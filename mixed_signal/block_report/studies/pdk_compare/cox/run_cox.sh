#!/bin/bash
# Re-run of /root/pdk_diff_792ef670/coxtest plus the poly resistors under both PDK commits,
# in the pinned image with plain docker (the image's /foss/pdks = f6eeac7d; the new
# 792ef670 install mounted read-only at /newpdk). Writes ../data/coxtest.txt (RESULT lines).
# Run: wsl -d UbuntuRestored -- bash -lc 'tr -d "\r" < .../cox/run_cox.sh | bash'
set -eu
HERE=/root/github/asic_rd/mixed_signal/block_report/studies/pdk_compare/cox
IMG='docker.io/hpretl/iic-osic-tools:2026.07@sha256:5d6adf1f437cd0f2f8f8614488ec3c247ba8c768f4663a25d5e997b30ccb13b0'
NEWPDK=$(readlink -f /root/github/asic_rd/.eda-tools/pdk/gf180mcuD)
W=$HERE/work
mkdir -p $W; chmod a+rwx $W
printf 'set num_threads=1\n' > $W/.spiceinit
tr -d '\r' < $HERE/cox_cj.sp | sed 's#@PDK@#/foss/pdks/gf180mcuD#' > $W/cox_cj.sp
for tag in old new; do
  if [ $tag = old ]; then p=/foss/pdks/gf180mcuD; else p=/newpdk; fi
  tr -d '\r' < $HERE/res_cap.sp | sed "s#@PDK@#$p#; s#@TAG@#$tag#" > $W/res_$tag.sp
done
chmod a+rw $W/*
/usr/bin/docker run --rm --entrypoint /bin/bash -e SPICE_USERINIT_DIR=/w \
  -v $W:/w -v $NEWPDK:/newpdk:ro "$IMG" -lc '
  cd /w
  echo "image PDK: $(cat /foss/pdks/gf180mcuD/SOURCES)"; echo "newpdk: $(cat /newpdk/SOURCES)"
  echo "old fox_sub: $(grep -A1 -m1 "model fox_sub" /foss/pdks/gf180mcuD/libs.tech/ngspice/sm141064.ngspice | tr "\n" " ")"
  echo "new fox_sub: $(grep -m1 "model fox_sub" /newpdk/libs.tech/ngspice/sm141064.ngspice)"
  echo "ngspice: $(ngspice -v 2>/dev/null | grep -m1 -i ngspice)"
  echo "== cox_cj"; ngspice -b cox_cj.sp 2>&1 | grep "^RESULT"
  for t in old new; do echo "== res $t"; ngspice -b res_$t.sp 2>&1 | grep "^RESULT"; done
' > $HERE/../data/coxtest.txt 2>&1
cat $HERE/../data/coxtest.txt
