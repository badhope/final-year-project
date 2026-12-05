"""Minimal DKIM signing (relaxed/relaxed, RSA-SHA256) for outbound mail.

Why this exists: the site sends invitations / verdicts through a shared relay
(腾讯企业邮). Until the relay signs for our own domain, DMARC at
``p=quarantine`` has nothing to align against once a message is forwarded, so
forwarded copies land in spam. Signing here, with a key we control, makes the
message survive forwarding regardless of what the relay adds.

No new dependency: ``cryptography`` is already required for password hashing.

Scope is deliberately small — sign a handful of stable headers, relaxed
canonicalisation for both headers and body, no body length limit (l=), no
``z=``/``i=``. That is what receivers actually verify.
"""

from __future__ import annotations

import base64
import hashlib
import re
import time
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

# Headers we always try to sign, in the order they appear in ``h=``. Only the
# ones actually present in the message are listed; ``from`` must be one of them
# (RFC 6376 §5.4).
_SIGNED_HEADERS = (
    "from",
    "to",
    "subject",
    "date",
    "message-id",
    "mime-version",
    "content-type",
    "content-transfer-encoding",
)

_WSP_RUN = re.compile(rb"[ \t]+")
_EDGE_WSP = re.compile(rb"^[ \t]+|[ \t]+$")


def _canon_header(name: bytes, value: bytes) -> bytes:
    """Relaxed header canonicalisation: unfold, collapse WSP, lowercase name."""
    unfolded = value.replace(b"\r\n", b"")
    collapsed = _WSP_RUN.sub(b" ", unfolded).strip(b" \t")
    return name.strip().lower() + b":" + collapsed + b"\r\n"


def _split_message(raw: bytes) -> tuple[list[tuple[bytes, bytes]], bytes]:
    head, separator, body = raw.partition(b"\r\n\r\n")
    if not separator:
        head, body = raw, b""
    fields: list[tuple[bytes, bytes]] = []
    for line in head.split(b"\r\n"):
        if not line:
            continue
        if line[:1] in (b" ", b"\t") and fields:
            # Folded continuation line: keep the CRLF so unfolding has something
            # to remove, exactly like the bytes a verifier will see.
            name, value = fields[-1]
            fields[-1] = (name, value + b"\r\n" + line)
            continue
        name, _, value = line.partition(b":")
        fields.append((name, _EDGE_WSP.sub(b"", value)))
    return fields, body


def _canon_body(body: bytes) -> bytes:
    """Relaxed body canonicalisation: collapse WSP, drop trailing empty lines."""
    lines = [ln.rstrip(b" \t") for ln in _WSP_RUN.sub(b" ", body).split(b"\r\n")]
    while lines and not lines[-1]:
        lines.pop()
    if not lines:
        return b""
    return b"\r\n".join(lines) + b"\r\n"


def _body_hash(body: bytes) -> str:
    return base64.b64encode(hashlib.sha256(_canon_body(body)).digest()).decode("ascii")


@lru_cache(maxsize=8)
def _load_key(path: str, mtime_ns: int) -> rsa.RSAPrivateKey:
    """Load (and cache) an unencrypted PEM RSA key; ``mtime_ns`` busts the cache."""
    del mtime_ns  # only part of the cache key
    pem = Path(path).read_bytes()
    return serialization.load_pem_private_key(pem, password=None)  # type: ignore[return-value]


def _private_key(path: str) -> rsa.RSAPrivateKey:
    stat = Path(path).stat()
    return _load_key(path, stat.st_mtime_ns)


def sign_message(
    raw: bytes,
    *,
    domain: str,
    selector: str,
    private_key_path: str,
    now: int | None = None,
) -> bytes:
    """Return ``raw`` with a ``DKIM-Signature`` header prepended.

    ``raw`` must already use CRLF line endings (``email.policy.SMTP`` serialises
    that way); the returned bytes are what should go on the wire, because the
    body hash covers these exact bytes.
    """
    if not domain or not selector or not private_key_path:
        raise ValueError("dkim: domain, selector and key path are all required")

    fields, body = _split_message(raw)
    present: dict[bytes, bytes] = {}
    for name, value in fields:
        present.setdefault(name.strip().lower(), value)

    signed = [h.encode("ascii") for h in _SIGNED_HEADERS if h.encode("ascii") in present]
    if not signed:
        raise ValueError("dkim: message has none of the signable headers")

    timestamp = int(time.time()) if now is None else now
    body_hash = _body_hash(body)
    h_list = ":".join(item.decode("ascii") for item in signed)
    unsigned_value = (
        f"v=1; a=rsa-sha256; c=relaxed/relaxed; d={domain}; s={selector}; "
        f"t={timestamp}; bh={body_hash}; h={h_list}; b="
    )

    signing_bytes = _canon_header(b"DKIM-Signature", unsigned_value.encode("ascii"))
    for item in signed:
        signing_bytes += _canon_header(item, present[item])

    signature = _private_key(private_key_path).sign(
        signing_bytes, padding.PKCS1v15(), hashes.SHA256()
    )
    final_value = unsigned_value + base64.b64encode(signature).decode("ascii")
    header = b"DKIM-Signature: " + final_value.encode("ascii") + b"\r\n"
    return header + raw


def signable_headers(raw: bytes) -> Iterable[str]:
    """Header names this module would sign for a given message (for tests/debug)."""
    fields, _ = _split_message(raw)
    present = {name.strip().lower() for name, _ in fields}
    return [h for h in _SIGNED_HEADERS if h.encode("ascii") in present]
