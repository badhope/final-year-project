"""口令哈希的边界用例：超长口令、历史截断哈希、脏哈希。"""

from __future__ import annotations

import uuid

import bcrypt
import pytest
from conftest import AGREEMENT_VERSION
from httpx import AsyncClient

from app.core.security import hash_password, is_weak_password, verify_password

LONG_CJK = "口" * 40  # 120 字节，超过 bcrypt 的 72 字节上限
LONG_ASCII = "a" * 128  # 表单允许的最大长度


def test_long_passwords_hash_and_verify() -> None:
    for password in (LONG_CJK, LONG_ASCII):
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True
        assert verify_password(password + "x", hashed) is False


def test_long_password_beyond_72_bytes_is_not_truncated() -> None:
    """前 72 字节相同的两个长口令不能互相通过（拒绝截断等价）。"""
    base = "a" * 72
    hashed = hash_password(base + "AAA")
    assert verify_password(base + "AAA", hashed) is True
    assert verify_password(base + "BBB", hashed) is False


def test_regular_password_round_trip() -> None:
    hashed = hash_password("AdminPassw0rdLong")
    assert verify_password("AdminPassw0rdLong", hashed) is True
    assert verify_password("AdminPassw0rdLonf", hashed) is False


def test_legacy_truncated_hash_still_verifies() -> None:
    """bcrypt 4.x 时代对长口令静默截断：老库里的哈希要能继续登录。"""
    raw = LONG_CJK.encode("utf-8")
    legacy = bcrypt.hashpw(raw[:72], bcrypt.gensalt()).decode("ascii")
    assert verify_password(LONG_CJK, legacy) is True


def test_malformed_hash_returns_false() -> None:
    """非 bcrypt 哈希（历史迁移/脏数据）判失败，不能抛 ValueError 变 500。"""
    assert verify_password("whatever", "not-a-bcrypt-hash") is False
    assert verify_password("whatever", "") is False


@pytest.mark.parametrize("password", [LONG_CJK, LONG_ASCII])
async def test_register_and_login_with_long_password(client: AsyncClient, password: str) -> None:
    """表单允许 128 字符，中文口令 24 字即超 72 字节：注册/登录不能 500。"""
    suffix = uuid.uuid4().hex[:10]
    register = await client.post(
        "/api/auth/register",
        json={
            "accepted_agreement_version": AGREEMENT_VERSION,
            "email": f"long{suffix}@example.com",
            "username": f"longpw{suffix}",
            "password": password,
        },
    )
    assert register.status_code < 500, register.text
    login = await client.post(
        "/api/auth/login",
        json={"username": f"longpw{suffix}", "password": password},
    )
    assert login.status_code == 200, login.text
    assert login.json()["access_token"]


def test_weak_passwords_are_named_not_guessed() -> None:
    """黑名单只管「一眼可猜」的那几个，不做复杂度规则。"""
    for weak in ("12345678", "password", "password123", "qwerty123", "1qaz2wsx", "woaini1314"):
        assert is_weak_password(weak) is True
    # 长度合规、顺序递增的键盘串也算。
    assert is_weak_password("abcdefghij") is True


def test_reasonable_passwords_pass_the_gate() -> None:
    """长度够且有变化的应当放行——包括中文口令与整段重复的边界值。"""
    for ok in (
        "quiet-harbor-27",
        "rubbish-pass-9f2c",
        LONG_CJK,
        LONG_ASCII,
    ):
        assert is_weak_password(ok) is False
