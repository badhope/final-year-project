#!/usr/bin/env bash
# 回滚：把流量切回另一个槽（不重装代码，不跑迁移）。
# 迁移已经是向前兼容的加法，所以代码回滚不需要反向迁移；
# 若某次迁移破坏了兼容性，说明发布流程被绕过，需要人工处理数据库。
#
# 用法：bash ops/rollback.sh
set -euo pipefail

HOST="${HOST:-root@103.116.247.174}"
SITE="${SITE:-https://rubbish.argjiemi.cn}"

ssh "$HOST" "SITE='$SITE' bash -s" <<'REMOTE'
set -euo pipefail
BLUE=/opt/rubbish-app
GREEN=/opt/rubbish-app-green
NGX=/www/server/panel/vhost/nginx/00-rubbish-backend.conf
ACTIVE_FILE=${BLUE}/.active-slot

active=$(cat "$ACTIVE_FILE" 2>/dev/null || echo blue)
if [ "$active" = green ]; then
  tgt_unit=rubbish-app; tgt_port=8080; old_unit=rubbish-app-green; tgt_slot=blue
else
  tgt_unit=rubbish-app-green; tgt_port=8081; old_unit=rubbish-app; tgt_slot=green
fi
echo "当前=$active 回滚到=$tgt_slot(:$tgt_port)"

sudo -n systemctl start "$tgt_unit" || { echo "START_FAILED $tgt_unit"; exit 1; }

ok=0
for i in $(seq 1 30); do
  v=$(curl -fsS -m 5 -H 'Host: rubbish.argjiemi.cn' "http://127.0.0.1:$tgt_port/api/health" 2>/dev/null | grep -o '"version":"[^"]*"' || true)
  if [ -n "$v" ]; then ok=1; echo "目标槽健康 $v"; break; fi
  sleep 1
done
[ "$ok" = 1 ] || { echo "HEALTH_FAILED"; exit 1; }

sudo -n bash -lc "printf 'map \$host \$rubbish_backend {\n    default 127.0.0.1:%s;\n}\n' '$tgt_port' > $NGX"
sudo -n nginx -t
sudo -n nginx -s reload
sleep 3
ext=$(curl -fsS -m 10 "$SITE/api/health" || true)
echo "外部 health: $ext"
echo "$tgt_slot" | sudo -n tee "$ACTIVE_FILE" >/dev/null
if sudo -n systemctl is-active --quiet "$old_unit"; then
  sudo -n systemd-run --on-active=100 --unit="rubbish-rollback-drain-$(date +%s)" /bin/systemctl stop "$old_unit" >/dev/null 2>&1 || true
fi
# RELEASE 是"当前在服务的槽"的事实记录：回滚必须改它，否则运维看到的是上一次发布的版本
ver=$(curl -fsS -m 5 -H 'Host: rubbish.argjiemi.cn' "http://127.0.0.1:$tgt_port/api/health" 2>/dev/null | grep -o '"version":"[^"]*"' | cut -d'"' -f4)
sudo -n bash -lc "printf 'version=%s\nslot=%s\nrolled_back_at=%s\nnote=手动回滚到 %s 槽，迁移未反向\n' '$ver' '$tgt_slot' '$(date -Is)' '$tgt_slot' > $BLUE/RELEASE"
sudo -n bash -lc "printf '%s rollback version=%s slot=%s\n' '$(date -Is)' '$ver' '$tgt_slot' >> $BLUE/RELEASE-LOG"
echo "ROLLBACK_OK → $tgt_slot（health version=$ver）"
REMOTE
