"""Password hashing + JWT issuing/decoding.

Tokens carry ``sub`` (user id) and ``token_version``. The user table stores
``token_version``; bumping it on logout/password change invalidates every
previously-issued token without a denylist.

Refresh tokens additionally carry ``rtv`` (refresh_token_version) — a
counter independent from ``token_version``. It is bumped only on bulk
revocation (``/auth/revoke-all``, password change), invalidating every
outstanding refresh token at once. A single ``/auth/refresh`` does NOT
bump ``rtv``: the consumed token's ``jti`` is added to the denylist
instead, so the user's other devices keep working. Bumping ``rtv`` per
refresh would revoke every other session and break multi-device use.

Signing key rotation (M3 hardening): JWT signing + verification lives
in ``app.core.key_rotation``. ``encode_jwt`` always signs with the
*current* key (``settings.secret_key``); ``decode_jwt`` tries the
current key then every entry in ``settings.previous_secret_keys``.
Operators rotate by setting a new ``RUBBISH_SECRET_KEY`` and the
old one in ``RUBBISH_PREVIOUS_SECRET_KEYS`` (comma-separated,
newest first) and then calling ``POST /api/admin/security/reload``
or ``app.core.key_rotation.reload_settings()``.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, TypedDict

import bcrypt

from app.core.key_rotation import decode_jwt, encode_jwt


class TokenClaims(TypedDict):
    sub: str
    token_version: int
    type: Literal["access", "refresh"]
    exp: datetime


# bcrypt 的安全输入上限：超过 72 字节的部分它根本不参与运算，
# 而 bcrypt 5.x 对超长输入直接抛 ValueError。中文口令 24 个字就到 72 字节，
# 而注册表单允许 128 字符——不处理就是「用户合规长度口令 → 注册 500」。
_BCRYPT_MAX_BYTES = 72

# 常见弱口令：长度够（≥8），但任何人拿到库第一秒就会试的那几个。
# 这里只收「确定是弱」的，不做复杂度规则——强制数字+符号只会把口令
# 逼成 Passw0rd!，可猜度并不会下降。拒绝黑名单，剩下的交给长度和密码管理器。
WEAK_PASSWORDS = frozenset(
    {
        "12345678",
        "123456789",
        "1234567890",
        "12345678910",
        "123456abc",
        "11111111",
        "00000000",
        "88888888",
        "66666666",
        "password",
        "password1",
        "password123",
        "passw0rd",
        "qwerty12",
        "qwertyui",
        "qwerty123",
        "abcdefgh",
        "abcd1234",
        "1qaz2wsx",
        "zaq12wsx",
        "iloveyou",
        "admin123",
        "letmein1",
        "welcome1",
        "changeme",
        "woaini1314",
        "5201314520",
        "a1234567",
        "aaaaaaaa",
        "aaaaaaaaaa",
        "bbbbbbbb",
    }
)


def is_weak_password(password: str) -> bool:
    """长度合规但一眼可猜的口令。#1 黑白名单，#2 同一字符重复。"""
    normalised = password.strip().lower()
    if normalised in WEAK_PASSWORDS:
        return True
    # 键盘顺序的一半：去掉首字符后仍是纯递增/递减序列（如 "abcdefgh"）。
    if len(normalised) >= 6:
        step = ord(normalised[1]) - ord(normalised[0])
        if step in (1, -1) and all(
            ord(normalised[i + 1]) - ord(normalised[i]) == step
            for i in range(len(normalised) - 1)
        ):
            return True
    return False


def _bcrypt_secret(password: str) -> bytes:
    """把任意长度的口令折进 bcrypt 的安全区间（≤72 字节时原样返回）。

    超过 72 字节时先 SHA-256 再取 hex（64 字节），所以长口令的每一位都参与
    校验，而不是被截断成「前 72 字节相同即通过」。
    """
    raw = password.encode("utf-8")
    if len(raw) <= _BCRYPT_MAX_BYTES:
        return raw
    return hashlib.sha256(raw).hexdigest().encode("ascii")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(_bcrypt_secret(password), bcrypt.gensalt()).decode("ascii")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        if bcrypt.checkpw(_bcrypt_secret(plain), hashed.encode("ascii")):
            return True
        raw = plain.encode("utf-8")
        if len(raw) > _BCRYPT_MAX_BYTES:
            # 兼容历史：bcrypt 4.x 对超长口令静默截断到 72 字节，
            # 老库里这类哈希只有截断版本能核对上。
            return bcrypt.checkpw(raw[:_BCRYPT_MAX_BYTES], hashed.encode("ascii"))
        return False
    except (ValueError, TypeError):
        # 库里存了非 bcrypt 哈希（历史迁移/脏数据）：判为不匹配，不要 500。
        from app.core.logging import get_logger

        get_logger("rubbish.security").warning("password_hash_unreadable")
        return False


def _create_token(
    data: dict[str, Any],
    expires_delta: timedelta,
    token_type: Literal["access", "refresh", "2fa_pending"],
) -> str:
    to_encode = data.copy()
    expire = datetime.now(UTC) + expires_delta
    to_encode.update({"exp": expire, "type": token_type})
    return encode_jwt(to_encode)


def create_access_token(data: dict[str, Any]) -> str:
    return _create_token(
        data,
        timedelta(minutes=_get_access_token_expire_minutes()),
        "access",
    )


def create_refresh_token(data: dict[str, Any]) -> str:
    return _create_token(
        data,
        timedelta(days=_get_refresh_token_expire_days()),
        "refresh",
    )


def _get_access_token_expire_minutes() -> int:
    """Read access-token TTL from settings at call time (so a hot reload
    picks up the new TTL without restarting the process)."""
    from app.core.config import get_settings

    return get_settings().access_token_expire_minutes


def _get_refresh_token_expire_days() -> int:
    """Read refresh-token TTL from settings at call time."""
    from app.core.config import get_settings

    return get_settings().refresh_token_expire_days


def token_version_matches(payload: dict[str, Any] | None, expected_version: int) -> bool:
    """Return True if the access-token payload carries the expected ``token_version``."""
    if payload is None:
        return False
    return payload.get("token_version") == expected_version


def refresh_token_version_matches(payload: dict[str, Any] | None, expected_version: int) -> bool:
    """Return True if the refresh-token payload carries the expected ``rtv``.

    ``rtv`` (refresh_token_version) is independent from ``token_version``
    so refresh rotation does not invalidate outstanding access tokens.
    """
    if payload is None:
        return False
    return payload.get("rtv") == expected_version


def decode_token(
    token: str, expected_type: Literal["access", "refresh"] | None = None
) -> dict[str, Any] | None:
    return decode_jwt(token, expected_type=expected_type)


def decode_access_token(token: str) -> dict[str, Any] | None:
    return decode_token(token, expected_type="access")


def create_account_restore_token(
    user_id: int, tenant_id: str, token_version: int, expires_at: datetime
) -> str:
    return encode_jwt(
        {
            "type": "account_restore",
            "sub": str(user_id),
            "tenant_id": tenant_id,
            "token_version": token_version,
            "exp": expires_at,
        }
    )


def decode_account_restore_token(token: str) -> dict[str, Any] | None:
    return decode_jwt(token, expected_type="account_restore")


def decode_refresh_token(token: str) -> dict[str, Any] | None:
    return decode_token(token, expected_type="refresh")
