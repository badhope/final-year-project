#!/usr/bin/env bash
# Prune anonymous telemetry past the retention window promised on /api/privacy
# (匿名页面访问记录保留 90 天). Analytics endpoints cap their window at the same
# 90 days, so this never removes a row a report still reads.
#
# Runs from /etc/cron.d/rubbish-automation (daily 05:30). Idempotent; a failure
# leaves old rows in place for the next run rather than touching recent data.
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/rubbish-app}"
ENV_FILE="${ENV_FILE:-/www/wwwroot/rubbish.argjiemi.cn/.env}"
DAYS="${DAYS:-90}"

if [ ! -f "$ENV_FILE" ]; then
  echo "env file missing: $ENV_FILE" >&2
  exit 1
fi

cd "$APP_DIR"
set -a
# shellcheck disable=SC1090
. "$ENV_FILE"
set +a
exec "$APP_DIR/.venv/bin/python" -m app.cli.prune_telemetry --days "$DAYS"
