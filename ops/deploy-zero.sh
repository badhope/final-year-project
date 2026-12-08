#!/usr/bin/env bash
# 零停机发布：蓝绿两槽 + nginx 切流。
#
# 现在的做法是「整目录替换 + restart」：重启那 2–5 秒里，正在提交的帖子、
# 正在登录的编辑都会撞到 502。这个脚本换一种顺序：
#
#   1. 把新代码装进当前空闲的槽（蓝 8080 / 绿 8081），旧槽继续接客；
#   2. 用共享 venv 跑 alembic（迁移必须向后兼容，新代码要能读旧表）；
#   3. 启动新槽，自己先按 /api/health 与 VERSION 验一遍；
#   4. nginx 变量从旧端口切到新端口，reload 是平滑的；
#   5. 等 8 秒让旧槽的 in-flight 请求走完，再停旧槽。
#
# 任何一步失败都回到「旧槽继续接客」的状态，不切流。
set -euo pipefail

HOST="${HOST:-rubbish-ops@103.116.247.174}"
STAMP="$(date +%Y%m%d%H%M%S)"
TGZ="/tmp/rubbish-code-${STAMP}.tgz"
VERSION="$(cat "$(dirname "$0")/../VERSION")"
# Two-phase releases (a migration that drops a column the old slot still reads):
#   ALEMBIC_PRE_TARGET=094_submission_status ALEMBIC_POST_TARGET=head bash ops/deploy-zero.sh
# The pre phase must be backward-compatible with the old slot; the post phase
# runs only after the old slot has drained.
ALEMBIC_PRE_TARGET="${ALEMBIC_PRE_TARGET:-head}"
ALEMBIC_POST_TARGET="${ALEMBIC_POST_TARGET:-}"

cd "$(dirname "$0")/../apps/backend"
tar czf "$TGZ" --exclude='__pycache__' --exclude='*.pyc' --exclude='*.db*' \
  app alembic alembic.ini deploy_server.py pyproject.toml uv.lock

retry() { local n=1; until "$@"; do [ "$n" -ge 3 ] && return 1; n=$((n+1)); sleep 3; done; }
retry scp -q "$TGZ" "$HOST:/tmp/"

retry ssh "$HOST" "STAMP='$STAMP' EXPECT='$VERSION' PRE_TARGET='$ALEMBIC_PRE_TARGET' POST_TARGET='$ALEMBIC_POST_TARGET' bash -s" <<'REMOTE'
set -euo pipefail
# 远端锁：两个发布同时操作蓝绿槽位会互相覆盖，宁可本次失败也不并发。
exec 9>/tmp/rubbish-deploy.lock
flock -n 9 || { echo "DEPLOY_BUSY：另一个发布正在远端执行"; exit 1; }
BLUE=/opt/rubbish-app
GREEN=/opt/rubbish-app-green
ENVFILE=/www/wwwroot/rubbish.argjiemi.cn/.env
NGX=/www/server/panel/vhost/nginx/00-rubbish-backend.conf
ACTIVE_FILE=${BLUE}/.active-slot
KEEP_ROLLBACK=3
PRE_TARGET=${PRE_TARGET:-head}
POST_TARGET=${POST_TARGET:-}

active=$(cat "$ACTIVE_FILE" 2>/dev/null || echo blue)
if [ "$active" = blue ]; then tgt_dir=$GREEN; tgt_unit=rubbish-app-green; tgt_port=8081; old_unit=rubbish-app; tgt_slot=green
else tgt_dir=$BLUE; tgt_unit=rubbish-app; tgt_port=8080; old_unit=rubbish-app-green; tgt_slot=blue; fi
echo "active=$active -> target=$tgt_unit:$tgt_port"

health() { curl -fsS -m 5 -H 'Host: rubbish.argjiemi.cn' "http://127.0.0.1:$1/api/health" 2>/dev/null; }

# 目标槽必须是停的，否则说明状态不对，别硬来。
systemctl stop "$tgt_unit" 2>/dev/null || true

NEW=/tmp/rubbish-code-${STAMP}
mkdir -p "$NEW"
tar xzf "/tmp/rubbish-code-${STAMP}.tgz" -C "$NEW"
ROLLBACK="${BLUE}/rollback-code-${STAMP}"
sudo -n mkdir -p "$ROLLBACK"
sudo -n cp -a "$tgt_dir/app" "$tgt_dir/alembic" "$tgt_dir/alembic.ini" "$tgt_dir/deploy_server.py" "$tgt_dir/pyproject.toml" "$ROLLBACK/" 2>/dev/null || true

# 依赖升级不能改共享 venv：旧槽还挂在 /opt/rubbish-app/.venv 上，原地升级会让
# 旧进程的延迟 import 读到新版本。这里按版本建独立 venv，目标槽只在自己的
# systemd drop-in 里指向它；旧槽继续用旧解释器，切流期间互不影响。
VENV_ROOT="${BLUE}/venvs"
NEW_VENV="${VENV_ROOT}/${EXPECT}"
UV_BIN="${UV_BIN:-/usr/local/bin/uv}"
if [ ! -x "$UV_BIN" ]; then
  echo "UV_MISSING: install uv at $UV_BIN before dependency rollout"
  exit 1
fi
sudo -n -u deploy mkdir -p "$VENV_ROOT"
if [ ! -x "$NEW_VENV/bin/python" ]; then
  echo "building venv $NEW_VENV"
  sudo -n -u deploy env UV_PROJECT_ENVIRONMENT="$NEW_VENV" "$UV_BIN" sync \
    --frozen --no-dev --no-install-project --extra monitoring --extra search \
    --project "$NEW" || { echo "VENV_BUILD_FAILED"; exit 1; }
