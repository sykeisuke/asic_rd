#!/bin/sh
# Run one command inside the pinned IIC-OSIC-TOOLS container, with
# mixed_signal/analog_layout/ as the working directory (signoff.py's home).
# No EDA tool runs on the host.
#
#   atop_dig/container.sh 'python3 atop_dig/gen_netlist.py'
set -eu

AD=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$AD")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$AL_DIR/work" "$AD/work" "$AD/build" "$AD/build/gds" "$AD/build/control" "$AD/assets"; do
    mkdir -p "$d"
    chmod 777 "$d" 2>/dev/null || :
done

exec "$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -v "$PDK_LIBS_ROOT:/foss/pdk_libs:ro" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    -e QT_QPA_PLATFORM=offscreen \
    "$EDA_IMAGE" -lc "set -euo pipefail; cd /foss/designs/mixed_signal/analog_layout; $*"
