"""导出抓图的安全边界：只许公网、只许图片、有体积上限、不许越界读本地文件。

这些用例都是「作者可控输入」的对抗路径：正文里的 URL / 路径由投稿人写，
服务端照做就等于把内网和本机文件当成图床。
"""

from __future__ import annotations

import socket
from pathlib import Path
from typing import Any

import pytest

from app.core import image_fetch
from app.domain.submission.docx_template import _add_picture

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 8


def _fake_addrinfo(ip: str) -> list[tuple[Any, ...]]:
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443))]


@pytest.mark.parametrize(
    ("ip", "expected"),
    [
        ("8.8.8.8", True),
        ("127.0.0.1", False),
        ("10.1.2.3", False),
        ("192.168.1.1", False),
        ("169.254.169.254", False),
        ("::1", False),
        ("fd00::1", False),
    ],
)
def test_host_is_public(monkeypatch: pytest.MonkeyPatch, ip: str, expected: bool) -> None:
    monkeypatch.setattr(
        image_fetch.socket,
        "getaddrinfo",
        lambda *a, **k: _fake_addrinfo(ip),  # type: ignore[arg-type]
    )
    assert image_fetch.host_is_public("example.com") is expected


def test_host_is_public_rejects_unresolvable(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_a: Any, **_k: Any) -> Any:
        raise socket.gaierror("no such host")

    monkeypatch.setattr(image_fetch.socket, "getaddrinfo", boom)
    assert image_fetch.host_is_public("does-not-exist.invalid") is False


def test_fetch_rejects_private_host(monkeypatch: pytest.MonkeyPatch) -> None:
    """即使能解析，指向内网也不取：连 opener 都不许开。"""
    monkeypatch.setattr(
        image_fetch.socket,
        "getaddrinfo",
        lambda *a, **k: _fake_addrinfo("169.254.169.254"),  # type: ignore[arg-type]
    )

    def fail(*_a: Any, **_k: Any) -> Any:
        raise AssertionError("private host must not be fetched")

    monkeypatch.setattr(image_fetch, "build_opener", fail)
    assert image_fetch.fetch_remote_image("https://metadata.internal/latest") is None


def test_fetch_rejects_non_http_scheme() -> None:
    assert image_fetch.fetch_remote_image("file:///etc/passwd") is None
    assert image_fetch.fetch_remote_image("ftp://example.com/a.png") is None


def test_sniff_image_mime() -> None:
    assert image_fetch.sniff_image_mime(PNG_BYTES) == "image/png"
    assert image_fetch.sniff_image_mime(b"\xff\xd8\xff\xe0") == "image/jpeg"
    assert image_fetch.sniff_image_mime(b"GIF89a....") == "image/gif"
    assert image_fetch.sniff_image_mime(b"<html>not an image</html>") is None


class _FakeResp:
    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = chunks

    def read(self, _n: int = -1) -> bytes:
        return self._chunks.pop(0) if self._chunks else b""

    def __enter__(self) -> _FakeResp:
        return self

    def __exit__(self, *_a: Any) -> None:
        return None


def test_fetch_enforces_size_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        image_fetch.socket,
        "getaddrinfo",
        lambda *a, **k: _fake_addrinfo("8.8.8.8"),  # type: ignore[arg-type]
    )
    monkeypatch.setattr(
        image_fetch,
        "build_opener",
        lambda *a, **k: type(
            "O", (), {"open": lambda self, req, timeout: _FakeResp([PNG_BYTES, b"x" * 9000])}
        )(),
    )
    assert image_fetch.fetch_remote_image("https://example.com/big.png", max_bytes=8000) is None


def test_fetch_rejects_non_image_body(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        image_fetch.socket,
        "getaddrinfo",
        lambda *a, **k: _fake_addrinfo("8.8.8.8"),  # type: ignore[arg-type]
    )
    monkeypatch.setattr(
        image_fetch,
        "build_opener",
        lambda *a, **k: type(
            "O", (), {"open": lambda self, req, timeout: _FakeResp([b"<html>hi</html>"])}
        )(),
    )
    assert image_fetch.fetch_remote_image("https://example.com/x.png") is None


def test_redirect_is_not_followed(monkeypatch: pytest.MonkeyPatch) -> None:
    """公网 URL 302 到内网地址不能被打：入口校验通过后也不许跟跳转。"""
    import http.server
    import threading

    class RedirectToMetadata(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(302)
            self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
            self.end_headers()

        def log_message(self, *_a: Any) -> None:
            return None

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RedirectToMetadata)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    # 绕过入口的「必须是公网」检查，专门验证重定向这一道闸。
    monkeypatch.setattr(image_fetch, "host_is_public", lambda *a, **k: True)
    try:
        url = f"http://127.0.0.1:{server.server_port}/logo.png"
        assert image_fetch.fetch_remote_image(url) is None
    finally:
        server.shutdown()
        server.server_close()


def test_local_picture_cannot_escape_base_dir(tmp_path: Path) -> None:
    """正文里写绝对路径（别的用户目录/私有文件）不应被读进下载件。"""
    outside = tmp_path.parent / "secret.png"
    outside.write_bytes(PNG_BYTES)
    base = tmp_path / "content"
    base.mkdir()
    assert _add_picture(_FakeDoc(), str(outside), base) is False
    assert _add_picture(_FakeDoc(), "../secret.png", base) is False


class _FakeDoc:
    def __init__(self) -> None:
        self.paragraphs: list[Any] = [type("P", (), {"alignment": None})()]

    def add_picture(self, *_a: Any, **_k: Any) -> None:
        raise AssertionError("must not embed outside image")
