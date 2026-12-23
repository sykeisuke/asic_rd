#!/usr/bin/env python3
"""stim_summary.py -- one record of the input-variant runs of run_stim.sh.

    python3 stim_summary.py stim_jobs.tsv <pex/data> <pex/work>

Reads data/<TAG>/<case>/func_measures.txt of every job (ngspice's measures of
the bench, nothing re-simulated) and prints scalars, one PASS: / FAIL: line per
test and REPORT: lines. Per cell k of a run:

    err_k  = (vramp at the plate's crossing - the input the cell was given) / LSB
             (the bench's bps_err: the input-referred plate error)
    low_k  = VREF at the decision minus VREF at the clock edge TS_k, mV

  A  four equal, steady inputs: spread of err over the four cells <= 0.25 LSB
     at every level (the bench's plate-spread limit, nothing moving).
  B  one input step: err of cells 1..3 (30 / 80 / 130 ns after the step) minus
     the same cell's err with that level steady (test A). Reported.
  C  10 MHz sine: the sampled values (vramp at the crossing) of the 16 points
     against the best-fit 10 MHz sine (offset, amplitude, phase free: gain and
     a constant sampling delay are not errors); residual peak to peak
     <= 0.25 LSB. Also reported with one offset per cell (pedestal calibration).
  D  the bench's own input at the other slow cells: the bench's own gate,
     spread of err <= 0.25 LSB.
"""
import math
import os
import re
import sys

LIMIT = 0.25
BASE = ("analog_top_pex_corners", "ss_85_3.0")      # the failing record, bench's own input
LEVELS = [16.5, 80.5, 160.5, 240.5]
F_SINE = 10e6


def tag_of(tag, stim):
    return tag if stim == "base" else tag + "__" + re.sub(r"[^A-Za-z0-9_.-]", "_", stim)


def load(data, tag, case):
    path = os.path.join(data, tag, case, "func_measures.txt")
    if not os.path.isfile(path):
        return None
    m = {}
    for line in open(path):
        f = line.split()
        if len(f) == 3 and f[1] == "=":
            try:
                m[f[0]] = float(f[2])
            except ValueError:
                pass
    need = ["p_lsb"] + ["%s%d" % (n, k) for n in ("p_vin", "vtop_bot", "vref_bot", "p_pos", "code", "p_ts") for k in range(4)]
    need += ["vref_ts_%d" % k for k in range(4)]
    if any(n not in m for n in need):
        return {"bad": [n for n in need if n not in m]}
    lsb = m["p_lsb"]
    return {
        "lsb": lsb, "pos": [m["p_pos%d" % k] for k in range(4)], "ts": [m["p_ts%d" % k] for k in range(4)],
        "samp": [(m["vtop_bot%d" % k] - m["p_vr_lo"]) / lsb for k in range(4)],
        "err": [(m["vtop_bot%d" % k] - m["p_vin%d" % k]) / lsb for k in range(4)],
        "low": [(m["vref_bot%d" % k] - m["vref_ts_%d" % k]) * 1e3 for k in range(4)],
        "code": [int(round(m["code%d" % k])) for k in range(4)],
        "kick": m.get("vref_kick_pk_mv"),
    }


