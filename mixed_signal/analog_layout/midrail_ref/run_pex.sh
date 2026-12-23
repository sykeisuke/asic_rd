#!/bin/sh
# Run Pre-layout vs PEX verification suite for midref inside the pinned IIC-OSIC-TOOLS container.
#
#   ./run_pex.sh                                          # full Pre + PEX suite + 6-stage ablation
#   PHASES="op opdev kick noise cmp sens" ./run_pex.sh    # quick screening pass
set -eu

MR_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$MR_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

JOBS="${JOBS:-12}"
N_MC="${N_MC:-200}"
PHASES="${PHASES:-op opdev kick noise cmp mc mchr sens}"
TARGETS="${TARGETS:-pre pex}"

for d in "$MR_LAY/data" "$MR_LAY/data/pre" "$MR_LAY/data/pex" "$MR_LAY/data/sens" "$MR_LAY/work_sim"; do
    mkdir -p "$d"
    chmod 777 "$d"
done

"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -v "$PDK_LIBS_ROOT:/foss/pdk_libs:ro" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    -e JOBS="$JOBS" -e N_MC="$N_MC" -e PHASES="$PHASES" -e TARGETS="$TARGETS" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout/midrail_ref
        python3 -u sim_pex.py | tee build/sim_pex.txt
    '
