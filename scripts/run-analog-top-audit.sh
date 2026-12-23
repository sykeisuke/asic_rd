#!/bin/sh
# Physical-robustness audit of the analog macro
# (mixed_signal/analog_layout/Analog_top): cut redundancy (single cuts whose
# loss disconnects a device), gate contacts, name-only connections, floating
# gates and wells, guard rings, matching tables. What DRC and LVS do not judge.
#
#   ./scripts/sim.sh analog-top-audit
#
# Read-only on the layout. It reads build/gds/wsa_analog_top_labelled.gds and
# the LVS database of the last `analog-top-layout` run
# (analog_layout/work/analog_top/lvs-macro); it does not rebuild either, and
# the checker FAILs when that database is older than the GDS: run
# analog-top-layout first.
set -eu

. "$(dirname -- "$0")/eda-common.sh"
block="$PROJECT_ROOT/mixed_signal/analog_layout/Analog_top"

status=0
out="$block/build/audit.txt"
rm -f "$out"
"$block/run_audit.sh" >"$block/build/audit-run.txt" 2>&1 || status=$?
if [ -s "$out" ]; then
    cat "$out"
    awk -f "$block/check-analog-top-audit.awk" "$block/audit_exceptions.csv" "$out" || status=1
else
    echo "FAIL: analog top audit wrote no result lines (see build/audit-run.txt)"
    status=1
fi
printf '%s\n' "Results: $out"
printf '%s\n' "Tables: $block/data/audit_*.csv"
printf '%s\n' "Report: $block/AUDIT.md"
exit "$status"
