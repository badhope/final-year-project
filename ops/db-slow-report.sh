#!/usr/bin/env bash
# 每周一次，把 pg_stat_statements 里最耗时的语句写进日志。
# 目的：让"哪条 SQL 一直在拖后腿"有据可查，而不是等页面变慢才猜。
# 依赖：数据库已加载 pg_stat_statements（2026-12-08 已开启 shared_preload_libraries）。
set -euo pipefail

LOG="${LOG:-/var/log/rubbish-db-slow.log}"
CONTAINER="${CONTAINER:-rubbish-db-1}"
DB_USER="${DB_USER:-rubbish}"
DB_NAME="${DB_NAME:-rubbish}"

mkdir -p "$(dirname "$LOG")"
{
  echo "=== $(date -Is) top by total_exec_time ==="
  docker exec "$CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" -tAc \
    "select round(total_exec_time::numeric)||'ms total / '||calls||' calls / avg '||round(mean_exec_time::numeric,1)||'ms / max '||round(max_exec_time::numeric,1)||'ms :: '||left(regexp_replace(query,'[[:space:]]+',' ','g'),110) from pg_stat_statements where query not ilike '%pg_stat_statements%' order by total_exec_time desc limit 10" \
    2>/dev/null || echo "pg_stat_statements 不可用（检查 shared_preload_libraries）"
} >> "$LOG"

# 只留最近 200 行，日志不会无限长
tail -n 200 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
echo "[$(date -Is)] db slow report ok: $LOG"
