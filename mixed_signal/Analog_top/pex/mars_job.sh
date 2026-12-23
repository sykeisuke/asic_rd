#!/bin/bash
# mars_job.sh -- runs ON MARS, in the run directory run_mars.sh unpacked there
# (started detached with nohup; an ssh drop does not stop it).
#
#   bash mars_job.sh
#
# In:  tb_pex.spice dut.spice stdcell.spice tb_params.inc tb_measure.inc
#      .spiceinit (one thread) job.env decimate.awk
# Out: measures.txt   `name = value`, the format of ../data/func_measures.txt
#      measfail.txt   measures that were not taken
#      errors.txt     simulator errors (first three)
#      wave_dec.csv.gz  the decimated waveforms (decimate.awk on a FIFO: the
#                     full-resolution CSV is never written to disk)
#      manifest.txt   host, ngspice, exit status, wall time, peak memory, sizes
#      results.tar    the five files above: the ONLY thing fetched
#      DONE           written last
# ngspice.out stays here (cut to its first and last 2000 lines if over 5 MB).
set -u
cd "$(dirname "$0")" || exit 1
rm -f DONE results.tar wave.csv wave_dec.csv wave_dec.csv.gz measures.txt manifest.txt
echo $$ > job.pid
# on Mars the tools come from eda-env.sh; in the pinned container (WHERE=local
# of run_mars.sh, PEX_WHERE=local) they are on the PATH already
[ -f "$HOME/Tools/eda-env.sh" ] && source "$HOME/Tools/eda-env.sh"
. ./job.env

mkfifo wave.csv
awk -v T_FINE1="$T_FINE1" -v T_FINE2="$T_FINE2" -f decimate.awk wave.csv > wave_dec.csv 2> decimate.txt &
apid=$!

t0=$(date +%s)
st=0
if [ -x /usr/bin/time ]; then
    /usr/bin/time -v -o time.txt nice -n 10 ngspice -b tb_pex.spice > ngspice.out 2>&1 || st=$?
else
    # no GNU time (the container): the same two figures from getrusage
    python3 -c 'import resource, subprocess, sys
st = subprocess.call(["nice", "-n", "10", "ngspice", "-b", "tb_pex.spice"], stdout=open("ngspice.out", "w"), stderr=subprocess.STDOUT)
r = resource.getrusage(resource.RUSAGE_CHILDREN)
open("time.txt", "w").write("User time (seconds): %.2f\nMaximum resident set size (kbytes): %d\n" % (r.ru_utime, r.ru_maxrss))
sys.exit(st)' || st=$?
fi
t1=$(date +%s)
# if ngspice never opened the FIFO the decimator still waits for a writer
timeout 5 bash -c ': > wave.csv' 2>/dev/null
wait "$apid"
rm -f wave.csv

# the same extraction as ../func.sh
awk '/^[a-z_][a-z_0-9]* +=/ { v = $3; sub(/^\+/, "", v); print $1 " = " v }' ngspice.out > measures.txt
awk 'tolower($0) ~ /meas/ && tolower($0) ~ /(error|fail)/ { print }' ngspice.out | sort -u | head -20 > measfail.txt
awk 'tolower($0) ~ /(^| )(error|fatal)|undefined parameter|cannot compute|timestep too small/ \
     && tolower($0) !~ /meas/ { print }' ngspice.out | head -3 > errors.txt

out_bytes=$(stat -c %s ngspice.out)
if [ "$out_bytes" -gt 5000000 ]; then
    { head -n 2000 ngspice.out; echo "... cut by mars_job.sh ($out_bytes bytes) ..."; tail -n 2000 ngspice.out; } > ngspice.cut
    mv ngspice.cut ngspice.out
fi
dec_bytes=$(stat -c %s wave_dec.csv)
gzip -9 -f wave_dec.csv
{
    echo "where = ${PEX_WHERE:-mars}"
    echo "host = $(hostname)"
    echo "ngspice = $(ngspice -v 2>/dev/null | grep -m1 -o 'ngspice-[0-9]*')"
    echo "pdk = ${PEX_PDK_NOTE:-$(readlink -f "$HOME/pdk/gf180mcuD")}"
    echo "run_dir = $PWD"
    echo "ngspice_status = $st"
    echo "wall_s = $((t1 - t0))"
    echo "maxrss_kb = $(awk '/Maximum resident set size/ { print $NF }' time.txt)"
    echo "user_s = $(awk '/User time/ { print $NF }' time.txt)"
    cat decimate.txt
    echo "n_measures = $(wc -l < measures.txt)"
    echo "ngspice_out_bytes = $out_bytes"
    echo "wave_dec_csv_bytes = $dec_bytes"
    echo "wave_dec_gz_bytes = $(stat -c %s wave_dec.csv.gz)"
} > manifest.txt
tar cf results.tar measures.txt measfail.txt errors.txt manifest.txt wave_dec.csv.gz
rm -f wave_dec.csv.gz time.txt decimate.txt job.pid
echo "run_dir_bytes = $(du -sb . | cut -f1)" > left.txt
date -u +%Y%m%dT%H%M%SZ > DONE
