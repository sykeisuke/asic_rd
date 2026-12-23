#!/bin/sh
# Build and sign off analog_layout/atop_sw inside the pinned IIC-OSIC-TOOLS container:
#   1. build.py          -> GDS, KLayout renders, LVS reference, device check
#   2. signoff.py drc    -> KLayout gf180mcu.drc (all,-density; density recorded, not judged)
#   3. pin_names.py      -> KLayout gf180mcu.lvs (5LM, 11K, MIM B 2f0, combine) + net-name check
#   4. --control         -> vfe <-> vramp and s0 <-> s1 label swaps (LVS and names MUST fail)
# Result: build/layout-signoff.txt
set -eu

SW_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$SW_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$AL_DIR/work" "$SW_LAY/build" "$SW_LAY/build/gds" \
         "$SW_LAY/build/control_vfe_vramp" "$SW_LAY/build/control_s0_s1" "$SW_LAY/assets"; do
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
        out=atop_sw/build/layout-signoff.txt
        : > "$out"
        gds=atop_sw/build/gds/atop_sw.gds
        rm -f "$gds" atop_sw/build/control_*/atop_sw.gds \
              work/atop_sw-drc.lyrdb work/atop_sw-density.lyrdb
        rm -rf work/atop_sw-lvs work/atop_sw-lvs-ctl-*

        python3 atop_sw/build.py | tee -a "$out"
        python3 signoff.py drc atop_sw --gds "$gds" | tee -a "$out"
        python3 atop_sw/build.py --markers | tee -a "$out"
        python3 atop_sw/pin_names.py "$gds" | tee -a "$out" || echo "atop_sw_signoff_lvs_failed = 1" | tee -a "$out"
        for pair in "vfe vramp" "s0 s1"; do
            set -- $pair
            python3 atop_sw/build.py --control "$1" "$2" | tee -a "$out"
            python3 atop_sw/pin_names.py "atop_sw/build/control_$1_$2/atop_sw.gds" --control "$1_$2" | tee -a "$out"
        done
    '
