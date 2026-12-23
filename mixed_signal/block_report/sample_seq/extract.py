"""Extract the sample_seq record into compact files under data/ (figures read only these).

Design: ADR 0031 (delay stage seq_dly = 4 x inv_2, gaps of a four-inverter delay), structure
ADR 0029. Sources (read-only):
  runs/sample-seq/20261115T105738Z/metrics.json      the cited record (39/39, phases
                                                      size schematic typ pvt duty wave check)
  mixed_signal/sample_seq/data/{typ,pvt,duty,size_fit}.csv, sizing.json   that record's tables
                                                      (written 2026-11-15T11:33-11:55Z, inside the run)
  mixed_signal/sample_seq/work/wave_typ/out.csv     the record's `wave` phase: the typical bench
                                                    of bench.py plus t0..t3 and cell 0's generator
                                                    nodes (written 2026-11-15T11:57Z, inside the run)
  runs/analog-top/20261217T014027Z/metrics.json      the macro (v9) at typical, 90/90
  runs/analog-top-pvt/20261130T083549Z/metrics.json  the macro over 45 PVT cells (sequencer line only)
Writes:
  data/record.json   run stamp, check / REPORT lines
  data/typ.csv, pvt.csv, duty.csv, size_fit.csv, sizing.json   copies
  data/wave_typ.npz  clk, acq, t0..t3, S2 / S0 / S1 of the four cells, cell 0's s0b / s1b, n1 / a1,
                     x1 / b1 / n2 / n2d / x2 / b2, I(DVDD); 520-1250 ns, float32
  data/edges_typ.json  VDD/2 crossing times per cell (entry and re-entry), from the waveform
  data/macro.json    sequencer measures of the macro record + the macro PVT sequencer check

Run (host venv):  python extract.py
"""
import json
import os
import re
import shutil

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLK = os.path.join(ROOT, "mixed_signal", "sample_seq")
RUN = "20261115T105738Z"
MACRO = "20261217T014027Z"
MACRO_PVT = "20261130T083549Z"
DATA = os.path.join(HERE, "data")
VDD = 3.3
R0 = 600e-9
TCOUNT = 50e-9
os.makedirs(DATA, exist_ok=True)


def crossings(t, v, level, direction):
    s = v - level
    if direction > 0:
        idx = np.where((s[:-1] < 0) & (s[1:] >= 0))[0]
    else:
        idx = np.where((s[:-1] > 0) & (s[1:] <= 0))[0]
    return t[idx] + (t[idx + 1] - t[idx]) * (0 - s[idx]) / (s[idx + 1] - s[idx])


def first_after(x, t0):
    x = x[x > t0]
    return float(x[0]) if len(x) else float("nan")


def macro():
    m = json.load(open(os.path.join(ROOT, "runs", "analog-top", MACRO, "metrics.json")))
    mm = m["metrics"]
    out = {"run": "runs/analog-top/%s" % MACRO, "pass": m["pass"],
           "n_pass": sum(1 for c in m["checks"] if c.startswith("PASS")),
           "n_fail": sum(1 for c in m["checks"] if c.startswith("FAIL")),
           "lines": [c for c in m["checks"] + m["reports"] if re.match(r"(PASS|FAIL|REPORT): sequencer", c)],
           "cells": []}
    for k in range(4):
        c = {q: mm.get("seq_%s_%d" % (q, k)) for q in ("ap", "g20", "g01", "t4", "sp")}
        out["cells"].append({q: (v * 1e9 if v is not None else None) for q, v in c.items()})
    # 10/90 clearances are only in the REPORT lines
    clr = [tuple(float(x) for x in re.search(r"clearance ([\d.]+) / ([\d.]+) ns", l).groups())
           for l in out["lines"] if "clearance" in l and l.startswith("REPORT")]
    out["clr20_min_ns"] = min(c[0] for c in clr)
    out["clr01_min_ns"] = min(c[1] for c in clr)
    out["spacing_err_max_ns"] = max(abs(c["sp"] - 50.0) for c in out["cells"] if c["sp"] is not None)
    p = json.load(open(os.path.join(ROOT, "runs", "analog-top-pvt", MACRO_PVT, "metrics.json")))
    out["pvt"] = {"run": "runs/analog-top-pvt/%s" % MACRO_PVT, "pass": p["pass"],
                  "n_pass": sum(1 for c in p["checks"] if c.startswith("PASS")),
                  "n_fail": sum(1 for c in p["checks"] if c.startswith("FAIL")),
                  "seq_line": [c for c in p["checks"] if "sequencer" in c][0],
                  "worst_gap_ns": p["metrics"].get("pvt_worst_seq_gap_min_ns")}
    json.dump(out, open(os.path.join(DATA, "macro.json"), "w"), indent=1)
    return out


