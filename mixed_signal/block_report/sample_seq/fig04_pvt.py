"""sample_seq_04_pvt -- the 45 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V) and the
clock-duty runs (30 / 70 % at typical, ff/0/3.6, ss/85/3.0) against SPEC.md (ADR 0031 gates).

(a) Q2: each gap over the same run's four-inverter delay (min over the four cells) vs 1.0 [U],
    with the sizer's 1.15 aim [A];
(b) Q2b: 10 / 90 clearance of the three transitions vs 0 [D];
(c) S0' open after the clock edge (min .. max over the four cells) vs 2 ns [A];
(d) cell spacing error vs 0.05 ns [A];  (e) DVDD power, tracking and holding (reported).
Data: data/pvt.csv, data/duty.csv (runs/sample-seq/20261115T105738Z).
"""
import csv

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.gridspec import GridSpec  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

P = list(csv.DictReader(open("data/pvt.csv")))
D = list(csv.DictReader(open("data/duty.csv")))
assert len(P) == 45 and len(D) == 6
CORN = ["ff", "fs", "typical", "sf", "ss"]
TEMPS, VDDS = ["0", "27", "85"], ["3", "3.3", "3.6"]
key = lambda r: (r["corner"], r["temp"], r["vdd"])
pos = {}
for i, c in enumerate(CORN):
    for j, t in enumerate(TEMPS):
        for k, v in enumerate(VDDS):
            pos[(c, t, v)] = i * 10.5 + j * 3.2 + k * 1.0
X = np.array([pos[key(r)] for r in P])
XD = np.array([pos[key(r)] for r in D])
g = lambda rows, k: np.array([float(r[k]) for r in rows])
ratio = lambda rows, gap: np.array([min(float(r["%s_%d_ns" % (gap, k)]) / float(r["t4inv_%d_ns" % k])
                                        for k in range(4)) for r in rows])
MK = {"3": "v", "3.3": "o", "3.6": "^"}
cellname = lambda r: "%s/%s/%.1f" % ("tt" if r["corner"] == "typical" else r["corner"], r["temp"], float(r["vdd"]))
GAPS = [("g20", "clr20_min_ns", "$S_0$′ open → $S_0$ open", BLUE, -0.25),
        ("g01", "clr01_min_ns", "$S_0$ open → $S_1$ closed", ORANGE, 0.0),
        ("gre", "clrre_min_ns", "re-entry: $S_1$ open → $S_0$ closed", PURPLE, 0.25)]

fig = plt.figure(figsize=(17, 9.0))
gs = GridSpec(2, 4, figure=fig, height_ratios=[1.3, 1.0], hspace=0.45, wspace=0.34)


def xaxis(ax, small=True):
    ax.set_xticks([i * 10.5 + 4.2 for i in range(5)])
    ax.set_xticklabels(["ff", "fs", "tt", "sf", "ss"], fontsize=FS_T if small else FS_S)
    for i in range(1, 5):
        ax.axvline(i * 10.5 - 1.3, color="#E0E0E0", lw=0.8)
    ax.set_xlim(-1, 4 * 10.5 + 9.4)
    ax.tick_params(labelsize=FS_T)


def strip(ax, yp, yd, col, dx, lab=None):
    for v in VDDS:
        m = np.array([r["vdd"] == v for r in P])
        ax.scatter(X[m] + dx, yp[m], marker=MK[v], s=26, color=col, zorder=3, label=lab if v == "3.3" else None)
    ax.scatter(XD + dx, yd, marker="s", s=60, facecolor="none", edgecolor=col, lw=1.0, zorder=4)


# ---------------- (a) gap / four-inverter delay
ax = fig.add_subplot(gs[0, :])
worst = []
for gap, _, lab, col, dx in GAPS:
    y = ratio(P, gap)
    strip(ax, y, ratio(D, gap), col, dx, lab)
    i = int(np.argmin(y))
    r = P[i]
    k = min(range(4), key=lambda k: float(r["%s_%d_ns" % (gap, k)]) / float(r["t4inv_%d_ns" % k]))
    worst.append((y[i], lab, r, float(r["%s_%d_ns" % (gap, k)]), float(r["t4inv_%d_ns" % k])))
ax.axhline(1.0, color=RED, lw=1.6)
ax.text(X.max() + 1.8, 1.0, "≥ 1.0 [U]", color=RED, va="center", fontsize=FS_S)
ax.axhline(1.15, color=RED, lw=1.0, ls="--")
ax.text(X.max() + 1.8, 1.2, "1.15 sizer aim [A]", color=RED, va="bottom", fontsize=FS_T)
wv, wl, wr, wg, wt = min(worst, key=lambda z: z[0])
ax.annotate("worst %.3f ×, %s, %s\n(%.3f ns over %.3f ns)" % (wv, wl, cellname(wr), wg, wt),
    xy=(pos[key(wr)], wv), xytext=(pos[key(wr)] - 20, 0.35), fontsize=FS_S, color=INK,
    arrowprops=dict(arrowstyle="->", color=INK, lw=0.9))
