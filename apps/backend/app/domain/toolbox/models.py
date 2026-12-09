"""官方工具库：与论坛「资源与工具」板块分开维护的一张表。

板块里是读者提交的讨论（好不好用、替代方案、踩了什么坑），这里放站点
自己认账的推荐：一条一个用途，写清代价。两者不混：读者推荐可能今天就被
作者下线，官方条目由运营负责，改一次就是一次承诺。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base, TenantScopedMixin
from app.core.time import utcnow


class ToolboxItem(Base, TenantScopedMixin):
    """工具库条目。``caveat`` 是必填的：不写代价的推荐不算推荐。"""

    __tablename__ = "toolbox_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    url: Mapped[str] = mapped_column(String(300), nullable=False)
    # finder / tool / data / course，前端按这个分组。
    category: Mapped[str] = mapped_column(String(16), nullable=False, default="tool")
    summary: Mapped[str] = mapped_column(String(200), nullable=False)
    caveat: Mapped[str] = mapped_column(String(200), nullable=False)
    tags: Mapped[str | None] = mapped_column(String(120), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
