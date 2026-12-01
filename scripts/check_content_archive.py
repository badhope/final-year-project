#!/usr/bin/env python3
"""校验 content/articles 清单与正文归档是否自洽。

只读：不访问生产库，不修改文件。清单里的字节数和 SHA256 必须与磁盘上的
逐篇正文一致；角色数量与公开口径固定，防止增量同步时只改目录不改索引。
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "content" / "articles"
EXPECTED = {"published": 276, "draft": 13, "duplicate-record": 15}
EXPECTED_RECORDS = 304


def main() -> None:
    manifest = json.loads((ARCHIVE / "manifest.json").read_text(encoding="utf-8"))
    records = manifest["records"]
    roles = Counter(record["role"] for record in records)
    if len(records) != EXPECTED_RECORDS or dict(roles) != EXPECTED:
        raise SystemExit(f"archive counts mismatch: records={len(records)} roles={dict(roles)}")
    expected_counts = {
        "resources": 276,
        "submissions": 317,
        "published": 276,
        "drafts": 13,
        "duplicate_records": 15,
        "records": 304,
    }
    if manifest.get("counts") != expected_counts:
        raise SystemExit(f"manifest counts mismatch: {manifest.get('counts')}")
    if len({record["submission_id"] for record in records}) != len(records):
        raise SystemExit("duplicate submission_id in archive manifest")
    published = [record for record in records if record["role"] == "published"]
    if len({record["resource_id"] for record in published}) != len(published):
        raise SystemExit("duplicate resource_id in published archive")
    for record in records:
        path = ARCHIVE / record["path"]
        blob = path.read_bytes()
        if len(blob) != record["bytes"]:
            raise SystemExit(f"size mismatch: {record['path']}")
        if hashlib.sha256(blob).hexdigest() != record["sha256"]:
            raise SystemExit(f"sha256 mismatch: {record['path']}")
    print(
        "CONTENT_ARCHIVE_OK: "
        f"{len(published)} published / {roles['draft']} drafts / "
        f"{roles['duplicate-record']} duplicates / {len(records)} records"
    )


if __name__ == "__main__":
    main()
