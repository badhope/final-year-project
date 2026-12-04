"""The published agreement and the acceptance attached to a new account."""

from functools import cache
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog, User

AGREEMENT_VERSION = "2026-12-01"


@cache
def agreement_markdown() -> str:
    path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / f"registration-agreement-{AGREEMENT_VERSION}.md"
    )
    return path.read_text(encoding="utf-8")


def require_current_agreement(version: str | None) -> None:
    if version != AGREEMENT_VERSION:
        raise HTTPException(428, "请阅读并同意当前版本的《隐私政策》和《用户服务协议》后再注册。")


async def commit_new_registration(db: AsyncSession, user: User) -> None:
    """Commit the new account and its timestamped acceptance in one transaction."""
    await db.flush()
    db.add(
        AuditLog(
            tenant_id=user.tenant_id,
            actor_user_id=user.id,
            action="registration.agreement.accepted",
            target_type="user",
            target_id=str(user.id),
            payload={"version": AGREEMENT_VERSION},
        )
    )
    await db.commit()
