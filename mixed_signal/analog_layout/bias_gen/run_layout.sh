#!/bin/sh
# Build and sign off analog_layout/bias_gen inside the pinned IIC-OSIC-TOOLS container:
#   1. build.py          -> GDS, KLayout renders, LVS reference, finger & 2D centroid check
#   2. signoff.py drc    -> KLayout gf180mcu.drc (all,-density + density record)
#   3. signoff.py lvs    -> KLayout run_lvs.py against bias_gen_lvs.spice
#   4. pin_names.py      -> device-by-device net-name check (MOS + resistors + MIMs)
#   5. --control         -> icmp0 <-> iramp swapped control (topological LVS passes, name check MUST fail)
set -eu

BG_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$BG_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$AL_DIR/work" "$BG_LAY/build" "$BG_LAY/build/gds" "$BG_LAY/build/render" \
         "$BG_LAY/build/control" "$BG_LAY/assets" "$BG_LAY/data"; do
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
        out=bias_gen/build/layout-signoff.txt
        : > "$out"
        gds=bias_gen/build/gds/bias_gen.gds
        rm -f "$gds" bias_gen/build/control/bias_gen.gds \
              work/bias_gen-drc.lyrdb work/bias_gen-density.lyrdb
        rm -rf work/bias_gen-lvs work/bias_gen-lvs-ctl

        python3 bias_gen/build.py | tee -a "$out"
        python3 signoff.py drc bias_gen --gds "$gds" | tee -a "$out"
        python3 signoff.py lvs bias_gen bias_gen/build/bias_gen_lvs.spice --gds "$gds" | tee -a "$out"
        python3 bias_gen/pin_names.py "$gds" | tee -a "$out"
        python3 bias_gen/build.py --control | tee -a "$out"
        python3 bias_gen/pin_names.py bias_gen/build/control/bias_gen.gds --control | tee -a "$out"
    '
