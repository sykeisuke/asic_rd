#!/bin/sh
# Cut census of one midref GDS inside the pinned container (no rebuild).
#   ./run_census.sh <gds relative to this folder> <output text file relative to this folder>
set -eu

MR_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$MR_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

GDS_REL="${1:-build/gds/midref.gds}"
OUT_REL="${2:-build/cut-census.txt}"

"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e GDS_REL="$GDS_REL" -e OUT_REL="$OUT_REL" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout/midrail_ref
        python3 cut_census.py "$GDS_REL" > "$OUT_REL"
    '
