"""Consent is explicit, versioned and recorded only for a newly created account."""

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.registration_agreement import AGREEMENT_VERSION
from app.models import AuditLog, User


async def test_registration_requires_current_displayed_agreement(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    published = await client.get("/api/privacy/registration-agreement")
    assert published.status_code == 200
    agreement = published.json()
    assert agreement["version"] == AGREEMENT_VERSION
    assert agreement["markdown"].count("生效日期： 2026.12.1") == 2
    assert "一、隐私政策（Privacy Policy）" in agreement["markdown"]
    assert "二、用户服务协议（Terms of Service）" in agreement["markdown"]
    assert agreement["markdown"].count("2716195082@qq.com") == 3
    assert "[隐私联系邮箱]" not in agreement["markdown"]

    account = {
        "username": "terms-reader",
        "email": "reader@example.com",
        "password": "long-password",
    }
    for extra in ({}, {"accepted_agreement_version": ""}, {"accepted_agreement_version": "old"}):
        assert (await client.post("/api/auth/register", json=account | extra)).status_code == 428
    assert (
        await client.post(
            "/api/auth/register", json=account | {"accepted_agreement_version": False}
        )
    ).status_code == 422
    assert await db_session.scalar(select(User.id).where(User.email == account["email"])) is None
    records = select(AuditLog).where(AuditLog.action == "registration.agreement.accepted")
    assert (await db_session.scalars(records)).all() == []

    payload = account | {"accepted_agreement_version": agreement["version"]}
    for _ in range(2):
        assert (await client.post("/api/auth/register", json=payload)).status_code == 201
    record = (await db_session.scalars(records)).one()
    user = (await db_session.scalars(select(User).where(User.email == account["email"]))).one()
    assert record.actor_user_id == user.id and record.tenant_id == user.tenant_id
    assert record.created_at and record.payload == {"version": agreement["version"]}
    assert user.rules_ack_version is None
