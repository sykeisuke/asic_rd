#!/bin/sh
# Run the full Pre-layout vs PEX verification suite for vrlo_ref inside the
# pinned IIC-OSIC-TOOLS container (JOBS=16 by default).
set -eu

VR_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$VR_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$VR_LAY/build" "$VR_LAY/build/sim" "$VR_LAY/data" \
         "$VR_LAY/data/pre" "$VR_LAY/data/pex" "$VR_LAY/data/sens"; do
    mkdir -p "$d"
    chmod 777 "$d"
done

"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -v "$PDK_LIBS_ROOT:/foss/pdk_libs:ro" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    -e JOBS="${JOBS:-16}" \
    -e PHASES="${PHASES:-op opdev tran loop ramp noise mc macro wave sens}" \
    -e VARIANTS="${VARIANTS:-pre pex}" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout/vrlo_ref
        python3 sim_pex.py | tee build/sim-pex.log
    '
