#!/bin/sh
# Run the full Pre-layout vs PEX verification suite for bias_gen in the EDA container.
set -eu

BG_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$BG_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

mkdir -p "$BG_LAY/build" "$BG_LAY/data"
chmod 777 "$BG_LAY/build" "$BG_LAY/data"

PHASES="${PHASES:-op opdev startup mc noise cmp xtalk xtalk12 midref sens}"
VARIANTS="${VARIANTS:-pre pex}"
JOBS="${JOBS:-16}"

"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -v "$PDK_LIBS_ROOT:/foss/pdk_libs:ro" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    -e PHASES="$PHASES" -e VARIANTS="$VARIANTS" -e JOBS="$JOBS" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout/bias_gen
        python3 -u sim_pex.py | tee build/sim_pex.txt
    '
