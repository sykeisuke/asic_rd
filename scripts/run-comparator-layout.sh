#!/bin/sh
# Layout of the Analog_top comparator (`comparator_d`) in gdsfactory, signed
# off with the PDK's own KLayout decks, then hardened as a macro by LibreLane.
#
#   ./scripts/sim.sh comparator-layout              # all stages
#   STAGE=cell ./scripts/sim.sh comparator-layout   # draw + KLayout DRC/LVS only
#
# Stage `cell` (container):
#   misc/build.py comparator_d   GDS, render, LVS reference generated from
#                                mixed_signal/Analog_top/analog_top.spice,
#                                finger-by-finger check of the drawing
#   signoff.py drc / lvs         gf180mcu.drc (density apart), run_lvs.py
#   misc/build.py --control      inp/inn labels swapped: the name check
#                                (misc/pin_names.py) must reject it
# Stage `macro` (container): LibreLane on the cell, misc/librelane/.
# Stage `compact` (container): the same row macros in the hand-routed cell's
#   floorplan (P2 mirrored onto P1, small channel), LibreLane routes:
#   comparator_pnrc (misc/librelane/build_pnr.py pnrc). Channel / edge in
#   tracks from PNRC_CH / PNRC_EDGE (default 1 / 2: the smallest that routes DRC-clean).
# Stage `two` (container): the same row macros in two bands, [P2 | N] under
#   P1, one channel: comparator_pnr2 (build_pnr.py pnr2). Channel / edge /
#   P2-to-N gap in tracks from PNR2_CH / PNR2_EDGE / PNR2_HGAP (default
#   1 / 2 / 0: the smallest that routes DRC-clean).
# Stage `one` (container): one NMOS row under one PMOS row, the N row padded
#   with dummy fingers on both sides: comparator_pnr1 (build_pnr.py pnr1).
#   Channel / edge in tracks from PNR1_CH / PNR1_EDGE.
# Stage `opt` (container): the generator-routed cell in its second floorplan,
#   comparator_opt (misc/gfp_misc/cells/comparator_opt.py): the pair in two
#   rows sharing one track band. Same gates as stage `cell`.
# Stage `opt12` (container): comparator_opt's floorplan for the 12-device
#   comparator now in analog_top.spice (comparator_d = cell + XREFP, plate
#   on inp): comparator_opt12 (misc/gfp_misc/cells/comparator_opt12.py,
#   misc/REPORT_OPT12.md). Same gates as stage `cell`.
# Stage `sk` (container): comparator_opt12's floorplan for the skewed-inverter
#   comparator in analog_top.spice since 2026-11-29 (comparator_d = OTA + three
#   skewed inverters + XREFP, plate on inp): comparator_sk
#   (misc/gfp_misc/cells/comparator_sk.py, misc/REPORT_SK.md). Same gates as
#   stage `cell`.
# STAGE=all runs cell, macro, compact, two, one, opt, opt12 and sk. Since
# 2026-11-29 analog_top.spice carries the skewed-inverter comparator, so only
# sk matches it; opt12 draws the 12-device cell of 2026-11-18, the other
# stages the 11-device cell.
#
# The verdicts are KLayout's (CLAUDE.md); LibreLane's own Magic/Netgen
# results are reported next to them, never in their place.
set -eu

. "$(dirname -- "$0")/eda-common.sh"

block="$PROJECT_ROOT/mixed_signal/analog_layout"
misc="$block/misc"
stage=${STAGE:-all}
for d in "$block/work" "$misc/build" "$misc/build/gds" "$misc/build/render" \
         "$misc/build/control" "$misc/librelane" "$misc/librelane/runs"; do
    mkdir -p "$d"
    chmod 777 "$d"
done

if [ ! -d "$EDA_TOOLS_DIR/lib/python3.12/site-packages/gf180mcu" ]; then
    printf '%s\n' 'gf180mcu gdsfactory plugin is not installed. Run: make tools' >&2
    exit 1
fi

