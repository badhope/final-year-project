"""Describe and verify one batch without combining files from different runs."""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

DB_NAME = re.compile(r"db-(?:(\d{8}T\d{6}Z)\.dump|(\d{8}-\d{4})\.sql\.gz)$")


def batch(db):
    match = DB_NAME.fullmatch(db.name)
    if not match:
        raise ValueError(f"unknown database backup name {db.name}")
    utc, local = match.groups()
    if utc:
        when = datetime.strptime(utc, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    else:
        when = datetime.strptime(local, "%Y%m%d-%H%M").astimezone(timezone.utc)
    return when, utc or local


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def describe(db, include_config):
    when, stamp = batch(db)
    files = [db, db.with_name(f"uploads-{stamp}.tar.gz")]
    if include_config:
        files.append(db.with_name(f"config-{stamp}.tar.gz"))
    for f in files:
        if not f.is_file() or not f.stat().st_size:
            raise ValueError(f"missing or empty backup member {f.name}")
    return {
        "stamp": stamp,
        "created_at": when.isoformat(),
        "format": "postgres-custom" if db.suffix == ".dump" else "sql-gzip",
        "sha256": {f.name: checksum(f) for f in files},
    }


def latest(directory, max_age, custom_only=False, data_only=False):
    dbs = [f for f in directory.glob("db-*") if DB_NAME.fullmatch(f.name)]
    for manifest in directory.glob("batch-*.json"):
        stamp = manifest.name[6:-5]
        suffix = ".dump" if stamp.endswith("Z") else ".sql.gz"
        member = directory / f"db-{stamp}{suffix}"
        if DB_NAME.fullmatch(member.name):
            dbs.append(member)
    if custom_only:
        dbs = [db for db in dbs if db.suffix == ".dump"]
    if not dbs:
        raise ValueError("no database backups")
    db = max(dbs, key=lambda f: batch(f)[0])
    when, stamp = batch(db)
    age = datetime.now(timezone.utc) - when
    if age > timedelta(hours=max_age) or age < -timedelta(minutes=5):
        raise ValueError(f"backup timestamp outside freshness window: {stamp}")
    manifest = directory / f"batch-{stamp}.json"
    cutoff = directory / (".manifest-from-dump" if db.suffix == ".dump" else ".manifest-from-sql")
    if cutoff.exists() and stamp >= cutoff.read_text().strip() and not manifest.is_file():
        raise ValueError(f"missing manifest: {stamp}")
    # Pre-manifest archives are still recoverable. Require the matching uploads even then.
    include_config = not data_only and (manifest.exists() or (directory / f"config-{stamp}.tar.gz").exists())
    result = describe(db, include_config)
    if manifest.exists():
        expected = json.loads(manifest.read_text())
        if data_only and isinstance(expected, dict) and isinstance(expected.get("sha256"), dict):
            # The data mirror can verify its inputs without permission to read the secrets archive.
            expected["sha256"].pop(f"config-{stamp}.tar.gz", None)
        if expected != result:
            raise ValueError(f"backup checksum or metadata mismatch: {stamp}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["manifest", "select"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--max-age-hours", type=float, default=48)
    parser.add_argument("--custom-only", action="store_true", help="Select the latest custom archive for the encrypted vault")
    parser.add_argument("--data-only", action="store_true", help="Verify database and uploads for the data mirror")
    args = parser.parse_args()
    if args.action == "manifest":
        print(json.dumps(describe(args.path, True), indent=2))
    else:
        result = latest(args.path, args.max_age_hours, args.custom_only, args.data_only)
        print(result["stamp"])
        print(next(iter(result["sha256"])))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"backup set: {exc}")
