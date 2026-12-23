#!/bin/sh
# cell-trannoise-pex on Mars: the one-cell VACASK transient noise with the
# EXTRACTED comparator (mixed_signal/cell_trannoise/pex: same ct.sh, benches,
# seeds and settings as ./scripts/sim.sh cell-trannoise-pex), simulated on
# Mars with its native ngspice-46 / VACASK (UH VPN), reduced and judged here
# in the pinned container (ct_reduce.py, check-ct.awk, pex/compare.py).
#
#   ./scripts/sim.sh cell-trannoise-pex-mars MODE=launch     send the package, start it detached (hours)
#   ./scripts/sim.sh cell-trannoise-pex-mars                 MODE=status: one line of progress
#   ./scripts/sim.sh cell-trannoise-pex-mars MODE=collect    fetch results.tar.gz, reduce, PASS / FAIL
#   ... MODE=stop     stop the job on Mars (its own process group only)
#   ... MODE=clean    delete this TAG's directories on Mars (not while it runs)
#
#   TAG    full (default)
#          smoke     SMOKE=1: NSEED=2 NREC_LO=8 NREC_HI=2 NSEED_G=1 NSEED_BAND=1
#                    NSEED_TOL=1 TWARM=5e-6; reduced into pex/work/mars/smoke/home,
#                    never into pex/sk
#          schcheck  SCH=1: the SCHEMATIC cell, noiseless steps only (models align
#                    ngspice); collect compares the translation and the aligned
#                    levels with the local schematic record
#   JOBS   parallel VACASK runs on Mars (10; at most 10 of its 12 threads)
#   LAYOUTS, NSEED, NREC_LO, NREC_HI, NSEED_G, NSEED_BAND, NSEED_TOL, TWARM, FMAX,
#   RELTOL, LOOSE_G, RELTOL_G as pex/run.sh; DISK_LIMIT_MB (8000) stops the run
#   WAIT=1 POLL=300   collect waits for the job instead of returning (exit 3)
#
# Sent: the bench scripts, tb_params.inc, Analog_top/analog_top.spice, the
# extracted comparator_d and the std-cell SPICE the local flow uses; nothing
# else. On Mars: $MARS_BASE/<TAG>/<stamp>/ (mars_job.sh). A raw file holds only
# the vectors the extraction reads and is deleted when its run is reduced.
# Back: results.tar.gz (r.csv per run, decks, translated netlists, console,
# two wave snippets for the figure), a few MB.
#
# collect puts the Mars results in a NEW pex/<layout>/work (an existing one
# that is not this Mars run's is renamed work.before-mars-<stamp>), so no
# locally cached run can enter the result.
set -eu

. "$(dirname -- "$0")/eda-common.sh"

BLOCK=$PROJECT_ROOT/mixed_signal/cell_trannoise
PEX=$BLOCK/pex
MODE=${1:-${MODE:-status}}
TAG=${TAG:-full}
[ "${SMOKE:-0}" = 1 ] && TAG=smoke
[ "${SCH:-0}" = 1 ] && TAG=schcheck
KIND=pex
case $TAG in
    smoke) : "${NSEED:=2}" "${NREC_LO:=8}" "${NREC_HI:=2}" "${NSEED_G:=1}" "${NSEED_BAND:=1}" "${NSEED_TOL:=1}" "${TWARM:=5e-6}" ;;
    schcheck) KIND=sch ;;
