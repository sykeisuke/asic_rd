#!/bin/sh
# One leaf layout of the analog macro (mixed_signal/analog_layout/<block>):
# the block's own run_layout.sh (build, KLayout DRC, LVS, negative controls),
# then check-leaf-layout.awk on its build/layout-signoff.txt.
#
#   ./scripts/sim.sh atop-sw-layout | atop-dig-layout | bias-gen-s-layout
#
# Called by run-atop-sw-layout.sh, run-atop-dig-layout.sh, run-bias-gen-s-layout.sh.
set -eu

. "$(dirname -- "$0")/eda-common.sh"
cell=${1:?block folder name}
layout="$PROJECT_ROOT/mixed_signal/analog_layout"
block="$layout/$cell"

status=0
mkdir -p "$block/build"
"$block/run_layout.sh" >"$block/build/run.txt" 2>&1 || status=$?
out="$block/build/layout-signoff.txt"
if [ -s "$out" ]; then
    grep -E '^(REPORT|[A-Za-z_0-9 ()]+ = )' "$out" || true
    awk -v "cell=$cell" -f "$layout/check-leaf-layout.awk" "$out" || status=1
else
    echo "FAIL: $cell layout wrote no result lines"
    status=1
fi
[ "$status" -eq 0 ] || echo "FAIL: $cell: run_layout.sh or a gate failed (status $status)"
printf '%s\n' "Results: $out"
[ -f "$block/build/gds/$cell.gds" ] && printf '%s\n' "Layout: $block/build/gds/$cell.gds"
exit "$status"
