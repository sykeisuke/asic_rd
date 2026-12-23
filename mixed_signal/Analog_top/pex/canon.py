#!/usr/bin/env python3
"""canon.py -- give the fetched waveform CSV the header ../func_reduce.py reads.

    python3 canon.py <columns.txt> <wave_dec.csv[.gz]> <wave.csv>

The DUT's own net names (probe map) are in the fetched header; columns.txt
(gen_tb.py) has the bench's name of every column, in order. The header is
replaced by those names; an optional probe the DUT does not have (`# dropped`
lines) gets a column of nan, so the reducer runs unchanged and reports nan.
Standard library only (runs on the host).
"""
import gzip
import sys


def main(cols_path, src, dst):
    cols, dropped = [], []
    for line in open(cols_path):
        s = line.strip()
        if s.startswith("# dropped "):
            dropped.append(s.split()[2])
        elif s and not s.startswith("#"):
            cols.append(s)
    op = gzip.open if src.endswith(".gz") else open
    n = 0
    pad = "".join(" nan" for _ in dropped)
    with op(src, "rt") as f, open(dst, "w", newline="\n") as g:
        head = f.readline().split()
        if len(head) != len(cols):
            sys.exit("FAIL: canon: %d columns in %s, %d names in %s" % (len(head), src, len(cols), cols_path))
        g.write(" ".join(cols + dropped) + "\n")
        for line in f:
            g.write(line.rstrip("\n") + pad + "\n")
            n += 1
    print("wave_rows = %d" % n)
    print("wave_columns = %d" % (len(cols) + len(dropped)))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
