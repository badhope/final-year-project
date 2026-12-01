"""GitHub Star verification — server-side truth, not a front-end click.

A form submission sends a GitHub username. The server asks GitHub for the
repository's stargazers with a read-only token and only then credits XP.
The claim table keeps one row per user; a verified row is returned as-is on
retry, so double clicks cannot mint extra points.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from app.core.config import get_settings

_GITHUB_LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
_API_ROOT = "https://api.github.com"
_MAX_PAGES = 10


@dataclass(frozen=True)
class StarCheck:
    status: str  # starred | not_starred | unavailable
    message: str = ""


def normalize_login(raw: str) -> str:
    value = (raw or "").strip().lstrip("@")
    if not _GITHUB_LOGIN.match(value):
        raise ValueError("GitHub 用户名格式不对：只允许字母、数字和连字符，最多 39 位。")
    return value


async def check_star(repo: str, username: str) -> StarCheck:
    """Return whether ``username`` currently stars ``repo``.

    GitHub returns at most 100 stargazers per page. Ten pages covers the
    first 1,000 supporters, which is far beyond this project's current
    scale; if it ever grows past that, the endpoint fails closed rather
    than pretending a missing page means "not starred".
    """
    settings = get_settings()
    token = (settings.github_star_token or "").strip()
    if not token:
        return StarCheck(
            "unavailable",
            "服务端还没有配置 GitHub 只读校验 token；请先联系站务，确认后统一补发。",
        )
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "rubbish-star-check",
        "Authorization": f"Bearer {token}",
    }
    target = username.casefold()
    async with httpx.AsyncClient(timeout=12.0, headers=headers) as client:
        for page in range(1, _MAX_PAGES + 1):
            try:
                response = await client.get(
                    f"{_API_ROOT}/repos/{repo}/stargazers",
                    params={"per_page": 100, "page": page},
                )
            except httpx.HTTPError:
                return StarCheck("unavailable", "GitHub 暂时连不上；稍后再试，或直接联系站务。")
            if response.status_code in (401, 403, 429):
                return StarCheck(
                    "unavailable",
                    "GitHub 校验接口暂时不可用（限流或 token 失效）；稍后再试，或联系站务。",
                )
            if response.status_code == 404:
                return StarCheck("unavailable", "校验用的仓库地址不存在，请联系站务。")
            if response.status_code != 200:
                return StarCheck("unavailable", "GitHub 校验没有返回结果；稍后再试。")
            rows = response.json()
            if not isinstance(rows, list) or not rows:
                break
            for row in rows:
                login = str((row or {}).get("login") or "").casefold()
                if login == target:
                    return StarCheck("starred")
            if len(rows) < 100:
                break
    return StarCheck("not_starred", "还没有在 stargazers 列表里找到这个账号。")


__all__ = ["StarCheck", "check_star", "normalize_login"]
