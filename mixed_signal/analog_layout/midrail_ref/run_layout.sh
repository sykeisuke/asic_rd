#!/bin/sh
# Build and sign off analog_layout/midrail_ref (cell midref) inside the pinned IIC-OSIC-TOOLS container:
#   1. build.py          -> GDS, KLayout renders, flat LVS ref, finger/resistor/MIM & centroid check
#   2. signoff.py drc    -> KLayout gf180mcu.drc (all,-density + density record)
#      drc_markers.py    -> rule, count and first marker boxes (generator debugging)
#      cut_census.py     -> cuts per connection, pins and outline (single-cut census)
#   3. pin_names.py     -> KLayout gf180mcu.lvs (5LM, 11K, MIM B 2f0, poly_res=3k, --combine)
#                           + device-by-device net-name check
#   4. --control         -> out <-> ib swapped negative control (LVS & pin_names MUST fail)
set -eu

MR_LAY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$MR_LAY")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$AL_DIR/work" "$MR_LAY/build" "$MR_LAY/build/gds" "$MR_LAY/build/render" \
         "$MR_LAY/build/control" "$MR_LAY/assets" "$MR_LAY/data"; do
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
        out=midrail_ref/build/layout-signoff.txt
        : > "$out"
        gds=midrail_ref/build/gds/midref.gds
        rm -f "$gds" midrail_ref/build/control/midref.gds \
              work/midref-drc.lyrdb work/midref-density.lyrdb
        rm -rf work/midref-lvs work/midref-lvs-ctl

        python3 midrail_ref/build.py | tee -a "$out"
        drc_rc=0
        python3 signoff.py drc midref --gds "$gds" | tee -a "$out" || drc_rc=$?
        python3 midrail_ref/drc_markers.py work/midref-drc.lyrdb | tee -a "$out"
        python3 midrail_ref/cut_census.py "$gds" | tee -a "$out"
        [ "$drc_rc" -eq 0 ] || exit "$drc_rc"
        python3 midrail_ref/pin_names.py "$gds" | tee -a "$out"
        python3 midrail_ref/build.py --control | tee -a "$out"
        python3 midrail_ref/pin_names.py midrail_ref/build/control/midref.gds --control | tee -a "$out"
    '
