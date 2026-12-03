"""Layer drawings: the structure read from a manuscript, and who may have it.

- a layer is a section, measured in the width its sentences take when set
- tables, formulas, images, quotes and code are components, never text
- headings are body text: no heading leaves the server for a guest behind the wall
- the answer follows the access policy an admin can change, not only the environment
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import auth_headers
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import site_settings
from app.core.config import settings
from app.core.storage import get_storage
from app.domain.catalog.models import Resource
from app.domain.catalog.structure import (
    CODE,
    FORMULA,
    HEADING,
    IMAGE,
    PARAGRAPH,
    QUOTE,
    TABLE,
    measure,
    width,
)
from app.domain.submission.models import Submission

MANUSCRIPT = """# 潮汐表

## 摘要

一句。两句话。

## 关键词

潮汐；纸船

## 1 引言

第一句，十个字左右吧。第二句[1]。

- 列表一项
- 列表又一项

### 1.1 材料

> 引文一句。

| 时 | 高 |
|---|---|
| 1 | 2 |
| 3 | 4 |

| 另一张表 |
|---|
| 1 |

## 2 方法

$$
x + y
$$

```
## 不是标题
code
```

![图 1](data:image/png;base64,AAAA)

## 参考文献

[1] 甲. 乙.

## 作者贡献

