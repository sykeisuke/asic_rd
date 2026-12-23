#!/bin/sh
# Run full Pre vs PEX + 135-cell PVT + 4-cell adc4 + Full 3-block Co-PEX + Ablation
# verification for analog_layout/ramp_simple inside the pinned IIC-OSIC-TOOLS container.
set -eu

RS_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$RS_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$RS_LAY/work" "$RS_LAY/data" "$RS_LAY/build"; do
    mkdir -p "$d"
    chmod 777 "$d"
done
rm -f "$RS_LAY/build/sim-pex.txt"

"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -v "$PDK_LIBS_ROOT:/foss/pdk_libs:ro" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    -e PHASES="${PHASES:-ramp pvt adc4 copex sens}" \
    -e JOBS="${JOBS:-16}" \
    -e JOBS_MACRO="${JOBS_MACRO:-10}" \
    -e JOBS_COPEX="${JOBS_COPEX:-6}" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout/ramp_simple
        python3 -u sim_pex.py | tee build/sim-pex.txt
    '
