"""全站活跃等级：只看 XP，不参与身份与权限。"""

from __future__ import annotations

from app.domain.gamification.activity import (
    activity_snapshot,
    level_for_xp,
    level_frame_keys,
    title_key_for_level,
)


def test_level_thresholds_are_stable_and_capped() -> None:
    assert level_for_xp(0) == 1
    assert level_for_xp(49) == 1
    assert level_for_xp(50) == 2
    assert level_for_xp(149) == 2
    assert level_for_xp(150) == 3
    assert level_for_xp(3000) == 10
    assert level_for_xp(999999) == 10


def test_activity_snapshot_progress_never_negative() -> None:
    snap = activity_snapshot(0)
    assert snap["level"] == 1
    assert snap["xp"] == 0
    assert snap["current_floor"] == 0
    assert 0 <= snap["progress"] <= 1


def test_each_band_has_a_display_title_that_is_not_a_permission() -> None:
    assert title_key_for_level(1) == "newcomer"
    assert title_key_for_level(5) == "collator"
    assert title_key_for_level(10) == "archivist"
    # 越界输入被夹到两端，而不是抛错或返回空称号。
    assert title_key_for_level(0) == "newcomer"
    assert title_key_for_level(99) == "archivist"


def test_snapshot_carries_title_key() -> None:
    snap = activity_snapshot(500)
    assert snap["level"] == 5
    assert snap["title_key"] == "collator"


def test_level_frames_are_unlocked_by_level_and_never_grant_permissions() -> None:
    assert level_frame_keys(4) == ()
    assert level_frame_keys(5) == ("level-brass",)
    assert level_frame_keys(8) == ("level-brass", "level-silver")
    assert level_frame_keys(10) == ("level-brass", "level-silver", "level-lamp")
    assert level_frame_keys(999) == ("level-brass", "level-silver", "level-lamp")
    assert activity_snapshot(1700)["level_frames"] == ["level-brass", "level-silver"]
