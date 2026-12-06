"""Release manifest serialization keeps the approver readable.

The approval signature is still bound to the numeric user id; the API only
adds a display name so the editor does not see "批准人 ID：5".
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from app.interfaces.http.release.routes import _serialize


def _manifest(**overrides: object) -> SimpleNamespace:
    base = dict(
        id=7,
        volume="3",
        issue="06",
        status="published",
        content_hash="hash",
        resource_count=38,
        error_count=0,
        warning_count=2,
        created_by=5,
        created_at=datetime(2026, 12, 6, tzinfo=UTC),
        published_at=datetime(2026, 12, 6, tzinfo=UTC),
        approved_by=5,
        approved_at=datetime(2026, 12, 6, tzinfo=UTC),
        approval_note=None,
        approval_signature="sig",
        scheduled_for=None,
        rollback_of=None,
        payload={"checks": []},
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def test_serialize_includes_approver_name() -> None:
    row = _serialize(_manifest(), "rubbish_ai_admin")

    assert row["approved_by"] == 5
    assert row["approved_by_name"] == "rubbish_ai_admin"
    # Signature stays on the id, not the display name.
    assert row["approval_signature"] == "sig"


def test_serialize_without_approver_keeps_name_empty() -> None:
    row = _serialize(_manifest(approved_by=None, approved_at=None))

    assert row["approved_by"] is None
    assert row["approved_by_name"] is None
