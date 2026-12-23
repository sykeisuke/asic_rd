#!/bin/bash
# In-container half of cell_trannoise/pex (run.sh calls it through ../container.sh):
# the cell_trannoise flow (../ct.sh, unchanged benches, seeds and settings) once per
# extracted comparator layout, with CT_HOME = pex/<layout> (its own work/, data/,
# assets/, cache) and CT_CMP = that layout's extracted comparator_d; every other
# subcircuit is read from ../Analog_top/analog_top.spice as for the schematic record.
# Then compare.py against the schematic record (../data/ct_summary.json).
#
#   LAYOUTS ('sk')   STEPS ('models align ngspice kick sim reduce': no schematic,
#   the drawing is the schematic cell's)   and every ct.sh variable (NSEED, JOBS, ...)
#
# Lines are prefixed with the layout: pex_<layout>_ct_... = ..., PASS/FAIL: <layout>: ...
set -uo pipefail
#- Outside the container (mars_job.sh; ../../../scripts/run-cell-trannoise-pex-mars.sh):
#-   CT_ROOT      the project root (default /foss/designs), see ../ct.sh
#-   CT_PEX_OUT   where <layout>/{work,data,assets} live (default: this folder)
#-   CT_REGRESS=0 / CT_COMPARE=0   leave out regress.sh (needs the schematic record's
#-                cache) / compare.py (needs both summaries and matplotlib)
R=${CT_ROOT:-/foss/designs}
P=$R/mixed_signal/cell_trannoise/pex
S=$R/mixed_signal/cell_trannoise
SRC=$R/mixed_signal/comparator/pex/build
OUT=${CT_PEX_OUT:-$P}
st=0
#- the hooks (CT_HOME, CT_CMP) must leave the schematic record's translation and
#- decks byte-identical, so its cache stays valid
if [ "${CT_REGRESS:-1}" = 1 ]; then bash "$P/regress.sh" || st=1
else echo "REPORT: regress.sh not run here (CT_REGRESS=0)"; fi
for L in ${LAYOUTS:-sk}; do
    H=$OUT/$L
    mkdir -p "$H/work" "$H/data" "$H/assets"
    src=$SRC/$L/comparator_d_pex.spice
    if [ ! -s "$src" ]; then
        echo "FAIL: $L: no $src (run ./scripts/sim.sh comparator-pex first)"; st=1; continue
    fi
    #- the netlist simulated is kept with the record
    cmp -s "$src" "$H/data/comparator_d_pex.spice" || cp "$src" "$H/data/comparator_d_pex.spice"
    echo "pex_${L}_cmp_sha256 = $(sha256sum "$H/data/comparator_d_pex.spice" | cut -c1-16)"
    t0=$(date +%s)
    CT_HOME=$H CT_CMP=$H/data/comparator_d_pex.spice \
        STEPS="${STEPS:-models align ngspice kick sim reduce}" bash "$S/ct.sh" 2>&1 \
        | sed -E "s/^(ct_[a-z0-9_]+) = /pex_${L}_\1 = /; s/^(PASS|FAIL): /\1: ${L}: /; s/^REPORT: /REPORT: ${L}: /" \
        || st=1
    echo "pex_${L}_wall_min = $(( ($(date +%s) - t0) / 60 ))"
done
if [ "${CT_COMPARE:-1}" = 1 ]; then python3 "$P/compare.py" || st=1; fi
exit $st
