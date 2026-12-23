#!/bin/sh
# Physical-robustness audit of the analog macro (what DRC / LVS do not judge):
# cut redundancy, device contacts, wells and taps, matching geometry,
# name-only connections. Read-only on the layout: it reads the GDS and the
# LVS database of the last `run_layout.sh lvs`, and writes
#   data/audit_*.csv   the tables
#   build/audit.txt    scalar lines (name = value) and REPORT: lines
#
#   Analog_top/run_audit.sh            # every section
#   Analog_top/run_audit.sh <section>  # cuts | devices | wells | matching | misc | blocks
set -eu

AT_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$AT_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)
args="$*"

"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -v "$PDK_LIBS_ROOT:/foss/pdk_libs:ro" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    -e QT_QPA_PLATFORM=offscreen \
    -e "AT_ARGS=$args" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout
        python3 Analog_top/audit.py $AT_ARGS
    ' 2>&1 | grep -v "^\[INFO\]"
