#!/bin/bash
# run_stim.sh -- the tests of the reference between samples: the post-layout
# bench (run_mars.sh WHERE=local) with other inputs and at the other slow
# cases, reduced to one record by stim_summary.py.
#
#   ./scripts/sim.sh analog-top-pex-stim                  all of stim_jobs.tsv
#   ./scripts/sim.sh analog-top-pex-stim PHASE=collect    start nothing: wait for
#                                                         what runs, reduce, judge
#   ./scripts/sim.sh analog-top-pex-stim PHASE=summary    judge what was reduced
#   ONLY='A B'     the tests to run (first column of stim_jobs.tsv); the
#                  summary always reads every job that has data
#   JOBS=12        ngspice containers at the same time (one thread each)
#
# A job that has data (data/<TAG>/<case>/func_measures.txt) is not run again;
# FORCE=1 runs it again. Details: README.md, "Input variants".
set -u

PEX=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$PEX/../../../scripts/eda-common.sh"
set +e      # a run whose gates FAIL must not end this script: every job is collected
PROJECT_ROOT=$(CDPATH= cd -- "$PEX/../../.." && pwd)
PHASE=${PHASE:-all}
JOBS=${JOBS:-12}
ONLY=${ONLY:-}
LIST=$PEX/stim_jobs.tsv
OUT=$PEX/work/stim
mkdir -p "$OUT"

tag_of() {  # <tag> <stim>: the TAG run_mars.sh ends up with
    if [ "$2" = base ]; then printf '%s' "$1"; else printf '%s__%s' "$1" "$(printf '%s' "$2" | tr -c 'A-Za-z0-9_.-' '_')"; fi
}
wanted() { [ -z "$ONLY" ] && return 0; for o in $ONLY; do [ "$o" = "$1" ] && return 0; done; return 1; }
running() { "$DOCKER_REAL" ps -q -f 'name=^atop_pex_' 2>/dev/null | wc -l; }
call() {  # <mode> <dut> <probes> <tag> <stim> <case>
    DUT=$2 PROBES=$3 TAG=$4 STIM=$5 CASES=$6 WHERE=local MODE=$1 POLL=${POLL:-60} bash "$PEX/run_mars.sh" "$1"
}

if [ "$PHASE" = all ]; then
    while read -r test dut probes tag stim case; do
        case $test in ''|'#'*) continue ;; esac
        wanted "$test" || continue
        T=$(tag_of "$tag" "$stim")
        if { [ -s "$PEX/data/$T/$case/func_measures.txt" ] || [ -f "$PEX/work/$T/$case/run/DONE" ]; } && [ "${FORCE:-0}" != 1 ]; then
            echo "stim: $test $stim $case: has data or a finished run ($T), not run again"; continue
        fi
        while [ "$(running)" -ge "$JOBS" ]; do sleep 30; done
        call start "$dut" "$probes" "$tag" "$stim" "$case" < /dev/null
    done < "$LIST"
fi

if [ "$PHASE" != summary ]; then
    while read -r test dut probes tag stim case; do
        case $test in ''|'#'*) continue ;; esac
        wanted "$test" || continue
        T=$(tag_of "$tag" "$stim")
        [ -d "$PEX/work/$T/$case/run" ] || continue
        # a run already reduced (its data newer than its DONE marker) is not
        # reduced again: a lost wrapper is resumed with PHASE=collect
        if [ -s "$OUT/$T.$case.out" ] && [ "$PEX/data/$T/$case/func_measures.txt" -nt "$PEX/work/$T/$case/run/DONE" ]; then :
        else call fetch "$dut" "$probes" "$tag" "$stim" "$case" < /dev/null > "$OUT/$T.$case.out" 2>&1
        fi
        # the run's own lines stay in its file; the record gets the run facts,
        # and, for the bench's own input, the gates of check-func.awk
        if [ "$stim" = base ]; then
            grep -E '^(PASS|FAIL): ' "$OUT/$T.$case.out" | sed -E "s/^(PASS|FAIL): /\1: [$test $tag $case] /"
        else
            grep -E '^FAIL: pex' "$OUT/$T.$case.out" | sed -E "s/^FAIL: /FAIL: [$test $stim $case] /"
            echo "REPORT: [$test $stim $case] gates of check-func.awk (written for the bench's own input, not judged here): $(grep -c '^PASS: ' "$OUT/$T.$case.out") PASS, $(grep -c '^FAIL: ' "$OUT/$T.$case.out") FAIL: $(sed -n 's/^FAIL: \([a-z_0-9 ]*\):.*/\1/p' "$OUT/$T.$case.out" | tr '\n' ' ')"
        fi
        grep -E '^REPORT: pex (bench: (DUT|INPUT)|run LOCAL)' "$OUT/$T.$case.out" | sed -E "s/^REPORT: /REPORT: [$test $stim $case] /"
    done < "$LIST"
fi

python3 "$PEX/stim_summary.py" "$LIST" "$PEX/data" "$PEX/work"
