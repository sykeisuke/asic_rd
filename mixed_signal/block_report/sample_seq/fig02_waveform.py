"""sample_seq_02_waveform -- one record at typical (27 C, 3.3 V, 50 % duty), the bench of the
cited record: (a) clk, acq and the three controls of the four cells, entry and re-entry;
(b) cell 0 at its sampling edge, t0 and the gaps annotated (time from the clock edge);
(c) cell 0 on re-entry.

Data: data/wave_typ.npz, data/edges_typ.json (extract.py, from
mixed_signal/sample_seq/work/wave_typ/out.csv, the wave phase of runs/sample-seq/20261115T105738Z;
ADR 0031 design, 4 x inv_2 delay stages).
Controls HIGH = switch closed. Slide naming: S2 (netlist) = S0'.
"""
import json

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.gridspec import GridSpec  # noqa: E402

from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, save_fig  # noqa: E402

w = np.load("data/wave_typ.npz")
E = json.load(open("data/edges_typ.json"))
t = w["time"] * 1e9
VDD = 3.3
COL = {"s2": BLUE, "s0": ORANGE, "s1": PURPLE}
NAME = {"s2": "$S_{0,%d}$′", "s0": "$S_{0,%d}$", "s1": "$S_{1,%d}$"}

fig = plt.figure(figsize=(16, 8.2))
gs = GridSpec(6, 2, figure=fig, width_ratios=[2.25, 1.0], wspace=0.12, hspace=0.18)
gsr = gs[:, 1].subgridspec(2, 1, hspace=0.32)


def clean(ax, last=False):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_yticks([])
    if not last:
        ax.spines["bottom"].set_visible(False)
        ax.set_xticks([])
    ax.tick_params(labelsize=FS_T)


# ---------------- (a) overview
XL = (540, 1240)
rows = ["clk", "acq", 0, 1, 2, 3]
axes = []
for r, name in enumerate(rows):
    ax = fig.add_subplot(gs[r, 0])
    axes.append(ax)
    clean(ax, r == len(rows) - 1)
    ax.set_xlim(*XL)
    if name in ("clk", "acq"):
        ax.plot(t, w[name] / VDD, color=GREEN, lw=1.0 if name == "clk" else 1.6)
        ax.set_ylim(-0.15, 1.15)
        ax.text(XL[0] - 8, 0.5, "clk 20 MHz" if name == "clk" else "acq", ha="right", va="center",
                fontsize=FS_S, color=GREEN)
    else:
        k = name
        for j, s in enumerate(("s2", "s0", "s1")):
            off = 2.4 - 1.2 * j
            ax.plot(t, w["%s_%d" % (s, k)] / VDD + off, color=COL[s], lw=1.5)
            if k == 0:
                ax.text(XL[1] + 6, off + 0.5, NAME[s].replace("%d", "k"), fontsize=FS_T, color=COL[s],
                        va="center")
        ax.set_ylim(-0.2, 3.7)
        ax.text(XL[0] - 8, 1.75, "cell %d" % k, ha="right", va="center", fontsize=FS_S)
axes[0].text(XL[0] + 4, 1.2, "(a)", fontsize=FS, va="bottom")
axes[-1].set_xlabel("time (ns)", fontsize=FS_S)
# 50 ns spacing between the S0' openings of cells 0 and 1, sampling and re-entry spans
e0, e1 = E["cells"][0]["s2_open"], E["cells"][1]["s2_open"]
axa = axes[1]
axa.annotate("", xy=(e1, 0.5), xytext=(e0, 0.5), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.0))
axa.text((e0 + e1) / 2, 0.62, "50 ns", ha="center", va="bottom", fontsize=FS_T)
axa.text(E["acq_fall_ns"] + 3, 0.62, "record", fontsize=FS_T, color=GREEN, va="bottom")
axa.text(E["acq_rise_ns"] + 3, 0.15, "acq back: re-entry", fontsize=FS_T, color=GREEN, va="bottom")
for c in E["cells"]:
    for ax in axes[2:]:
        ax.axvline(c["s2_open"], color=GREY, lw=0.6, ls=":")

# ---------------- (b) cell 0 entry, (c) re-entry


def zoom(rowsel, tref, x0, x1, marks, tag):
    ax = fig.add_subplot(gsr[rowsel])
    clean(ax, last=True)
    ax.set_xlim(x0, x1)
    tr = t - tref
    ax.plot(tr, w["clk"] / VDD + 4.8, color=GREEN, lw=1.2)
    ax.text(x0 - 0.04, 5.3, "clk", ha="right", va="center", fontsize=FS_T, color=GREEN)
    ax.plot(tr, w["t0"] / VDD + 3.6, color=GREY, lw=1.2)
    ax.text(x0 - 0.04, 4.1, "$t_0$", ha="right", va="center", fontsize=FS_T, color=GREY)
    for j, s in enumerate(("s2", "s0", "s1")):
        off = 2.4 - 1.2 * j
        ax.plot(tr, w["%s_0" % s] / VDD + off, color=COL[s], lw=1.6)
        ax.text(x0 - 0.04, off + 0.5, NAME[s] % 0, ha="right", va="center", fontsize=FS_T, color=COL[s])
    ax.set_ylim(-0.3, 6.1)
    for (ta, tb, y, s) in marks:
        ta, tb = ta - tref, tb - tref
        ax.annotate("", xy=(tb, y), xytext=(ta, y), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.0,
                                                                    shrinkA=0, shrinkB=0))
        ax.text(tb + 0.1, y, s, ha="left", va="center", fontsize=FS_T)
        for tt in (ta, tb):
            ax.axvline(tt, color=GREY, lw=0.6, ls=":")
    ax.text(x0, 6.05, tag, fontsize=FS, va="top")
    ax.set_xlabel("time from the clock edge (ns)", fontsize=FS_S)
    return ax


c = E["cells"][0]
zoom(0, c["clk"], -0.3, 2.3,
     [(c["clk"], c["s2_open"], 3.0, "%.2f ns" % (c["s2_open"] - c["clk"])),
      (c["s2_open"], c["s0_open"], 1.75, "%.2f ns" % (c["s0_open"] - c["s2_open"])),
      (c["s0_open"], c["s1_close"], 0.3, "%.2f ns" % (c["s1_close"] - c["s0_open"]))], "(b)")
zoom(1, c["clk_re"], -0.3, 2.3,
     [(c["s1_open"], c["s0_close"], 0.6, "%.2f ns" % (c["s0_close"] - c["s1_open"]))], "(c)")
save_fig(fig, "sample_seq_02_waveform")
