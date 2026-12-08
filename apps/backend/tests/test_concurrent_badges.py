import asyncio
import os
from uuid import uuid4

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.domain.gamification.models import UserAchievement
from app.domain.gamification.service import evaluate_badges
from app.models import Base, Tenant, User


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", pytest.param("postgres", marks=pytest.mark.pg)])
async def test_simultaneous_profile_reads_award_each_badge_once(tmp_path, backend):
    tenant_id = uuid4()
    if backend == "postgres":
        url = os.environ.get("RUBBISH_DATABASE_URL", "")
        if not url.startswith("postgresql"):
            pytest.skip("requires the PostgreSQL migrations test database")
    else:
        url = f"sqlite+aiosqlite:///{tmp_path / 'badges.db'}"
    engine = create_async_engine(url)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    both_read = asyncio.Barrier(2)

    class ProfileSession(AsyncSession):
        async def execute(self, statement, *args, **kwargs):
            result = await super().execute(statement, *args, **kwargs)
            if statement.is_select:
                # Both requests see the same pre-award state before either can insert.
                await asyncio.wait_for(both_read.wait(), timeout=15)
            return result

    try:
        if backend == "sqlite":
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        async with sessions.begin() as session:
            tenant = Tenant(
                id=tenant_id, slug=f"badges-{tenant_id.hex}", name="Badge concurrency test"
            )
            session.add(tenant)
            await session.flush()
            user = User(
                tenant_id=tenant.id,
                username="reader",
                email="reader@example.test",
                hashed_password="test",
            )
            session.add(user)

        concurrent = async_sessionmaker(engine, class_=ProfileSession, expire_on_commit=False)

        async def read_profile():
            async with concurrent.begin() as session:
                awards = await evaluate_badges(session, user, metrics={"comments": 25})
                return [row.badge_key for row in awards]

        first, second = await asyncio.gather(read_profile(), read_profile())
        assert sorted(first + second) == ["comment.25", "comment.first"]
        async with sessions.begin() as session:
            assert sorted(
                await session.scalars(
                    select(UserAchievement.badge_key).where(UserAchievement.tenant_id == tenant_id)
                )
            ) == [
                "comment.25",
                "comment.first",
            ]
            assert await evaluate_badges(session, user, metrics={"comments": 25}) == []
    finally:
        if backend == "postgres":
            async with sessions.begin() as session:
                await session.execute(
                    delete(UserAchievement).where(UserAchievement.tenant_id == tenant_id)
                )
                await session.execute(delete(User).where(User.tenant_id == tenant_id))
                await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
        await engine.dispose()
