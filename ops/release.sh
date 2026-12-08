#!/usr/bin/env bash
# 唯一发布入口：本地锁 → 预检 → 前端构建校验 → 静态增量发布 → 蓝绿代码发布 → 上线验证
#
# 存在的意义是解决「一边开发一边上线」的冲突：
#   - 本地 flock：同一台机器不会有两个发布同时跑
#   - 远端 flock（deploy-zero.sh 内）：两个终端/两个人也不会互踩同一个槽
#   - 预检：工作区不干净、HEAD 没推到 main、迁移多 head、版本倒退，一律不发
#   - 静态：assets 只增不删（旧页面懒加载的旧 hash 不会 404）
#   - 代码：蓝绿切流，不 restart 主进程，发布期间不产生 502
#   - 验证：health 版本、首页、新入口 chunk、sitemap、核心 API，任一失败即报错并给出回滚命令
#
# 用法：
#   bash ops/release.sh              # 完整发布
#   bash ops/release.sh --skip-frontend   # 只发后端（前端 dist 已是最新）
#   bash ops/release.sh --dry-run    # 只做预检与构建，不碰线上
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
HOST="${HOST:-root@103.116.247.174}"
SITE="${SITE:-https://rubbish.argjiemi.cn}"
LOCK="${RELEASE_LOCK:-/tmp/rubbish-release.lock}"
SKIP_FE=0
DRY=0
for a in "$@"; do
  case "$a" in
    --skip-frontend) SKIP_FE=1 ;;
    --dry-run) DRY=1 ;;
    *) echo "未知参数: $a"; exit 1 ;;
  esac
done

# 0) 并发锁：拿不到锁说明另一次发布正在进行，直接退出（不排队，避免两个版本交叉）
exec 9>"$LOCK"
flock -n 9 || { echo "RELEASE_BUSY：另一个发布正在进行，本次退出"; exit 1; }

VERSION=$(cat VERSION)
COMMIT=$(git rev-parse --short HEAD)
echo "== 发布 $VERSION @ $COMMIT =="

# 1) 预检
[ -z "$(git status --porcelain)" ] || { echo "WORKTREE_DIRTY：工作区有未提交改动，先提交再发"; exit 1; }
# 版本一致性交给 scripts/check-version.sh（CI 也跑它），避免两套判断逻辑各说各话
bash scripts/check-version.sh >/tmp/rubbish-version-check.txt 2>&1 \
  || { cat /tmp/rubbish-version-check.txt; echo "先跑 bash ops/set-version.sh $VERSION"; exit 1; }
sed -n '1,2p' /tmp/rubbish-version-check.txt | sed 's/^/   /'
git fetch -q origin main:refs/remotes/origin/main 2>/dev/null || git fetch -q origin main 2>/dev/null || true
REMOTE_HEAD=$(git ls-remote origin refs/heads/main 2>/dev/null | cut -f1 || true)
[ "$REMOTE_HEAD" = "$(git rev-parse HEAD)" ] \
  || { echo "NOT_PUSHED：HEAD $(git rev-parse --short HEAD) 不等于 origin/main ${REMOTE_HEAD:0:8}，先把三端推齐"; exit 1; }

( cd apps/backend && uv run --no-sync alembic heads >/tmp/rubbish-heads.txt 2>/dev/null )
HEADS=$(grep -c '(head)' /tmp/rubbish-heads.txt || true)
[ "$HEADS" -eq 1 ] || { echo "MULTI_HEAD：alembic 有 $HEADS 个 head，先合并迁移"; exit 1; }

ONLINE=$(ssh "$HOST" "grep -oP 'version=\K.*' /opt/rubbish-app/RELEASE 2>/dev/null" || echo 0)
python3 - "$ONLINE" "$VERSION" <<'PY'
import sys
def t(v):
    try: return tuple(int(x) for x in v.strip().split('.'))
    except Exception: return (0,)
o, n = t(sys.argv[1]), t(sys.argv[2])
if n < o:
    print(f"VERSION_BACKWARD：线上 {sys.argv[1]} > 本地 {sys.argv[2]}，版本号只能往前"); sys.exit(1)
PY
echo "   线上版本 $ONLINE → $VERSION，迁移 head 唯一"

