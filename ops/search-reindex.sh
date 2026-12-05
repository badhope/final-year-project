#!/usr/bin/env bash
# Weekly reconcile of the Meilisearch resource index.
#
# The write path indexes on create/update and unindexes on delete, but those
# calls are best-effort by design: if Meilisearch is down during a save the
# document silently drifts until someone notices. A cheap full reindex closes
# that gap — the corpus is a few hundred documents, so the run costs seconds.
#
# Silent no-op when search is not configured (self-hosters without the sidecar).
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/rubbish-app}"
ENV_FILE="${ENV_FILE:-/www/wwwroot/rubbish.argjiemi.cn/.env}"
RUN_USER="${RUN_USER:-deploy}"

[ -r "$ENV_FILE" ] || { echo "env file not readable: $ENV_FILE"; exit 1; }

if ! grep -q '^RUBBISH_MEILISEARCH_URL=' "$ENV_FILE"; then
  echo "RUBBISH_MEILISEARCH_URL not set — search sidecar disabled, skipping reindex."
  exit 0
fi

run_as=()
if [ "$(id -u)" -eq 0 ] && [ "$RUN_USER" != "root" ]; then
  run_as=(sudo -n -u "$RUN_USER")
fi

cd "$APP_DIR"
${run_as[@]+"${run_as[@]}"} bash -lc \
  "set -a; . '$ENV_FILE'; set +a; exec '$APP_DIR/.venv/bin/python' -m app.cli.backfill_search"
