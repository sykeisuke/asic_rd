#!/bin/bash
# In-container: netlists -> LibreLane run of one group -> its figures.
# Run from mixed_signal/analog_layout (run_layout.sh does). Prints
# `name = value` lines; the flow's log stays in work/.
set -euo pipefail

python3 atop_dig/gen_netlist.py
python3 atop_dig/gen_pnr.py

rm -rf atop_dig/work/pnr/runs
rc=0
(
    cd atop_dig/work/pnr
    librelane --manual-pdk --pdk-root /foss/pdk_libs \
        -p gf180mcuD -s gf180mcu_as_sc_mcu7t3v3 \
        --run-tag grp --overwrite --condensed --hide-progress-bar \
        config.yaml > ../librelane-grp.log 2>&1
) || rc=$?
echo "grp_librelane_exit = $rc"
#- the flow's own error lines, never the log
grep -h -i -A3 '^\[ERROR\]\|ERROR \[\|^Error\|Errors have occurred\|invalid\|Traceback' atop_dig/work/librelane-grp.log 2>/dev/null \
    | head -n 12 | cut -c1-300 | sed 's/^/REPORT: librelane: /' || :

python3 atop_dig/collect.py

#- second cut on the router's single-cut vias, in the group cell (so the four
#- groups get the same polygons); the router's own cell stays as *_routed.gds
#- (ATOP_DIG_SKIP_RV=1: routing experiments only, the router's cell as it is)
if [ -z "${ATOP_DIG_SKIP_RV:-}" ]; then
    python3 atop_dig/redundant_vias.py
fi
