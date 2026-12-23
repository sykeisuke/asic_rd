#!/bin/bash
# run_mars.sh -- the functional record of analog_top (the `func` bench) with a
# chosen DUT netlist, simulated on Mars, reduced and judged here.
#
#   ./scripts/sim.sh analog-top-pex DUT=schematic
#   ./scripts/sim.sh analog-top-pex DUT=<extracted netlist> [TOP=<subckt>] [PROBES=<map>] [CASES='tt_27_3.3 ss_85_3.0']
#   ./scripts/sim.sh analog-top-pex DUT=... MODE=fetch        after a dropped connection
#
#   MODE  all (default) = start + fetch + reduce
#         start    build the deck set (gen_tb.py), send it, start it detached
#         status   one line per case: running / done / dead
#         fetch    wait for the DONE marker (POLL s apart, up to MAX_WAIT s;
#                  WAIT=0: do not wait), fetch results.tar, then reduce
#         reduce   reduce and judge what was fetched (no connection)
#         clean    delete this DUT's run directories on Mars
#         decim-check   no Mars: decimate.awk on the LOCAL func record's
#                  waveforms, reducer on both, differences (what the decimation costs)
#   DUT   schematic (../analog_top.spice) or the path of a netlist defining
#         the macro (README.md); TAG (default: the file's name) names the run
#   PROBES  probe map, default probes_<TAG>.tsv next to this script
#   WHERE   mars (default) or local: the same deck set, job script, decimation,
#           reduce / check / compare, but ngspice runs in the pinned container
#           (one detached container per case, work/<TAG>/<case>/run/), no
#           connection. MODE start / status / fetch / reduce / clean work the
#           same way; clean stops this DUT's containers.
#   STIM    the input: base (default, the bench's own), equal:<pos>,
#           step:<pos0>:<pos>, sine:<deg> (gen_tb.py; README "Input variants")
#   CASES   corner_temp_vdd; default tt_27_3.3. Defined, not run by default:
#           ss_85_3.0 ff_0_3.6 (CASES=all runs the three, in parallel)
#
# Local state: work/<TAG>/<case>/{pkg,remote,fetched,func}; results kept in
# data/<TAG>/<case>/. On Mars: $MARS_BASE/<TAG>/<case>/<stamp>/.
# Data rule: only results.tar comes back (measures, manifest, a decimated
# gzip CSV); nothing else is read from Mars but a few status lines.
set -eu

PEX=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BLOCK=$(dirname -- "$PEX")
. "$BLOCK/../../scripts/eda-common.sh"
PROJECT_ROOT=$(CDPATH= cd -- "$BLOCK/../.." && pwd)

MODE=${1:-${MODE:-all}}
DUT=${DUT:-schematic}
TOP=${TOP:-}
CASES=${CASES:-tt_27_3.3}
[ "$CASES" = all ] && CASES='tt_27_3.3 ss_85_3.0 ff_0_3.6'
POLL=${POLL:-60}
MAX_WAIT=${MAX_WAIT:-21600}
WAIT=${WAIT:-1}
MAX_JOBS=6
WHERE=${WHERE:-mars}
case $WHERE in mars|local) ;; *) echo "FAIL: pex: WHERE=$WHERE (mars or local)"; exit 2 ;; esac

if [ "$DUT" = schematic ]; then
    TAG=${TAG:-schematic}
