#!/bin/bash
# The host wrapper of run_old_ic_source.sh (sim.sh -> run.sh) was stopped by Claude Code's
# memory-pressure reaper at ~17:30Z on 2026-11-13; its container (docker client pid 1892294,
# PHASES = the default nine, JOBS=4, old tree, image f6eeac7d) kept running and writes
# its console to /tmp/tmp.Z6KyZ4OvBJ/console.log (run.sh's NO_RECORD temp dir).
# This script waits for that container and then does what run.sh + sim.sh would have done:
# status from FAIL lines, the old tree's summarize-metrics.awk over console + extra lines,
# into the run directory sim.sh had created (runs/ic-source/20261113T163345Z), and `latest`.
set -u
OLD=/root/asic_rd_pdk792
PID=1892294
TMP=/tmp/tmp.Z6KyZ4OvBJ
STAMP=20261113T163345Z
RUN=$OLD/runs/ic-source/$STAMP
OUT=/root/github/asic_rd/mixed_signal/block_report/studies/pdk_compare/data/old_ic_source_run.txt
echo "wrapper stopped by the memory-pressure reaper; container pid $PID left running; finish_old_ic_source.sh waiting $(date -u +%Y%m%dT%H%M%SZ)" >> $OUT
while kill -0 $PID 2>/dev/null; do sleep 60; done
status=0
grep -q '^FAIL:' $TMP/console.log && status=1
BLOCK_DIR=$OLD/mixed_signal/ic_source
{
    printf '%s\n' "Netlist: $BLOCK_DIR/ic_source.spice"
    printf '%s\n' "Sizing: $BLOCK_DIR/data/sizing.json"
    for f in "$BLOCK_DIR"/assets/*.png; do [ -e "$f" ] && printf '%s\n' "Figure: $f"; done
} > $RUN/extra-metrics.txt
cp $TMP/console.log $RUN/console.block.log
awk -v target=ic-source -v stamp=$STAMP -v status=$status -v corner=typical_27c \
    -f $OLD/scripts/summarize-metrics.awk $TMP/console.log $RUN/extra-metrics.txt > $RUN/metrics.json
ln -sfn $STAMP $OLD/runs/ic-source/latest
{
  echo "end $(date -u +%Y%m%dT%H%M%SZ) exit=$status (container finished; record finalised by finish_old_ic_source.sh)"
  echo "run $RUN"
} >> $OUT
