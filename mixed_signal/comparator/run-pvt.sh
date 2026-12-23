#!/bin/sh
# comparator over PVT and Monte Carlo (ngspice), the 12-device comparator
# (ref/comparator_12dev.spice) as `base` through the same benches; the replica of
# ../comparator_bkp/comparator_12dev/run-pvt.sh without its VACASK phases (not carried over yet).
#
#   ./run-pvt.sh                         every phase (about 1-2 h at JOBS=6)
#   PHASES='bench plot' ./run-pvt.sh     PVT grid only
#
# Phases (pvt.py):
#   bench   45 cells, sw (4 levels over the whole conversion) and base (2 levels):
#           delay, fall, arming, polarity, noise, power, delay at 3.25 uA
#   mc      ngspice Monte Carlo at 7 corner cells, sw and base
#   lin     offset signal-independence at the 7 MC cells, sw
#   plot    assets/pvt_summary.png
#
# Writes runs/$TARGET/<stamp>/metrics.json.
set -eu

BLOCK_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$BLOCK_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$BLOCK_DIR/../.." && pwd)

TARGET=${TARGET:-comparator-pvt}
PHASES=${PHASES:-'bench mc lin plot'}
JOBS=${JOBS:-6}
MC_SAMPLES=${MC_SAMPLES:-100}
LIN_SAMPLES=${LIN_SAMPLES:-30}

stamp=$(date -u +%Y%m%dT%H%M%SZ)
if [ "${NO_RECORD:-0}" = 1 ]; then run_dir=$(mktemp -d); else run_dir="$PROJECT_ROOT/runs/$TARGET/$stamp"; mkdir -p "$run_dir"; fi
for d in work data assets; do mkdir -p "$BLOCK_DIR/$d"; done
chmod -R a+rwX "$BLOCK_DIR/work" "$BLOCK_DIR/data" "$BLOCK_DIR/assets"

status=0
"$BLOCK_DIR/container.sh" "
    PHASES='$PHASES' JOBS=$JOBS MC_SAMPLES=$MC_SAMPLES LIN_SAMPLES=$LIN_SAMPLES python3 -u pvt.py
" >"$run_dir/console.log" 2>&1 || status=$?
if grep -q '^FAIL:' "$run_dir/console.log"; then status=1; fi
{
    printf '%s\n' "PVT table (sw): $BLOCK_DIR/data/pvt.csv"
    printf '%s\n' "PVT table (base): $BLOCK_DIR/data/pvt_base.csv"
    printf '%s\n' "MC table: $BLOCK_DIR/data/pvt_mc.csv"
    printf '%s\n' "Offset lin: $BLOCK_DIR/data/pvt_offset_lin.csv"
    printf '%s\n' "Figure: $BLOCK_DIR/assets/pvt_summary.png"
} >"$run_dir/extra-metrics.txt"
if [ "${NO_RECORD:-0}" = 1 ]; then cat "$run_dir/console.log"; rm -rf "$run_dir"; exit "$status"; fi
awk -v target="$TARGET" -v stamp="$stamp" -v status="$status" \
    -v corner="${ASIC_RD_CORNER:-pvt}" \
    -f "$PROJECT_ROOT/scripts/summarize-metrics.awk" \
    "$run_dir/console.log" "$run_dir/extra-metrics.txt" >"$run_dir/metrics.json"
ln -sfn "$stamp" "$PROJECT_ROOT/runs/$TARGET/latest"
printf '%s\n' "Metrics: $run_dir/metrics.json"
exit "$status"
