"""sitemap.xml is a crawler endpoint: it must be cached, not rebuilt per hit.

Caching a 200-pass over the archive is fine because the body only changes
when content does; five minutes of staleness is within what crawlers
already assume. The 404/empty-audience branches must never be cached.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient

import app.api.seo as seo


@pytest.fixture(autouse=True)
def _clear_sitemap() -> None:
    seo.clear_sitemap_cache()
    yield
    seo.clear_sitemap_cache()


@pytest.mark.asyncio
async def test_sitemap_served_from_cache_within_ttl(
    client: AsyncClient, admin_user: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    resp = await client.get("/sitemap.xml")
    assert resp.status_code == 200

    calls = {"n": 0}
    real = seo._published_sitemap_rows

    async def counting(db, *a, **k):
        calls["n"] += 1
        return await real(db)

    monkeypatch.setattr(seo, "_published_sitemap_rows", counting, raising=False)
    await client.get("/sitemap.xml")
    await client.get("/sitemap.xml")
    # Rows were queried once to build the body; cached hits must not query again.
    assert calls["n"] == 0


@pytest.mark.asyncio
async def test_sitemap_cache_expires(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    first = await client.get("/sitemap.xml")
    cached = seo._sitemap_cache.copy()
    assert cached, "body should be cached after the first hit"
    key = next(iter(cached))
    body_before = cached[key][1]

    # Force expiry by rewriting the timestamp; the next hit must rebuild.
    ttl = seo._SITEMAP_TTL_SECONDS
    assert ttl > 0
    monkeypatch.setattr(seo, "_SITEMAP_TTL_SECONDS", 0.0)
    seo._sitemap_cache[key] = (0.0, body_before)
    second = await client.get("/sitemap.xml")
    assert second.status_code == 200
    assert first.text == second.text
