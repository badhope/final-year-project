"""ORCID-related endpoint tests: UserUpdate + PATCH /me/orcid + ResourceCreate/Update.

Covers:
  - GET /api/auth/me includes the ORCID field
  - PATCH /api/auth/me/orcid accepts a valid ORCID and rejects junk
  - PATCH /api/auth/me/orcid with empty string clears the field
  - POST /api/catalog/ accepts an authors_meta parallel to authors
  - PATCH /api/catalog/{id} updates authors_meta when present
  - Pydantic validator on authors_meta rejects an oversized list
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient

# Reuse existing fixtures (test_user, admin_user, etc.) from conftest.


@pytest.mark.asyncio
async def test_me_includes_orcid_field(client: AsyncClient, test_user: dict) -> None:
    token = test_user["token"]
    r = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    body = r.json()
    # ORCID field is exposed even when unset.
    assert "orcid" in body
    assert body["orcid"] is None


@pytest.mark.asyncio
async def test_patch_orcid_sets_value(client: AsyncClient, test_user: dict) -> None:
    token = test_user["token"]
    r = await client.patch(
        "/api/auth/me/orcid",
        json={"orcid": "0000-0002-1825-0097"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert r.json()["orcid"] == "0000-0002-1825-0097"


@pytest.mark.asyncio
async def test_patch_orcid_accepts_url_form(client: AsyncClient, test_user: dict) -> None:
    token = test_user["token"]
    r = await client.patch(
        "/api/auth/me/orcid",
        json={"orcid": "https://orcid.org/0000-0002-1825-0097"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert r.json()["orcid"] == "0000-0002-1825-0097"


@pytest.mark.asyncio
async def test_patch_orcid_rejects_invalid(client: AsyncClient, test_user: dict) -> None:
    token = test_user["token"]
    r = await client.patch(
        "/api/auth/me/orcid",
        json={"orcid": "not-a-real-orcid"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 422
    assert "ORCID" in r.text.upper() or "orcid" in r.text


@pytest.mark.asyncio
async def test_patch_orcid_empty_string_clears(client: AsyncClient, test_user: dict) -> None:
    token = test_user["token"]
    # Set first.
    r = await client.patch(
        "/api/auth/me/orcid",
        json={"orcid": "0000-0002-1825-0097"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    # Then clear.
    r = await client.patch(
        "/api/auth/me/orcid",
        json={"orcid": ""},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert r.json()["orcid"] is None


@pytest.mark.asyncio
async def test_patch_orcid_noop_when_field_omitted(client: AsyncClient, test_user: dict) -> None:
    token = test_user["token"]
    # No orcid key at all: no-op.
    r = await client.patch(
        "/api/auth/me/orcid",
        json={},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_create_resource_with_authors_meta(client: AsyncClient, admin_user: dict) -> None:
    """Admin POSTs a resource with authors_meta parallel to authors."""
    token = admin_user["token"]
    r = await client.post(
        "/api/catalog",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": "paper",
            "title": "Sample paper with ORCID",
            "authors": ["Alice Author", "Bob Researcher"],
            "year": 2026,
            "discipline": "Computer Science",
            "tags": [],
            "abstract": "We present a sample resource with ORCID metadata.",
            "authors_meta": [
                {"name": "Alice Author", "orcid": "0000-0002-1825-0097"},
                {"name": "Bob Researcher"},
            ],
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["authors_meta"] is not None
    assert len(body["authors_meta"]) == 2
    assert body["authors_meta"][0]["orcid"] == "0000-0002-1825-0097"
    assert body["authors_meta"][1]["orcid"] is None


@pytest.mark.asyncio
async def test_patch_authors_rebuilds_meta_without_stale_names(
    client: AsyncClient, admin_user: dict
) -> None:
    """后台改作者顺序/增删后，authors_meta 必须等长且按姓名跟随。"""
    token = admin_user["token"]
    created = await client.post(
        "/api/catalog",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": "paper",
            "title": "Author edit keeps ORCID",
            "authors": ["Alice Author", "Bob Researcher"],
            "year": 2026,
            "discipline": "Computer Science",
            "tags": [],
            "abstract": "Test author metadata reconciliation.",
            "authors_meta": [
                {"name": "Alice Author", "orcid": "0000-0002-1825-0097"},
                {"name": "Bob Researcher"},
            ],
        },
    )
    assert created.status_code == 201, created.text
    resource_id = created.json()["id"]

    updated = await client.patch(
        f"/api/catalog/{resource_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"authors": ["Bob Researcher", "Alice Author", "Carol New"]},
    )
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert [item["name"] for item in body["authors_meta"]] == [
        "Bob Researcher",
        "Alice Author",
        "Carol New",
    ]
    assert body["authors_meta"][1]["orcid"] == "0000-0002-1825-0097"
    assert body["authors_meta"][1]["claimed"] is False


@pytest.mark.asyncio
async def test_create_resource_rejects_oversized_authors_meta(
    client: AsyncClient, admin_user: dict
) -> None:
    """authors_meta longer than authors must be rejected at validation time."""
    token = admin_user["token"]
    r = await client.post(
        "/api/catalog",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": "paper",
            "title": "Bad metadata",
            "authors": ["Alice"],
            "year": 2026,
            "discipline": "Computer Science",
            "tags": [],
            "abstract": "Will fail because authors_meta is longer than authors.",
            "authors_meta": [
                {"name": "Alice"},
                {"name": "Extra"},
            ],
        },
    )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_create_resource_invalid_orcid_in_meta(client: AsyncClient, admin_user: dict) -> None:
    """A bad ORCID inside authors_meta must be rejected at validation."""
    token = admin_user["token"]
    r = await client.post(
        "/api/catalog",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": "paper",
            "title": "Bad ORCID",
            "authors": ["Alice"],
            "year": 2026,
            "discipline": "Computer Science",
            "tags": [],
            "abstract": "Will fail because ORCID is malformed.",
            "authors_meta": [{"name": "Alice", "orcid": "totally-not-an-orcid"}],
        },
    )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_create_resource_rejects_meta_names_misaligned(
    client: AsyncClient, admin_user: dict
) -> None:
    """authors_meta 的姓名与 authors 逐位不一致时必须 422，不能按位错挂 ORCID。"""
    token = admin_user["token"]
    r = await client.post(
        "/api/catalog",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": "paper",
            "title": "Misaligned metadata",
            "authors": ["Alice Author", "Bob Researcher"],
            "year": 2026,
            "discipline": "Computer Science",
            "tags": [],
            "abstract": "Metadata names must align with authors.",
            "authors_meta": [
                {"name": "Bob Researcher", "orcid": "0000-0002-1825-0097"},
            ],
        },
    )
    assert r.status_code == 422
    assert "不一致" in r.text


@pytest.mark.asyncio
async def test_patch_resource_rejects_meta_names_misaligned(
    client: AsyncClient, admin_user: dict
) -> None:
    token = admin_user["token"]
    created = await client.post(
        "/api/catalog",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": "paper",
            "title": "Patch misaligned metadata",
            "authors": ["Alice Author", "Bob Researcher"],
            "year": 2026,
            "discipline": "Computer Science",
            "tags": [],
            "abstract": "PATCH must also reject misaligned metadata.",
        },
    )
    assert created.status_code == 201, created.text
    resource_id = created.json()["id"]

    r = await client.patch(
        f"/api/catalog/{resource_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"authors_meta": [{"name": "Bob Researcher", "orcid": "0000-0002-1825-0097"}]},
    )
    assert r.status_code == 422
    assert "不一致" in r.text


@pytest.mark.asyncio
async def test_public_meta_hides_unclaimed_email(
    client: AsyncClient, admin_user: dict
) -> None:
    """未认领作者的邮箱不能从 authors_meta 裸结构泄露。"""
    token = admin_user["token"]
    created = await client.post(
        "/api/catalog",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": "paper",
            "title": "Private email must stay private",
            "authors": ["Alice Author"],
            "year": 2026,
            "discipline": "Computer Science",
            "tags": [],
            "abstract": "Unclaimed author email must not be returned publicly.",
            "authors_meta": [
                {
                    "name": "Alice Author",
                    "email": "alice@private.example.com",
                    "user_id": 99,
                    "username": "stale-account",
                }
            ],
        },
    )
    assert created.status_code == 201, created.text
    resource_id = created.json()["id"]

    detail = await client.get(f"/api/catalog/{resource_id}")
    assert detail.status_code == 200, detail.text
    body = detail.json()
    assert body["authors_meta"][0]["email"] is None
    assert body["authors_meta"][0]["user_id"] is None
    assert body["authors_meta"][0]["username"] is None
    assert body["authors_detail"][0]["email"] is None
    assert body["authors_detail"][0]["user_id"] is None


@pytest.mark.asyncio
async def test_patch_partial_meta_keeps_trailing_orcid_and_claim(
    client: AsyncClient, admin_user: dict
) -> None:
    """只提交前几位结构化信息时，尾位不能因为列表短而丢失 ORCID。"""
    token = admin_user["token"]
    created = await client.post(
        "/api/catalog",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": "paper",
            "title": "Partial metadata keeps trailing authors",
            "authors": ["Alice Author", "Bob Researcher"],
            "year": 2026,
            "discipline": "Computer Science",
            "tags": [],
            "abstract": "Trailing author metadata must survive a partial PATCH.",
            "authors_meta": [
                {"name": "Alice Author"},
                {"name": "Bob Researcher", "orcid": "0000-0002-1825-0097"},
            ],
        },
    )
    assert created.status_code == 201, created.text
    resource_id = created.json()["id"]

    updated = await client.patch(
        f"/api/catalog/{resource_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"authors_meta": [{"name": "Alice Author", "affiliation": "Example Lab"}]},
    )
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["authors_meta"][0]["affiliation"] == "Example Lab"
    assert body["authors_meta"][1]["orcid"] == "0000-0002-1825-0097"