else
    case $DUT in /*) ;; *) DUT=$PROJECT_ROOT/$DUT ;; esac
    b=$(basename -- "$DUT"); TAG=${TAG:-${b%.*}}
fi
TAG=$(printf '%s' "$TAG" | tr -c 'A-Za-z0-9_.-' '_')
PROBES=${PROBES:-$PEX/probes_$TAG.tsv}
case $PROBES in /*) ;; *) PROBES=$PROJECT_ROOT/$PROBES ;; esac
# the input variant (gen_tb.py --stim); a variant is its own run: TAG gets its name
STIM=${STIM:-base}
[ "$STIM" = base ] || TAG=${TAG}__$(printf '%s' "$STIM" | tr -c 'A-Za-z0-9_.-' '_')
STDCELL=$PDK_LIBS_ROOT/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/spice/gf180mcu_as_sc_mcu7t3v3.spice
REF_MEAS=${REF_MEAS:-$BLOCK/data/func_measures.txt}
REF_REDUCE=${REF_REDUCE:-$BLOCK/data/func_reduce.txt}

MARS_HOST=${MARS_HOST:?set MARS_HOST=user@host of the simulation server}
MARS_PDK=${MARS_PDK:?set MARS_PDK to the PDK root on the server}
MARS_BASE=${MARS_BASE:?set MARS_BASE to a scratch folder on the server}
# Docker lives in WSL, the Mars key on Windows: Git for Windows' ssh / scp
# (scripts/run-mars-crosscheck.sh). MARS_SSH_DIR="" uses the native ssh.
MARS_SSH_DIR=${MARS_SSH_DIR-/mnt/c/Program Files/Git/usr/bin}
MARS_KEY=${MARS_KEY:?set MARS_KEY to the ssh key file}
if [ -n "$MARS_SSH_DIR" ]; then
    SSH="$MARS_SSH_DIR/ssh.exe"; SCP="$MARS_SSH_DIR/scp.exe"
    lp() { printf '//wsl.localhost/%s%s' "$WSL_DISTRO_NAME" "$1"; }
else
    SSH=ssh; SCP=scp
    lp() { printf '%s' "$1"; }
fi
quiet() { grep -v -E 'post-quantum|store now|openssh.com/pq|server may need' || true; }
rssh() { "$SSH" -i "$MARS_KEY" -o BatchMode=yes -o ConnectTimeout=30 "$MARS_HOST" "$@" </dev/null 2>&1 | tr -d '\r' | quiet; }
rscp() { "$SCP" -q -i "$MARS_KEY" -o BatchMode=yes -o ConnectTimeout=30 "$@" </dev/null 2>&1 | quiet; }

wdir() { printf '%s/work/%s/%s' "$PEX" "$TAG" "$1"; }
ddir() { printf '%s/data/%s/%s' "$PEX" "$TAG" "$1"; }
remote_of() {
    r=$(cat "$(wdir "$1")/remote" 2>/dev/null || true)
    case $r in "$MARS_BASE"/*) printf '%s' "$r" ;; *) printf '' ;; esac
}
# one ssh call: STATE line, then the manifest and what is left on Mars
state_of() {
    rssh "cd $1 2>/dev/null || { echo STATE missing; exit 0; }
          if [ -f DONE ]; then echo STATE done; cat manifest.txt left.txt
          elif [ -f job.pid ] && kill -0 \$(cat job.pid) 2>/dev/null; then echo STATE running \$(( \$(date +%s) - \$(stat -c %Y job.pid) )) s
          else echo STATE dead; tail -n 5 job.out 2>/dev/null; fi"
}

# ---- WHERE=local: the job in the pinned container instead of on Mars -------
CWORK=/foss/designs/mixed_signal/Analog_top/pex/work
cname() { printf 'atop_pex_%s_%s' "$TAG" "$1" | tr -c 'A-Za-z0-9_.-' '_'; }
alive() { [ -n "$("$DOCKER_REAL" ps -q -f "name=^$(cname "$1")\$" 2>/dev/null)" ]; }
# simulated time so far: the last `Reference value` ngspice printed
progress() { tr '\r' '\n' < "$(wdir "$1")/run/ngspice.out" 2>/dev/null | awk '/Reference value/ { v = $4 } END { print (v == "" ? "?" : v) }'; }
state_local() {
    R=$(wdir "$1")/run
    if [ -f "$R/DONE" ]; then echo "STATE done"
    elif alive "$1"; then echo "STATE running $(( $(date +%s) - $(stat -c %Y "$R/job.pid" 2>/dev/null || date +%s) )) s, simulated to $(progress "$1") s of $(sed -n 's/^TSTOP=//p' "$R/job.env") s"
    elif [ -f "$R/DONE" ]; then echo "STATE done"
    elif [ -d "$R" ]; then echo "STATE dead (simulated to $(progress "$1") s of $(sed -n 's/^TSTOP=//p' "$R/job.env") s)"
    else echo "STATE missing"; fi
}
start_local() {
    c=$1; W=$(wdir "$c"); mkdir -p "$W"; n=$(cname "$c")
    if alive "$c"; then
        echo "pex: $TAG $c is already running in container $n: MODE=fetch waits for it, MODE=clean stops it"; return 0
    fi
    for d in pkg fetched run; do [ -d "$W/$d" ] && rm -r "$W/$d"; done
    python3 "$PEX/gen_tb.py" --dut "$DUT" ${TOP:+--top "$TOP"} --probes "$PROBES" --case "$c" --stim "$STIM" \
        --pdk-root /foss/pdks --stdcell "$STDCELL" --out "$W/pkg" >/dev/null
    mkdir "$W/run"
    cp -a "$W/pkg/." "$W/run/"
    cp "$PEX/mars_job.sh" "$PEX/decimate.awk" "$W/run/"
    chmod -R a+rwX "$W/run" 2>/dev/null || true
    id=$("$DOCKER_CLI" run -d --rm --name "$n" --entrypoint /bin/bash \
        -e PEX_WHERE=local -e "PEX_PDK_NOTE=gf180mcuD $PDK_COMMIT bound over /foss/pdks/gf180mcuD" \
        -v "$PROJECT_ROOT:/foss/designs:rw" \
        "$EDA_IMAGE" -lc "cd $CWORK/$TAG/$c/run && exec bash mars_job.sh > job.out 2>&1" 2>&1) || { echo "FAIL: pex: container $n did not start: $id"; return 1; }
    printf '%s\n' "$n" > "$W/local"
    echo "pex: $TAG $c started locally in container $n ($(printf '%s' "$id" | cut -c1-12)), run directory $W/run"
}
fetch_local() {
    c=$1; W=$(wdir "$c"); R=$W/run
    [ -d "$R" ] || { echo "FAIL: pex: $TAG $c has no local run in $R (MODE=start WHERE=local first)"; return 1; }
    waited=0
    while :; do
        s=$(state_local "$c" | sed -n 's/^STATE //p')
        case $s in
            done) break ;;
            running*)
                [ "$WAIT" = 1 ] || { echo "pex: $TAG $c still $s; MODE=fetch again later"; return 3; }
                [ "$waited" -lt "$MAX_WAIT" ] || { echo "FAIL: pex: $TAG $c not finished after $MAX_WAIT s (still $s in container $(cname "$c"))"; return 1; }
                sleep "$POLL"; waited=$((waited + POLL)) ;;
            *) echo "FAIL: pex: $TAG $c: the local run is $s, no DONE marker in $R"; return 1 ;;
        esac
    done
    [ -d "$W/fetched" ] && rm -r "$W/fetched"
    mkdir -p "$W/fetched"
    [ -s "$R/results.tar" ] || { echo "FAIL: pex: no results.tar in $R"; return 1; }
    tar xf "$R/results.tar" -C "$W/fetched"
    echo "run_dir = $R" >> "$W/fetched/manifest.txt"
    echo "left_on_mars_bytes = $(du -sb "$R" | cut -f1)" >> "$W/fetched/manifest.txt"
    echo "fetched_bytes = $(stat -c %s "$R/results.tar")" >> "$W/fetched/manifest.txt"
}

start_case() {
    c=$1; W=$(wdir "$c"); mkdir -p "$W"
    r=$(remote_of "$c")
    if [ -n "$r" ] && [ "${FORCE:-0}" != 1 ]; then
        s=$(state_of "$r" | sed -n 's/^STATE //p')
        case $s in running*) echo "pex: $TAG $c is already running on Mars ($r, $s): MODE=fetch waits for it, FORCE=1 starts another"; return 0 ;; esac
    fi
    [ -d "$W/pkg" ] && rm -r "$W/pkg"
    [ -d "$W/fetched" ] && rm -r "$W/fetched"
    python3 "$PEX/gen_tb.py" --dut "$DUT" ${TOP:+--top "$TOP"} --probes "$PROBES" --case "$c" --stim "$STIM" \
        --pdk-root "$MARS_PDK" --stdcell "$STDCELL" --out "$W/pkg" >/dev/null
    cp "$PEX/mars_job.sh" "$PEX/decimate.awk" "$W/pkg/"
    tar cf "$W/pkg.tar" -C "$W/pkg" .
    R=$MARS_BASE/$TAG/$c/$(date -u +%Y%m%dT%H%M%SZ)
    n=$(rssh "mkdir -p $R && pgrep -u \$USER -c -x ngspice; true" | tail -n 1)
    case $n in ''|*[!0-9]*) echo "FAIL: pex: no connection to Mars ($MARS_HOST; UH VPN up?)"; return 1 ;; esac
    if [ "$n" -ge "$MAX_JOBS" ]; then echo "FAIL: pex: $n ngspice already running on Mars (limit $MAX_JOBS), $c not started"; return 1; fi
    rscp "$(lp "$W/pkg.tar")" "$MARS_HOST:$R/"
    ok=$(rssh "cd $R && tar xf pkg.tar && rm pkg.tar && { nohup setsid bash mars_job.sh > job.out 2>&1 < /dev/null & } ; sleep 3; test -f job.pid && echo STARTED")
    case $ok in *STARTED*) ;; *) echo "FAIL: pex: $c did not start on Mars ($R): $ok"; return 1 ;; esac
    printf '%s\n' "$R" > "$W/remote"
    echo "pex: $TAG $c started on Mars: $R ($(stat -c %s "$W/pkg.tar") bytes sent)"
    echo "$(stat -c %s "$W/pkg.tar")" > "$W/sent_bytes"
}

fetch_case() {
    c=$1; W=$(wdir "$c"); r=$(remote_of "$c")
    [ -n "$r" ] || { echo "FAIL: pex: $TAG $c has no run on Mars recorded in $W/remote (MODE=start first)"; return 1; }
    waited=0
    while :; do
        st=$(state_of "$r")
        s=$(printf '%s\n' "$st" | sed -n 's/^STATE //p')
        case $s in
            done) break ;;
            running*)
                [ "$WAIT" = 1 ] || { echo "pex: $TAG $c still $s on Mars; MODE=fetch again later"; return 3; }
                [ "$waited" -lt "$MAX_WAIT" ] || { echo "FAIL: pex: $TAG $c not finished after $MAX_WAIT s (still running on Mars: $r)"; return 1; }
                sleep "$POLL"; waited=$((waited + POLL)) ;;
            dead|missing) echo "FAIL: pex: $TAG $c on Mars is $s ($r): $(printf '%s' "$st" | tail -n 3 | tr '\n' ' ')"; return 1 ;;
            *)  # no answer: the connection, not the job
                [ "$WAIT" = 1 ] && [ "$waited" -lt "$MAX_WAIT" ] || { echo "FAIL: pex: no answer from Mars; the job is detached, MODE=fetch again"; return 1; }
                sleep "$POLL"; waited=$((waited + POLL)) ;;
        esac
    done
    mkdir -p "$W/fetched"
    rscp "$MARS_HOST:$r/results.tar" "$(lp "$W/fetched/")"
    [ -s "$W/fetched/results.tar" ] || { echo "FAIL: pex: results.tar of $c not fetched from $r"; return 1; }
    tar xf "$W/fetched/results.tar" -C "$W/fetched"
    printf '%s\n' "$st" | sed -n 's/^run_dir_bytes = /left_on_mars_bytes = /p' >> "$W/fetched/manifest.txt"
    echo "fetched_bytes = $(stat -c %s "$W/fetched/results.tar")" >> "$W/fetched/manifest.txt"
}

reduce_case() {
    c=$1; W=$(wdir "$c"); D=$(ddir "$c"); F=$W/fetched
    [ -s "$F/measures.txt" ] || { echo "FAIL: pex: $TAG $c: nothing fetched (no measures.txt in $F)"; return 0; }
    mkdir -p "$W/func" "$D"
    cat "$W/pkg/gen_report.txt"
    cp "$F/measures.txt" "$D/func_measures.txt"
    cp "$F/manifest.txt" "$D/mars_manifest.txt"
    rm -f "$D/func_reduce.txt" "$D/func_cells.csv" "$D/func_timeline.csv"
    # run facts: numeric ones as metrics, all of them in one REPORT line
    m() { sed -n "s/^$1 = //p" "$F/manifest.txt" | tail -n 1; }
    if [ "$(m where)" = local ]; then
        awk '$2 == "=" && $3 ~ /^[0-9.]+$/ { print "local_" $1 " = " $3 }' "$F/manifest.txt"
        echo "REPORT: pex run LOCAL, in the pinned container (not on Mars): container $(m host), $(m ngspice), PDK $(m pdk), exit status $(m ngspice_status), wall $(m wall_s) s, peak memory $(m maxrss_kb) kB, $(m rows_in) time points decimated to $(m rows_kept) rows; run directory $(m run_dir) ($(m left_on_mars_bytes) bytes), waveforms $(m wave_dec_gz_bytes) gzip, $(m wave_dec_csv_bytes) as CSV"
        [ "$(m ngspice_status)" = 0 ] || echo "FAIL: pex: ngspice exited with status $(m ngspice_status) in the local container"
    else
    awk '$2 == "=" && $3 ~ /^[0-9.]+$/ { print "mars_" $1 " = " $3 }' "$F/manifest.txt"
    echo "REPORT: pex run on Mars: $(m host), $(m ngspice), exit status $(m ngspice_status), wall $(m wall_s) s, peak memory $(m maxrss_kb) kB, $(m rows_in) time points decimated to $(m rows_kept) rows; left on Mars $(m left_on_mars_bytes) bytes in $(m run_dir), fetched $(m fetched_bytes) bytes (waveforms $(m wave_dec_gz_bytes) gzip, $(m wave_dec_csv_bytes) as CSV), sent $(cat "$W/sent_bytes" 2>/dev/null) bytes"
    [ "$(m ngspice_status)" = 0 ] || echo "FAIL: pex: ngspice exited with status $(m ngspice_status) on Mars"
    fi
    if [ -s "$F/measfail.txt" ]; then
        echo "REPORT: pex: measure(s) not taken, the event never happened: $(sed -nE 's/.*meas[a-z]* +(tran +)?([a-z_0-9]+).*/\2/Ip' "$F/measfail.txt" | sort -u | tr '\n' ' ')"
    fi
    if [ -s "$F/errors.txt" ]; then sed 's/^/FAIL: pex: ngspice: /' "$F/errors.txt"; fi
    python3 "$PEX/canon.py" "$W/pkg/columns.txt" "$F/wave_dec.csv.gz" "$W/func/wave.csv" || { echo "FAIL: pex: canon.py"; return 0; }
    cat "$D/func_measures.txt"
    # the local flow's own reducer and checker, in the container
    chmod -R a+rwX "$W/func" "$D" 2>/dev/null || true
    CW=pex/work/$TAG/$c/func; CD=pex/data/$TAG/$c
    sh "$BLOCK/container.sh" "FUNC_WORK=\$PWD/$CW FUNC_DATA=\$PWD/$CD python3 func_reduce.py || echo 'FAIL: pex: func_reduce.py'
        awk -f check-func.awk $CD/func_measures.txt $CD/func_reduce.txt || true" > "$W/reduce.out" 2>&1 || echo "FAIL: pex: the container step failed"
    grep -v '^\[INFO\] Final ' "$W/reduce.out" || true
    rm -f "$W/func/wave.npz"
    python3 "$PEX/compare.py" local "$REF_MEAS" "$REF_REDUCE" "$D/func_measures.txt" "$D/func_reduce.txt"
    echo "REPORT: pex: reference of the comparison: $REF_MEAS (sha256 $(sha256sum "$REF_MEAS" 2>/dev/null | cut -c1-16)), the local schematic record"
    echo "Measures: $D/func_measures.txt"
    echo "Waveforms: $W/func/wave.csv"
}

