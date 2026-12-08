#!/usr/bin/env bash
# Integration test in the CI Postgres service. Only remove databases created by this process.
set -euo pipefail
restore=$1
src=rubbish_ci_source_$$
dst=rubbish_ci_target_$$
tmp=$(mktemp -d)
created=()
cleanup() {
  for db in "${created[@]}"; do dropdb "$db"; done
  rm -rf -- "$tmp"
}
trap cleanup EXIT
createdb "$src"
created+=("$src")
createdb "$dst"
created+=("$dst")
sql() { psql -XAt -v ON_ERROR_STOP=1 -d "$1" -c "$2"; }
sql "$src" "CREATE TABLE works(title text); INSERT INTO works VALUES ('paper')"
pg_dump -Fc --no-acl --no-owner -f "$tmp/good.dump" "$src"
sql "$dst" "CREATE TABLE original(id integer); INSERT INTO original VALUES (17)"
# The archive is structurally valid, but its data fails a target-side check constraint.
sql "$src" "CREATE TABLE guard(id int CHECK (current_database() <> '$dst')); INSERT INTO guard VALUES (1)"
pg_dump -Fc --no-acl --no-owner -f "$tmp/fails.dump" "$src"
for file in "$tmp/fails.dump" "$tmp/corrupt.dump"; do
  printf 'invalid' > "$tmp/corrupt.dump"
  if bash "$restore" "$file" --db-url "$dst"; then echo 'expected restore failure' >&2; exit 1; fi
  test "$(sql "$dst" 'SELECT id FROM original')" = 17
done
bash "$restore" "$tmp/good.dump" --db-url "$dst"
test "$(sql "$dst" 'SELECT title FROM works')" = paper
test "$(sql "$dst" "SELECT to_regclass('public.original') IS NULL")" = t
echo "transactional restore checks passed"
