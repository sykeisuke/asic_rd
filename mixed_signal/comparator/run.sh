#!/bin/sh
# comparator: the comparator for the swapped cell (plate on inp, VREF on inn):
# PMOS 5T OTA + three plain skewed inverters (11 devices, size.py), dout falls
# once at the decision. Typical characterization against ADR 0015's gates, with
# the present 12-device comparator (ref/comparator_12dev.spice) through the same
# benches as `base`.
#
#   ./run.sh                              phases size verify lin bias (~1 h at JOBS=8)
#   PHASES='size verify' ./run.sh         netlist check + typical only (~5 min)
#   PHASES='search size verify' ./run.sh  re-run the sizing search (stages A and B, ~20 min) first
#
# Phases:
#   search  size.py PHASE=B: OTA balance point, inverter DC trips (stage A,
#           data/stage_a.csv), transient delay of the shortlist (stage B,
#           data/stage_b.csv). Overwrites the record.
#   size    size.py PHASE=SELECT into work/: comparator.spice, comparator_d.spice and
#           data/sizing.json must equal what the record selects
#   verify  bench.py PHASE=verify: delay over four levels, polarity over the whole
#           conversion, noise, Monte Carlo; sw (comparator) / base (comparator) side by side
#   lin     bench.py PHASE=lin: offset signal-independence (30 samples x 4 levels x
#           typical/27/3.3, ss/85/3.0, ff/85/3.6), sw and base
#   bias    bench.py PHASE=bias: bias multiple for 12.5 ns, sw at all 45 PVT cells
#           (data/bias_req.csv), base at typical and ss/85
#
# Writes runs/$TARGET/<stamp>/metrics.json (scripts/summarize-metrics.awk).
set -eu

BLOCK_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$BLOCK_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$BLOCK_DIR/../.." && pwd)

TARGET=${TARGET:-comparator}
PHASES=${PHASES:-'size verify lin bias'}
N_MC=${N_MC:-200}
JOBS=${JOBS:-8}
LIN_SAMPLES=${LIN_SAMPLES:-30}

stamp=$(date -u +%Y%m%dT%H%M%SZ)
if [ "${NO_RECORD:-0}" = 1 ]; then
    run_dir=$(mktemp -d)
else
    run_dir="$PROJECT_ROOT/runs/$TARGET/$stamp"
    mkdir -p "$run_dir"
fi
for d in work data; do mkdir -p "$BLOCK_DIR/$d"; done
chmod -R a+rwX "$BLOCK_DIR/work" "$BLOCK_DIR/data"
for p in verify lin bias; do
    case " $PHASES " in *" $p "*) rm -f "$BLOCK_DIR/data/values_$p.txt";; esac
done

status=0
"$BLOCK_DIR/container.sh" "
    has() { case ' $PHASES ' in *\" \$1 \"*) return 0;; *) return 1;; esac; }
    if has search; then PHASE=B JOBS=$JOBS python3 -u size.py || echo 'FAIL: size.py search'; fi
    if has size; then
        mkdir -p work/select
        SIZING_OUT=work/select PHASE=SELECT python3 -u size.py || echo 'FAIL: size.py select'
        for f in comparator.spice comparator_d.spice; do
            if cmp -s work/select/\$f \$f; then echo \"PASS: size: \$f is what the sizing record selects\"
            else echo \"FAIL: size: \$f differs from work/select/\$f\"; fi
        done
        if cmp -s work/select/sizing.json data/sizing.json; then
            echo 'PASS: size: data/sizing.json is what the sizing record selects'
        else
            echo 'FAIL: size: data/sizing.json differs from work/select/sizing.json'
        fi
        echo \"comparator_devices = \$(grep -c '^X' comparator.spice)\"
    fi
    if has verify; then PHASE=verify N_MC=$N_MC JOBS=$JOBS python3 -u bench.py || echo 'FAIL: bench.py verify'; fi
    if has lin; then PHASE=lin LIN_SAMPLES=$LIN_SAMPLES JOBS=$JOBS python3 -u bench.py || echo 'FAIL: bench.py lin'; fi
    if has bias; then PHASE=bias JOBS=$JOBS python3 -u bench.py || echo 'FAIL: bench.py bias'; fi
" >"$run_dir/console.log" 2>&1 || status=$?

# the gates (check-comparator.awk) on this run's values
vals=""
for p in verify lin bias; do
    case " $PHASES " in *" $p "*) vals="$vals $BLOCK_DIR/data/values_$p.txt"; [ -e "$BLOCK_DIR/data/values_$p.txt" ] || : >"$BLOCK_DIR/data/values_$p.txt";; esac
done
if [ -n "$vals" ]; then
    # shellcheck disable=SC2086
    awk -v phases="$PHASES" -f "$BLOCK_DIR/check-comparator.awk" $vals >>"$run_dir/console.log" 2>&1 || status=1
fi

if grep -q '^FAIL:' "$run_dir/console.log"; then status=1; fi
{
    printf '%s\n' "Netlist: $BLOCK_DIR/comparator.spice"
    printf '%s\n' "Macro netlist: $BLOCK_DIR/comparator_d.spice"
    printf '%s\n' "Sizing: $BLOCK_DIR/data/sizing.json"
    for p in verify lin bias; do
        [ -s "$BLOCK_DIR/data/values_$p.txt" ] && printf '%s\n' "Values $p: $BLOCK_DIR/data/values_$p.txt"
    done
    [ -s "$BLOCK_DIR/data/offset_lin.csv" ] && printf '%s\n' "Offset lin: $BLOCK_DIR/data/offset_lin.csv"
    [ -s "$BLOCK_DIR/data/bias_req.csv" ] && printf '%s\n' "Bias requirement: $BLOCK_DIR/data/bias_req.csv"
    true
} >"$run_dir/extra-metrics.txt"

if [ "${NO_RECORD:-0}" = 1 ]; then
    cat "$run_dir/console.log" "$run_dir/extra-metrics.txt"
    rm -rf "$run_dir"
    exit "$status"
fi
awk -v target="$TARGET" -v stamp="$stamp" -v status="$status" \
    -v corner="${ASIC_RD_CORNER:-typical_27c}" \
    -f "$PROJECT_ROOT/scripts/summarize-metrics.awk" \
    "$run_dir/console.log" "$run_dir/extra-metrics.txt" >"$run_dir/metrics.json"
ln -sfn "$stamp" "$PROJECT_ROOT/runs/$TARGET/latest"
printf '%s\n' "Metrics: $run_dir/metrics.json"
printf '%s\n' "Console: $run_dir/console.log"
exit "$status"