# several cases: every line carries its case
label() {
    if [ "$ncase" -gt 1 ]; then
        s=$(printf '%s' "$1" | tr '.' 'p')
        sed -E "s/^(PASS|FAIL|REPORT): /\1: [$1] /; s/^([A-Za-z][A-Za-z0-9_]*) = /\1__$s = /"
    else cat; fi
}

if [ "$WHERE" = local ]; then
    start_case() { start_local "$@"; }
    fetch_case() { fetch_local "$@"; }
fi

ncase=$(printf '%s\n' $CASES | wc -l)
[ "$ncase" -le "$MAX_JOBS" ] || { echo "FAIL: pex: $ncase cases, at most $MAX_JOBS ngspice at once on Mars"; exit 1; }
LOG=$PEX/work/$TAG/last.out
mkdir -p "$PEX/work/$TAG"
# status and clean judge nothing and must not touch a running call's log
case $MODE in status|clean) LOG=/dev/null ;; *) : > "$LOG" ;; esac

case $MODE in
    all|start|decim-check)
        [ -f "$PROBES" ] || { echo "FAIL: pex: no probe map $PROBES: copy probes_schematic.tsv to it and fill the third column (README.md)"; exit 1; }
        [ -s "$STDCELL" ] || { echo "FAIL: pex: no standard-cell SPICE at $STDCELL (make pdk)"; exit 1; } ;;
