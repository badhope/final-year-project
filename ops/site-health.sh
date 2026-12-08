#!/usr/bin/env bash
# Site health probe for the current production shape:
#   /opt/rubbish-app + systemd rubbish-app.service + PostgreSQL container rubbish-db-1
# Runs from cron as root, but also works as deploy for manual checks.
# Exit 0 only when every deadline-critical signal is healthy.
set -uo pipefail

BASE="${BASE:-https://rubbish.argjiemi.cn}"
LOG="${LOG:-/var/log/rubbish-health.log}"
ACTIVE_FILE="${ACTIVE_FILE:-/opt/rubbish-app/.active-slot}"
RELEASE_FILE="${RELEASE_FILE:-/opt/rubbish-app/RELEASE}"
DB_CONTAINER="${DB_CONTAINER:-rubbish-db-1}"
MIN_RESOURCES="${MIN_RESOURCES:-200}"
MAX_DISK_PCT="${MAX_DISK_PCT:-85}"

mkdir -p "$(dirname "$LOG")" 2>/dev/null || true
touch "$LOG" 2>/dev/null || LOG=/tmp/rubbish-health.log

fail=0
note() { printf '[%s] %s\n' "$(date -Is)" "$*" >>"$LOG"; }
bad() { fail=1; note "FAIL $*"; }

curl_code() {
  local path="$1"
  curl -sS -L -m 20 -o /dev/null -w '%{http_code}' "$BASE$path" 2>/dev/null || echo 000
}

retry_code() {
  local path="$1" expected="$2" code=000 i
  for i in 1 2 3 4 5; do
    code=$(curl_code "$path")
    [ "$code" = "$expected" ] && break
    sleep 3
  done
  printf '%s' "$code"
}

# 1) Public shell + no-cache header (deploy restarts are allowed a short grace).
code=$(retry_code "/" 200)
[ "$code" = 200 ] || bad "home=$code"

hdr=$(mktemp)
ok=0
for i in 1 2 3; do
  curl -sS -L -m 15 -D "$hdr" -o /dev/null "$BASE/" 2>/dev/null || true
  if grep -qi 'cache-control: no-cache' "$hdr" 2>/dev/null; then ok=1; break; fi
  sleep 2
done
rm -f "$hdr"
[ "$ok" = 1 ] || bad "html cache-control missing"

# 2) App version + database through the public health endpoint.
health=$(curl -sS -L -m 20 "$BASE/api/health" 2>/dev/null || true)
version=$(printf '%s' "$health" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d.get("version",""))' 2>/dev/null || true)
status=$(printf '%s' "$health" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d.get("status",""))' 2>/dev/null || true)
[ "$status" = "ok" ] || bad "api/health status=$status version=$version"

# 2b) Full-text search sidecar. Missing sidecar is not fatal (catalog falls
# back to DB ILIKE), but a keyless/unauthorised probe means the master key
# is broken and search silently degraded — that we do want to know about.
if curl -sS -o /dev/null -m 5 http://127.0.0.1:7700/health 2>/dev/null; then
  meili_status=$(curl -sS -m 5 http://127.0.0.1:7700/health 2>/dev/null \
    | python3 -c 'import sys,json;print(json.load(sys.stdin).get("status",""))' 2>/dev/null || true)
  [ "$meili_status" = "available" ] || bad "meilisearch status=$meili_status"
fi

# 2c) 明文 HTTP 必须 301 到 HTTPS；200 说明有人还能拿明文页面
http_code=$(curl -sS -m 10 -o /dev/null -w '%{http_code}' "http://${BASE#https://}/" 2>/dev/null || echo 000)
[ "$http_code" = "301" ] || bad "http:// 未跳转 (code=$http_code)"

# 2d) RELEASE 与 health 版本必须一致：不一致说明部署记录和实际服务脱节
if [ -r "$RELEASE_FILE" ]; then
  rel_version=$(sed -n 's/^version=//p' "$RELEASE_FILE" | head -1)
  [ -n "$rel_version" ] && [ "$rel_version" = "$version" ] || bad "RELEASE($rel_version) != health($version)"

  # 2e) 当前入口 chunk 必须可访问：换 assets 后入口 404 就是白屏
  asset=$(sed -n 's/^static_asset=//p' "$RELEASE_FILE" | head -1)
  if [ -n "$asset" ]; then
    a_code=$(curl -sS -L -m 15 -o /dev/null -w '%{http_code}' "$BASE/${asset#/}" 2>/dev/null || echo 000)
    [ "$a_code" = "200" ] || bad "入口 $asset=$a_code"
  fi
fi

# 3) Public catalog count. /api/catalog/stats requires admin and returns 403
# for anonymous probes; /api/explore/overview is the public surface.
total=0
for i in 1 2 3; do
  total=$(curl -sS -L -m 20 "$BASE/api/explore/overview" \
    | python3 -c 'import sys,json;print((json.load(sys.stdin).get("stats") or {}).get("resources",0))' 2>/dev/null || echo 0)
  [ "${total:-0}" -ge "$MIN_RESOURCES" ] && break
  sleep 3
done
[ "${total:-0}" -ge "$MIN_RESOURCES" ] || bad "catalog resources=$total (<$MIN_RESOURCES)"

# 4) Disk headroom.

disk=$(df -P / | awk 'NR==2{gsub("%","",$5);print $5}')
[ "${disk:-100}" -le "$MAX_DISK_PCT" ] || bad "disk ${disk}% (>$MAX_DISK_PCT%)"

# 5) Service + database container. The app is systemd, not a container; the
# old rubbish-app-1 / rubbish-caddy-1 names do not exist on this host.
if [ -z "${APP_SERVICE:-}" ]; then
  slot=blue
  if [ -e "$ACTIVE_FILE" ]; then slot=$(cat "$ACTIVE_FILE"); fi
  case "$slot" in
    blue) APP_SERVICE=rubbish-app;; green) APP_SERVICE=rubbish-app-green;;
    *) bad "invalid active slot: $slot";;
  esac
fi
if [ -n "${APP_SERVICE:-}" ]; then
  systemctl is-active --quiet "$APP_SERVICE" || bad "systemd $APP_SERVICE inactive"
fi
DOCKER="docker"
docker info >/dev/null 2>&1 || DOCKER="sudo -n docker"
db_state=$($DOCKER inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$DB_CONTAINER" 2>/dev/null || echo missing)
case "$db_state" in
  healthy|running) ;;
  *) bad "$DB_CONTAINER=$db_state" ;;
esac

if [ "$fail" -eq 0 ]; then
  note "OK version=$version resources=$total disk=${disk}% db=$db_state"
else
  note "DEGRADED version=$version resources=$total disk=${disk}% db=$db_state"
fi
exit "$fail"
