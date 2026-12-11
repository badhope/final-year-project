"""Android App Links / 通行密钥的站点关联文件必须与正式 APK 的签名一致。"""

from __future__ import annotations

import json
from pathlib import Path

_FINGERPRINT = "C5:A9:A7:67:AA:73:2F:A1:EE:DF:19:84:DD:62:F3:51:2C:AE:0E:65:60:7B:36:43:A8:75:B0:50:CA:E0:43:A6"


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
