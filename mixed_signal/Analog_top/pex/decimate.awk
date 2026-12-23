# decimate.awk -- thin ngspice's wrdata stream (one time column, header line)
# to what the reducer and the plots need. Reads the stream once; on Mars it
# reads the FIFO ngspice writes, so the full-resolution CSV never exists.
#
#   awk -v T_FINE1=<s> -v T_FINE2=<s> [-v DT_PRE=20e-9 -v DT_CONV=2e-9 -v DV=0.02]
#       -f decimate.awk wave.csv > wave_dec.csv
#
# A row is kept when
#   - it is the first or the last row, or
#   - its time is inside [T_FINE1, T_FINE2] (acq, the four samples, the
#     connection, the ramp release: full resolution), or
#   - DT_PRE (before T_FINE1: power-up) or DT_CONV (after T_FINE2: the ramp;
#     the bench's own step ceiling is 2 ns) has passed since the last kept row, or
#   - a voltage moved more than DV from its value in the last kept row: every
#     edge and every glitch of dout / q / the controls survives; then the row
#     before it is kept too, so an edge is not smeared backwards.
# The count clock (an ideal source, 5000 edges) and the currents do not
# trigger the DV rule. The measures are NOT affected: ngspice takes them from
# its own full-resolution vectors.
BEGIN {
    if (DT_PRE == "") DT_PRE = 20e-9
    if (DT_CONV == "") DT_CONV = 2e-9
    if (DV == "") DV = 0.02
    nk = 0; nin = 0; pend = ""
}
NR == 1 {
    print
    nc = 0
    for (i = 2; i <= NF; i++) {
        n = tolower($i)
        if (n ~ /cnt_clk/ || n ~ /^i\(/ || n ~ /#branch/ || n ~ /^@/) continue
        col[++nc] = i
    }
    next
}
{
    nin++
    t = $1 + 0
    keep = (nk == 0) || (t >= T_FINE1 && t <= T_FINE2) || (t - tk >= (t < T_FINE1 ? DT_PRE : DT_CONV))
    jump = 0
    if (!keep) for (j = 1; j <= nc; j++) { d = $(col[j]) - last[j]; if (d > DV || d < -DV) { keep = 1; jump = 1; break } }
    if (keep) {
        if (jump && pend != "") { print pend; nk++ }
        print; nk++
        for (j = 1; j <= nc; j++) last[j] = $(col[j])
        tk = t; pend = ""
    } else pend = $0
}
END {
    if (pend != "") { print pend; nk++ }
    printf "rows_in = %d\nrows_kept = %d\n", nin, nk > "/dev/stderr"
}
