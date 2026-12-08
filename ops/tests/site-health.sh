#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
ops=$(cd "$here/.." && pwd)
fixture=$(mktemp -d)
trap 'rm -rf -- "$fixture"' EXIT
mkdir -p "$fixture/bin"
export FIX_RELEASE="$fixture/RELEASE" STUB_RECORD="$fixture/calls"
export RELEASE_FILE="$FIX_RELEASE" ACTIVE_FILE="$fixture/active-slot"
export PATH="$fixture/bin:/usr/bin:/bin"
cat >"$fixture/bin/curl" <<'SH'
#!/usr/bin/env bash
for ((i=1;i<=$#;i++)); do
    if [[ "${!i}" == "-D" ]]; then j=$((i+1)); printf 'Cache-Control: no-cache\n' > "${!j}"; fi
done
case "$*" in
    *'%{http_code}'*'http://health-fixture.local/'*) printf '301' ;;
    *'%{http_code}'*) printf '200' ;;
    *127.0.0.1:7700/health*) printf '{"status":"available"}' ;;
    */api/health*) printf '{"status":"ok","version":"1.37.6"}' ;;
    */api/explore/overview*) printf '{"stats":{"resources":301}}' ;;
esac
exit 0
SH
cat >"$fixture/bin/systemctl" <<'SH'
#!/usr/bin/env bash
printf 'slot=%s systemctl %s\n' "$ACTIVE_SLOT_FIXTURE" "$*" >> "$STUB_RECORD"
if [[ "${1:-}" == list-unit-files ]]; then exit 0; fi
if [[ "${1:-}" == is-active && "${3:-}" == "$ACTIVE_SLOT_FIXTURE" ]]; then exit 0; fi
exit 3
SH
cat >"$fixture/bin/docker" <<'SH'
#!/usr/bin/env bash
[[ "${1:-}" != inspect ]] || printf 'healthy\n'
exit 0
SH
cat >"$fixture/bin/df" <<'SH'
#!/usr/bin/env bash
printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\nfixture 1000 200 800 20%% /\n'
SH
chmod +x "$fixture/bin/"*
for binary in curl docker df systemctl; do [[ "$(command -v "$binary")" == "$fixture/bin/$binary" ]]; done
unset APP_SERVICE
export BASE=https://health-fixture.local
for slot in blue green; do
    if [[ "$slot" == blue ]]; then export ACTIVE_SLOT_FIXTURE=rubbish-app; else export ACTIVE_SLOT_FIXTURE=rubbish-app-green; fi
    echo "$slot" >"$ACTIVE_FILE"
    printf 'version=1.37.6\nslot=%s\nstatic_asset=assets/sample.js\n' "$slot" > "$FIX_RELEASE"
    export LOG="$fixture/$slot.log"
    bash "$ops/site-health.sh"
    code=0
    printf '%s traffic, health=%d\n' "$slot" "$code"
    cat "$LOG"
done
echo blue >"$ACTIVE_FILE"
export ACTIVE_SLOT_FIXTURE=rubbish-app-green
if bash "$ops/site-health.sh"; then echo "expected inactive blue to trigger alert" >&2; exit 1; fi
grep -F 'FAIL systemd rubbish-app inactive' "$LOG"
echo "blue, green and inactive-slot checks passed"
