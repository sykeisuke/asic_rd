"""fig10_bias -- the bias requirement: smallest tested multiple of the ideal 1.931 uA per tail
finger from which the delay from the static trip is <= 12.5 ns at 4.5 and 40.5 LSB, at the 45
PVT cells (drawn S/D geometry; the controlled deck gives the same), and the delay against the
bias scale for this cell (45 cells) and for the 12-device comparator (its 4 cells in the record);
the macro's 3.25 uA = 1.683x marked. Data: data/bias_req.csv (runs/comparator/20261130T034438Z)."""
import csv
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from style import BLUE, FILL_GREEN, FILL_ORANGE, FS, FS_S, FS_T, GREEN, GREY, INK, RED, save_fig  # noqa: E402

allr = list(csv.DictReader(open(os.path.join("data", "bias_req.csv"))))
b = [r for r in allr if r["variant"] == "sw"]
base = [r for r in allr if r["variant"] == "base" and r["geom"] == "1"]
CORNERS = ["typical", "ss", "ff", "sf", "fs"]
TEMPS = ["0", "27", "85"]
VDDS = ["3", "3.3", "3.6"]
COLS = [(t, v) for t in TEMPS for v in VDDS]
MACRO = 1.683
SCALES = [0.8, 1, 1.2, 1.4, 1.6, 1.683, 1.8, 2, 2.5, 3, 4]
cell = {(r["geom"],) + tuple(r["cell"].split("_")): r for r in b}
same = all(cell[("0",) + k[1:]]["req_scale"] == cell[k]["req_scale"] for k in cell if k[0] == "1")

fig = plt.figure(figsize=(16, 6.0))
gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.05], wspace=0.18, left=0.05, right=0.99, top=0.86, bottom=0.12)
ax = fig.add_subplot(gs[0, 0])
vals = {(c, t, v): float(cell[("1", c, t, v)]["req_scale"]) for c in CORNERS for t, v in COLS}
for i, c in enumerate(CORNERS):
    for j, (t, v) in enumerate(COLS):
        x = vals[(c, t, v)]
        fc = FILL_GREEN if x <= 1.0 else (FILL_ORANGE if x <= MACRO else "#F8DADA")
        ax.add_patch(Rectangle((j, i), 1, 1, facecolor=fc, edgecolor="white", lw=1.5))
        ax.text(j + 0.5, i + 0.5, "%.1f" % x, ha="center", va="center", fontsize=FS_T + 0.5)
ax.set_xlim(0, 9)
ax.set_ylim(5, 0)
ax.set_yticks([q + 0.5 for q in range(5)])
ax.set_yticklabels(["tt" if c == "typical" else c for c in CORNERS], fontsize=FS_S)
ax.set_xticks([q + 0.5 for q in range(9)])
ax.set_xticklabels(["%s V" % ("3.0" if v == "3" else v) for _, v in COLS], fontsize=FS_T)
for q, tc in enumerate(TEMPS):
    ax.text(3 * q + 1.5, -0.12, "%s °C" % tc, ha="center", va="bottom", fontsize=FS_S)
for q in (3, 6):
    ax.axvline(q, color=INK, lw=1.2)
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.text(0, -0.75, "bias for ≤ 12.5 ns (× 1.931 µA), drawn S/D geometry", fontsize=FS, va="bottom")
ax.text(9, 5.55, "worst %.1f× (the smallest scale tested)%s" % (max(vals.values()),
                                                                  "; controlled deck identical" if same else ""),
        ha="right", va="top", fontsize=FS_S)

a = fig.add_subplot(gs[0, 1])
for r in b:
    if r["geom"] != "1":
        continue
    a.plot(SCALES, [float(r["delay_x%g" % s]) * 1e9 for s in SCALES], color=BLUE, lw=0.7, alpha=0.45)
for r in base:
    a.plot(SCALES, [float(r["delay_x%g" % s]) * 1e9 for s in SCALES], color=GREY, lw=1.4, ls="--", marker="o", ms=3)
a.axhline(12.5, color=RED, ls="--", lw=1.2)
a.text(3.95, 12.7, "12.5 ns", color=RED, ha="right", va="bottom", fontsize=FS_T)
a.axvline(1.0, color=BLUE, lw=1.0, ls=":")
a.axvline(MACRO, color=GREEN, lw=1.2, ls=":")
a.text(1.02, 20.5, "1.931 µA", color=BLUE, fontsize=FS_T, ha="left")
a.text(MACRO + 0.04, 19.3, "3.25 µA", color=GREEN, fontsize=FS_T, ha="left")
a.plot([], [], color=BLUE, label="this cell, 45 cells")
a.plot([], [], color=GREY, ls="--", marker="o", ms=3, label="12-device, tt + ss/85 (4 cells)")
a.legend(fontsize=FS_T, frameon=False, loc="upper right")
a.set_xscale("log")
a.set_xticks([0.8, 1, 1.4, 2, 3, 4])
a.set_xticklabels(["0.8", "1", "1.4", "2", "3", "4"])
a.minorticks_off()
a.set_ylim(0, 22)
a.set_xlabel("bias current / 1.931 µA")
a.set_ylabel("delay from the static trip (ns), drawn S/D")
save_fig(fig, "comparator_10_bias")
