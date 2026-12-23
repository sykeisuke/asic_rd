#!/bin/bash
# In-container half of the comparator place and route (scripts/run-comparator-layout.sh,
# stages `macro` and `compact`): gdsfactory row macros -> LibreLane placement
# and routing -> the PDK's KLayout DRC and LVS on the routed, flattened GDS.
#
#   bash misc/librelane/harden.sh [pnr|pnrc]
#
# pnr   comparator_pnr, wide channels (the row macros' own DRC runs here)
# pnrc  comparator_pnrc, the compact floorplan of the hand-routed cell
#       (build_pnr.py; the row macros are the same GDS, not re-checked)
# pnr2  comparator_pnr2, the same macros in two bands
# pnr1  comparator_pnr1, one NMOS row and one PMOS row (own macros, checked)
# Run from mixed_signal/analog_layout. Prints `name = value` lines, every
# flow line prefixed with the variant.
set -euo pipefail

v=${1:-pnr}
top=comparator_$v

python3 misc/librelane/build_pnr.py "$v"

#- row macros checked where they are made: pnr (three rows), pnr1 (two rows)
if [ "$v" = pnr ] || [ "$v" = pnr1 ]; then
    for m in misc/build/$v/macros/*/*.gds; do
        n=$(basename "$m" .gds)
        python3 signoff.py drc "$n" --gds "$m"
    done
fi

rm -rf "misc/build/$v/runs"
rc=0
(
    cd "misc/build/$v"
    librelane --manual-pdk --pdk-root /foss/pdk_libs \
        -p gf180mcuD -s gf180mcu_as_sc_mcu7t3v3 \
        --run-tag "$v" --overwrite --condensed --hide-progress-bar \
        config.yaml > "../librelane-$v.log" 2>&1
) || rc=$?
echo "${v}_librelane_exit = $rc"
#- the flow's own error lines, never the log
grep -h '^\[ERROR\]\|ERROR \[' "misc/build/$v/runs/$v/error.log" 2>/dev/null \
    | head -n 5 | sed 's/^/REPORT: librelane error: /' || :
grep -c 'ERROR' "misc/build/librelane-$v.log" | sed "s/^/${v}_librelane_error_lines = /" || :

python3 misc/librelane/collect.py "$v"
gds=misc/build/gds/$top.gds
if [ -f "$gds" ]; then
    klayout -z -rd input="$gds" -rd out="misc/build/render/$top.png" \
        -r klayout/render.rb > "misc/build/render-$top.log" 2>&1 || :
    echo "${v}_render_bytes = $(stat -c %s "misc/build/render/$top.png" 2>/dev/null || echo 0)"
    python3 signoff.py drc "$top" --gds "$gds"
    python3 signoff.py lvs "$top" "misc/build/$top.spice" --gds "$gds"
    python3 misc/pin_names.py "$top" "$gds"
fi
