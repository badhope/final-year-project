"""Android App Links / 通行密钥的站点关联文件必须与正式 APK 的签名一致。"""

from __future__ import annotations

import json
from pathlib import Path

_FINGERPRINT = "56:6F:51:5E:C3:FC:25:ED:E5:3C:41:26:B4:62:AD:50:44:E4:7D:B6:00:FC:F5:20:2A:9D:12:90:2A:B3:BF:67"


def test_android_assetlinks_is_pinned_to_release_certificate() -> None:
    path = (
        Path(__file__).resolve().parents[2]
        / "frontend"
        / "public"
        / ".well-known"
        / "assetlinks.json"
    )
    document = json.loads(path.read_text("utf-8"))
    assert len(document) == 1
    statement = document[0]
    assert set(statement["relation"]) == {
        "delegate_permission/common.handle_all_urls",
        "delegate_permission/common.get_login_creds",
    }
    target = statement["target"]
    assert target["namespace"] == "android_app"
    assert target["package_name"] == "cn.argjiemi.rubbish"
    assert target["sha256_cert_fingerprints"] == [_FINGERPRINT]
