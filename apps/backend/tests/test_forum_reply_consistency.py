from __future__ import annotations

import pytest
from conftest import auth_headers
from sqlalchemy import insert, select
from test_forum_questions import _create_question
from test_forum_report_result import _chief

from app.domain.forum.models import ForumReply, ForumTopic


@pytest.mark.asyncio
async def test_question_pages_reach_every_answer_and_put_accepted_first(
    client, db_session, test_user
):
    question = await _create_question(client, test_user)
    topic = await db_session.get(ForumTopic, question["id"])
    values = [
        {
            "topic_id": topic.id,
            "tenant_id": topic.tenant_id,
            "author_id": test_user["user_id"],
            "body": f"Fixture answer number {i + 1}.",
        }
        for i in range(501)
    ]
    await db_session.execute(insert(ForumReply), values)
    topic.answer_count = topic.reply_count = len(values)
    await db_session.commit()
    ids = (
        await db_session.scalars(
            select(ForumReply.id)
            .where(ForumReply.topic_id == question["id"])
            .order_by(ForumReply.id)
        )
    ).all()
    child = await client.post(
        f"/api/forum/topics/{topic.id}/replies",
        json={"body": "A comment on the accepted answer.", "parent_id": ids[-1]},
        headers=auth_headers(test_user),
    )
    child.raise_for_status()
    child_id = child.json()["id"]
    accepted = await client.post(
        f"/api/forum/topics/{question['id']}/accept/{ids[-1]}", headers=auth_headers(test_user)
    )
    accepted.raise_for_status()
    url = f"/api/forum/topics/{question['id']}/replies"
    first = await client.get(url, params={"limit": 100})
    first.raise_for_status()
    first_ids = [item["id"] for item in first.json()]
    assert len(first_ids) == 100 and first_ids[0] == ids[-1]
    seen = first_ids.copy()
    response = first
    while response.headers["x-has-more"] == "1":
        response = await client.get(
            url, params={"limit": 100, "before_id": response.headers["x-next-before-id"]}
        )
        response.raise_for_status()
        page = [r["id"] for r in response.json()]
        assert 0 < len(page) <= 100 and set(seen).isdisjoint(page)
        seen.extend(page)
    assert seen[1] == child_id
    assert set(seen) == {*ids, child_id}
    focused = await client.get(url, params={"focus_id": child_id})
    focused.raise_for_status()
    assert [r["id"] for r in focused.json()] == [ids[-1], child_id]


@pytest.mark.asyncio
async def test_accepted_answer_removed_in_moderation(client, test_user, admin_user):
    chief = await _chief(client, admin_user, "fixturechief")
    user = auth_headers(test_user)
    question = await _create_question(client, test_user)
    url = f"/api/forum/topics/{question['id']}"
    answer = await client.post(
        url + "/replies", json={"body": "Fixture answer for moderation."}, headers=user
    )
    answer.raise_for_status()
    aid = answer.json()["id"]
    accept = await client.post(url + f"/accept/{aid}", headers=user)
    accept.raise_for_status()
    report = await client.post(
        "/api/forum/reports", json={"reply_id": aid, "reason": "fixture review"}, headers=user
    )
    report.raise_for_status()
    resolution = await client.patch(
        f"/api/forum/reports/{report.json()['id']}",
        json={"action": "remove_content"},
        headers=chief,
    )
    resolution.raise_for_status()
    topic = await client.get(url)
    topic.raise_for_status()
    data = topic.json()
    answers = await client.get(url + "/replies")
    answers.raise_for_status()
    unanswered = await client.get(
        "/api/forum/topics", params={"kind": "question", "sort": "unanswered"}
    )
    unanswered.raise_for_status()
    in_list = question["id"] in [row["id"] for row in unanswered.json()["data"]]
    assert resolution.json()["status"] == "resolved"
    assert answers.json() == [] and data["answer_count"] == data["reply_count"] == 0
    assert data["accepted_reply_id"] is None and in_list
