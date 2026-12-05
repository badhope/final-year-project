"""互评附件：和稿件上传同一套安全口径，下载不被浏览器当成网页。

- 附件在上传时必须过安全扫描（互评成员是普通账号，不能当恶意文件中转）；
- 下载件的 content_type 来自上传客户端，不能原样回显成 text/html（站内 XSS），
  且必须带 nosniff、以 attachment 下发。
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from conftest import register_reviewer
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.antivirus import ScanResult
from app.domain.review.models import ReviewAssignment, ReviewReport
from app.domain.submission.models import Submission
from app.models import Tenant


def _infected(filename: str = "notes.txt") -> ScanResult:
    return ScanResult("infected", "clamav", "Eicar-Test-Signature", "0" * 64)


def _clean(filename: str = "notes.txt") -> ScanResult:
    return ScanResult("clean", "clamav", None, "0" * 64)


async def _setup(db_session: AsyncSession, client: AsyncClient, admin_user: dict, test_user: dict):
    tenant = (await db_session.execute(select(Tenant).where(Tenant.slug == "default"))).scalar_one()
    reviewer = await register_reviewer(client, admin_user, "attrev", "attrev@example.com")
    submission = Submission(
        tenant_id=tenant.id,
        submitted_by=int(test_user["user_id"]),
        title="互评附件安全测试",
        type="paper",
        authors=["测试作者"],
        year=2026,
        discipline="计算机科学",
        tags=[],
        keywords=[],
        jel_codes=[],
        abstract="摘要",
        preview="预览",
        status="under_review",
    )
    db_session.add(submission)
    await db_session.flush()
    assignment = ReviewAssignment(
        tenant_id=tenant.id,
        submission_id=submission.id,
        reviewer_id=int(reviewer["user_id"]),
        assigned_by=int(admin_user["user_id"]),
        status="completed",
        round=1,
        slot=1,
        completed_at=datetime.now(UTC),
    )
    db_session.add(assignment)
    await db_session.flush()
    report = ReviewReport(
        tenant_id=tenant.id,
        assignment_id=assignment.id,
        recommendation="accept",
        scores={},
        comments_to_editor="编辑意见",
        comments_to_author="作者意见",
        is_anonymous=True,
        submitted_at=datetime.now(UTC),
    )
    db_session.add(report)
    await db_session.commit()
    return report, reviewer


async def test_infected_attachment_is_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    admin_user: dict,
    test_user: dict,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report, reviewer = await _setup(db_session, client, admin_user, test_user)
    monkeypatch.setattr("app.domain.submission.security.scan_bytes", _fake_scan(_infected))

    resp = await client.post(
        f"/api/review/reports/{report.id}/attachments",
        files={"file": ("notes.txt", b"anything", "text/plain")},
        headers={"Authorization": f"Bearer {reviewer['token']}"},
    )
    assert resp.status_code == 422, resp.text
    assert "恶意" in resp.text


async def test_attachment_download_is_forced_download_and_nosniff(
    client: AsyncClient,
    db_session: AsyncSession,
    admin_user: dict,
    test_user: dict,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report, reviewer = await _setup(db_session, client, admin_user, test_user)
    monkeypatch.setattr("app.domain.submission.security.scan_bytes", _fake_scan(_clean))

    upload = await client.post(
        f"/api/review/reports/{report.id}/attachments",
        # 客户端把 .txt 标成 text/html：服务端不能照单全收。
        files={"file": ("notes.txt", b"<script>alert(1)</script>", "text/html")},
        headers={"Authorization": f"Bearer {reviewer['token']}"},
    )
    assert upload.status_code == 201, upload.text

    download = await client.get(
        f"/api/review/reports/{report.id}/attachments/0",
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert download.status_code == 200
    assert download.headers["content-type"].split(";")[0] == "application/octet-stream"
    assert download.headers["content-disposition"].startswith("attachment;")
    assert "nosniff" in download.headers["x-content-type-options"]


def _fake_scan(result_factory):
    async def fake(contents: bytes, filename: str = "upload") -> ScanResult:
        return result_factory(filename)

    return fake