def main():
    m = json.load(open(os.path.join(ROOT, "runs", "sample-seq", RUN, "metrics.json")))
    rec = {"run": "runs/sample-seq/%s" % RUN, "pass": m["pass"],
           "n_pass": sum(1 for c in m["checks"] if c.startswith("PASS")),
           "n_fail": sum(1 for c in m["checks"] if c.startswith("FAIL")),
           "checks": m["checks"], "reports": m["reports"]}
    json.dump(rec, open(os.path.join(DATA, "record.json"), "w"), indent=1)
    for f in ("typ.csv", "pvt.csv", "duty.csv", "size_fit.csv", "sizing.json"):
        shutil.copy(os.path.join(BLK, "data", f), os.path.join(DATA, f))

    p = os.path.join(BLK, "work", "wave_typ", "out.csv")
    with open(p) as h:
        names = h.readline().split()
    g0 = ["v(xseq.xg0.%s)" % n for n in ("n1", "a1", "x1", "b1", "n2", "n2d", "x2", "b2")]
    want = ["time", "v(clk)", "v(acq)"] + ["v(xseq.t%d)" % k for k in range(4)] + \
        ["v(s%d_%d)" % (s, k) for s in (2, 0, 1) for k in range(4)] + ["v(s0b_0)", "v(s1b_0)"] + g0 + \
        ["i(vdvdd)"]
    cols = [names.index(n) for n in want]       # first occurrence (b1 / b2 are saved twice)
    a = np.loadtxt(p, skiprows=1, usecols=cols)
    t = a[:, 0]
    keep = np.concatenate(([True], np.diff(t) > 0))
    a = a[keep]
    t = a[:, 0]
    w = {n: a[:, i] for i, n in enumerate(want)}
    m_ = (t >= 520e-9) & (t <= 1250e-9)
    key = lambda n: n.replace("v(", "").replace(")", "").replace("xseq.xg0.", "g0_").replace(
        "xseq.", "").replace("i(vdvdd", "i_dvdd")
    np.savez_compressed(os.path.join(DATA, "wave_typ.npz"),
                        **{key(n): w[n][m_].astype(np.float32 if n != "time" else np.float64) for n in want})
    h = VDD / 2
    clk_r = crossings(t, w["v(clk)"], h, +1)
    t_start = R0 - 60e-9
    edges = {"source": "mixed_signal/sample_seq/work/wave_typ/out.csv (record %s, wave phase)" % RUN,
             "acq_fall_ns": first_after(crossings(t, w["v(acq)"], h, -1), 500e-9) * 1e9,
             "acq_rise_ns": first_after(crossings(t, w["v(acq)"], h, +1), 900e-9) * 1e9, "cells": []}
    for k in range(4):
        s2, s0, s1 = w["v(s2_%d)" % k], w["v(s0_%d)" % k], w["v(s1_%d)" % k]
        tclk = first_after(clk_r, R0 + k * TCOUNT - 5e-9)
        e2 = first_after(crossings(t, s2, h, -1), t_start)
        e0 = first_after(crossings(t, s0, h, -1), t_start)
        e1 = first_after(crossings(t, s1, h, +1), t_start)
        x1 = first_after(crossings(t, s1, h, -1), e1)
        x0 = first_after(crossings(t, s0, h, +1), e1)
        x2 = first_after(crossings(t, s2, h, +1), e1)
        tclk_re = float(clk_r[clk_r < x1][-1]) if np.any(clk_r < x1) else float("nan")
        edges["cells"].append({k2: v * 1e9 for k2, v in (("clk", tclk), ("s2_open", e2), ("s0_open", e0),
                                                        ("s1_close", e1), ("clk_re", tclk_re), ("s1_open", x1),
                                                        ("s0_close", x0), ("s2_close", x2))})
    # cell 0: four-inverter delay n1 -> a1 (both edges after the clock edge, as the bench measures it)
    c0 = edges["cells"][0]
    n1 = w["v(xseq.xg0.n1)"]
    a1 = w["v(xseq.xg0.a1)"]
    t0c = c0["clk"] * 1e-9
    tn = min(first_after(crossings(t, n1, h, +1), t0c), first_after(crossings(t, n1, h, -1), t0c))
    ta = min(first_after(crossings(t, a1, h, +1), tn), first_after(crossings(t, a1, h, -1), tn))
    edges["cell0_t4inv_ns"] = (ta - tn) * 1e9
    json.dump(edges, open(os.path.join(DATA, "edges_typ.json"), "w"), indent=1)
    for k, c in enumerate(edges["cells"]):
        print("cell %d: S2 open %.3f ns after clk, S2->S0 %.3f, S0->S1 %.3f, re-entry S1 open->S0 close %.3f ns"
              % (k, c["s2_open"] - c["clk"], c["s0_open"] - c["s2_open"], c["s1_close"] - c["s0_open"],
                 c["s0_close"] - c["s1_open"]))
    print("cell 0 four-inverter delay n1 -> a1 %.3f ns" % edges["cell0_t4inv_ns"])
    mc = macro()
    print("macro %s %d/%d: g20 %.3f g01 %.3f t4 %.3f ap %.3f sp err %.4f clr %.3f/%.3f; pvt %s" % (
        mc["run"], mc["n_pass"], mc["n_pass"] + mc["n_fail"], mc["cells"][0]["g20"], mc["cells"][0]["g01"],
        mc["cells"][0]["t4"], max(c["ap"] for c in mc["cells"]), mc["spacing_err_max_ns"],
        mc["clr20_min_ns"], mc["clr01_min_ns"], mc["pvt"]["seq_line"]))
    print("wrote", DATA)


if __name__ == "__main__":
    main()
