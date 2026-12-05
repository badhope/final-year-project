"""预览文件渲染：把文章 Markdown 规范化为品牌 DOCX / PDF。

所有出口（发布自动生成、/file 下载、/preview 内联预览、后台回填）
共用这一份渲染逻辑。此前下载件在 HTTP 路由里临时拼元数据，后台任务
无法复用；现在题录口径在 ``export_meta``，正文清洗与渲染在这里。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.domain.catalog.export_meta import docx_meta_for_resource
from app.domain.submission.export_docs import preprocess_md


def redact_essay_sensitive(md_text: str, resource: Any) -> str:
    """娱乐轨正文里的个人邮箱/手机号对读者隐藏。

    论文轨保留通信作者邮箱（学术惯例）；娱乐轨面向大众，联系方式不应
    出现在网页、Word、PDF 任一出口。
    """
    if (getattr(resource, "content_track", "") or "").lower() != "essay":
        return md_text
    md_text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[邮箱已隐藏]", md_text)
    md_text = re.sub(r"(?<!\d)1[3-9]\d{9}(?!\d)", "[手机号已隐藏]", md_text)
    return md_text


def localize_catalog_images(md_text: str, resource_id: int, submission: Any) -> str:
    """把正文里的 /api/catalog/{id}/img/{n} 换成本地缓存绝对路径。

    下载件由同步的 python-docx 在请求线程里生成；若让它再 HTTP 请求同站
    /img/{n}，单 worker 会被自己阻塞，4 张图就能把下载拖过 30 秒。图片
    缓存本来就在 storage 的 ``<markdown_stem>.img/`` 下，直接读本地文件。
    """
    from app.core.config import get_settings
    from app.core.storage import get_storage

    if not submission or not submission.markdown_path:
        return md_text
    try:
        if get_storage().backend != "local":
            return md_text
        storage_root = Path(get_settings().storage_path)
        md_path = storage_root / submission.markdown_path
        img_dir = md_path.parent / f"{md_path.stem}.img"
        if not img_dir.is_dir():
            return md_text
    except Exception:
        return md_text

    pattern = re.compile(rf"(?:https://rubbish\.argjiemi\.cn)?/api/catalog/{resource_id}/img/(\d+)")

    def _replace(match: re.Match[str]) -> str:
        n = match.group(1)
        candidates = sorted(img_dir.glob(f"{n}.*"))
        return str(candidates[0]) if candidates else match.group(0)

    return pattern.sub(_replace, md_text)


def prepare_markdown(md_text: str, resource: Any, submission: Any) -> str:
    """统一正文预处理，保证网页、Word、PDF 三端同一份内容。"""
    md = preprocess_md(md_text or "")
    md = redact_essay_sensitive(md, resource)
    md = localize_catalog_images(md, int(getattr(resource, "id", 0) or 0), submission)
    return md


def render_docx(md_text: str, resource: Any, submission: Any) -> tuple[bytes, str]:
    """返回 (docx_bytes, 预处理后的 markdown)。"""
    # python-docx + lxml 约 0.5s 导入成本，只有真要出 DOCX 时才拉起来。
    from app.domain.submission.docx_template import build as build_docx

    md = prepare_markdown(md_text, resource, submission)
    meta = docx_meta_for_resource(resource, md)
    return build_docx(md, meta), md
