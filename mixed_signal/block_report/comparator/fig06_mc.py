"""fig06_mc -- mismatch of the 11-device comparator (runs/comparator-pvt/20261130T191715Z).
(a) sigma(Vos) at the pins at the 7 Monte Carlo corner cells, ngspice, 100 samples each, this
cell beside the 12-device comparator. (b) the ADR 0015 gate: per mismatch sample, the code offset
in the cell's charge path at four input levels, 30 samples x 7 cells; undecided samples marked.
Data: data/pvt_mc.csv, data/pvt_offset_lin.csv, data/pvt_meta.json."""
import csv
import json
import math
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

meta = json.load(open(os.path.join("data", "pvt_meta.json")))
mc = list(csv.DictReader(open(os.path.join("data", "pvt_mc.csv"))))
sw = {r["tag"]: r for r in mc if r["variant"] == "sw"}
base = {r["tag"]: r for r in mc if r["variant"] == "base"}
tags = list(sw)
assert set(tags) == set(base)


def lab(t, sep="\n"):
    c, tc, v = t.split("_")
    return sep.join(("tt" if c == "typical" else c, "%s °C" % tc, "%s V" % ("3.0" if v == "3" else v)))


fig, (a0, a1) = plt.subplots(1, 2, figsize=(16, 5.8), gridspec_kw=dict(width_ratios=[1.1, 1], wspace=0.22))
x = np.arange(len(tags))
for k, (dd, col, name) in enumerate(((sw, BLUE, "this cell"), (base, GREY, "12-device comparator"))):
    s = [float(dd[t]["sigma_v"]) * 1e3 for t in tags]
    a0.bar(x + (k - 0.5) * 0.4, s, 0.38, color=col, label=name + ", 100 samples")
    for i, t in enumerate(tags):
        a0.text(i + (k - 0.5) * 0.4, s[i] + 0.15, "%.1f" % s[i], ha="center", va="bottom", fontsize=FS_T)
        a0.text(i + (k - 0.5) * 0.4, 0.4, "%.2f" % float(dd[t]["sigma_lsb"]), ha="center", va="bottom",
                fontsize=FS_T - 1, color="white", rotation=90)
a0.set_xticks(x)
a0.set_xticklabels([lab(t) for t in tags], fontsize=FS_T)
a0.set_ylabel("σ($V_{OS}$) at the pins (mV), ngspice")
a0.set_ylim(0, 14)
a0.legend(fontsize=FS_S, frameon=False, loc="upper left", ncol=2)
a0.text(0.99, 0.86, "white: σ in LSB at the ADC input (bench α, the cell's LSB)", transform=a0.transAxes,
        ha="right", va="top", fontsize=FS_T, color=GREY)

rows = [r for r in csv.DictReader(open(os.path.join("data", "pvt_offset_lin.csv"))) if r["variant"] == "sw"]
cells = sorted({r["cell"] for r in rows}, key=lambda c: tags.index(c) if c in tags else 99)
COL = [BLUE, ORANGE, GREEN, PURPLE, GREY, RED, INK]
LV = [4.5, 40.5, 128.5, 250.5]
nund = 0
for k, c in enumerate(cells):
    rc = [r for r in rows if r["cell"] == c]
    for s in sorted({r["sample"] for r in rc}, key=int):
        rs = sorted((float(r["level_lsb"]), float(r["code_offset_lsb"])) for r in rc if r["sample"] == s)
        lv, off = zip(*rs)
        a1.plot(lv, off, color=COL[k], lw=0.8, alpha=0.6, marker="o", ms=2.2)
        for L, o in rs:
            if math.isnan(o):
                ok = [q for q in off if not math.isnan(q)]
                a1.plot(L, ok[0], "x", color=RED, ms=11, mew=2.2, zorder=5)
                nund += 1
key = meta["lin_spread_lsb"]
und = meta["lin_undecided"]
for k, c in enumerate(cells):
    kk = c.replace("3.3", "3p3").replace("3.6", "3p6")
    a1.text(1.01, 0.98 - 0.075 * k, "%s: %.4f%s" % (lab(c, "/"), key[kk], ", 1 undecided" if und[kk] else ""),
            transform=a1.transAxes, color=COL[k], fontsize=FS_T, ha="left", va="top")
a1.text(1.01, 0.98 - 0.075 * len(cells), "max spread (LSB), gate 0.1;\n× = no decision (dout\nlow at the ramp start)",
        transform=a1.transAxes, color=GREY, fontsize=FS_T, ha="left", va="top")
a1.set_xscale("log")
a1.set_xticks(LV)
a1.set_xticklabels(["4.5", "40.5", "128.5", "250.5"])
a1.minorticks_off()
a1.set_xlabel("input level (LSB)")
a1.set_ylabel("code offset per mismatch sample (LSB)")
a1.axhline(0, color=INK, lw=0.6)
assert nund == sum(und.values()), (nund, und)
save_fig(fig, "comparator_06_mc")