esac
TAG=$(printf '%s' "$TAG" | tr -c 'A-Za-z0-9_.-' '_')
LAYOUTS=${LAYOUTS:-sk}
JOBS=${JOBS:-10}
[ "$JOBS" -le 10 ] || { echo "FAIL: mars: JOBS=$JOBS, at most 10 (the machine is shared, 12 threads)"; exit 1; }
if [ "$KIND" = sch ]; then SIM_STEPS='models align ngspice'; else SIM_STEPS='models align ngspice kick sim'; fi
SETTINGS="NSEED=${NSEED:-12} NREC_LO=${NREC_LO:-48} NREC_HI=${NREC_HI:-16} NSEED_G=${NSEED_G:-4} NSEED_BAND=${NSEED_BAND:-4} NSEED_TOL=${NSEED_TOL:-4} TWARM=${TWARM:-150e-6} FMAX=${FMAX:-2e9} RELTOL=${RELTOL:-1e-6} LOOSE_G='${LOOSE_G:-ramp ff sw}' RELTOL_G=${RELTOL_G:-1e-5}"
STDCELL=$PDK_LIBS_ROOT/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/spice/gf180mcu_as_sc_mcu7t3v3.spice
SRC=$PROJECT_ROOT/mixed_signal/comparator/pex/build
REF=${REF:-$PROJECT_ROOT/runs/cell-trannoise/20261130T083549Z/metrics.json}    # schcheck: the schematic record

MARS_HOST=${MARS_HOST:?set MARS_HOST=user@host of the simulation server}
MARS_PDK=${MARS_PDK:?set MARS_PDK to the PDK root on the server}
MARS_BASE=${MARS_BASE:-/home/scratch/vikas/asic_rd/cell_trannoise_pex}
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
# MARS_SSH_OPTS: extra ssh / scp options, e.g. "-o BindAddress=<VPN address>" when the default route misses the VPN
rssh() { "$SSH" -i "$MARS_KEY" -o BatchMode=yes -o ConnectTimeout=30 ${MARS_SSH_OPTS:-} "$MARS_HOST" "$@" </dev/null 2>&1 | tr -d '\r' | quiet; }
rscp() { "$SCP" -q -i "$MARS_KEY" -o BatchMode=yes -o ConnectTimeout=30 ${MARS_SSH_OPTS:-} "$@" </dev/null 2>&1 | quiet; }

