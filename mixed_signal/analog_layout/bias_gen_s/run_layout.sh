#!/bin/sh
# Build and sign off analog_layout/bias_gen_s inside the pinned IIC-OSIC-TOOLS container:
#   1. build.py          -> GDS, KLayout renders, LVS reference, finger & 2D centroid check
#   2. signoff.py drc    -> KLayout gf180mcu.drc (all,-density + density record)
#   3. signoff.py lvs    -> KLayout run_lvs.py against bias_gen_s_lvs.spice
#   4. pin_names.py      -> device-by-device net-name check (MOS + resistors + MIMs)
#   5. --control         -> icmp0 <-> ivref swapped control (LVS and the name check must both reject it)
set -eu

BG_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$BG_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$AL_DIR/work" "$BG_LAY/build" "$BG_LAY/build/gds" "$BG_LAY/build/render" \
         "$BG_LAY/build/control" "$BG_LAY/assets"; do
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
        out=bias_gen_s/build/layout-signoff.txt
        : > "$out"
        gds=bias_gen_s/build/gds/bias_gen_s.gds
        rm -f "$gds" bias_gen_s/build/control/bias_gen_s.gds \
              work/bias_gen_s-drc.lyrdb work/bias_gen_s-density.lyrdb
        rm -rf work/bias_gen_s-lvs work/bias_gen_s-lvs-ctl

        python3 bias_gen_s/build.py | tee -a "$out"
        python3 signoff.py drc bias_gen_s --gds "$gds" | tee -a "$out"
        python3 signoff.py lvs bias_gen_s bias_gen_s/build/bias_gen_s_lvs.spice --gds "$gds" | tee -a "$out"
        python3 bias_gen_s/pin_names.py "$gds" | tee -a "$out"
        python3 bias_gen_s/build.py --control | tee -a "$out"
        python3 bias_gen_s/pin_names.py bias_gen_s/build/control/bias_gen_s.gds --control | tee -a "$out"
    '