def solve(a, b):
    """least squares by the normal equations (a: rows, b: values)"""
    n = len(a[0])
    m = [[sum(r[i] * r[j] for r in a) for j in range(n)] + [sum(r[i] * y for r, y in zip(a, b))] for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    return [m[i][n] / m[i][i] for i in range(n)]


def fmt(v):
    return " / ".join("%+.3f" % x for x in v)


def key(s):
    return re.sub(r"[^a-z0-9]", "p", ("%g" % s).lower()) if isinstance(s, float) else re.sub(r"[^a-z0-9]", "_", s.lower())


def main():
    jobs_file, data = sys.argv[1], sys.argv[2]
    jobs = []
    for line in open(jobs_file):
        f = line.split()
        if len(f) == 6 and not f[0].startswith("#"):
            jobs.append(dict(test=f[0], tag=f[3], stim=f[4], case=f[5]))
    out, bad = [], []
    for j in jobs:
        j["d"] = load(data, tag_of(j["tag"], j["stim"]), j["case"])
        if j["d"] is None or "bad" in j["d"]:
            why = "no data (not run, or not finished)" if j["d"] is None else "measures missing: " + " ".join(j["d"]["bad"][:6])
            bad.append("%s %s %s" % (j["test"], j["stim"], j["case"]))
            out.append("REPORT: stim: %s %s %s (%s): %s" % (j["test"], j["stim"], j["case"], j["tag"], why))
            j["d"] = None
    base = load(data, *BASE)
    if base is None or "bad" in base:
        print("FAIL: stim: the reference record data/%s/%s is missing" % BASE)
        return 1
    sp = lambda v: max(v) - min(v)
    print("base_spread_lsb = %.4f" % sp(base["err"]))
    for k in range(4):
        print("base_err%d_lsb = %.4f" % (k, base["err"][k]))
        print("base_low%d_mv = %.4f" % (k, base["low"][k]))
    out.append("REPORT: stim: reference, the bench's own input at ss / 85 C / 3.0 V (data/%s/%s): err %s LSB, spread %.4f; VREF low at the samples %s mV"
               % (BASE[0], BASE[1], fmt(base["err"]), sp(base["err"]), fmt(base["low"])))

    def missing(test):
        return [b for b in bad if b.split()[0] == test]

    # ------------------------------------------------------------------ A
    A = {}
    for j in jobs:
        if j["test"] == "A" and j["d"]:
            A[j["d"]["pos"][0]] = j["d"]
    if A:
        worst = 0.0
        for L in sorted(A):
            d = A[L]
            s = sp(d["err"])
            worst = max(worst, s)
            print("a_spread_lsb_pos%s = %.4f" % (key(L), s))
            for k in range(4):
                print("a_err%d_lsb_pos%s = %.4f" % (k, key(L), d["err"][k]))
            print("a_low_max_mv_pos%s = %.4f" % (key(L), max(abs(x) for x in d["low"])))
            out.append("REPORT: stim A: four equal steady inputs at %g LSB: err %s LSB (cells 0..3), spread %.4f; codes %s; VREF low at the samples %s mV"
                       % (L, fmt(d["err"]), s, " / ".join(str(c) for c in d["code"]), fmt(d["low"])))
        print("a_spread_max_lsb = %.4f" % worst)
        ok = worst <= LIMIT and not missing("A") and len(A) == 4
        print("%s: stim A: four equal, steady inputs, spread of the plate error over the four cells %.4f LSB at worst over %d levels <= %.2f LSB%s"
              % ("PASS" if ok else "FAIL", worst, len(A), LIMIT, "" if not missing("A") else "; missing: " + ", ".join(missing("A"))))
        if all(L in A for L in LEVELS):
            diag = [A[LEVELS[k]]["err"][k] for k in range(4)]
            lev = [sum(A[L]["err"]) / 4 for L in LEVELS]
            dyn = [base["err"][k] - diag[k] for k in range(4)]
            print("a_static_spread_lsb = %.4f" % sp(diag))
            print("a_level_mean_spread_lsb = %.4f" % sp(lev))
            for k in range(4):
                print("dyn%d_lsb = %.4f" % (k, dyn[k]))
            print("dyn_spread_lsb = %.4f" % sp(dyn))
            out.append("REPORT: stim A: cell k at the bench's level k, input steady: err %s LSB, spread %.4f (the bench's own input: %.4f). "
                       "Mean err per level %s LSB (spread %.4f: the part that depends on the level alone)" % (fmt(diag), sp(diag), sp(base["err"]), fmt(lev), sp(lev)))
            out.append("REPORT: stim A: what the moving input adds, bench's own input minus steady input, cell by cell: %s LSB (spread %.4f)" % (fmt(dyn), sp(dyn)))
    else:
        print("FAIL: stim A: no run has data")

    # ------------------------------------------------------------------ B
    for j in jobs:
        d = j["d"]
        if j["test"] != "B" or not d:
            continue
        p0, p1 = d["pos"][0], d["pos"][1]
        name = "up" if p1 > p0 else "down"
        if p0 not in A or p1 not in A:
            out.append("REPORT: stim B %s: no steady record (test A) at %g / %g LSB to compare with" % (j["stim"], p0, p1))
            continue
        ref = [A[p0]["err"][0]] + [A[p1]["err"][k] for k in (1, 2, 3)]
        leak = [d["err"][k] - ref[k] for k in range(4)]
        for k in range(4):
            print("b_%s_leak%d_lsb = %.4f" % (name, k, leak[k]))
            print("b_%s_low%d_mv = %.4f" % (name, k, d["low"][k]))
        print("b_%s_leak1_pct_of_step = %.4f" % (name, 100 * leak[1] / (p1 - p0)))
        out.append("REPORT: stim B: one step %g -> %g LSB (%+.0f LSB) 20 ns after sample 0: err minus the same cell's steady err %s LSB "
                   "(cell 0 before the step; cells 1 / 2 / 3 sample 30 / 80 / 130 ns after it); the first sample after the step carries %.3f %% of the step; "
                   "VREF low at the samples %s mV; codes %s" % (p0, p1, p1 - p0, fmt(leak), 100 * leak[1] / (p1 - p0), fmt(d["low"]),
                                                               " / ".join(str(c) for c in d["code"])))
    if missing("B"):
        print("FAIL: stim B: missing: " + ", ".join(missing("B")))

    # ------------------------------------------------------------------ C, CS
    for test, what in (("C", "after layout"), ("CS", "schematic netlist")):
        pts = []
        for j in jobs:
            d = j["d"]
            if j["test"] != test or not d:
                continue
            phi = math.radians(float(j["stim"].split(":")[1]))
            for k in range(4):
                th = phi + 2 * math.pi * F_SINE * (d["ts"][k] - d["ts"][0])
                pts.append((j["stim"], k, th, d["samp"][k], d["pos"][k], d["low"][k]))
        if not any(j["test"] == test for j in jobs):
            continue
        if len(pts) < 8:
            print("FAIL: stim %s: 10 MHz sine, %s: %d sample points with data, at least 8 needed" % (test, what, len(pts)))
            continue
        t = test.lower()
        y = [p[3] for p in pts]
        c = solve([[1.0, math.sin(p[2]), math.cos(p[2])] for p in pts], y)
        res = [yy - (c[0] + c[1] * math.sin(p[2]) + c[2] * math.cos(p[2])) for p, yy in zip(pts, y)]
        amp, dphi = math.hypot(c[1], c[2]), math.atan2(c[2], c[1])
        c4 = solve([[1.0 if p[1] == k else 0.0 for k in range(4)] + [math.sin(p[2]), math.cos(p[2])] for p in pts], y)
        res4 = [yy - (c4[p[1]] + c4[4] * math.sin(p[2]) + c4[5] * math.cos(p[2])) for p, yy in zip(pts, y)]
        raw = [yy - p[4] for p, yy in zip(pts, y)]
        rms = lambda v: math.sqrt(sum(x * x for x in v) / len(v))
        print("%s_points = %d" % (t, len(pts)))
        print("%s_res_pp_lsb = %.4f" % (t, sp(res)))
        print("%s_res_rms_lsb = %.4f" % (t, rms(res)))
        print("%s_res_pp_cal_lsb = %.4f" % (t, sp(res4)))
        print("%s_res_rms_cal_lsb = %.4f" % (t, rms(res4)))
        print("%s_gain_err_pct = %.4f" % (t, 100 * (amp / 112.0 - 1)))
        print("%s_delay_ns = %.4f" % (t, dphi / (2 * math.pi * F_SINE) * 1e9))
        print("%s_offset_lsb = %.4f" % (t, c[0] - 128.5))
        print("%s_raw_pp_lsb = %.4f" % (t, sp(raw)))
        print("%s_low_max_mv = %.4f" % (t, max(abs(p[5]) for p in pts)))
        for p, r, r4 in zip(pts, res, res4):
            n = "%s_c%d" % (key(p[0]), p[1])
            print("%s_res_%s_lsb = %.4f" % (t, n, r))
            print("%s_rescal_%s_lsb = %.4f" % (t, n, r4))
            print("%s_pos_%s_lsb = %.4f" % (t, n, p[4]))
            print("%s_low_%s_mv = %.4f" % (t, n, p[5]))
        # the same with amplitude and phase free per cell (one offset): a sampling
        # instant of its own for each cell absorbs an error proportional to the slope
        if len(pts) >= 12:
            rows = [[1.0] + [f(p[2]) if p[1] == k else 0.0 for k in range(4) for f in (math.sin, math.cos)] for p in pts]
            c9 = solve(rows, y)
            res9 = [yy - sum(a * b for a, b in zip(r, c9)) for r, yy in zip(rows, y)]
            dly = [math.atan2(c9[2 + 2 * k], c9[1 + 2 * k]) / (2 * math.pi * F_SINE) * 1e9 for k in range(4)]
            gk = [100 * (math.hypot(c9[1 + 2 * k], c9[2 + 2 * k]) / 112.0 - 1) for k in range(4)]
            print("%s_res_pp_percell_lsb = %.4f" % (t, sp(res9)))
            print("%s_res_rms_percell_lsb = %.4f" % (t, rms(res9)))
            for k in range(4):
                print("%s_delay%d_ns = %.4f" % (t, k, dly[k]))
                print("%s_gain%d_err_pct = %.4f" % (t, k, gk[k]))
                print("%s_low_slope%d_mv = %.4f" % (t, k, max(abs(p[5]) for p in pts if p[1] == k)))
            print("%s_delay_spread_ns = %.4f" % (t, sp(dly)))
            out.append("REPORT: stim %s: with amplitude and phase free for each cell (one offset): the cells sample %s ns after the clock edge "
                       "(spread %.3f ns between cells), amplitude %s %%; residual %.4f LSB peak to peak, rms %.4f. VREF away from its settled level at the "
                       "clock edge, largest per cell: %s mV" % (test, " / ".join("%+.3f" % d for d in dly), sp(dly), " / ".join("%+.3f" % g for g in gk),
                                                               sp(res9), rms(res9), " / ".join("%.2f" % max(abs(p[5]) for p in pts if p[1] == k) for k in range(4))))
        ok = sp(res) <= LIMIT and not missing(test)
        print("%s: stim %s: 10 MHz sine of the bench's range, %s, %d sample points: residual of the sine fit %.4f LSB peak to peak <= %.2f LSB%s"
              % ("PASS" if ok else "FAIL", test, what, len(pts), sp(res), LIMIT, "" if not missing(test) else "; missing: " + ", ".join(missing(test))))
        out.append("REPORT: stim %s: sine fit: amplitude %+.3f %% of the applied one, the samples %.3f ns after the clock edge, offset %+.3f LSB; residual rms %.4f LSB; "
                   "with one offset per cell %.4f LSB peak to peak, rms %.4f; before any fit (sample minus the sine at the clock edge) %.2f LSB peak to peak; "
                   "VREF away from its level at the decisions by at most %.3f mV at a clock edge"
                   % (test, 100 * (amp / 112.0 - 1), dphi / (2 * math.pi * F_SINE) * 1e9, c[0] - 128.5, rms(res), sp(res4), rms(res4), sp(raw),
                      max(abs(p[5]) for p in pts)))

    # ------------------------------------------------------------------ D
    nd = nf = 0
    worst = (0.0, "")
    for j in jobs:
        d = j["d"]
        if j["test"] != "D":
            continue
        nd += 1
        if not d:
            nf += 1
            continue
        s = sp(d["err"])
        n = key(j["tag"].replace("analog_top_pex_", "") + "_" + j["case"])
        print("d_spread_lsb_%s = %.4f" % (n, s))
        print("d_low_max_mv_%s = %.4f" % (n, max(abs(x) for x in d["low"])))
        for k in range(4):
            print("d_code%d_%s = %d" % (k, n, d["code"][k]))
        if s > worst[0]:
            worst = (s, j["case"])
        if s > LIMIT:
            nf += 1
        print("%s: stim D: [%s %s] bench's own input: spread of the plate error %.4f LSB <= %.2f LSB (err %s; codes %s; VREF low %s mV)"
              % ("PASS" if s <= LIMIT else "FAIL", j["tag"], j["case"], s, LIMIT, fmt(d["err"]), " / ".join(str(c) for c in d["code"]), fmt(d["low"])))
    if nd:
        print("d_cases = %d" % nd)
        print("d_cases_over_limit_or_missing = %d" % nf)
        print("d_spread_max_lsb = %.4f" % worst[0])
        if missing("D"):
            print("FAIL: stim D: missing: " + ", ".join(missing("D")))
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
