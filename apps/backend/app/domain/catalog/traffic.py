"""First-party traffic source labels for creator analytics.

The frontend sends the immediate in-app entry point when one page opens
another.  Everything is aggregate: no reader identity, no full URL storage
beyond the already-existing referrer field, and no third-party SDK.
"""

from __future__ import annotations

from collections.abc import Iterable
from urllib.parse import urlsplit

SOURCE_LABELS: dict[str, str] = {
    "home": "首页",
    "search": "搜索",
    "following": "关注",
    "series": "系列",
    "internal": "站内其他",
    "external": "外链",
    "direct": "直接访问",
    "unknown": "未分类",
}
SOURCE_ORDER = tuple(SOURCE_LABELS)


def path_source(path: str) -> str:
    """Classify an internal path such as ``/explore?tab=following``."""
    cleaned = path.strip()
    if not cleaned.startswith("/"):
        return "unknown"
    parts = urlsplit(cleaned)
    route = parts.path
    query = parts.query
    if route == "/":
        return "home"
    if route.startswith("/search"):
        return "search"
    if route.startswith("/explore"):
        return "following" if "tab=following" in query else "internal"
    if route.startswith("/series"):
        return "series"
    return "internal"


def classify_page_view_source(source: str | None, referrer: str | None) -> str:
    """Prefer the explicit current source, then fall back for legacy rows."""
    if source in SOURCE_LABELS:
        return source
    if not referrer:
        return "direct"
    value = referrer.strip()
    if not value:
        return "direct"
    if value.startswith("/"):
        return path_source(value)
    if value.startswith(("http://", "https://")):
        return "external"
    return "direct"


def summarize_sources(
    rows: Iterable[tuple[str | None, str | None, int]],
) -> list[dict[str, object]]:
    """Return ordered source rows with integer counts and rounded percent."""
    counts: dict[str, int] = {key: 0 for key in SOURCE_ORDER}
    for source, referrer, count in rows:
        counts[classify_page_view_source(source, referrer)] += int(count or 0)
    total = sum(counts.values())
    non_zero = [key for key in SOURCE_ORDER if counts[key]]
    items: list[dict[str, object]] = []
    running = 0.0
    for index, key in enumerate(non_zero):
        value = counts[key]
        if index == len(non_zero) - 1:
            # 最后一项吃掉四舍五入的尾差，保证展示占比合计为 100%。
            percent = round(100.0 - running, 1)
        else:
            percent = round(value * 100 / total, 1) if total else 0.0
            running += percent
        items.append(
            {
                "key": key,
                "label": SOURCE_LABELS[key],
                "views": value,
                "percent": percent,
            }
        )
    return items


__all__ = [
    "SOURCE_LABELS",
    "SOURCE_ORDER",
    "classify_page_view_source",
    "path_source",
    "summarize_sources",
]
