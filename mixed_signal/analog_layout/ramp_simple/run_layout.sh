#!/bin/sh
# Build and sign off analog_layout/ramp_simple inside the pinned IIC-OSIC-TOOLS container:
#   1. build.py          -> GDS, KLayout renders, LVS ref, device/MIM & symmetry check
#   2. signoff.py drc    -> KLayout gf180mcu.drc (all,-density + density record)
#   3. pin_names.py      -> KLayout gf180mcu.lvs (5LM, 11K, MIM B 2f0, --combine) + net-name check
#   4. --control         -> vramp <-> vrlo swapped negative control (LVS & pin_names MUST fail)
set -eu

RS_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$RS_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$AL_DIR/work" "$RS_LAY/build" "$RS_LAY/build/gds" "$RS_LAY/build/render" \
         "$RS_LAY/build/control" "$RS_LAY/assets" "$RS_LAY/data"; do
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
        cd /foss/designs/mixed_signal/analog_layout
        out=ramp_simple/build/layout-signoff.txt
        : > "$out"
        gds=ramp_simple/build/gds/ramp_simple.gds
        rm -f "$gds" ramp_simple/build/control/ramp_simple.gds \
              work/ramp_simple-drc.lyrdb work/ramp_simple-density.lyrdb
        rm -rf work/ramp_simple-lvs work/ramp_simple-lvs-ctl

        python3 ramp_simple/build.py | tee -a "$out"
        python3 signoff.py drc ramp_simple --gds "$gds" | tee -a "$out"
        python3 ramp_simple/pin_names.py "$gds" | tee -a "$out"
        python3 ramp_simple/build.py --control | tee -a "$out"
        python3 ramp_simple/pin_names.py ramp_simple/build/control/ramp_simple.gds --control | tee -a "$out"
    '
