#!/usr/bin/env bash
# 静态产物发布：把本地 npm run build 出来的 dist 换成线上 /opt/rubbish-app/static。
#
# 两个必须遵守的规矩，都是踩过坑换来的：
#   1. assets/ 只增不删。文件名带 hash，但用户浏览器里可能还跑着上一版的页面，
#      它懒加载的 chunk 是旧 hash；一删就是 404，表现为「点注册没反应」「页面白屏」。
#      这里先把线上现有 assets 并进新产物（只补缺失），再整体替换。
#   2. index.html 必须 no-cache（deploy_server 已这么发），旧页面拿不到新入口就自己加载。
#
# 用法：deploy-static.sh <static.tgz> <version> <commit>
set -euo pipefail

ARCHIVE="${1:?用法: deploy-static.sh <static.tgz> <version> <commit>}"
VERSION="${2:?缺少 version}"
COMMIT="${3:?缺少 commit}"
ROOT="${ROOT:-/opt/rubbish-app}"
KEEP_ROLLBACK="${KEEP_ROLLBACK:-3}"

TS="$(date +%Y%m%d%H%M%S)"
TMP="$(mktemp -d /tmp/newstatic.XXXXXX)"
trap 'rm -rf "$TMP"' EXIT

tar xzf "$ARCHIVE" -C "$TMP"

# 旧 chunk 并进新产物：同名文件以新产物为准，旧的一律补回去
if [ -d "$ROOT/static/assets" ]; then
  rsync -a --ignore-existing "$ROOT/static/assets/" "$TMP/assets/"
fi

cp -a "$ROOT/static" "$ROOT/rollback-static-$TS"
rsync -a --delete --exclude='.well-known/' "$TMP/" "$ROOT/static/"
chown -R deploy:deploy "$ROOT/static"

cat >"$ROOT/RELEASE" <<EOF
version=$VERSION
commit=$COMMIT
deployed_at=$(date -Is)
static_asset=$(grep -o 'assets/[^"]*index-[^"]*\.js' "$ROOT/static/index.html" | head -1)
note=assets 只增不删，旧 hash 保留给已打开的老会话
EOF
chown deploy:deploy "$ROOT/RELEASE"

# 回滚目录只留最近几份，别把磁盘塞满
ls -1dt "$ROOT"/rollback-static-* 2>/dev/null | tail -n +$((KEEP_ROLLBACK + 1)) | xargs -r rm -rf

echo "deployed $VERSION @ $COMMIT"
echo "rollback: $ROOT/rollback-static-$TS"
ls -1 "$ROOT"/rollback-static-* 2>/dev/null | tail -n $KEEP_ROLLBACK