ax.set_ylim(0, 4.6)
ax.set_ylabel("gap / four-inverter delay\n(min over 4 cells)", fontsize=FS_S)
xaxis(ax, small=False)
for j, t in enumerate(TEMPS):
    ax.text(j * 3.2 + 1.0, 4.5, "%s °C" % t, ha="center", va="top", fontsize=FS_T, color=GREY)
h, l = ax.get_legend_handles_labels()
h += [Line2D([], [], marker=MK[v], ls="", color=GREY) for v in VDDS] + \
     [Line2D([], [], marker="s", ls="", mfc="none", mec=GREY)]
l += ["3.0 V", "3.3 V", "3.6 V", "duty 30 / 70 %"]
ax.legend(h, l, ncol=4, fontsize=FS_T, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.16))
ax.text(-0.03, 1.07, "(a)", transform=ax.transAxes, fontsize=FS)

# ---------------- (b) 10 / 90 clearance
ax = fig.add_subplot(gs[1, 0])
for _, ck, lab, col, dx in GAPS:
    ax.scatter(X + dx, g(P, ck), s=12, color=col)
    ax.scatter(XD + dx, g(D, ck), marker="s", s=40, facecolor="none", edgecolor=col, lw=0.9)
ax.axhline(0.0, color=RED, lw=1.6)
ax.text(X.max() + 1.0, 0.02, "> 0", color=RED, va="bottom", ha="right", fontsize=FS_T)
w = min(P, key=lambda r: float(r["clr01_min_ns"]))
ax.text(pos[key(w)] + 1, float(w["clr01_min_ns"]) - 0.05, "%.3f ns  %s" % (float(w["clr01_min_ns"]), cellname(w)),
        ha="left", va="top", fontsize=FS_T)
ax.set_ylim(-0.1, 1.0)
ax.set_ylabel("10 / 90 clearance (ns)", fontsize=FS_S)
xaxis(ax)
ax.text(-0.2, 1.04, "(b)", transform=ax.transAxes, fontsize=FS)

# ---------------- (c) S0' open after the clock edge
ax = fig.add_subplot(gs[1, 1])
lo, hi = g(P, "aperture_min_ns"), g(P, "aperture_max_ns")
ax.vlines(X, lo, hi, color=BLUE, lw=2.0)
ax.scatter(X, hi, s=10, color=BLUE)
ax.axhline(2.0, color=RED, lw=1.6)
ax.text(X.max() + 1.0, 2.0, "≤ 2 ns", color=RED, va="bottom", ha="right", fontsize=FS_T)
w = max(P, key=lambda r: float(r["aperture_max_ns"]))
ax.text(pos[key(w)] - 1, float(w["aperture_max_ns"]) + 0.08, "%.3f ns  %s" % (float(w["aperture_max_ns"]), cellname(w)),
        ha="right", va="bottom", fontsize=FS_T)
ax.set_ylim(0, 2.3)
ax.set_ylabel("$S_0$′ open after clk (ns)", fontsize=FS_S)
xaxis(ax)
ax.text(-0.2, 1.04, "(c)", transform=ax.transAxes, fontsize=FS)

# ---------------- (d) spacing error
ax = fig.add_subplot(gs[1, 2])
sp = g(P, "spacing_err_max_ns") * 1e3
ax.scatter(X, sp, s=18, color=INK)
ax.axhline(50, color=RED, lw=1.6)
ax.text(X.max() + 1.0, 50, "≤ 50 ps", color=RED, va="bottom", ha="right", fontsize=FS_T)
w = max(P, key=lambda r: float(r["spacing_err_max_ns"]))
ax.text(pos[key(w)] - 1, float(w["spacing_err_max_ns"]) * 1e3 + 2, "%.1f ps  %s" % (
    float(w["spacing_err_max_ns"]) * 1e3, cellname(w)), fontsize=FS_T, va="bottom", ha="right")
ax.set_ylim(0, 56)
ax.set_ylabel("cell spacing error (ps)", fontsize=FS_S)
xaxis(ax)
ax.text(-0.2, 1.04, "(d)", transform=ax.transAxes, fontsize=FS)

# ---------------- (e) power
ax = fig.add_subplot(gs[1, 3])
ax.scatter(X - 0.2, g(P, "p_track_uw"), s=18, color=GREEN, label="tracking")
ax.scatter(X + 0.2, g(P, "p_hold_uw"), s=18, facecolor="none", edgecolor=GREEN, label="holding")
w = max(P, key=lambda r: float(r["p_track_uw"]))
ax.text(pos[key(w)] + 1, float(w["p_track_uw"]) + 0.8, "%.1f µW  %s" % (float(w["p_track_uw"]), cellname(w)),
        fontsize=FS_T, ha="left", va="bottom")
ax.set_ylim(0, 48)
ax.set_ylabel("DVDD power (µW)", fontsize=FS_S)
ax.legend(fontsize=FS_T, frameon=False, loc="lower right")
xaxis(ax)
ax.text(-0.2, 1.04, "(e)", transform=ax.transAxes, fontsize=FS)
save_fig(fig, "sample_seq_04_pvt")
