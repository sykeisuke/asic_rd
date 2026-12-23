#!/bin/sh
# Run Pre-layout vs PEX verification suite for ic_source inside the pinned IIC-OSIC-TOOLS container.
# Defaults to JOBS=6 per mixed_signal/ic_source/CLAUDE.md (70 us transient RAM safety).
#
#   ./run_pex.sh                                   # full Pre + PEX suite (op, loop, noise, pvt, mc, sens, opdev)
#   PHASES="op loop noise sens opdev" ./run_pex.sh # quick screening pass
set -eu

IC_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$IC_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

JOBS="${JOBS:-6}"
NMC="${NMC:-100}"
PHASES="${PHASES:-op loop noise pvt mc sens opdev}"
TARGETS="${TARGETS:-pre pex}"

for d in "$IC_LAY/data" "$IC_LAY/data/pre" "$IC_LAY/data/pex" "$IC_LAY/data/sens" "$IC_LAY/work_sim"; do
    mkdir -p "$d"
    chmod 777 "$d"
done

"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -v "$PDK_LIBS_ROOT:/foss/pdk_libs:ro" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    -e JOBS="$JOBS" -e NMC="$NMC" -e PHASES="$PHASES" -e TARGETS="$TARGETS" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout/ic_source
        python3 -u sim_pex.py | tee build/sim_pex.txt
    '