fi

sudo -n rsync -a --delete "$NEW/app/" "$tgt_dir/app/"
sudo -n rsync -a --delete "$NEW/alembic/" "$tgt_dir/alembic/"
sudo -n cp "$NEW/alembic.ini" "$NEW/deploy_server.py" "$NEW/pyproject.toml" "$tgt_dir/"
sudo -n chown -R deploy:deploy "$tgt_dir"

# 目标槽的 systemd drop-in：只替换 ExecStart，指向本版本 venv；旧槽单元不动。
DROPIN="/etc/systemd/system/${tgt_unit}.service.d/20-venv.conf"
sudo -n mkdir -p "$(dirname "$DROPIN")"
sudo -n tee "$DROPIN" >/dev/null <<UNIT
[Service]
Environment=VENV=${NEW_VENV}
ExecStart=
ExecStart=/bin/bash -lc 'set -a; . ${ENVFILE}; set +a; export RUBBISH_STORAGE_PATH=/www/wwwroot/rubbish.argjiemi.cn/uploads; export RUBBISH_STATIC_DIR=${BLUE}/static; export RUBBISH_JOB_DIR=${BLUE}/jobs; export PORT=${tgt_port}; exec \$VENV/bin/python deploy_server.py'
UNIT
sudo -n systemctl daemon-reload

# 迁移：本版本 venv + 新代码的 migration 目录；失败就别启动新槽。
# 迁移必须用「迁移角色」跑：应用角色没有 schema public 的 CREATE 权限
# （RLS 也正因如此才拦得住它）；.env 里的 RUBBISH_MIGRATE_DATABASE_URL 才有。
sudo -n -u deploy bash -lc "set -a; . $ENVFILE; set +a; cd $tgt_dir && RUBBISH_DATABASE_URL=\${RUBBISH_MIGRATE_DATABASE_URL:-\$RUBBISH_DATABASE_URL} $NEW_VENV/bin/python -m alembic upgrade '$PRE_TARGET'" \
  || { echo "MIGRATION_FAILED"; exit 1; }

if ! sudo -n systemctl start "$tgt_unit"; then
  echo "START_FAILED"; exit 1
fi

ok=0
for i in $(seq 1 45); do
  body=$(health "$tgt_port" || true)
  case "$body" in *"\"$EXPECT\""*) ok=1; break;; esac
  sleep 2
done
if [ "$ok" != 1 ]; then
  echo "HEALTH_FAILED: $(health "$tgt_port" || echo no-response)"
  sudo -n systemctl stop "$tgt_unit" || true
  exit 1
fi
echo "new slot healthy on :$tgt_port"

# 切流：只改这一行，nginx -t 不过就退回旧端口。
sudo -n bash -lc "printf 'map \$host \$rubbish_backend {\n    default 127.0.0.1:%s;\n}\n' '$tgt_port' > $NGX"
if ! sudo -n nginx -t 2>"/tmp/ngt-${STAMP}.err"; then
  sudo -n bash -lc "printf 'map \$host \$rubbish_backend {\n    default 127.0.0.1:%s;\n}\n' '$([ "$tgt_port" = 8081 ] && echo 8080 || echo 8081)' > $NGX"
  cat "/tmp/ngt-${STAMP}.err"; sudo -n systemctl stop "$tgt_unit" || true; echo "NGINX_FAILED"; exit 1
fi
sudo -n nginx -s reload
sleep 8

# 外部入口必须已经回新版本，才算切流成功。
ext=$(curl -fsS -m 5 -H 'Host: rubbish.argjiemi.cn' https://rubbish.argjiemi.cn/api/health || true)
case "$ext" in *"\"$EXPECT\""*) :;; *) echo "SWITCH_FAILED: $ext"; exit 1;; esac

# 新槽接客后不要立刻停旧槽：客户端到 nginx 的 keep-alive 长连接还挂在
# 旧 worker 上（keepalive_timeout 默认 75s），旧 worker 仍会往旧端口转发，
# 一停就是 503。交给 systemd 定时器 100 秒后再停，覆盖 keepalive 窗口。
if sudo -n systemctl is-active --quiet "$old_unit"; then
  sudo -n systemd-run --on-active=100 --unit="rubbish-drain-${STAMP}" \
    /bin/systemctl stop "$old_unit" >/dev/null 2>&1 \
    || echo "WARN: 旧槽延迟停止未安排，请手动停 $old_unit"
fi
sudo -n bash -lc "echo '$tgt_slot' > '$ACTIVE_FILE'"

if [ -n "$POST_TARGET" ]; then
  # 旧槽还挂着 keep-alive（默认 75s），100s 后再停；多留 30s 再动只被旧代码依赖的列。
  echo "waiting 130s for the old slot to drain before post-migration"
  sleep 130
  if sudo -n -u deploy bash -lc "set -a; . $ENVFILE; set +a; cd $tgt_dir && RUBBISH_DATABASE_URL=\${RUBBISH_MIGRATE_DATABASE_URL:-\$RUBBISH_DATABASE_URL} /opt/rubbish-app/.venv/bin/python -m alembic upgrade '$POST_TARGET'"; then
    echo "post-migration ok target=$POST_TARGET"
  else
    echo "WARN: post-migration failed target=$POST_TARGET; site stays on the new slot, retry before the next release"
  fi
fi

# 只留最近几个回滚包
ls -1dt "${BLUE}"/rollback-code-* 2>/dev/null | tail -n +$((KEEP_ROLLBACK+1)) | xargs -r sudo -n rm -rf

echo "zero-downtime deploy ok version=$EXPECT active=$(cat "$ACTIVE_FILE")"
REMOTE
