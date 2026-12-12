from __future__ import annotations

from httpx import AsyncClient

from app.core.images import image_pixel_size, quantize_thumbnail_width

_PNG = b"\x89PNG\r\n\x1a\n" + b"test"


def test_image_pixel_size_reads_headers_without_decoding() -> None:
    import pymupdf

    png = _real_png(width=640, height=360)
    assert image_pixel_size(png, "png") == (640, 360)
    with pymupdf.open() as document:
        page = document.new_page(width=800, height=600)
        page.draw_rect(pymupdf.Rect(0, 0, 800, 600), color=None, fill=(0.8, 0.2, 0.1))
        jpeg = document.load_page(0).get_pixmap(alpha=False).tobytes("jpeg")
    assert image_pixel_size(jpeg, "jpg") == (800, 600)

    # 手写最小 WebP VP8L / GIF 头，只验证尺寸读取，不做像素解码。
    bits = (320 - 1) | ((200 - 1) << 14)
    payload = b"\x2f" + bits.to_bytes(4, "little")
    chunk = b"VP8L" + len(payload).to_bytes(4, "little") + payload
    webp = b"RIFF" + (4 + len(chunk)).to_bytes(4, "little") + b"WEBP" + chunk
    assert image_pixel_size(webp, "webp") == (320, 200)
    gif = b"GIF89a" + (320).to_bytes(2, "little") + (200).to_bytes(2, "little") + b"\x00" * 10
    assert image_pixel_size(gif, "gif") == (320, 200)


def test_thumbnail_widths_keep_large_display_sizes() -> None:
    """头像/列表要小图，但封面、横幅仍需要 1600 档，不能被截成 512。"""
    assert quantize_thumbnail_width(96) == 96
    assert quantize_thumbnail_width(1200) == 1280
    assert quantize_thumbnail_width(1600) == 1600


def _real_png(width: int = 640, height: int = 360) -> bytes:
    """A decodable PNG, so thumbnail generation has real pixels to resize."""
    import pymupdf

    with pymupdf.open() as document:
        page = document.new_page(width=width, height=height)
        page.draw_rect(pymupdf.Rect(0, 0, width, height), color=None, fill=(0.1, 0.5, 0.3))
        return document.load_page(0).get_pixmap(alpha=False).tobytes("png")


async def test_upload_media_image_and_read_it_back(client: AsyncClient, admin_user: dict) -> None:
    response = await client.post(
        "/api/media/images?purpose=submission",
        files={"file": ("figure.png", _PNG, "image/png")},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert response.status_code == 201
    url = response.json()["url"]
    assert url.startswith("/api/media/images/")

    read = await client.get(url)
    assert read.status_code == 200
    assert read.headers["content-type"] == "image/png"
    assert read.content == _PNG


async def test_upload_media_image_rejects_wrong_magic(
    client: AsyncClient, admin_user: dict
) -> None:
    response = await client.post(
        "/api/media/images",
        files={"file": ("figure.png", b"not-a-png", "image/png")},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert response.status_code == 400


async def test_upload_media_image_requires_auth(client: AsyncClient) -> None:
    response = await client.post(
        "/api/media/images",
        files={"file": ("figure.png", _PNG, "image/png")},
    )
    assert response.status_code == 401


async def test_upload_media_image_rejects_unknown_purpose(
    client: AsyncClient, admin_user: dict
) -> None:
    response = await client.post(
        "/api/media/images?purpose=avatar",
        files={"file": ("figure.png", _PNG, "image/png")},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert response.status_code == 422


async def test_shop_cover_has_its_own_media_purpose(client: AsyncClient, admin_user: dict) -> None:
    response = await client.post(
        "/api/media/images?purpose=shop",
        files={"file": ("cover.png", _PNG, "image/png")},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert response.status_code == 201
    url = response.json()["url"]
    read = await client.get(url)
    assert read.status_code == 200
    assert read.content == _PNG


async def test_media_image_thumbnail_is_smaller_and_original_stays_intact(
    client: AsyncClient, admin_user: dict
) -> None:
    original = _real_png()
    response = await client.post(
        "/api/media/images?purpose=forum",
        files={"file": ("avatar.png", original, "image/png")},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert response.status_code == 201, response.text
    url = response.json()["url"]

    thumb = await client.get(f"{url}?w=96")
    assert thumb.status_code == 200
    assert thumb.headers["content-type"] == "image/jpeg"
    assert thumb.headers["x-image-thumbnail"] == "96"
    assert len(thumb.content) < len(original)

    # 缓存命中仍是 JPEG；原图没有被缩略图覆盖。
    again = await client.get(f"{url}?w=96")
    assert again.status_code == 200
    assert again.content == thumb.content
    full = await client.get(url)
    assert full.status_code == 200
    assert full.headers["content-type"] == "image/png"
    assert full.content == original


async def test_media_image_thumbnail_uses_pixel_width_for_large_banner(
    client: AsyncClient, admin_user: dict
) -> None:
    """1920px 的图在 PyMuPDF 里是 1440pt，1600 档不能因此回退成原图。"""
    original = _real_png(width=1920, height=1080)
    response = await client.post(
        "/api/media/images?purpose=forum",
        files={"file": ("banner.png", original, "image/png")},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert response.status_code == 201, response.text
    url = response.json()["url"]

    thumb = await client.get(f"{url}?w=1600")
    assert thumb.status_code == 200
    assert thumb.headers["content-type"] == "image/jpeg"
    assert thumb.headers["x-image-thumbnail"] == "1600"
    import pymupdf

    pixmap = pymupdf.Pixmap(thumb.content)
    assert pixmap.width == 1600
    assert pixmap.height == 900


async def test_media_image_thumbnail_falls_back_for_undecodable_fake_png(
    client: AsyncClient, admin_user: dict
) -> None:
    response = await client.post(
        "/api/media/images?purpose=forum",
        files={"file": ("broken.png", _PNG, "image/png")},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert response.status_code == 201
    url = response.json()["url"]
    read = await client.get(f"{url}?w=96")
    assert read.status_code == 200
    assert read.headers["content-type"] == "image/png"
    assert read.content == _PNG
