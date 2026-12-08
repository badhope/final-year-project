#!/usr/bin/env bash
# Compatibility entry for a prebuilt archive. Publish through the regular paired release.
set -euo pipefail
archive=${1:?expected static archive, version and commit}
version=${2:?missing version}
commit=${3:?missing commit}
ops=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$ops/.." && pwd)
if [ ! -f "$ops/release.sh" ] || [ ! -f "$root/VERSION" ]; then
  echo 'Run ops/deploy-static.sh from the release checkout with the matching backend.' >&2
  exit 1
fi
[ "$version" = "$(cat "$root/VERSION")" ] && [ "$(git -C "$root" rev-parse HEAD)" = "$(git -C "$root" rev-parse --verify "$commit^{commit}")" ] ||
  { echo 'Static archive release and checkout differ' >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
tar xzf "$archive" -C "$tmp"
RELEASE_DIST="$tmp" bash "$ops/release.sh" --skip-frontend
