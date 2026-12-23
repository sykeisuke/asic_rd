#!/bin/sh
# Run dual-extractor parasitic extraction (Magic CC .ext + kpex 2.5D CC + Magic RC)
# for analog_layout/vrlo_ref inside the pinned IIC-OSIC-TOOLS container.
set -eu

VR_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$VR_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$VR_LAY/build" "$VR_LAY/data"; do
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
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout/vrlo_ref
        python3 extract.py | tee build/extract.txt
    '
