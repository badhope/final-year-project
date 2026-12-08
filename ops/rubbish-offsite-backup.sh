#!/usr/bin/env bash
# 异地备份：DB dump + config 加密后推私有仓库。uploads 太大不进 git。
set -euo pipefail
KEY=/etc/rubbish-vault.key
REMOTE=$(cat /etc/rubbish-vault-remote)
B=/www/backups/rubbish
WORK=/tmp/rubbish-vault-work
TS=$(date +%Y%m%d)

DB=$(ls -t "$B"/db-*.dump 2>/dev/null | head -1)
CFG=$(ls -t "$B"/config-*.tar.gz 2>/dev/null | head -1)
[ -n "${DB:-}" ] && [ -n "${CFG:-}" ] || { echo "no backup files"; exit 1; }

rm -rf "$WORK"; mkdir -p "$WORK"
git -C "$WORK" init -q
git -C "$WORK" remote add origin "$REMOTE"
git -C "$WORK" fetch -q --depth 1 origin main 2>/dev/null && git -C "$WORK" reset -q --hard FETCH_HEAD || true
mkdir -p "$WORK/daily" "$WORK/archive"

gzip -c "$DB" | openssl enc -aes-256-cbc -pbkdf2 -iter 120000 -salt -pass "file:$KEY" -out "$WORK/daily/rubbish-db-$TS.dump.gz.enc"
openssl enc -aes-256-cbc -pbkdf2 -iter 120000 -salt -pass "file:$KEY" -in "$CFG" -out "$WORK/daily/rubbish-config-$TS.tar.gz.enc"

find "$WORK/daily" -name '*.enc' -mtime +14 -delete
cd "$WORK"
git branch -M main
git add -A
git -c user.name=rubbish-backup -c user.email=ops@rubbish.argjiemi.cn commit -q -m "encrypted backup $TS" || { echo "nothing to commit"; exit 0; }
git push -q -u origin main
echo "offsite ok $TS $(du -sh daily | cut -f1)"
