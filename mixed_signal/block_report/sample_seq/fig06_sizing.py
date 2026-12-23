"""sample_seq_06_sizing -- choosing N, the inv_2 count per delay stage (ADR 0031): every PVT cell's
three gaps run at N = 2 and 6 and fitted to gap = a + b N (135 lines), each divided by that cell's
four-inverter delay; the smallest even N with every gap >= 1.15 x the four-inverter delay
(1.0 [U] + 15 % layout skew / mismatch [A]) is 4, set by S0 -> S1 at ff/0/3.6.
(a) the fitted lines, normalised; (b) the fit at N = 4 against the PVT runs made at N = 4.

Data: data/size_fit.csv, data/sizing.json (size phase), data/pvt.csv (pvt phase), all of
runs/sample-seq/20261115T105738Z.
"""
import csv
import json

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from style import BLUE, FS, FS_S, FS_T, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

F = list(csv.DictReader(open("data/size_fit.csv")))
P = {(r["corner"], float(r["temp"]), float(r["vdd"])): r for r in csv.DictReader(open("data/pvt.csv"))}
S = json.load(open("data/sizing.json"))
assert len(F) == 135 and len(P) == 45
COL = {"g20_min_ns": BLUE, "g01_min_ns": ORANGE, "gre_min_ns": PURPLE}
LAB = {"g20_min_ns": "$S_0$′ → $S_0$", "g01_min_ns": "$S_0$ → $S_1$", "gre_min_ns": "re-entry $S_1$ → $S_0$"}
n = S["n_stage"]
aim = S["gap_margin"]
b = S["binding"]
ck = lambda r: (r["corner"], float(r["temp"]), float(r["vdd"]))
fit = lambda r, N: float(r["a_ns"]) + float(r["b_ns_per_cell"]) * N

fig, (ax, bx) = plt.subplots(1, 2, figsize=(15, 5.8), gridspec_kw=dict(width_ratios=[1.45, 1.0], wspace=0.28))
N = np.linspace(0, 8, 81)

# ---------------- (a) fitted gap / four-inverter delay vs N
for r in F:
    ax.plot(N, fit(r, N) / float(r["t4inv_ns"]), color=COL[r["gap"]], lw=0.6, alpha=0.35)
yb = lambda N: (b["a_ns"] + b["b_ns_per_cell"] * N) / b["t4inv_ns"]
ax.plot(N, yb(N), color=INK, lw=2.0)
ax.axhline(1.0, color=RED, lw=1.4)
ax.axhline(aim, color=RED, lw=1.0, ls="--")
ax.text(7.9, 1.0 - 0.06, "1.0 [U]", color=RED, va="top", ha="right", fontsize=FS_S)
ax.text(7.9, aim + 0.06, "%.2f: + 15 %% layout skew / mismatch [A]" % aim, color=RED, va="bottom", ha="right",
        fontsize=FS_S)
for Ne in (2, 4, 6):
    ax.plot(Ne, yb(Ne), "o", color=INK, ms=6 if Ne != n else 8, zorder=5,
            mfc=INK if Ne == n else "white")
ax.axvline(n, color=INK, lw=1.0, ls=":")
ax.annotate("N = 2: %.2f × < %.2f" % (yb(2), aim), xy=(2, yb(2)), xytext=(0.3, 0.35), fontsize=FS_S,
            arrowprops=dict(arrowstyle="->", color=INK, lw=0.9))
ax.annotate("N = %d: %.2f ×  at %s/%d/%.1f V\n%s: a %.3f ns + %.4f ns per inv_2,\nfour-inverter delay %.3f ns" % (
    n, yb(n), b["corner"], b["temp"], b["vdd"], LAB[b["gap"]], b["a_ns"], b["b_ns_per_cell"], b["t4inv_ns"]),
    xy=(n, yb(n)), xytext=(4.3, 4.6), fontsize=FS_S, arrowprops=dict(arrowstyle="->", color=INK, lw=0.9))
for p in S["n_probe"]:
    ax.text(p, 6.35, "N = %d run" % p, ha="center", fontsize=FS_T, color=GREY)
    ax.axvline(p, color=GREY, lw=0.6, ls=":")
ax.legend([Line2D([], [], color=c) for c in COL.values()] + [Line2D([], [], color=INK, lw=2)],
          list(LAB.values()) + ["binding cell %s/%d/%.1f" % (b["corner"], b["temp"], b["vdd"])],
          fontsize=FS_T, frameon=False, loc="upper left", bbox_to_anchor=(0.0, 0.93))
ax.set_xlim(0, 8)
ax.set_ylim(0, 6.6)
ax.set_xlabel("N, inv_2 per delay stage", fontsize=FS_S)
ax.set_ylabel("fitted gap / four-inverter delay, 45 PVT cells", fontsize=FS_S)
ax.tick_params(labelsize=FS_T)
ax.text(-0.08, 1.02, "(a)", transform=ax.transAxes, fontsize=FS)

# ---------------- (b) fit at N = 4 vs the PVT runs at N = 4
err = []
for r in F:
    sim = float(P[ck(r)][r["gap"]])
    fv = fit(r, n)
    err.append(fv - sim)
    bx.scatter(sim, fv, s=16, color=COL[r["gap"]], zorder=3)
lim = (0.15, 1.0)
bx.plot(lim, lim, color=GREY, lw=1.0)
bx.set_xlim(*lim)
bx.set_ylim(*lim)
bx.set_aspect("equal")
bx.text(0.98, 0.03, "fit − simulated: %+.3f .. %+.3f ns" % (min(err), max(err)), transform=bx.transAxes,
        ha="right", va="bottom", fontsize=FS_S)
bx.set_xlabel("simulated gap at N = %d, pvt phase (ns)" % n, fontsize=FS_S)
bx.set_ylabel("fitted gap at N = %d (ns)" % n, fontsize=FS_S)
bx.tick_params(labelsize=FS_T)
bx.text(-0.16, 1.02, "(b)", transform=bx.transAxes, fontsize=FS)
save_fig(fig, "sample_seq_06_sizing")
