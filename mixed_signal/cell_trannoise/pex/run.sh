#!/bin/sh
# cell_trannoise/pex: VACASK transient noise of one Analog_top cell with the
# EXTRACTED comparator (../../comparator/pex: comparator_sk, ADR 0033), every
# other block as drawn, against the schematic record of ../ (same benches, seeds,
# reltol, band, NF1). Hours: launch detached.
#
#   ./scripts/sim.sh cell-trannoise-pex                 the sk layout, every step
#   LAYOUTS=sk ./scripts/sim.sh cell-trannoise-pex    one layout
#   STEPS='reduce' ./scripts/sim.sh cell-trannoise-pex  re-judge the cached runs
#   NSEED=2 NREC_LO=8 NREC_HI=2 NSEED_G=1 NSEED_BAND=1 NSEED_TOL=1 TWARM=5e-6 LAYOUTS=sk ...   smoke
#
# Needs ./scripts/sim.sh comparator-pex (the extracted netlists).
set -eu

PEX_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BLOCK_DIR=$(dirname -- "$PEX_DIR")
chmod -R a+rwX "$PEX_DIR" 2>/dev/null || true
export JOBS=${JOBS:-20}
env_line="LAYOUTS='${LAYOUTS:-sk}' STEPS='${STEPS:-models align ngspice kick sim reduce}' NSEED=${NSEED:-12} NREC_LO=${NREC_LO:-48} NREC_HI=${NREC_HI:-16} NSEED_G=${NSEED_G:-4} NSEED_BAND=${NSEED_BAND:-4} NSEED_TOL=${NSEED_TOL:-4} TWARM=${TWARM:-150e-6} FMAX=${FMAX:-2e9} RELTOL=${RELTOL:-1e-6} LOOSE_G='${LOOSE_G:-ramp ff sw}' RELTOL_G=${RELTOL_G:-1e-5}"
sh "$BLOCK_DIR/container.sh" "$env_line bash pex/ct_pex.sh"
