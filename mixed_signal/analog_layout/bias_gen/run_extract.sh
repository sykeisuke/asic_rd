#!/bin/sh
# Run kpex 2.5D CC extraction (+ Magic RC check) on analog_layout/bias_gen/build/gds/bias_gen.gds
set -eu

BG_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$BG_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

mkdir -p "$BG_LAY/build" "$BG_LAY/data"
chmod 777 "$BG_LAY/build" "$BG_LAY/data"

"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -v "$PDK_LIBS_ROOT:/foss/pdk_libs:ro" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout/bias_gen
        python3 -u extract.py | tee build/extract.txt
    '
