#!/usr/bin/env bash
# 发布后端代码到当前公网 systemd 形态（deploy.sh 只发前端静态，本脚本补齐后端）。
# 同步 app/ alembic/ alembic.ini deploy_server.py pyproject.toml 与仓库根 VERSION，
# 备份旧代码 → 覆盖 → 重启 → 健康门禁 → 失败自动回滚代码并再重启。
set -euo pipefail

HOST="${HOST:-rubbish-ops@103.116.247.174}"
APP_DIR="${APP_DIR:-/opt/rubbish-app}"
SERVICE="${SERVICE:-rubbish-app}"
KEEP_ROLLBACK="${KEEP_ROLLBACK:-3}"
STAMP="$(date +%Y%m%d%H%M%S)"
TGZ="/tmp/rubbish-code-${STAMP}.tgz"

cd "$(dirname "$0")/../apps/backend"
tar czf "$TGZ" \
  --exclude='__pycache__' --exclude='*.pyc' --exclude='*.db' --exclude='*.db-shm' --exclude='*.db-wal' \
  app alembic alembic.ini deploy_server.py pyproject.toml
# 连接数越少越稳：同一分钟内连开多条 SSH 会被对端限速/掐断（实测第二条 scp 直接
# "lost connection"），因此代码包与 VERSION 合并成一次 scp，并对整段传输做重试。
LOCAL_VERSION="/tmp/rubbish-version-${STAMP}"
cp ../../VERSION "$LOCAL_VERSION"

retry() {
  local n=1
  until "$@"; do
    if [ "$n" -ge 3 ]; then
      echo "gave up after 3 attempts: $*" >&2
      return 1
    fi
    n=$((n + 1))
    sleep 3
  done
}

retry scp -q "$TGZ" "$LOCAL_VERSION" "$HOST:/tmp/"

retry ssh "$HOST" "APP_DIR='$APP_DIR' SERVICE='$SERVICE' KEEP_ROLLBACK='$KEEP_ROLLBACK' STAMP='$STAMP' bash -s" <<'REMOTE'
set -euo pipefail
NEW_DIR="/tmp/rubbish-code-${STAMP}"
ROLLBACK="${APP_DIR}/rollback-code-${STAMP}"

rm -rf "$NEW_DIR"
mkdir -p "$NEW_DIR"
tar xzf "/tmp/rubbish-code-${STAMP}.tgz" -C "$NEW_DIR"

# 备份旧代码（只备代码目录，不动 .venv/static/content/uploads）。
sudo -n mkdir -p "$ROLLBACK"
for item in app alembic alembic.ini deploy_server.py pyproject.toml VERSION; do
  if [ -e "${APP_DIR}/${item}" ]; then
    sudo -n cp -a "${APP_DIR}/${item}" "$ROLLBACK/"
  fi
done

sudo -n rsync -a --delete --exclude='__pycache__' "$NEW_DIR/app/" "${APP_DIR}/app/"
sudo -n rsync -a --delete --exclude='__pycache__' "$NEW_DIR/alembic/" "${APP_DIR}/alembic/"
sudo -n cp -a "$NEW_DIR/alembic.ini" "$NEW_DIR/deploy_server.py" "$NEW_DIR/pyproject.toml" "${APP_DIR}/"
sudo -n cp -a "/tmp/rubbish-version-${STAMP}" "${APP_DIR}/VERSION"
sudo -n chown -R deploy:deploy "${APP_DIR}/app" "${APP_DIR}/alembic"

# Schema before serving: migrations are idempotent and additive here (never drop
# columns a rollback might still need). A failure aborts before restart, so the
# old process keeps running on the old schema instead of half-applying code.
# 迁移必须用「能改表」的账号：生产表属主是 rubbish，应用账号 rubbish_app 只是
# 使用者（也正因如此 RLS 才拦得住它）。.env 里的 RUBBISH_MIGRATE_DATABASE_URL
# 指向 rubbish_dba；没有这一项时退回应用账号（会在 ALTER 处报权限错误，不静默）。
ENV_FILE="${ENV_FILE:-/www/wwwroot/rubbish.argjiemi.cn/.env}"
if ! sudo -n -u deploy bash -lc "set -a; . '${ENV_FILE}'; set +a; cd '${APP_DIR}' && RUBBISH_DATABASE_URL=\"\${RUBBISH_MIGRATE_DATABASE_URL:-\$RUBBISH_DATABASE_URL}\" .venv/bin/python -m alembic upgrade head"; then
  echo "migration failed, restoring code from ${ROLLBACK}"
  sudo -n rsync -a --delete --exclude='__pycache__' "$ROLLBACK/app/" "${APP_DIR}/app/"
  sudo -n rsync -a --delete --exclude='__pycache__' "$ROLLBACK/alembic/" "${APP_DIR}/alembic/"
  sudo -n cp -a "$ROLLBACK/alembic.ini" "$ROLLBACK/deploy_server.py" "$ROLLBACK/pyproject.toml" "${APP_DIR}/"
  [ -f "$ROLLBACK/VERSION" ] && sudo -n cp -a "$ROLLBACK/VERSION" "${APP_DIR}/VERSION"
  sudo -n chown -R deploy:deploy "${APP_DIR}/app" "${APP_DIR}/alembic"
  exit 1
fi

sudo -n systemctl restart "$SERVICE"
sleep 4

health_ok() {
  curl -fsS --max-time 10 -H 'Host: rubbish.argjiemi.cn' http://127.0.0.1:8080/api/health 2>/dev/null \
    | grep -q '"status":"ok"' || return 1
  curl -fsS --max-time 10 -o /dev/null -H 'Host: rubbish.argjiemi.cn' http://127.0.0.1:8080/ 2>/dev/null || return 1
}
wait_health() {
  local i
  for i in $(seq 1 40); do
    health_ok && return 0
    sleep 1
  done
  return 1
}

if ! wait_health; then
  echo "health failed after 40s, rolling back code to ${ROLLBACK}"
  sudo -n rsync -a --delete --exclude='__pycache__' "$ROLLBACK/app/" "${APP_DIR}/app/"
  sudo -n rsync -a --delete --exclude='__pycache__' "$ROLLBACK/alembic/" "${APP_DIR}/alembic/"
  sudo -n cp -a "$ROLLBACK/alembic.ini" "$ROLLBACK/deploy_server.py" "$ROLLBACK/pyproject.toml" "${APP_DIR}/"
  [ -f "$ROLLBACK/VERSION" ] && sudo -n cp -a "$ROLLBACK/VERSION" "${APP_DIR}/VERSION"
  sudo -n chown -R deploy:deploy "${APP_DIR}/app" "${APP_DIR}/alembic"
  sudo -n systemctl restart "$SERVICE"
  if ! wait_health; then
    echo "rollback also failed"
    exit 1
  fi
  echo "rolled back"
  exit 1
fi

find "${APP_DIR}" -maxdepth 1 -type d -name 'rollback-code-[0-9]*' -printf '%T@ %p\n' 2>/dev/null \
  | sort -nr | tail -n +$((KEEP_ROLLBACK + 1)) | cut -d' ' -f2- | xargs -r sudo -n rm -rf
echo "backend deployed ${STAMP} version=$(curl -fsS -H 'Host: rubbish.argjiemi.cn' http://127.0.0.1:8080/api/health)"
REMOTE