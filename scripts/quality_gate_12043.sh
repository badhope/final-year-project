#!/usr/bin/env bash
# 1.20.43 收口门槛：任一项失败即退出非 0。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/apps/backend"
FRONTEND="$ROOT/apps/frontend"

echo "[1/7] backend ruff"
(cd "$ROOT" && ruff check apps/backend scripts)

echo "[2/7] backend pytest"
(cd "$BACKEND" && .venv/bin/python -m pytest -q)

echo "[3/7] frontend typecheck"
(cd "$FRONTEND" && npx tsc -b --pretty false)

echo "[4/7] frontend eslint"
(cd "$FRONTEND" && npx eslint src --max-warnings=0)

echo "[5/7] frontend build"
(cd "$FRONTEND" && npm run build)

echo "[6/7] frontend vitest full"
(cd "$FRONTEND" && npx vitest run)

echo "[7/7] backend spa route smoke"
(cd "$BACKEND" && .venv/bin/python -m pytest tests/test_spa_routes_12042.py -q)

echo "QUALITY_GATE_12043: PASS"
