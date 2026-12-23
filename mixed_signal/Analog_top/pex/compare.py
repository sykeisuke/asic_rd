#!/usr/bin/env python3
"""compare.py -- one record against a reference record, name by name.

    python3 compare.py <label> <ref measures> <ref reduce> <new measures> <new reduce>

Files are `name = value`. For the ngspice measures and for the reducer's
scalars separately: how many names are in both, how many values are equal
as numbers (the text ngspice printed, 6 digits), the largest relative
difference of the rest, the largest difference of an event time in ps; then
the codes. Prints `name = value` and REPORT: lines; judges nothing (the gates
are ../check-func.awk's). Standard library only.
"""
import math
import sys


def load(path):
    d = {}
    try:
        for line in open(path):
            p = line.split()
            if len(p) >= 3 and p[1] == "=":
                try:
                    d[p[0]] = float(p[2])
                except ValueError:
                    pass
    except OSError:
        pass
    return d


def block(label, tag, ref, new):
    both = [k for k in ref if k in new]
    same, diffs, tdiff = 0, [], []
    for k in both:
        a, b = ref[k], new[k]
        if a == b or (math.isnan(a) and math.isnan(b)):
            same += 1
            continue
        if math.isnan(a) or math.isnan(b):
            diffs.append((float("inf"), k, a, b))
            continue
        diffs.append((abs(a - b) / max(abs(a), abs(b)), k, a, b))
        if k.startswith(("t_", "seq_t", "seq_n1", "seq_a1", "seq_s")) and abs(a) > 1e-9:
            tdiff.append((abs(a - b), k))
    diffs.sort(reverse=True)
    print("cmp_%s_%s_common = %d" % (label, tag, len(both)))
    print("cmp_%s_%s_identical = %d" % (label, tag, same))
    print("cmp_%s_%s_max_rel_diff = %.3g" % (label, tag, diffs[0][0] if diffs else 0))
    only_ref = sorted(k for k in ref if k not in new)
    only_new = sorted(k for k in new if k not in ref)
    s = "REPORT: pex vs %s, %s: %d names in both, %d equal, %d differ" % (label, tag, len(both), same, len(diffs))
    if diffs:
        s += "; largest relative differences: " + ", ".join(
            "%s %.6g -> %.6g (%.2g)" % (k, a, b, r) for r, k, a, b in diffs[:6])
    if tdiff:
        tdiff.sort(reverse=True)
        s += "; largest event-time difference %.3f ps (%s)" % (tdiff[0][0] * 1e12, tdiff[0][1])
        print("cmp_%s_%s_max_time_diff_ps = %.4g" % (label, tag, tdiff[0][0] * 1e12))
    print(s)
    if only_ref or only_new:
        print("REPORT: pex vs %s, %s: only in the reference (%d): %s; only in this run (%d): %s" % (
            label, tag, len(only_ref), " ".join(only_ref[:40]) or "-", len(only_new), " ".join(only_new[:40]) or "-"))


def main(label, rm, rr, nm, nr):
    ref_m, new_m = load(rm), load(nm)
    if not ref_m:
        print("REPORT: pex vs %s: no reference measures at %s, nothing compared" % (label, rm))
        return 0
    block(label, "measures", ref_m, new_m)
    block(label, "reduce", load(rr), load(nr))
    codes = lambda d: " / ".join("%g" % d.get("code%d" % k, float("nan")) for k in range(4))
    print("REPORT: pex vs %s: codes %s, reference %s; comparator delay %s ns, reference %s ns" % (
        label, codes(new_m), codes(ref_m),
        " / ".join("%.3f" % (new_m.get("cmp_delay%d" % k, float("nan")) * 1e9) for k in range(4)),
        " / ".join("%.3f" % (ref_m.get("cmp_delay%d" % k, float("nan")) * 1e9) for k in range(4))))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:6]))
