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
        "C5:A9:A7:67:AA:73:2F:A1:EE:DF:19:84:DD:62:F3:51:2C:AE:0E:65:60:7B:36:43:A8:75:B0:50:CA:E0:43:A6"
    ]
    assert set(document[0]["relation"]) == {
        "delegate_permission/common.handle_all_urls",
        "delegate_permission/common.get_login_creds",
    }
