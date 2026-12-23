#!/bin/sh
# Parasitic extraction of the analog macro (wsa_analog_top) inside the pinned
# IIC-OSIC-TOOLS container:
#
#   Analog_top/run_extract.sh            # all: flat view, Magic C extraction, net mapping,
#                                        #      netlists, tables, ngspice smoke test
#   Analog_top/run_extract.sh <step>     # flat | magic | emit | smoke | kpex | rc
#
# `all` and every step append their scalar lines (name = value, REPORT:) to
# build/extract.txt; check-analog-top-extract.awk judges them. `kpex` (the
# KLayout / kpex 2.5D cross-check) is slow and is a step of its own; `all`
# reuses its result file if it is there.
set -eu

AT_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$AT_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)
step=${1:-all}

for d in "$AT_LAY/build" "$AT_LAY/build/extract" "$AT_LAY/data"; do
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
    -e "AT_STEP=$step" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout/Analog_top
        if [ "$AT_STEP" = all ]; then
            python3 extract.py all | tee build/extract.txt
        else
            python3 extract.py "$AT_STEP" | tee "build/extract/step-$AT_STEP.txt"
        fi
    '

# The probe map in the post-layout bench's own folder (the one file this flow
# writes there; the container user cannot).
bench="$AL_DIR/../Analog_top/pex"
if [ -d "$bench" ] && [ -s "$AT_LAY/build/probes_analog_top_pex.tsv" ]; then
    cp "$AT_LAY/build/probes_analog_top_pex.tsv" "$bench/probes_analog_top_pex.tsv"
fi