# 2) 前端构建 + 产物自检：index.html 引用的每个 /assets/* 必须真实存在
if [ "$SKIP_FE" -eq 0 ]; then
  echo "== 构建前端 =="
  ( cd apps/frontend && npm run build )
fi
DIST=apps/frontend/dist
[ -f "$DIST/index.html" ] || { echo "NO_DIST：$DIST/index.html 不存在"; exit 1; }
python3 - "$DIST" <<'PY'
import os, re, sys
d = sys.argv[1]
html = open(os.path.join(d, "index.html"), encoding="utf-8").read()
refs = re.findall(r'/assets/([^"\'?>]+)', html)
missing = [r for r in refs if not os.path.exists(os.path.join(d, "assets", r))]
if missing:
    print("MISSING_ASSETS：index.html 引用了不存在的文件", missing); sys.exit(1)
print(f"   入口资源自检通过（{len(refs)} 个）")
PY

if [ "$DRY" -eq 1 ]; then
  echo "DRY_RUN：预检与构建通过，未发布"
  exit 0
fi

# 3) 静态发布（assets 只增不删，线上旧 chunk 保留）
echo "== 发布静态产物 =="
TGZ="/tmp/rubbish-static-${VERSION}.tgz"
tar czf "$TGZ" -C "$DIST" .
scp -q "$TGZ" "$HOST:/tmp/"
ssh "$HOST" "/opt/rubbish-app/ops-deploy-static.sh /tmp/rubbish-static-${VERSION}.tgz '$VERSION' '$COMMIT'"

# 4) 代码蓝绿发布（deploy-zero.sh 内部有远端锁 + 迁移两阶段 + 失败不切流）
echo "== 发布后端（蓝绿切流）=="
HOST="$HOST" bash ops/deploy-zero.sh

# 5) 上线验证
echo "== 上线验证 =="
fail=0
health=$(curl -fsS -m 10 "$SITE/api/health" || true)
case "$health" in
  *"\"$VERSION\""*) echo "   health: $health" ;;
  *) echo "   HEALTH_VERSION_MISMATCH: $health"; fail=1 ;;
esac
code() { curl -s -o /dev/null -w '%{http_code}' -m 10 "$1" || echo 000; }
[ "$(code "$SITE/")" = 200 ] || { echo "   首页非 200"; fail=1; }
ENTRY=$(grep -o '/assets/[^"]*index-[^"]*\.js' "$DIST/index.html" | head -1)
[ "$(code "$SITE$ENTRY")" = 200 ] || { echo "   新入口 $ENTRY 非 200"; fail=1; }
locs=$(curl -s -m 15 "$SITE/sitemap.xml" | grep -c '<loc>' || true)
[ "$locs" -gt 0 ] || { echo "   sitemap 为空"; fail=1; }
[ "$(code "$SITE/api/catalog/stats")" = 200 ] || { echo "   /api/catalog/stats 非 200"; fail=1; }

if [ "$fail" -ne 0 ]; then
  echo "VERIFY_FAILED：已切流但验证未通过，回滚执行：bash ops/rollback.sh"
  exit 1
fi

# 6) 发布记录：写远端，不落本地工作区（否则下次预检会被自己弄脏）
SLOT=$(ssh "$HOST" "cat /opt/rubbish-app/.active-slot 2>/dev/null || echo unknown")
ssh "$HOST" "printf 'version=%s\ncommit=%s\ndeployed_at=%s\nstatic_asset=%s\nslot=%s\nnote=assets 只增不删；发布经蓝绿切流，旧槽 100 秒后停\n' '$VERSION' '$COMMIT' '$(date -Is)' '$ENTRY' '$SLOT' > /opt/rubbish-app/RELEASE; chown deploy:deploy /opt/rubbish-app/RELEASE"
ssh "$HOST" "printf '%s version=%s commit=%s static=%s slot=%s\n' '$(date -Is)' '$VERSION' '$COMMIT' '$ENTRY' '$SLOT' >> /opt/rubbish-app/RELEASE-LOG; chown deploy:deploy /opt/rubbish-app/RELEASE-LOG"
echo "RELEASE_OK $VERSION @ $COMMIT slot=$SLOT"
