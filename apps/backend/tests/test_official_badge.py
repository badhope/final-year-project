"""官方认证蓝标：编辑部默认带标，普通读者不带，非编制身份靠 is_verified 显式开启。"""

from __future__ import annotations

from conftest import auth_headers, register_user
from httpx import AsyncClient

from app.domain.users.badge import is_verified_badge
from tests.test_catalog import _SAMPLE


def test_badge_rule() -> None:
    assert is_verified_badge(True, "user", False) is True
    assert is_verified_badge(False, "editor", False) is True
    assert is_verified_badge(False, "editor_in_chief", False) is True
    assert is_verified_badge(False, "user", True) is True
    assert is_verified_badge(False, "reviewer", False) is False
    assert is_verified_badge(None, None, None) is False


async def test_comment_author_badge_flag(client: AsyncClient, admin_user: dict) -> None:
    resource = (
        await client.post(
            "/api/catalog",
            json={**_SAMPLE, "title": "Badge Target"},
            headers=auth_headers(admin_user),
        )
    ).json()
    reader = await register_user(client, email="badge-reader@example.com", username="badge_reader")

    for user, expected in ((reader, False), (admin_user, True)):
        posted = await client.post(
            "/api/comments",
            json={"resource_id": resource["id"], "body": f"来自 {user['username']} 的留言"},
            headers=auth_headers(user),
        )
        assert posted.status_code == 201
        assert posted.json()["author_verified"] is expected

    listing = (await client.get(f"/api/comments?resource_id={resource['id']}")).json()["data"]
    assert {row["author_verified"] for row in listing} == {True, False}
