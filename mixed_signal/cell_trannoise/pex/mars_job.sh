#!/bin/bash
# mars_job.sh -- the Mars half of cell-trannoise-pex-mars
# (scripts/run-cell-trannoise-pex-mars.sh sends this with the package and
# starts it detached). Native tools of ~/Tools, no container.
#
#   bash mars_job.sh run       the flow (job.env: settings), then results.tar.gz and DONE
#   bash mars_job.sh status    one line: state, runs done / queued, disk
#
# JOB_KIND (job.env):
#   pex   pex/ct_pex.sh: ../ct.sh once per layout with the extracted comparator,
#         steps `models align ngspice kick sim` (reduce and compare are done by
#         the local `collect`, in the pinned container)
#   sch   ../ct.sh on the schematic cell, noiseless steps only (`models align
#         ngspice`): what the translation and VACASK give on Mars against the
#         local schematic record
#
# Disk: a VACASK / ngspice raw file holds only the vectors ct_extract.py /
# ct_kick.py read (ct_bench.py's save / write lines) and is deleted by ct.sh as
# soon as its run is reduced to r.csv, also on an aborted run. A watcher
# samples the run directory every 20 s (peak.txt: peak bytes, largest raw) and
# stops the simulations if it grows past DISK_LIMIT_MB. Nothing but
# results.tar.gz is meant to leave: r.csv per run, the decks, the translated
# netlists, the console lines, two wave snippets for the figure.
set -uo pipefail
R=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$R" || exit 1
CT=$R/mixed_signal/cell_trannoise
[ -f job.env ] && . ./job.env
JOB_KIND=${JOB_KIND:-pex}
if [ "$JOB_KIND" = sch ]; then OUT=$R/out; else OUT=$CT/pex; fi

state() {
    if [ -f DONE ]; then echo done
    elif [ -f job.pid ] && kill -0 "$(cat job.pid)" 2>/dev/null; then echo "running $(( $(date +%s) - $(stat -c %Y job.pid) )) s"
    else echo dead; fi
}

