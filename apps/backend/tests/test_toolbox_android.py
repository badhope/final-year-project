from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from httpx import AsyncClient
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_official_android_downloads(
    client: AsyncClient, admin_user: dict, db_session: AsyncSession
) -> None:
    official = "https://rubbish.argjiemi.cn/assets/android/Rubbish-Android-0.3.0.apk"
    github = "https://github.com/badhope/rubbish/releases/download/android-v0.3.0/Rubbish-Android-0.3.0.apk"
    headers = {"Authorization": f"Bearer {admin_user['token']}"}
    other = await client.post(
        "/api/toolbox/admin/items",
        headers=headers,
        json={
            "slug": "ordinary-tool",
            "name": "Another tool",
            "category": "finder",
            "summary": "An ordinary entry.",
            "caveat": "Requires internet access.",
            "url": official,
        },
    )
    assert other.status_code == 201, other.text

    def seed(connection: Connection) -> None:
        scripts = ScriptDirectory(str(Path(__file__).resolve().parents[1] / "alembic"))
        revision = scripts.get_revision("117_toolbox_android")
        assert revision is not None
        with Operations.context(MigrationContext.configure(connection)):
            revision.module.upgrade()

    await (await db_session.connection()).run_sync(seed)
    await db_session.commit()
    listed = (await client.get("/api/toolbox")).json()["items"]
    assert [item["slug"] for item in listed[:2]] == ["rubbish-android", "ordinary-tool"]
    assert listed[1]["github_download_url"] is None
    detail = (await client.get("/api/toolbox/rubbish-android")).json()["item"]
    assert listed[0]["url"] == detail["url"] == official
    assert listed[0]["github_download_url"] == detail["github_download_url"] == github
    for word in ("Android", "安卓", "APK"):
        result = await client.get("/api/toolbox", params={"category": "tool", "q": word})
        assert [item["id"] for item in result.json()["items"]] == [detail["id"]]

    updated = await client.patch(
        f"/api/toolbox/admin/items/{detail['id']}",
        headers=headers,
        json={"url": official.replace("0.3.0", "0.4.0")},
    )
    assert updated.status_code == 200, updated.text
    await (await db_session.connection()).run_sync(seed)
    await db_session.commit()
    item = (await client.get("/api/toolbox/rubbish-android")).json()["item"]
    assert item["id"] == detail["id"]
    assert item["github_download_url"] == github.replace("0.3.0", "0.4.0")
