"""Index of first lines (round two): openings, reading time, conversations.

Pinned here:

- the opening is the author's first real sentence or two: headings, a title or
  abstract repeated in the body, labels, code and images are skipped, Markdown
  is removed, and nothing is rewritten; Chinese and English both cut at whole
  sentences;
- openings and margin quotes are body text: an overseas guest gets the public
  summary, reading time and thread count, never the words; a restricted guest
  gets nothing; drafts and scheduled works never appear.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from conftest import auth_headers
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.storage import get_storage
from app.core.time import utcnow
from app.domain.catalog.models import Resource
from app.domain.catalog.openings import extract, first_sentences, prose_blocks, reading_minutes
from app.domain.submission.models import Submission

FERRY_ABSTRACT = "Three crossings, a broken timetable and the notes I nearly left out."
FERRY = (
    "# The last ferry leaves at six\n\n"
    "Three crossings, a broken timetable and the notes I nearly left out.\n\n"
    "## The second crossing\n\n"
    "At five forty the person beside me **folded** a paper timetable into a boat. "
    "The ferry was already coming around the bend. I drew both in the margin.\n\n"
    "## What the notebook missed\n\n"
    "The notes give the time of each departure.\n"
)


def test_opening_skips_title_abstract_and_headings() -> None:
    found = extract(
        FERRY,
        title="The last ferry leaves at six",
        abstract="Three crossings, a broken timetable and the notes I nearly left out.",
    )
    assert found.text == (
        "At five forty the person beside me folded a paper timetable into a boat. "
        "The ferry was already coming around the bend."
    )
    assert found.lang == "en"
    assert found.minutes == 1


def test_opening_skips_author_front_matter_and_a_repeated_title() -> None:
    md = (
        "作者：李明（独立研究者，liming@example.org）通讯作者：李明，liming@example.org\n\n"
        "第一作者：王山 单位：某大学\n\n"
        "# 当“吃不死”成为最高标准\n\n"
        "当“吃不死”成为最高标准高校食堂的公共讨论，常把自营当作非营利。"
        "先把这句话拆开：自营并不等于不赚钱。\n"
    )
    found = extract(md, title="当“吃不死”成为最高标准")
    assert found.text.startswith("高校食堂的公共讨论")
    assert "作者" not in found.text and "单位" not in found.text


def test_opening_skips_classification_codes() -> None:
    md = (
        "JEL / MSC 分类（可选）：MSC 60K25；MSC 68U20\n\n"
        "## 1 引言\n\n"
        "在超市、机场安检与食堂窗口，并列双队是默认布局。"
        "常见解释有两种：另一台收银员更熟练，或者我天生选队运气差。\n"
    )
    found = extract(md)
    assert found.text.startswith("在超市、机场安检与食堂窗口")


def test_opening_cleans_markdown_without_rewriting_words() -> None:
    md = (
        "```\nprint('not prose')\n```\n\n"
        "![a map](/img/1.png)\n\n"
        "> 摘要：这一段不该出现。\n\n"
        "- 我在[第三个路口](https://example.org)停下来，把*每一句*都写在掌心里。"
        "后来雨把它们洗掉了。又过了很久我才明白。\n"
    )
    found = extract(md)
    # Short sentences gather until the line has some weight (about 36 Han characters).
    assert (
        found.text
        == "我在第三个路口停下来，把每一句都写在掌心里。后来雨把它们洗掉了。又过了很久我才明白。"
    )
    assert found.lang == "zh"


def test_long_first_sentence_is_cut_on_a_word_and_marked() -> None:
    sentence = "word " * 80 + "end."
    cut = first_sentences(sentence.strip(), "en")
    assert cut.endswith("…") and len(cut) <= 191 and "  " not in cut
    assert first_sentences("一。二。三。", "zh") == "一。二。三。"


def test_reading_minutes_counts_han_and_latin() -> None:
    assert reading_minutes(prose_blocks("字" * 800)) == 2
    assert reading_minutes(prose_blocks(" ".join(["word"] * 690))) == 3
    assert reading_minutes(prose_blocks("short")) == 1


async def _work(
    client: AsyncClient,
    admin: dict,
    db: AsyncSession,
    *,
    title: str,
    body: str | None,
    status: str = "published",
    abstract: str | None = None,
) -> int:
    abstract = abstract or f"About {title}."
    response = await client.post(
        "/api/catalog",
        json={
            "type": "paper",
            "title": title,
            "authors": ["Rowan Xu"],
            "year": 2026,
            "discipline": "humanities",
            "tags": ["field notes"],
            "abstract": abstract,
            "preview": abstract,
            "publication_status": status,
            "content_track": "essay",
        },
        headers=auth_headers(admin),
    )
    assert response.status_code == 201, response.text
    resource_id = int(response.json()["id"])
    if body is not None:
        resource = (
            await db.execute(select(Resource).where(Resource.id == resource_id))
        ).scalar_one()
        path = f"{resource.tenant_id}/{resource_id}/preview.md"
        await get_storage().save(path, body.encode("utf-8"))
        db.add(
            Submission(
                tenant_id=resource.tenant_id,
                title=title,
                type="paper",
                authors=["Rowan Xu"],
                year=2026,
                discipline="humanities",
                tags=["field notes"],
                abstract=abstract,
                preview=abstract,
                content_track="essay",
                resource_id=resource_id,
                submitted_by=int(admin["user_id"]),
                markdown_path=path,
                status="accepted",
            )
        )
        await db.commit()
    return resource_id


async def test_member_sees_openings_minutes_and_the_conversation(
    client: AsyncClient, test_user: dict, admin_user: dict, db_session: AsyncSession
) -> None:
    ferry = await _work(
        client,
        admin_user,
        db_session,
        title="The last ferry leaves at six",
        body=FERRY,
        abstract=FERRY_ABSTRACT,
    )
    await _work(
        client, admin_user, db_session, title="Draft stays hidden", body=FERRY, status="draft"
    )
    topic = await client.post(
        "/api/forum/topics",
        json={
            "title": "Why keep the paper boat?",
            "paper_id": ferry,
            "passage": {"quote": "I drew both in the margin."},
        },
        headers=auth_headers(test_user),
    )
    assert topic.status_code == 201, topic.text

    response = await client.get("/api/explore/first-lines", headers=auth_headers(test_user))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["shows_openings"] is True
    assert body["total_works"] == 1
    [card] = body["data"]
    assert card["id"] == ferry
    assert card["opening"].startswith("At five forty the person beside me folded")
    assert card["reading_minutes"] == 1
    assert card["lang"] == "en"
    assert card["margin_count"] == 1
    assert card["margin_latest"] == {
        "topic_id": topic.json()["id"],
        "title": "Why keep the paper boat?",
        "quote": "I drew both in the margin.",
    }


async def test_scheduled_works_and_works_without_text(
    client: AsyncClient, test_user: dict, admin_user: dict, db_session: AsyncSession
) -> None:
    later = await _work(client, admin_user, db_session, title="Scheduled for next week", body=FERRY)
    row = (await db_session.execute(select(Resource).where(Resource.id == later))).scalar_one()
    row.publish_at = utcnow() + timedelta(days=7)
    await db_session.commit()
    bare = await _work(client, admin_user, db_session, title="No online text", body=None)

    body = (await client.get("/api/explore/first-lines", headers=auth_headers(test_user))).json()
    assert [card["id"] for card in body["data"]] == [bare]
    assert body["data"][0]["opening"] is None
    assert body["data"][0]["reading_minutes"] is None
    assert body["data"][0]["note"] == "About No online text."


async def test_overseas_guest_gets_summaries_never_the_words(
    client: AsyncClient,
    test_user: dict,
    admin_user: dict,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ferry = await _work(
        client,
        admin_user,
        db_session,
        title="The last ferry leaves at six",
        body=FERRY,
        abstract=FERRY_ABSTRACT,
    )
    await client.post(
        "/api/forum/topics",
        json={
            "title": "Why keep the paper boat?",
            "paper_id": ferry,
            "passage": {"quote": "I drew both in the margin."},
        },
        headers=auth_headers(test_user),
    )
    monkeypatch.setattr(settings, "region_access_enabled", True)
    monkeypatch.setattr(settings, "trusted_proxies_count", 1)
    monkeypatch.setattr(settings, "auth_wall_enabled", True)

    guest = await client.get("/api/explore/first-lines", headers={"x-forwarded-for": "8.8.8.8"})
    assert guest.status_code == 200, guest.text
    body = guest.json()
    assert body["shows_openings"] is False
    [card] = body["data"]
    assert card["opening"] is None
    assert card["note"] == FERRY_ABSTRACT
    assert card["reading_minutes"] == 1
    assert card["margin_count"] == 1
    assert card["margin_latest"]["title"] == "Why keep the paper boat?"
    assert card["margin_latest"]["quote"] is None
    assert "folded a paper timetable" not in guest.text
    assert "drew both" not in guest.text

    restricted = await client.get(
        "/api/explore/first-lines", headers={"x-forwarded-for": "1.0.1.1"}
    )
    assert restricted.status_code == 403
