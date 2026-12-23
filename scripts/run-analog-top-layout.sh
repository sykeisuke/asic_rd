#!/bin/sh
# Analog macro (mixed_signal/analog_layout/Analog_top): every block layout
# placed and wired in `wsa_analog_top`; renders, KLayout DRC, antenna,
# density, the LVS reference from the schematic with its checks, KLayout
# LVS and the four negative controls.
#
#   ./scripts/sim.sh analog-top-layout
#
# The block GDS files are read as they are (comparator-layout STAGE=sk and
# each block's run_layout.sh make them); this target does not rebuild them.
set -eu

. "$(dirname -- "$0")/eda-common.sh"
block="$PROJECT_ROOT/mixed_signal/analog_layout/Analog_top"

status=0
"$block/run_layout.sh" all >"$block/build/run.txt" 2>&1 || status=$?
out="$block/build/layout-signoff.txt"
if [ -s "$out" ]; then
    cat "$out"
    awk -f "$block/check-analog-top-layout.awk" "$out" || status=1
else
    echo "FAIL: analog top layout wrote no result lines"
    status=1
fi
printf '%s\n' "Results: $out"
[ -f "$block/build/gds/wsa_analog_top.gds" ] && printf '%s\n' "Layout: $block/build/gds/wsa_analog_top.gds"
[ -f "$block/assets/wsa_analog_top.png" ] && printf '%s\n' "Render: $block/assets/wsa_analog_top.png"
exit "$status"