esac

case $MODE in
    start)
        for c in $CASES; do start_case "$c" 2>&1 | tee -a "$LOG"; done ;;
    status)
        [ "$WHERE" = local ] && { for c in $CASES; do echo "pex: $TAG $c: local, $(state_local "$c")"; done; exit 0; }
        for c in $CASES; do r=$(remote_of "$c"); echo "pex: $TAG $c: ${r:-no run recorded} $( [ -n "$r" ] && state_of "$r" | head -n 1)"; done ;;
    all|fetch|reduce)
        if [ "$MODE" = all ]; then for c in $CASES; do start_case "$c" 2>&1 | tee -a "$LOG"; done; fi
        grep -q '^FAIL' "$LOG" && exit 1
        for c in $CASES; do
            if [ "$MODE" != reduce ]; then
                rc=0; fetch_case "$c" > "$LOG.fetch" 2>&1 || rc=$?
                label "$c" < "$LOG.fetch" | tee -a "$LOG"
                [ "$rc" = 3 ] && exit 3
                [ "$rc" = 0 ] || continue
            fi
            reduce_case "$c" 2>&1 | label "$c" | tee -a "$LOG"
        done ;;
    clean)
        if [ "$WHERE" = local ]; then
            for c in $CASES; do
                if alive "$c"; then "$DOCKER_REAL" stop -t 5 "$(cname "$c")" >/dev/null 2>&1 || true; echo "STOPPED container $(cname "$c")"; fi
                [ -d "$(wdir "$c")/run" ] && rm -r "$(wdir "$c")/run"
                echo "CLEANED $(wdir "$c")/run"
            done
            exit 0
        fi
        for c in $CASES; do
            d=$MARS_BASE/$TAG/$c
            rssh "for j in $d/*/job.pid; do [ -f \"\$j\" ] && kill -0 \$(cat \"\$j\") 2>/dev/null && { echo RUNNING; exit 0; }; done; rm -r $d 2>/dev/null; rmdir $MARS_BASE/$TAG 2>/dev/null; echo CLEANED $d"
        done ;;
    decim-check)
        W=$PEX/work/decim_check
        mkdir -p "$W/func" "$W/data"
        python3 "$PEX/gen_tb.py" --dut schematic --probes "$PEX/probes_schematic.tsv" --case tt_27_3.3 \
            --pdk-root "$MARS_PDK" --stdcell "$STDCELL" --out "$W/pkg" >/dev/null
        . "$W/pkg/job.env"
        cp "$REF_MEAS" "$W/data/func_measures.txt"
        chmod -R a+rwX "$W" 2>/dev/null || true
        sh "$BLOCK/container.sh" "test -s work/func/wave.csv || { echo 'FAIL: decim-check: no local work/func/wave.csv (run analog-top PHASES=func)'; exit 0; }
            awk -v T_FINE1=$T_FINE1 -v T_FINE2=$T_FINE2 -f pex/decimate.awk work/func/wave.csv > pex/work/decim_check/func/wave.csv 2> pex/work/decim_check/decimate.txt
            cat pex/work/decim_check/decimate.txt
            echo \"decim_full_csv_bytes = \$(stat -c %s work/func/wave.csv)\"
            echo \"decim_csv_bytes = \$(stat -c %s pex/work/decim_check/func/wave.csv)\"
            echo \"decim_gz_bytes = \$(gzip -9 -c pex/work/decim_check/func/wave.csv | wc -c)\"
            FUNC_WORK=\$PWD/pex/work/decim_check/func FUNC_DATA=\$PWD/pex/work/decim_check/data python3 func_reduce.py > /dev/null || echo 'FAIL: decim-check: func_reduce.py'
            awk -f check-func.awk pex/work/decim_check/data/func_measures.txt pex/work/decim_check/data/func_reduce.txt | grep -E '^(PASS|FAIL)' | sed -E 's/^(PASS|FAIL): /\\1: decimated local record: /'
            python3 pex/compare.py decim data/func_measures.txt data/func_reduce.txt pex/work/decim_check/data/func_measures.txt pex/work/decim_check/data/func_reduce.txt" 2>&1 | grep -v '^\[INFO\] Final ' | tee -a "$LOG" ;;
    *) echo "usage: run_mars.sh [all|start|status|fetch|reduce|clean|decim-check]  (DUT= CASES= PROBES= TOP= TAG=)"; exit 2 ;;
esac

grep -q '^FAIL' "$LOG" && exit 1
exit 0
