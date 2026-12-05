"""PDF 页渲染必须离开事件循环。

公网的 `/{id}/export?format=png` 与 `/{id}/preview/{page}.png` 都是匿名可达的：
冷页会调 `pdftoppm` 子进程（超时 45s），直接跑会把单进程 uvicorn 的整个事件
循环冻住——一个访客连点几页，全站一起卡。这里用线程名断言渲染发生在工作线程。
"""

from __future__ import annotations

import inspect
import threading
from typing import Any

import pytest

from app.interfaces.http.catalog import routes as catalog_routes


def _one_page_pdf() -> bytes:
    import pymupdf

    doc = pymupdf.open()
    doc.new_page()
    doc.new_page()
    data: bytes = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def thread_log(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    log: list[str] = []

    def record() -> None:
        log.append(threading.current_thread().name)

    return log


def test_export_png_uses_thread_pool() -> None:
    """导出 PNG 分支唯一的重活（pdftoppm 子进程，超时 45s）必须走 to_thread。

    这个分支内部会递归调用自身去拿 PDF 缓存，没法在单测里绕开整条导出链，
    所以用源码断言守住「不许再改回同步调用」。
    """
    src = inspect.getsource(catalog_routes.export_resource_manuscript)
    assert "asyncio.to_thread(_pdf_page_png" in src


def test_source_preview_png_uses_thread_pool() -> None:
    from app.interfaces.http.submission import routes_files

    src = inspect.getsource(routes_files.preview_uploaded_source_page)
    assert "asyncio.to_thread(_render_source_page_png" in src


async def test_preview_page_renders_off_loop(
    thread_log: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf_bytes = _one_page_pdf()

    async def fake_load(*_a: Any, **_k: Any) -> tuple[Any, bytes]:
        return (object(), pdf_bytes)

    monkeypatch.setattr(catalog_routes, "_load_resource_preview_pdf", fake_load)

    real_render = catalog_routes._render_preview_png

    def spotting_render(pdf: bytes, page: int) -> bytes:
        thread_log.append(threading.current_thread().name)
        return real_render(pdf, page)

    monkeypatch.setattr(catalog_routes, "_render_preview_png", spotting_render)

    resp = await catalog_routes.preview_resource_page(
        resource_id=1,  # type: ignore[call-arg]
        page=1,
        db=object(),  # type: ignore[arg-type]
        viewer=None,
    )
    assert resp.status_code == 200
    assert resp.body.startswith(b"\x89PNG")
    assert thread_log and thread_log[0] != threading.current_thread().name
