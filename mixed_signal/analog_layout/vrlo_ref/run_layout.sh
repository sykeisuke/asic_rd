#!/bin/sh
# Build and sign off analog_layout/vrlo_ref inside the pinned IIC-OSIC-TOOLS container:
#   1. build.py          -> GDS, KLayout renders, LVS reference, finger/resistor/MIM & centroid check
#   2. signoff.py drc    -> KLayout gf180mcu.drc (all,-density + density record)
#   3. pin_names.py      -> KLayout gf180mcu.lvs (5LM, 11K, MIM B 2f0, poly_res=3k, --combine)
#                           + device-by-device net-name check (MOS + 48:7 divider + MIMs)
#   4. --control         -> vrlo <-> ib swapped negative control (LVS & pin_names MUST fail)
set -eu

VR_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$VR_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$AL_DIR/work" "$VR_LAY/build" "$VR_LAY/build/gds" "$VR_LAY/build/render" \
         "$VR_LAY/build/control" "$VR_LAY/assets" "$VR_LAY/data"; do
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
        out=vrlo_ref/build/layout-signoff.txt
        : > "$out"
        gds=vrlo_ref/build/gds/vrlo_ref.gds
        rm -f "$gds" vrlo_ref/build/control/vrlo_ref.gds \
              work/vrlo_ref-drc.lyrdb work/vrlo_ref-density.lyrdb
        rm -rf work/vrlo_ref-lvs work/vrlo_ref-lvs-ctl

        python3 vrlo_ref/build.py | tee -a "$out"
        python3 signoff.py drc vrlo_ref --gds "$gds" | tee -a "$out"
        python3 vrlo_ref/pin_names.py "$gds" | tee -a "$out"
        python3 vrlo_ref/build.py --control | tee -a "$out"
        python3 vrlo_ref/pin_names.py vrlo_ref/build/control/vrlo_ref.gds --control | tee -a "$out"
    '
