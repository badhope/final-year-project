#!/usr/bin/env bash
# 异地备份：只备份数据库 + 上传文件，不备份代码/镜像/构建产物。
# 代码随时可从远程仓库取；配置 rclone 远端后启用；未配置时明确 SKIP，不假装已备份。
set -euo pipefail
BACKUP_DIR="${BACKUP_DIR:-/www/backups/rubbish}"
LOG="${LOG:-/var/log/rubbish-offsite.log}"
ENV_FILE="$(dirname "$0")/offsite.env"
# shellcheck disable=SC1090
[ -f "$ENV_FILE" ] && . "$ENV_FILE"
REMOTE="${RCLONE_REMOTE:-}"
note(){ printf '[%s] %s\n' "$(date -Is)" "$*" >> "$LOG"; }
if [ -z "$REMOTE" ]; then note "SKIP rclone remote not configured"; exit 0; fi
command -v rclone >/dev/null || { note "FAIL rclone missing"; exit 1; }
helper=$(dirname "$0")/backup-set.py
[ -f "$helper" ] || helper=/usr/local/lib/rubbish-ops/backup-set.py
batch=$(python3 "$helper" select "$BACKUP_DIR" --data-only --max-age-hours "${BACKUP_MAX_AGE_HOURS:-48}") || { note "FAIL no complete fresh backup with matching checksums"; exit 1; }
stamp=${batch%%$'\n'*}
db="$BACKUP_DIR/${batch#*$'\n'}"
up="$BACKUP_DIR/uploads-$stamp.tar.gz"
for member in "$db" "$up"; do
  name=$(basename "$member")
  dest=db
  if [ "$member" = "$up" ]; then dest=uploads; fi
  rclone copyto "$member" "$REMOTE/rubbish/$dest/$name" --checksum
  rclone check "$BACKUP_DIR" "$REMOTE/rubbish/$dest" --include "/$name" --one-way --download
done
# Publish a data-only receipt after verifying both remote objects.
(cd "$BACKUP_DIR" && sha256sum "$(basename "$db")" "$(basename "$up")") |
  rclone rcat "$REMOTE/rubbish/manifests/$stamp.sha256"
note "offsite ok $(basename "$db") $(basename "$up")"
