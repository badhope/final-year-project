"""Run with the website's test fixtures and RUBBISH_STATIC_DIR set to frontend/public."""

import json
from pathlib import Path

import pytest


@pytest.mark.asyncio
async def test_signed_android_association_is_served_as_json(client):
    response = await client.get("/.well-known/assetlinks.json", follow_redirects=False)
    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0] == "application/json"
    public_file = (
        Path(__file__).resolve().parents[2] / "frontend/public/.well-known/assetlinks.json"
    )
    document = response.json()
    assert document == json.loads(public_file.read_bytes())
    assert len(document) == 1
    target = document[0]["target"]
    assert target["package_name"] == "cn.argjiemi.rubbish"
    assert target["namespace"] == "android_app"
    assert target["sha256_cert_fingerprints"] == [
        "56:6F:51:5E:C3:FC:25:ED:E5:3C:41:26:B4:62:AD:50:44:E4:7D:B6:00:FC:F5:20:2A:9D:12:90:2A:B3:BF:67"
    ]
    assert set(document[0]["relation"]) == {
        "delegate_permission/common.handle_all_urls",
        "delegate_permission/common.get_login_creds",
    }
