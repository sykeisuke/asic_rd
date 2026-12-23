#!/bin/sh
# Build and sign off analog_layout/atop_dig (the macro's standard-cell island:
# sample_seq + the four cell latches) inside the pinned IIC-OSIC-TOOLS container:
#   1. harden.sh         -> gen_netlist.py (structural Verilog + flat LVS reference from
#                           Analog_top/analog_top.spice), gen_pnr.py (fixed placement, pins),
#                           LibreLane on one group (no synthesis / resizer / CTS), collect.py,
#                           redundant_vias.py (second cut on the router's single-cut vias)
#   2. wrap.py           -> four groups at 41.0 um, rails, clk trunk, pins, DNWELL, avss ring,
#                           cut census (library / router / wrapper)
#   3. signoff.py drc    -> KLayout gf180mcu.drc (all,-density + density record)
#   4. lvs_check.py      -> KLayout LVS (run_lvs.py, variant D, --combine) + devices, ports,
#                           avss / dvss isolation
#   5. --control         -> s0_0 <-> s1_0 swapped negative control (LVS MUST fail)
set -eu

AD=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
AL_DIR=$(dirname -- "$AD")
. "$AL_DIR/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$AL_DIR/../.." && pwd)

for d in "$AL_DIR/work" "$AD/work" "$AD/build" "$AD/build/gds" "$AD/build/control" "$AD/assets"; do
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
        out=atop_dig/build/layout-signoff.txt
        : > "$out"
        gds=atop_dig/build/gds/atop_dig.gds
        rm -f "$gds" atop_dig/build/gds/atop_dig_grp.gds atop_dig/build/control/atop_dig.gds \
              work/atop_dig-drc.lyrdb work/atop_dig-density.lyrdb
        rm -rf work/atop_dig-lvs work/atop_dig-lvs-ctl

        bash atop_dig/harden.sh | tee -a "$out"
        python3 atop_dig/wrap.py | tee -a "$out"
        for v in "" "12/0,21/0,204/0,31/0,32/0"; do
            png=atop_dig/assets/atop_dig${v:+_nowell}.png
            klayout -z -rd input="$gds" -rd out="$png" ${v:+-rd hide="$v"} \
                -r klayout/render.rb > atop_dig/work/render.log 2>&1 || :
            echo "atop_dig_render_bytes${v:+_nowell} = $(stat -c %s "$png" 2>/dev/null || echo 0)" | tee -a "$out"
        done
        python3 signoff.py drc atop_dig --gds "$gds" | tee -a "$out"
        python3 atop_dig/antenna_report.py work/atop_dig-drc.lyrdb | tee -a "$out"
        python3 atop_dig/lvs_check.py "$gds" | tee -a "$out"
        python3 atop_dig/wrap.py --control | tail -n 1 | tee -a "$out"
        python3 atop_dig/lvs_check.py atop_dig/build/control/atop_dig.gds --control | tee -a "$out"
    '
