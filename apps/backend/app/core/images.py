"""Shared image upload rules for user-generated content.

论坛、作品正文、后续的评论/消息都只接受浏览器能直接显示的四种位图。
SVG 不能收——SVG 可带脚本和外部引用，不能和正文 Markdown 共享同源执行权限。
"""

from __future__ import annotations

import re

IMAGE_MAX_BYTES = 5 * 1024 * 1024
IMAGE_MIME_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/gif": ".gif",
    "image/webp": ".webp",
}
IMAGE_NAME_RE = re.compile(r"^[0-9a-f]{32}\.(png|jpg|gif|webp)$")
IMAGE_EXT_MIME = {ext.lstrip("."): mime for mime, ext in IMAGE_MIME_EXT.items()}
IMAGE_CACHE_HEADERS = {"Cache-Control": "public, max-age=31536000, immutable"}

# 头像/列表缩略图只接受有限几档宽度：任意宽度都会生成一个新缓存对象，
# 放开整数会让一个匿名循环把磁盘打满。调用方取最接近的一档。
THUMBNAIL_WIDTHS = (32, 48, 64, 96, 128, 160, 192, 256, 384, 512, 768, 1024, 1280, 1600)
THUMBNAIL_QUALITY = 82
# 缩略图解码上限：5MB 的 PNG 可以声明成几万像素见方，直接丢给解码器
# 会把内存打穿。超过这个尺寸就不做缩略图，继续发原图。
THUMBNAIL_MAX_SOURCE_PIXELS = 16_000_000
THUMBNAIL_MAX_OUTPUT_PIXELS = 8_000_000


def image_pixel_size(contents: bytes, ext: str) -> tuple[int, int] | None:
    """Read width/height from the header without decoding pixels.

    PyMuPDF's ``Pixmap(contents)`` decodes the whole image. A 5 MB crafted
    PNG can be 20k×20k, so the thumbnail path must know the declared size
    before it hands the bytes to a decoder.
    """
    ext = ext.lower().lstrip(".")
    try:
        if ext == "png" and contents.startswith(b"\x89PNG\r\n\x1a\n"):
            return int.from_bytes(contents[16:20], "big"), int.from_bytes(
                contents[20:24], "big"
            )
        if ext == "gif" and contents.startswith((b"GIF87a", b"GIF89a")):
            return int.from_bytes(contents[6:8], "little"), int.from_bytes(
                contents[8:10], "little"
            )
        if ext == "jpeg" or ext == "jpg":
            return _jpeg_pixel_size(contents)
        if ext == "webp" and contents.startswith(b"RIFF") and contents[8:12] == b"WEBP":
            return _webp_pixel_size(contents)
    except (IndexError, ValueError):
        return None
    return None


def _jpeg_pixel_size(contents: bytes) -> tuple[int, int] | None:
    if not contents.startswith(b"\xff\xd8"):
        return None
    index = 2
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while index + 9 < len(contents):
        if contents[index] != 0xFF:
            index += 1
            continue
        marker = contents[index + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            index += 2
            continue
        length = int.from_bytes(contents[index + 2 : index + 4], "big")
        if length < 2:
            return None
        if marker in sof_markers:
            height = int.from_bytes(contents[index + 5 : index + 7], "big")
            width = int.from_bytes(contents[index + 7 : index + 9], "big")
            return width, height
        index += 2 + length
    return None


def _webp_pixel_size(contents: bytes) -> tuple[int, int] | None:
    chunk = contents[12:16]
    if chunk == b"VP8X":
        width = 1 + int.from_bytes(contents[24:27], "little")
        height = 1 + int.from_bytes(contents[27:30], "little")
        return width, height
    if chunk == b"VP8 ":
        # 3-byte frame tag, 3-byte start code, then 14-bit width/height.
        width = int.from_bytes(contents[26:28], "little") & 0x3FFF
        height = int.from_bytes(contents[28:30], "little") & 0x3FFF
        return width, height
    if chunk == b"VP8L" and contents[20] == 0x2F:
        bits = int.from_bytes(contents[21:25], "little")
        width = 1 + (bits & 0x3FFF)
        height = 1 + ((bits >> 14) & 0x3FFF)
        return width, height
    return None


def quantize_thumbnail_width(width: int) -> int:
    """把请求宽度收敛到最近的标准档，避免缓存键无限膨胀。"""
    return min(THUMBNAIL_WIDTHS, key=lambda item: (abs(item - width), item))


def thumbnail_storage_key(filename: str, width: int) -> str:
    """缩略图不覆盖原图，按源文件名 + 宽度单独存一份。"""
    stem = filename.rsplit(".", 1)[0]
    return f"media/thumbs/{stem}.w{width}.jpg"


def image_magic_ok(contents: bytes, mime: str) -> bool:
    """Check the file signature, not just the client-declared MIME."""
    if mime == "image/png":
        return contents.startswith(b"\x89PNG\r\n\x1a\n")
    if mime == "image/jpeg":
        return contents.startswith(b"\xff\xd8\xff")
    if mime == "image/gif":
        return contents.startswith((b"GIF87a", b"GIF89a"))
    if mime == "image/webp":
        return contents.startswith(b"RIFF") and contents[8:12] == b"WEBP"
    return False


def image_mime_for_name(filename: str) -> str:
    """Resolve MIME only for the four allowed extensions (or raise KeyError)."""
    return IMAGE_EXT_MIME[filename.rsplit(".", 1)[1]]
