#!/bin/bash
# ic-source PVT + MC under the OLD PDK (open_pdks f6eeac7d), in the old-tree copy
# /root/asic_rd_pdk792, exactly as /root/pdk_diff_792ef670/paired.sh ran its old side
# (plain docker: the image's own /foss/pdks = f6eeac7d, PDK_LIBS_ROOT=/root/pdks),
# with the new tree's default phases (size schematic op loop noise pvt mc plot check).
# The old tree's ic_source/data is copied to pdk_compare/data/old_tree_ic_source_data_before/
# first (the run overwrites it). Writes pdk_compare/data/old_ic_source_run.txt.
# Run: wsl -d UbuntuRestored -- bash -lc 'tr -d "\r" < .../scripts/run_old_ic_source.sh | bash'
set -u
OLD=/root/asic_rd_pdk792
HERE=/root/github/asic_rd/mixed_signal/block_report/studies/pdk_compare
OUT=$HERE/data/old_ic_source_run.txt
mkdir -p $HERE/data/old_tree_ic_source_data_before
cp -p $OLD/mixed_signal/ic_source/data/* $HERE/data/old_tree_ic_source_data_before/
{
  echo "start $(date -u +%Y%m%dT%H%M%SZ)"
  echo "docker $(PATH=/usr/local/bin:/usr/bin:/bin command -v docker)"
  echo "old tree $(grep -o "PDK_COMMIT='[0-9a-f]*'" $OLD/scripts/eda-common.sh)"
  echo "old tree has docker-pdk.sh: $(test -f $OLD/scripts/docker-pdk.sh && echo yes || echo no)"
  echo "PDK_LIBS_ROOT /root/pdks SOURCES: $(cat /root/pdks/gf180mcuD/SOURCES)"
} > $OUT
s=$(date +%s); st=0
(cd $OLD && env -u PDK_LIBS_ROOT PDK_LIBS_ROOT=/root/pdks PATH=/usr/local/bin:/usr/bin:/bin JOBS=4 ./scripts/sim.sh ic-source) >/dev/null 2>&1 || st=$?
{
  echo "end $(date -u +%Y%m%dT%H%M%SZ) exit=$st $(( $(date +%s) - s ))s"
  echo "run /root/asic_rd_pdk792/runs/ic-source/$(readlink $OLD/runs/ic-source/latest)"
} >> $OUT