LW=$PEX/work/mars/$TAG
mkdir -p "$LW"
remote() {
    r=$(cat "$LW/remote" 2>/dev/null || true)
    case $r in "$MARS_BASE/$TAG"/*) printf '%s' "$r" ;; *) printf '' ;; esac
}
status_line() { rssh "bash $1/mars_job.sh status" | grep '^STATE' | tail -n 1; }

launch() {
    r=$(remote)
    if [ -n "$r" ] && [ "${FORCE:-0}" != 1 ]; then
        case $(status_line "$r") in "STATE running"*) echo "FAIL: mars: $TAG is already running in $r (MODE=status; MODE=stop stops it; FORCE=1 starts another)"; return 1 ;; esac
    fi
    [ -s "$STDCELL" ] || { echo "FAIL: mars: no standard-cell SPICE at $STDCELL (make pdk-libs)"; return 1; }
    [ -d "$LW/pkg" ] && rm -r "$LW/pkg"
    K=$LW/pkg; C=$K/mixed_signal/cell_trannoise
    mkdir -p "$C/pex" "$K/mixed_signal/Analog_top" "$K/stdcell"
    for f in ct.sh ct_align.py ct_bench.py ct_common.py ct_extract.py ct_kick.py ct_models.py ct_netlist.py gf180_vacask.py tb_params.inc; do
        cp "$BLOCK/$f" "$C/"
    done
    cp "$PEX/ct_pex.sh" "$C/pex/"
    cp "$PEX/mars_job.sh" "$K/"
    cp "$PROJECT_ROOT/mixed_signal/Analog_top/analog_top.spice" "$K/mixed_signal/Analog_top/"
    cp "$STDCELL" "$K/stdcell/"
    if [ "$KIND" = pex ]; then
        for L in $LAYOUTS; do
            [ -s "$SRC/$L/comparator_d_pex.spice" ] || { echo "FAIL: mars: no $SRC/$L/comparator_d_pex.spice (./scripts/sim.sh comparator-pex)"; return 1; }
            mkdir -p "$K/mixed_signal/comparator/pex/build/$L"
            cp "$SRC/$L/comparator_d_pex.spice" "$K/mixed_signal/comparator/pex/build/$L/"
            echo "pex_${L}_cmp_sent_sha256 = $(sha256sum "$SRC/$L/comparator_d_pex.spice" | cut -c1-16)"
        done
    fi
    {
        echo "export JOB_KIND=$KIND MARS_PDK=$MARS_PDK JOBS=$JOBS DISK_LIMIT_MB=${DISK_LIMIT_MB:-8000}"
        echo "export LAYOUTS='$LAYOUTS' STEPS='$SIM_STEPS'"
        echo "export $SETTINGS"
    } > "$K/job.env"
    printf '%s\n' "$SETTINGS" > "$LW/settings"
    tar czf "$LW/pkg.tar.gz" -C "$K" .
    stamp=$(date -u +%Y%m%dT%H%M%SZ)
    R=$MARS_BASE/$TAG/$stamp
    pre=$(rssh "mkdir -p $R && echo FREE \$(df -BG --output=avail $R | tail -n 1) BASE_MB \$(du -sm ${MARS_BASE%/*} | cut -f1) MINE \$(pgrep -u \$(id -u) -c -x 'vacask|ngspice')" | grep '^FREE' || true)
    [ -n "$pre" ] || { echo "FAIL: mars: no connection to Mars ($MARS_HOST; UH VPN up?)"; return 1; }
    set -- $pre
    echo "REPORT: mars: before the launch: $2 free on the scratch volume, ${MARS_BASE%/*} holds $4 MB, $6 simulators of this user running"
    if [ "$6" -gt 0 ] && [ "${FORCE:-0}" != 1 ]; then echo "FAIL: mars: $6 simulators of this user already running on Mars; not started (FORCE=1 overrides)"; return 1; fi
    rscp "$(lp "$LW/pkg.tar.gz")" "$MARS_HOST:$R/"
    ok=$(rssh "cd $R && tar xzf pkg.tar.gz && rm pkg.tar.gz && { nohup setsid nice -n 10 bash mars_job.sh run > job.out 2>&1 < /dev/null & } ; sleep 4; test -f job.pid && echo STARTED pid \$(cat job.pid)")
    case $ok in *STARTED*) ;; *) echo "FAIL: mars: the job did not start in $R: $ok"; return 1 ;; esac
    printf '%s\n' "$R" > "$LW/remote"
    echo "mars_sent_bytes = $(stat -c %s "$LW/pkg.tar.gz")"
    echo "REPORT: mars: $TAG started detached at $stamp in $R ($ok; pid file $R/job.pid), JOBS=$JOBS, steps '$SIM_STEPS', $SETTINGS"
    echo "PASS: mars: $TAG launched; MODE=status for progress, MODE=collect when it is done"
}

fetch() {
    r=$(remote)
    [ -n "$r" ] || { echo "FAIL: mars: no $TAG run recorded in $LW/remote (MODE=launch first)"; return 1; }
    waited=0
    while :; do
        s=$(status_line "$r")
        case $s in
            "STATE done"*) break ;;
            "STATE running"*)
                [ "${WAIT:-0}" = 1 ] || { echo "REPORT: mars: $TAG not finished: $s"; return 3; }
                sleep "${POLL:-300}"; waited=$((waited + ${POLL:-300})) ;;
            "STATE dead"*) echo "FAIL: mars: the job in $r is dead without a DONE marker: $s"; return 1 ;;
            *) echo "FAIL: mars: no answer from Mars ($MARS_HOST; UH VPN up?); the job is detached, collect again"; return 1 ;;
        esac
    done
    echo "REPORT: mars: $s"
    F=$LW/fetched
    [ -d "$F" ] && rm -r "$F"
    mkdir -p "$F"
    rscp "$MARS_HOST:$r/results.tar.gz" "$(lp "$F/")"
    [ -s "$F/results.tar.gz" ] || { echo "FAIL: mars: results.tar.gz not fetched from $r"; return 1; }
    tar xzf "$F/results.tar.gz" -C "$F"
    echo "mars_fetched_bytes = $(stat -c %s "$F/results.tar.gz")"
    rm "$F/results.tar.gz"
}

m() { sed -n "s/^$1 = //p" "$LW/fetched/manifest.txt" | tail -n 1; }

facts() {
    F=$LW/fetched
    awk '$1 != "sha256" && $2 == "=" && $3 ~ /^[0-9.]+$/ && NF == 3 { print "mars_" $1 " = " $3 }' "$F/manifest.txt"
    echo "REPORT: mars: run on $(m host), $(m ngspice), VACASK '$(m vacask)', python $(m python), JOBS $(m jobs), wall $(m wall_s) s, exit status $(m exit_status); peak of the run directory $(( $(m peak_bytes) / 1048576 )) MB, largest raw file $(( $(m raw_max_bytes) / 1048576 )) MB, $(m raw_left_deleted) raw files left at the end (deleted); PDK models sha256 $(m pdk_models_sha256), std cells $(m stdcell_sha256); directory $(m run_dir)"
}

collect_pex() {
    F=$LW/fetched
    [ -s "$F/manifest.txt" ] && [ -s "$F/console.txt" ] || { echo "FAIL: mars: nothing fetched in $F"; return 1; }
    facts
    if [ "$TAG" = full ]; then OUT=$PEX; cmpflag=1; else OUT=$LW/home; cmpflag=0; fi
    r=$(remote)
    for L in $LAYOUTS; do
        [ -d "$F/$L/work" ] || { echo "FAIL: mars: $L: no results for this layout in the fetched set"; return 1; }
        # the netlist Mars simulated must be the one comparator-pex has here now
        a=$(sha256sum "$F/$L/data/comparator_d_pex.spice" | cut -c1-16)
        b=$(sha256sum "$SRC/$L/comparator_d_pex.spice" | cut -c1-16)
        [ "$a" = "$b" ] || { echo "FAIL: mars: $L: Mars simulated comparator_d_pex.spice $a, comparator/pex/build/$L holds $b now: launch again"; return 1; }
        H=$OUT/$L
        mkdir -p "$H/data" "$H/assets"
        if [ -d "$H/work" ] && [ "$(cat "$H/work/MARS_RUN" 2>/dev/null)" != "$r" ]; then
            old=$H/work.before-mars-$(basename -- "$r")
            mv "$H/work" "$old"
            echo "REPORT: mars: $L: the local cache that was in $H/work is now $old (not read)"
        fi
        [ -d "$H/work" ] && rm -r "$H/work"
        cp -r "$F/$L/work" "$H/work"
        printf '%s\n' "$r" > "$H/work/MARS_RUN"
        cp "$F/$L/data/comparator_d_pex.spice" "$H/data/"
    done
    cat "$F/console.txt"
    chmod -R a+rwX "$PEX" 2>/dev/null || true
    # reduce + judge (+ compare for the full run) in the pinned container, from the Mars r.csv only
    env_line="LAYOUTS='$LAYOUTS' STEPS=reduce CT_COMPARE=$cmpflag CT_PEX_OUT=/foss/designs/${OUT#"$PROJECT_ROOT"/} $(cat "$LW/settings")"
    sh "$BLOCK/container.sh" "$env_line bash pex/ct_pex.sh" 2>&1 | grep -v -E '^\[INFO\] Final |_wall_min = ' || true
}

collect_sch() {
    F=$LW/fetched
    [ -s "$F/manifest.txt" ] && [ -s "$F/console.txt" ] || { echo "FAIL: mars: nothing fetched in $F"; return 1; }
    facts
    sed -E 's/^(ct_[a-z0-9_]+) = /mars_sch_\1 = /; s/^(PASS|FAIL|REPORT): /\1: mars schematic cell: /' "$F/console.txt"
    # the translation: byte-identical to the local schematic record's (models.inc
    # names the PDK file it was converted from in its header: that path is mapped)
    for f in models.inc net_drawn.inc net_all.inc; do
        a=$(sed "s#$MARS_PDK/#/foss/pdks/#g" "$F/sch/work/$f" 2>/dev/null | sha256sum | cut -c1-16)
        b=$(sha256sum "$BLOCK/work/$f" 2>/dev/null | cut -c1-16)
        if [ -s "$F/sch/work/$f" ] && [ "$a" = "$b" ]; then echo "PASS: mars: $f translated on Mars is byte-identical to the local record's ($a)"
        else echo "FAIL: mars: $f differs: Mars ${a:-none}, local ${b:-none}"; fi
    done
    # the noiseless VACASK decision (default reltol, maxstep 0.2 ns): Mars' build against
    # the container's, the schematic record. Tolerance 0.002 LSB (assumed: 1 % of the
    # 0.25 LSB noise share) = 0.1 ns of the 50 ns count.
    for k in ct_align_c16_td_nominal_ns ct_align_c240_td_nominal_ns ct_align_c16_pos ct_align_c240_pos; do
        tol=0.002; case $k in *_ns) tol=0.1 ;; esac
        a=$(sed -n "s/^$k = //p" "$F/console.txt" | tail -n 1)
        b=$(sed -n "s/^ *\"$k\": \([-0-9.eE+]*\),*$/\1/p" "$REF" | tail -n 1)
        awk -v k="$k" -v a="$a" -v b="$b" -v tol="$tol" 'BEGIN {
            if (a == "" || b == "") { printf "FAIL: mars: %s: Mars \"%s\", local record \"%s\"\n", k, a, b; exit }
            d = a - b; if (d < 0) d = -d
            printf "%s: mars: %s Mars %s, local record %s (difference %.4g, tolerance %s)\n", (d <= tol ? "PASS" : "FAIL"), k, a, b, d, tol }'
    done
    echo "REPORT: mars: local reference $REF"
}

LOG=$LW/last.out
case $MODE in
    launch) launch 2>&1 | tee "$LOG" ;;
    status)
        r=$(remote)
        [ -n "$r" ] || { echo "mars: $TAG: no run recorded (MODE=launch)"; exit 0; }
        s=$(status_line "$r")
        echo "mars: $TAG: $r: ${s:-no answer from Mars (UH VPN up?)}"
        exit 0 ;;
    collect)
        rc=0; fetch > "$LOG" 2>&1 || rc=$?
        cat "$LOG"
        [ "$rc" = 0 ] || exit "$rc"
        if [ "$KIND" = sch ]; then collect_sch 2>&1 | tee -a "$LOG"; else collect_pex 2>&1 | tee -a "$LOG"; fi ;;
    reduce)    # what was fetched, again (no connection)
        : > "$LOG"
        if [ "$KIND" = sch ]; then collect_sch 2>&1 | tee -a "$LOG"; else collect_pex 2>&1 | tee -a "$LOG"; fi ;;
    stop)
        r=$(remote)
        [ -n "$r" ] || { echo "mars: $TAG: no run recorded"; exit 0; }
        rssh "cd $r && p=\$(cat job.pid) && kill -0 \$p 2>/dev/null && { kill -TERM -- -\$p; sleep 3; kill -KILL -- -\$p 2>/dev/null; }; find $r -name '*.raw' -delete; echo STOPPED $r"
        exit 0 ;;
    clean)
        rssh "for j in $MARS_BASE/$TAG/*/job.pid; do [ -f \"\$j\" ] && [ ! -f \"\${j%job.pid}DONE\" ] && kill -0 \$(cat \"\$j\") 2>/dev/null && { echo RUNNING \$j: not cleaned; exit 0; }; done; [ -d $MARS_BASE/$TAG ] && rm -r $MARS_BASE/$TAG; rmdir $MARS_BASE 2>/dev/null; echo CLEANED $MARS_BASE/$TAG"
        rm -f "$LW/remote"
        exit 0 ;;
    *) echo "usage: run-cell-trannoise-pex-mars.sh [launch|status|collect|reduce|stop|clean]  (TAG= SMOKE=1 SCH=1 JOBS=)"; exit 2 ;;
esac

grep -q '^FAIL' "$LOG" && exit 1
exit 0
