"""互评台默认「待处理」与逾期筛选。

评审人打开互评台时最该看到的是「还没回应/还没交意见」的任务；以前默认
「全部」，评过几十篇的人一进来先看到几百条 Done。这里守住新筛选参数与
响应里的 counts/overdue_count，避免前端 tab 数量与列表口径漂移。
"""

from __future__ import annotations

import pytest
from conftest import auth_headers, register_reviewer
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_assignments_support_todo_and_overdue(client: AsyncClient, admin_user: dict) -> None:
    reviewer = await register_reviewer(
        client, admin_user, "todo_reviewer", "todo-reviewer@example.com"
    )
    headers = auth_headers(reviewer)

    todo = await client.get(
        "/api/review/assignments/me", params={"status": "todo"}, headers=headers
    )
    assert todo.status_code == 200, todo.text
    body = todo.json()
    assert body["data"] == []
    assert body["counts"] == {}
    assert body["overdue_count"] == 0

    due = await client.get(
        "/api/review/assignments/me", params={"overdue": "true"}, headers=headers
    )
    assert due.status_code == 200, due.text
    assert due.json()["data"] == []

    invalid = await client.get(
        "/api/review/assignments/me", params={"status": "nonsense"}, headers=headers
    )
    assert invalid.status_code == 422
