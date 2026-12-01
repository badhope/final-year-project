#!/usr/bin/env bash
# 1.20.43 收口门槛：任一项失败即退出非 0。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/apps/backend"
FRONTEND="$ROOT/apps/frontend"

echo "[1/8] backend ruff"
(cd "$ROOT" && "$BACKEND/.venv/bin/ruff" check apps/backend scripts)

echo "[2/8] backend pytest"
(cd "$BACKEND" && .venv/bin/python -m pytest -q)

echo "[3/8] frontend typecheck"
(cd "$FRONTEND" && npx tsc -b --pretty false)

echo "[4/8] frontend eslint"
(cd "$FRONTEND" && npx eslint src --max-warnings=0)

echo "[5/8] frontend build"
(cd "$FRONTEND" && npm run build)

echo "[6/8] frontend vitest full"
(cd "$FRONTEND" && npx vitest run)

echo "[7/8] backend spa route smoke"
(cd "$BACKEND" && .venv/bin/python -m pytest tests/test_spa_routes_12042.py -q)

echo "[8/8] content archive integrity"
(cd "$ROOT" && python3 scripts/check_content_archive.py)

echo "QUALITY_GATE_12043: PASS"