status() {
    q=0; d=0
    for j in "$OUT"/*/work/jobs.txt; do
        [ -f "$j" ] || continue
        w=$(dirname "$j")
        while read -r _ dir; do
            q=$((q + 1)); [ -s "$w/../$dir/r.csv" ] && d=$((d + 1))
        done < "$j"
    done
    nf=0; nr=0
    [ -f console.txt ] && { nf=$(grep -c '^FAIL' console.txt); nr=$(grep -c 'retried once' console.txt); }
    pk=$(cat peak.txt 2>/dev/null || echo "0 0")
    echo "STATE $(state); VACASK runs done $d of $q queued; FAIL lines $nf, retried $nr; simulators running $(pgrep -u "$(id -u)" -c -x 'vacask|ngspice'); disk now $(du -sm . | cut -f1) MB, peak $(( ${pk% *} / 1048576 )) MB, largest raw $(( ${pk#* } / 1048576 )) MB; free on the volume $(df -BG --output=avail . | tail -n 1 | tr -d ' '); memory available $(free -g | awk 'NR == 2 { print $7 }') GB"
}

run() {
    echo $$ > job.pid
    rm -f DONE watch.stop guard.txt
    . "$HOME/Tools/eda-env.sh"
    export PATH=$HOME/Tools/pyenv/bin:$PATH        # python3 with numpy
    export CT_ROOT=$R CT_PDK_ROOT=$MARS_PDK CT_STDLIB=$R/stdcell/gf180mcu_as_sc_mcu7t3v3.spice
    export CT_VACASK_PY=$HOME/Tools/vacask/lib/vacask/python
    export CT_REGRESS=0 CT_COMPARE=0
    sid=$(ps -o sid= -p $$ | tr -d ' ')
    t0=$(date +%s)
    (   # the watcher
        peak=0; rawmax=0
        while [ ! -f watch.stop ]; do
            s=$(du -sb . 2>/dev/null | cut -f1)
            r=$(find . -name '*.raw' -printf '%s\n' 2>/dev/null | sort -n | tail -n 1)
            [ "${s:-0}" -gt "$peak" ] && peak=$s
            [ "${r:-0}" -gt "$rawmax" ] && rawmax=$r
            echo "$peak $rawmax" > peak.txt
            if [ "${s:-0}" -gt $(( ${DISK_LIMIT_MB:-8000} * 1048576 )) ] && [ ! -f guard.txt ]; then
                echo "FAIL: mars: run directory reached $(( s / 1048576 )) MB > DISK_LIMIT_MB ${DISK_LIMIT_MB:-8000}: simulations stopped" > guard.txt
                pkill -s "$sid" -x xargs; pkill -s "$sid" -x vacask; pkill -s "$sid" -x ngspice
            fi
            sleep 20
        done
    ) &
    if [ "$JOB_KIND" = sch ]; then
        mkdir -p "$OUT/sch"
        CT_HOME=$OUT/sch bash "$CT/ct.sh" > console.txt 2>&1; rc=$?
    else
        bash "$CT/pex/ct_pex.sh" > console.txt 2>&1; rc=$?
    fi
    touch watch.stop; wait
    [ -f guard.txt ] && cat guard.txt >> console.txt
    left=$(find . -name '*.raw' | wc -l)
    find . -name '*.raw' -delete
    {
        echo "host = $(hostname -s)"
        echo "kind = $JOB_KIND"
        echo "exit_status = $rc"
        echo "wall_s = $(( $(date +%s) - t0 ))"
        echo "jobs = ${JOBS:-}"
        echo "ngspice = $(ngspice -v 2>/dev/null | grep -m1 -o 'ngspice-[0-9]*')"
        echo "vacask = $(vacask --version 2>&1 | head -n 1 | cut -c1-60)"
        echo "python = $(python3 -c 'import sys, numpy; print(sys.version.split()[0], "numpy", numpy.__version__)')"
        echo "peak_bytes = $(cut -d' ' -f1 peak.txt)"
        echo "raw_max_bytes = $(cut -d' ' -f2 peak.txt)"
        echo "raw_left_deleted = $left"
        echo "pdk_models_sha256 = $(sha256sum "$MARS_PDK/gf180mcuD/libs.tech/ngspice/sm141064.ngspice" | cut -c1-16)"
        echo "stdcell_sha256 = $(sha256sum "$CT_STDLIB" | cut -c1-16)"
        for f in "$OUT"/*/work/models.inc "$OUT"/*/work/net_drawn.inc "$OUT"/*/work/net_all.inc "$OUT"/*/data/comparator_d_pex.spice; do
            [ -f "$f" ] && echo "sha256 ${f#"$OUT"/} = $(sha256sum "$f" | cut -c1-16)"
        done
        echo "run_dir = $R"
    } > manifest.txt
    ( cd "$OUT" && find . -type f \( -name r.csv -o -name params.txt -o -name wall.txt -o -name tn.sim -o -name tn.key \
        -o -name extract.txt -o -name tb.spice -o -name align.txt -o -name kick.txt -o -name jobs.txt \
        -o -name 'net_*' -o -name models.inc -o -name macro_no_cmp.spice -o -name comparator_d_pex.spice \
        -o -path '*/n_c16/s0/r.csv.waves.npz' -o -path '*/q_c16/s0/r.csv.waves.npz' \) ) > keep.txt
    tar czf results.tar.gz console.txt manifest.txt -C "$OUT" -T keep.txt
    echo "run_dir_bytes = $(du -sb . | cut -f1)" >> manifest.txt
    touch DONE
}

case ${1:-status} in
    run) run ;;
    status) status ;;
    *) echo "usage: mars_job.sh run|status"; exit 2 ;;
esac
