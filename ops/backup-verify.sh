#!/usr/bin/env bash
# 备份演练：gzip/tar 完整性校验 + 临时库恢复 + 表行数核对。
# 生产由 root cron 调用；脚本本身不写业务库，只创建/删除一个临时库。
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-/www/backups/rubbish}"
LOG="${LOG:-/var/log/rubbish-backup-verify.log}"
DB_CONTAINER="${DB_CONTAINER:-rubbish-db-1}"
DB_USER="${DB_USER:-rubbish}"
CHECK_DB="${CHECK_DB:-rubbish_restore_check}_$(date +%s)_$$"
[[ "$CHECK_DB" =~ ^[a-zA-Z_][a-zA-Z0-9_]{0,62}$ ]] || exit 1
MIN_RESOURCES="${MIN_RESOURCES:-1}"

note() { printf '[%s] %s\n' "$(date -Is)" "$*" >> "$LOG"; }
mkdir -p "$(dirname "$LOG")"

helper=$(dirname "$0")/backup-set.py
[ -f "$helper" ] || helper=/usr/local/lib/rubbish-ops/backup-set.py
batch=$(python3 "$helper" select "$BACKUP_DIR" --max-age-hours "${BACKUP_MAX_AGE_HOURS:-48}") || { note "FAIL no complete fresh backup with matching checksums"; exit 1; }
stamp=${batch%%$'\n'*}
db="$BACKUP_DIR/${batch#*$'\n'}"
up="$BACKUP_DIR/uploads-$stamp.tar.gz"
note "checking $db / $up"
tar -tzf "$up" >/dev/null
if [ -f "$BACKUP_DIR/config-$stamp.tar.gz" ]; then tar -tzf "$BACKUP_DIR/config-$stamp.tar.gz" >/dev/null; fi
docker exec "$DB_CONTAINER" createdb -U "$DB_USER" "$CHECK_DB"
trap 'docker exec "$DB_CONTAINER" dropdb -U "$DB_USER" "$CHECK_DB"' EXIT
if [[ "$db" == *.dump ]]; then
  docker exec -i "$DB_CONTAINER" pg_restore --exit-on-error --no-owner --no-acl -U "$DB_USER" -d "$CHECK_DB" <"$db"
else
  gunzip -c "$db" | docker exec -i "$DB_CONTAINER" psql -X -U "$DB_USER" -d "$CHECK_DB" -v ON_ERROR_STOP=1 >/dev/null
fi

resources=$(docker exec "$DB_CONTAINER" psql -U "$DB_USER" -d "$CHECK_DB" \
  -Atc 'SELECT count(*) FROM resources')
users=$(docker exec "$DB_CONTAINER" psql -U "$DB_USER" -d "$CHECK_DB" \
  -Atc 'SELECT count(*) FROM users')
[ "$resources" -ge "$MIN_RESOURCES" ] || {
  note "FAIL resources=$resources users=$users"
  exit 1
}
note "restore ok $(basename "$db") resources=$resources users=$users"
