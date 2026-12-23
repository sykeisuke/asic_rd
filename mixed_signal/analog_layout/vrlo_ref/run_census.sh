#!/bin/sh
# Cut census of any GDS of this block inside the pinned container:
#   run_census.sh <gds path relative to analog_layout/> <name> <output file relative to analog_layout/>
set -eu

VR_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$VR_LAY")
BLOCK=$(basename -- "$VR_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    -e C_GDS="$1" -e C_NAME="$2" -e C_OUT="$3" -e C_BLOCK="$BLOCK" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout
        python3 "$C_BLOCK/cut_census.py" "$C_GDS" "$C_NAME" | tee "$C_OUT"
    '