status=0
"$DOCKER_CLI" run --rm \
    --entrypoint /bin/bash \
    -v "$PROJECT_ROOT:/foss/designs:rw" \
    -v "$PDK_LIBS_ROOT:/foss/pdk_libs:ro" \
    -e PYTHONUSERBASE=/foss/designs/.eda-tools \
    -e PDK_ROOT=/foss/pdks -e PDK=gf180mcuD \
    -e QT_QPA_PLATFORM=offscreen \
    -e STAGE="$stage" \
    -e PNRC_CH="${PNRC_CH:-1}" -e PNRC_EDGE="${PNRC_EDGE:-2}" \
    -e PNR1_CH="${PNR1_CH:-1}" -e PNR1_EDGE="${PNR1_EDGE:-2}" \
    -e PNR2_CH="${PNR2_CH:-1}" -e PNR2_EDGE="${PNR2_EDGE:-2}" -e PNR2_HGAP="${PNR2_HGAP:-0}" \
    "$EDA_IMAGE" -lc '
        set -euo pipefail
        cd /foss/designs/mixed_signal/analog_layout
        out=work/comparator-layout.txt
        : > "$out"
        gds=misc/build/gds/comparator_d.gds
        if [ "$STAGE" = all ] || [ "$STAGE" = cell ]; then
            rm -f "$gds" misc/build/control/comparator_d.gds \
                work/comparator_d-drc.lyrdb work/comparator_d-density.lyrdb
            rm -rf work/comparator_d-lvs
            python3 misc/build.py comparator_d | tee -a "$out"
            python3 signoff.py drc comparator_d --gds "$gds" | tee -a "$out"
            python3 signoff.py lvs comparator_d misc/build/comparator_d.spice --gds "$gds" \
                | tee -a "$out"
            python3 misc/pin_names.py comparator_d "$gds" | tee -a "$out"
            python3 misc/build.py --control comparator_d | tee -a "$out"
            python3 misc/pin_names.py comparator_d misc/build/control/comparator_d.gds \
                --control | tee -a "$out"
        fi
        if [ "$STAGE" = all ] || [ "$STAGE" = macro ]; then
            bash misc/librelane/harden.sh pnr | tee -a "$out"
        fi
        if [ "$STAGE" = all ] || [ "$STAGE" = compact ]; then
            bash misc/librelane/harden.sh pnrc | tee -a "$out"
        fi
        if [ "$STAGE" = all ] || [ "$STAGE" = two ]; then
            bash misc/librelane/harden.sh pnr2 | tee -a "$out"
        fi
        if [ "$STAGE" = all ] || [ "$STAGE" = one ]; then
            bash misc/librelane/harden.sh pnr1 | tee -a "$out"
        fi
        if [ "$STAGE" = all ] || [ "$STAGE" = opt ]; then
            g=misc/build/gds/comparator_opt.gds
            rm -f "$g" misc/build/control/comparator_opt.gds \
                work/comparator_opt-drc.lyrdb work/comparator_opt-density.lyrdb
            rm -rf work/comparator_opt-lvs
            python3 misc/build.py comparator_opt | tee -a "$out"
            python3 signoff.py drc comparator_opt --gds "$g" | tee -a "$out"
            python3 signoff.py lvs comparator_opt misc/build/comparator_opt.spice --gds "$g" \
                | tee -a "$out"
            python3 misc/pin_names.py comparator_opt "$g" | tee -a "$out"
            python3 misc/build.py --control comparator_opt | tee -a "$out"
            python3 misc/pin_names.py comparator_opt misc/build/control/comparator_opt.gds \
                --control | tee -a "$out"
        fi
        if [ "$STAGE" = all ] || [ "$STAGE" = opt12 ]; then
            g=misc/build/gds/comparator_opt12.gds
            rm -f "$g" misc/build/control/comparator_opt12.gds \
                work/comparator_opt12-drc.lyrdb work/comparator_opt12-density.lyrdb
            rm -rf work/comparator_opt12-lvs work/comparator_opt12-lvs-ctl
            python3 misc/build.py comparator_opt12 | tee -a "$out"
            python3 signoff.py drc comparator_opt12 --gds "$g" | tee -a "$out"
            python3 signoff.py lvs comparator_opt12 misc/build/comparator_opt12.spice --gds "$g" \
                | tee -a "$out"
            python3 misc/pin_names.py comparator_opt12 "$g" | tee -a "$out"
            python3 misc/build.py --control comparator_opt12 | tee -a "$out"
            python3 misc/pin_names.py comparator_opt12 misc/build/control/comparator_opt12.gds \
                --control | tee -a "$out"
        fi
        if [ "$STAGE" = all ] || [ "$STAGE" = sk ]; then
            g=misc/build/gds/comparator_sk.gds
            rm -f "$g" misc/build/control/comparator_sk.gds \
                work/comparator_sk-drc.lyrdb work/comparator_sk-density.lyrdb
            rm -rf work/comparator_sk-lvs work/comparator_sk-lvs-ctl
            python3 misc/build.py comparator_sk | tee -a "$out"
            python3 signoff.py drc comparator_sk --gds "$g" | tee -a "$out"
            python3 signoff.py lvs comparator_sk misc/build/comparator_sk.spice --gds "$g" \
                | tee -a "$out"
            python3 misc/pin_names.py comparator_sk "$g" | tee -a "$out"
            python3 misc/build.py --control comparator_sk | tee -a "$out"
            python3 misc/pin_names.py comparator_sk misc/build/control/comparator_sk.gds \
                --control | tee -a "$out"
        fi
        awk -v stage="$STAGE" -f misc/check-comparator-layout.awk "$out"
    ' || status=$?

printf '%s\n' "Results: $block/work/comparator-layout.txt"
[ -f "$misc/build/gds/comparator_d.gds" ] && printf '%s\n' "Layout: $misc/build/gds/comparator_d.gds"
[ -f "$misc/build/render/comparator_d.png" ] && printf '%s\n' "Render: $misc/build/render/comparator_d.png"
[ -f "$block/work/comparator_d-drc.lyrdb" ] && printf '%s\n' "Report: $block/work/comparator_d-drc.lyrdb"
[ -d "$block/work/comparator_d-lvs" ] && printf '%s\n' "Report: $block/work/comparator_d-lvs/"
exit "$status"
