#!/bin/sh
# Parasitic extraction of the analog macro (mixed_signal/analog_layout/Analog_top):
# flat view of wsa_analog_top, Magic C extraction, pairing with the LVS
# reference, build/analog_top_pex.spice (+ the RC variant, the probe table),
# the checks and an ngspice smoke test of the macro bench.
#
#   ./scripts/sim.sh analog-top-extract
#
# The layout is read as it is (analog-top-layout builds it). The two slow
# cross-checks are steps of their own and are taken from their result files
# when they belong to this layout:
#   mixed_signal/analog_layout/Analog_top/run_extract.sh kpex   (~6 min)
#   mixed_signal/analog_layout/Analog_top/run_extract.sh rc
set -eu

. "$(dirname -- "$0")/eda-common.sh"
block="$PROJECT_ROOT/mixed_signal/analog_layout/Analog_top"

status=0
mkdir -p "$block/build/extract"
"$block/run_extract.sh" all >"$block/build/extract/run.txt" 2>&1 || status=$?
out="$block/build/extract.txt"
if [ -s "$out" ]; then
    grep -E '^(pex_[a-z0-9_]+ = |REPORT: |FAIL: )' "$out" || true
    awk -f "$block/check-analog-top-extract.awk" "$out" || status=1
else
    echo "FAIL: analog top extraction wrote no result lines"
    status=1
fi
printf '%s\n' "Results: $out"
[ -f "$block/build/analog_top_pex.spice" ] && printf '%s\n' "Netlist: $block/build/analog_top_pex.spice"
[ -f "$block/build/analog_top_pex_probes.csv" ] && printf '%s\n' "Probes: $block/build/analog_top_pex_probes.csv"
exit "$status"
