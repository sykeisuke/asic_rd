#!/bin/sh
# Build and sign off analog_layout/ic_source inside the pinned IIC-OSIC-TOOLS container:
#   1. build.py          -> GDS, KLayout renders, flat LVS ref, finger/resistor/MIM & centroid check
#   2. signoff.py drc    -> KLayout gf180mcu.drc (all,-density + density record)
#   3. pin_names.py      -> KLayout gf180mcu.lvs (5LM, 11K, MIM B 2f0, poly_res=3k, --combine)
#                           + DNWELL isolation (avss != dvss) + device-by-device net-name check
#   4. --control         -> iout <-> ibias swapped negative control (LVS & pin_names MUST fail)
set -eu

IC_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$IC_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$AL_DIR/work" "$IC_LAY/build" "$IC_LAY/build/gds" "$IC_LAY/build/render" \
         "$IC_LAY/build/control" "$IC_LAY/assets" "$IC_LAY/data"; do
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
        out=ic_source/build/layout-signoff.txt
        : > "$out"
        gds=ic_source/build/gds/ic_source.gds
        rm -f "$gds" ic_source/build/control/ic_source.gds \
              work/ic_source-drc.lyrdb work/ic_source-density.lyrdb
        rm -rf work/ic_source-lvs work/ic_source-lvs-ctl

        python3 ic_source/build.py | tee -a "$out"
        prev=ic_source/data/prev_single_cut/ic_source_prev.gds
        python3 ic_source/cut_census.py "$prev" --std-from ic_source/build/cut_tags.json \
            --prefix ic_source_prev | grep -v "^REPORT" | tee -a "$out"
        python3 ic_source/cut_census.py "$gds" --tags ic_source/build/cut_tags.json \
            --ref "$prev" | tee -a "$out"
        python3 signoff.py drc ic_source --gds "$gds" | tee -a "$out"
        python3 ic_source/cut_census.py --drc work/ic_source-drc.lyrdb | tee -a "$out"
        python3 ic_source/pin_names.py "$gds" | tee -a "$out"
        python3 ic_source/build.py --control | tee -a "$out"
        python3 ic_source/pin_names.py ic_source/build/control/ic_source.gds --control | tee -a "$out"
    '