全部。
"""


def test_measures_layers_and_components() -> None:
    shape = measure(MANUSCRIPT, title="潮汐表")
    assert shape is not None
    assert [(s.title, s.role, s.parts) for s in shape.sections] == [
        ("摘要", "front", 1),
        ("1 引言", "body", 1),
        ("2 方法", "body", 1),
        ("参考文献", "back", 2),
    ]
    intro = shape.sections[1].blocks
    assert intro[0] == [PARAGRAPH, 1, 11, 6]
    assert [block[0] for block in intro] == [
        PARAGRAPH,
        PARAGRAPH,
        PARAGRAPH,
        HEADING,
        QUOTE,
        TABLE,
        TABLE,
    ]
    assert intro[5] == [TABLE, 3, 2] and intro[6] == [TABLE, 2, 1]
    assert shape.sections[2].blocks == [[FORMULA], [CODE, 2], [IMAGE]]
    assert shape.minutes >= 1


def test_keeps_the_words_out_of_the_measurements() -> None:
    shape = measure("## A\n\nOne secret sentence. Another one.\n\n## B\n\nMore.")
    assert shape is not None
    assert all(isinstance(n, int) for s in shape.sections for block in s.blocks for n in block)
    assert shape.sections[0].blocks == [[PARAGRAPH, 0, width("One secret sentence."), 6]]


def test_text_without_sections_is_one_layer_and_nothing_is_nothing() -> None:
    shape = measure("只有一段。\n\n又一段。", title="短诗")
    assert shape is not None
    assert len(shape.sections) == 1 and shape.sections[0].title == ""
    assert measure("") is None
    assert measure("# 潮汐表", title="潮汐表") is None


def test_front_lines_before_the_first_section_are_left_out() -> None:
    shape = measure("作者：某某\n\n## 一\n\n甲。\n\n## 二\n\n乙。", title="题")
    assert shape is not None
    assert [s.title for s in shape.sections] == ["一", "二"]


def test_a_creative_work_is_drawn_as_its_reader_page_shows_it() -> None:
    shape = measure(MANUSCRIPT, title="潮汐表", essay=True)
    assert shape is not None
    assert [s.title for s in shape.sections] == ["1 引言", "2 方法"]


def test_every_published_manuscript_has_layers() -> None:
    folder = Path(__file__).resolve().parents[3] / "content/articles/published"
    files = sorted(folder.glob("*.md"))
    if not files:
        pytest.skip("the published archive is not part of this checkout")
    for file in files:
        shape = measure(file.read_text(encoding="utf-8"))
        assert shape is not None and shape.sections, file.name


async def _work(
    client: AsyncClient, admin: dict, db: AsyncSession, title: str, status: str = "published"
) -> int:
    response = await client.post(
        "/api/catalog",
        json={
            "type": "paper",
            "title": title,
            "authors": ["Rowan Xu"],
            "year": 2026,
            "discipline": "humanities",
            "tags": ["tides"],
            "abstract": "About tides.",
            "preview": "About tides.",
            "publication_status": status,
        },
        headers=auth_headers(admin),
    )
    assert response.status_code == 201, response.text
    resource_id = int(response.json()["id"])
    resource = (await db.execute(select(Resource).where(Resource.id == resource_id))).scalar_one()
    path = f"{resource.tenant_id}/{resource_id}/structure.md"
    await get_storage().save(path, MANUSCRIPT.encode())
    db.add(
        Submission(
            tenant_id=resource.tenant_id,
            title=title,
            type="paper",
            authors=["Rowan Xu"],
            year=2026,
            discipline="humanities",
            tags=["tides"],
            abstract="About tides.",
            preview="About tides.",
            resource_id=resource_id,
            submitted_by=int(admin["user_id"]),
            markdown_path=path,
            status="accepted",
        )
    )
    await db.commit()
    return resource_id


async def test_structure_covers_public_works_only(
    client: AsyncClient, admin_user: dict, test_user: dict, db_session: AsyncSession
) -> None:
    public = await _work(client, admin_user, db_session, "潮汐表")
    draft = await _work(client, admin_user, db_session, "草稿", status="draft")
    response = await client.get(
        "/api/catalog/structure",
        params={"ids": f"{public},{draft},999999"},
        headers=auth_headers(test_user),
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert list(data) == [str(public)]
    assert data[str(public)]["sections"][1]["title"] == "1 引言"


@pytest.mark.parametrize("ids", ["", "1,", "abc", "1;2", ",".join(str(n) for n in range(1, 33))])
async def test_structure_rejects_a_malformed_or_long_list(
    client: AsyncClient, test_user: dict, ids: str
) -> None:
    response = await client.get(
        "/api/catalog/structure", params={"ids": ids}, headers=auth_headers(test_user)
    )
    assert response.status_code == 422


async def test_guest_behind_the_wall_gets_no_headings(
    client: AsyncClient,
    admin_user: dict,
    test_user: dict,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    work = await _work(client, admin_user, db_session, "潮汐表")
    monkeypatch.setattr(settings, "region_access_enabled", True)
    monkeypatch.setattr(settings, "trusted_proxies_count", 1)
    monkeypatch.setattr(settings, "auth_wall_enabled", True)
    guest = await client.get(
        "/api/catalog/structure", params={"ids": work}, headers={"x-forwarded-for": "8.8.8.8"}
    )
    assert guest.status_code == 200 and guest.json() == {"data": {}}
    restricted = await client.get(
        "/api/catalog/structure", params={"ids": work}, headers={"x-forwarded-for": "1.0.1.1"}
    )
    assert restricted.status_code == 403
    member = await client.get(
        "/api/catalog/structure", params={"ids": work}, headers=auth_headers(test_user)
    )
    assert str(work) in member.json()["data"]


@pytest.mark.parametrize("environment, policy", [(True, False), (False, True)])
async def test_body_access_follows_the_policy_an_admin_set(
    client: AsyncClient,
    admin_user: dict,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    environment: bool,
    policy: bool,
) -> None:
    """The admin switch and the environment can differ; the switch is what the wall obeys."""
    from app.domain.catalog.visibility import viewer_can_read_bodies

    work = await _work(client, admin_user, db_session, "潮汐表")
    monkeypatch.setattr(settings, "auth_wall_enabled", policy)
    snapshot = site_settings.default_access_policy()
    monkeypatch.setattr(settings, "auth_wall_enabled", environment)
    monkeypatch.setattr(site_settings, "_ACCESS_POLICY", snapshot)
    assert viewer_can_read_bodies(None) is (not policy)
    assert viewer_can_read_bodies(object()) is True
    if not policy:
        response = await client.get("/api/catalog/structure", params={"ids": work})
        assert str(work) in response.json()["data"]
