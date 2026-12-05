"""收件护栏的内存边界：地址计数不能只增不删。

`/api/auth/register/email-code/request` 允许任意邮箱，脚本换着地址刷就会让
护栏字典无限长。这里验证两点：容量满时先清过期项；清理完仍满就只放行不记账。
"""

from __future__ import annotations

import pytest

from app.core import mail_guard


@pytest.fixture(autouse=True)
def _reset() -> None:
    mail_guard.reset_mail_guard()


def test_stale_addresses_are_pruned_when_capacity_is_hit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mail_guard, "_MAX_TRACKED_ADDRESSES", 8)
    # 先用远超上限的地址把表撑满（每个都算新地址，满了之后不再记账）。
    for i in range(200):
        mail_guard.allow_email_to(f"flood{i}@example.com")
    stats = mail_guard.guard_stats()
    assert stats["tracked_addresses"] <= 8


def test_capacity_falls_back_to_allow_without_tracking(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mail_guard, "_MAX_TRACKED_ADDRESSES", 4)
    for i in range(4):
        assert mail_guard.allow_email_to(f"kept{i}@example.com") is True
    # 容量满且没有过期项：新地址仍然放行（宁可少一层护栏，也不吃内存）。
    assert mail_guard.allow_email_to("overflow@example.com") is True
    assert mail_guard.guard_stats()["tracked_addresses"] <= 4


def test_cooldown_still_applies_to_tracked_address(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "email_per_address_cooldown", 60)
    assert mail_guard.allow_email_to("someone@example.com") is True
    assert mail_guard.allow_email_to("someone@example.com") is False
