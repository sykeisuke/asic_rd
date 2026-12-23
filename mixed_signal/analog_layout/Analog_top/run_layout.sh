#!/bin/sh
# Build and sign off the analog macro (wsa_analog_top) inside the pinned
# IIC-OSIC-TOOLS container:
#
#   Analog_top/run_layout.sh            # all: build, renders, DRC, antenna, density,
#                                       #      LVS reference + its checks, LVS, controls
#   Analog_top/run_layout.sh build      # GDS + pin contract + connectivity only
#   Analog_top/run_layout.sh drc        # build + KLayout DRC (rule, count, first markers)
#   Analog_top/run_layout.sh lvs        # build + LVS reference + KLayout LVS (what differs)
#   Analog_top/run_layout.sh controls   # the four wrong layouts, each must be rejected
#   Analog_top/run_layout.sh probe      # what each block GDS offers (build/probe.txt)
#   Analog_top/run_layout.sh py <file.py> [args]   # one script in the container
#
# `all` writes the verdict lines (name = value, REPORT:) to
# build/layout-signoff.txt; check-analog-top-layout.awk judges them. The
# other steps print to the terminal only.
set -eu

AT_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$AT_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)
step=${1:-all}
[ "$#" -gt 0 ] && shift
args="$*"

for d in "$AL_DIR/work" "$AT_LAY" "$AT_LAY/build" "$AT_LAY/build/gds" \
         "$AT_LAY/assets" "$AT_LAY/data"; do
    mkdir -p "$d"
    chmod 777 "$d"
done

"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -v "$PDK_LIBS_ROOT:/foss/pdk_libs:ro" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    -e QT_QPA_PLATFORM=offscreen \
    -e "AT_STEP=$step" -e "AT_ARGS=$args" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout
        gen=Analog_top/analog_top_layout.py
        controls="pbias_swap vref_vramp_swap q_label_swap avdd_open"
        case "$AT_STEP" in
        py)
            python3 $AT_ARGS ;;
        probe)
            python3 Analog_top/probe.py \
                misc/build/gds/comparator_sk.gds bias_gen_s/build/gds/bias_gen_s.gds \
                atop_sw/build/gds/atop_sw.gds atop_dig/build/gds/atop_dig.gds \
                midrail_ref/build/gds/midref.gds ramp_simple/build/gds/ramp_simple.gds \
                ic_source/build/gds/ic_source.gds vrlo_ref/build/gds/vrlo_ref.gds \
                > Analog_top/build/probe.txt 2>&1 ;;
        build)
            python3 $gen build ;;
        drc)
            python3 $gen build > /dev/null
            python3 $gen drc ;;
        lvs)
            python3 $gen build > /dev/null
            python3 Analog_top/make_lvs_ref.py
            python3 Analog_top/lvs.py ;;
        controls)
            python3 Analog_top/make_lvs_ref.py > /dev/null
            for c in ${AT_ARGS:-$controls}; do
                python3 $gen control $c
                python3 Analog_top/lvs.py --control $c
            done ;;
        all)
            out=Analog_top/build/layout-signoff.txt
            : > "$out"
            python3 $gen build | tee -a "$out"
            python3 $gen render | tee -a "$out"
            python3 $gen drc | tee -a "$out"
            python3 $gen antenna | tee -a "$out"
            python3 $gen density | tee -a "$out"
            python3 $gen bbox | tee -a "$out"
            python3 Analog_top/make_lvs_ref.py | tee -a "$out"
            python3 Analog_top/lvs.py | tee -a "$out"
            for c in $controls; do
                python3 $gen control $c | tee -a "$out"
                python3 Analog_top/lvs.py --control $c | tee -a "$out"
            done ;;
        *)
            echo "unknown step $AT_STEP" >&2
            exit 2 ;;
        esac
    '
