from __future__ import annotations
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_anon_used(client: AsyncClient, admin_user: dict) -> None:
    h = {"Authorization": f"Bearer {admin_user['token']}"}
    c = await client.post("/api/toolbox/admin/items", json={
        "slug":"anon-used","name":"匿名点","url":"https://example.org/","category":"tool",
        "summary":"用途","caveat":"代价"}, headers=h)
    print("CREATE", c.status_code)
    iid = c.json()["id"]
    r = await client.post(f"/api/toolbox/items/{iid}/used")
    print("STATUS", r.status_code, r.text[:500])
