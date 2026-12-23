"""latch_02_waveform -- the drive bench at typical (27 C, 3.3 V, clock edge 0.5 ns, d edge
10.4 ns = the comparator's slowest dout fall, q into 50 fF): (a) d moves once in each clock
phase in each direction and q follows at the next falling clock edge only; (b) the sampling
edge at 425 ns with clock-to-q and the q fall.

Data: data/wave_drive_typ.npz (extract.py, mixed_signal/latch/work/drive_typ/out.csv of
runs/latch/20261119T003808Z); numbers on the plot are read from the waveform here and agree
with data/drive.csv (tcq_f1_ns, q_edge_f1_ns) of the same record.
"""
import csv

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.gridspec import GridSpec  # noqa: E402

from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE, save_fig  # noqa: E402

w = np.load("data/wave_drive_typ.npz")
t = w["time"] * 1e9
VDD = 3.3
dr = next(r for r in csv.DictReader(open("data/drive.csv")) if r["tag"] == "drive_typ")


def cross(v, lvl, sgn, t0):
    s = v - lvl
    i = np.where((s[:-1] > 0) & (s[1:] <= 0))[0] if sgn < 0 else np.where((s[:-1] < 0) & (s[1:] >= 0))[0]
    x = t[i] + (t[i + 1] - t[i]) * (-s[i]) / (s[i + 1] - s[i])
    return float(x[x > t0][0])


fig = plt.figure(figsize=(15, 6.0))
gs = GridSpec(3, 2, figure=fig, width_ratios=[2.3, 1.0], wspace=0.12, hspace=0.15)
ROWS = [("clk", "clk", GREEN), ("d", "dout (d)", INK), ("q", "q", BLUE)]
EV = [(412.5, "d ↓, clk high"), (587.5, "d ↑, clk low"), (787.5, "d ↓, clk low"), (962.5, "d ↑, clk high")]
for r, (k, lab, col) in enumerate(ROWS):
    ax = fig.add_subplot(gs[r, 0])
    ax.plot(t, w[k], color=col, lw=1.0 if k == "clk" else 1.6)
    ax.set_xlim(380, 1000)
    ax.set_ylim(-0.3, 3.7)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_yticks([])
    ax.text(372, 1.65, lab, ha="right", va="center", fontsize=FS_S, color=col)
    if r < 2:
        ax.spines["bottom"].set_visible(False)
        ax.set_xticks([])
    else:
        ax.set_xlabel("time (ns)", fontsize=FS_S)
        ax.tick_params(labelsize=FS_T)
    for te, s in EV:
        ax.axvline(te, color=GREY, lw=0.6, ls=":")
        if r == 1:
            ax.text(te + 4, 3.75, s, fontsize=FS_T, va="bottom")
    if r == 0:
        ax.text(380, 3.9, "(a)", fontsize=FS, va="bottom")

# (b) zoom at the 425 ns sampling edge
ax = fig.add_subplot(gs[:, 1])
x0, x1 = 424.0, 426.6
m = (t >= x0) & (t <= x1)
ax.plot(t[m], w["clk"][m], color=GREEN, lw=1.6, label="clk")
ax.plot(t[m], w["q"][m], color=BLUE, lw=1.8, label="q (50 fF)")
tc = cross(w["clk"], VDD / 2, -1, 420)
tq = cross(w["q"], VDD / 2, -1, 420)
t90 = cross(w["q"], 0.9 * VDD, -1, 420)
t10 = cross(w["q"], 0.1 * VDD, -1, 420)
for x in (tc, tq):
    ax.axvline(x, color=GREY, lw=0.6, ls=":")
ax.annotate("", xy=(tq, VDD / 2), xytext=(tc, VDD / 2), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.0))
ax.text((tc + tq) / 2, VDD / 2 + 0.1, "%.2f ns" % (tq - tc), ha="center", va="bottom", fontsize=FS_S)
ax.text(tc, 3.95, "clock-to-q", ha="left", va="bottom", fontsize=FS_T)
ax.plot([t90, t90], [0.9 * VDD - 0.12, 0.9 * VDD + 0.12], color=INK, lw=1.0)
ax.plot([t10, t10], [0.1 * VDD - 0.12, 0.1 * VDD + 0.12], color=INK, lw=1.0)
ax.text(t10 + 0.08, 0.1 * VDD, "q 90-10 %%: %.2f ns" % (t10 - t90), va="center", fontsize=FS_S)
ax.set_xlim(x0, x1)
ax.set_ylim(-0.2, 4.3)
ax.set_xlabel("time (ns)", fontsize=FS_S)
ax.set_ylabel("V", fontsize=FS_S)
ax.tick_params(labelsize=FS_T)
ax.legend(fontsize=FS_T, frameon=False, loc="center right")
ax.text(x0, 4.25, "(b)", fontsize=FS, va="top")
assert abs((tq - tc) - float(dr["tcq_f1_ns"])) < 0.01 and abs((t10 - t90) - float(dr["q_edge_f1_ns"])) < 0.01
save_fig(fig, "latch_02_waveform")
