#!/bin/sh
# comparator/pex: extract the comparator_sk layout of comparator_d (the
# skewed-inverter comparator: PMOS 5T OTA + three skewed inverters, + XREFP,
# plate on inp) and simulate it against the pre-layout comparator_d of
# Analog_top/analog_top.spice, same benches, tt / ss / ff at the macro's
# 3.25 uA and tt at the block's 1.931 uA.
# Adapted from the 12-device record's flow (comparator_opt12, REPORT_OPT12.md).
#
#   ./scripts/sim.sh comparator-pex          (make comparator-pex)
#
# Needs the layout: STAGE=sk ./scripts/sim.sh comparator-layout first.
# Steps (container): extract.py (kpex 2.5D CC; Magic RC for the RC bound),
# sim.py (ngspice: DC, transient at four levels, AC + noise; JOBS in
# parallel; the typical delay sensitivity), plots.py (assets/*.png),
# check-pex.awk (PASS/FAIL lines).
set -eu

PEX_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BLOCK_DIR=$(dirname -- "$PEX_DIR")
JOBS=${JOBS:-6}
for d in work build data assets; do mkdir -p "$PEX_DIR/$d"; done
chmod -R a+rwX "$PEX_DIR/work" "$PEX_DIR/build" "$PEX_DIR/data" "$PEX_DIR/assets"

"$BLOCK_DIR/container.sh" "
    export PYTHONUSERBASE=/foss/designs/.eda-tools
    rm -rf pex/work/pre pex/work/plot pex/work/sens pex/work/*_tt pex/work/*_ss pex/work/*_ff pex/work/*_tti
    python3 pex/extract.py | tee pex/work/extract.txt
    JOBS=$JOBS PEX_SENS=\"${PEX_SENS:-sk}\" python3 pex/sim.py | tee pex/work/sim.txt
    python3 pex/plots.py | tee pex/work/plots.txt
    cat pex/work/extract.txt pex/work/sim.txt pex/work/plots.txt | awk -f pex/check-pex.awk
"
