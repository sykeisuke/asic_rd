"""fig10_pvt -- f003 vs GP over 45 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V), ideal constant
bias, and the delay against the bench bias at the slowest cells (data/compare_pvt.csv, compare_bias.csv,
compare.json; runs/comparator-gp/20261117T003434Z). Heat maps: delay from the static trip (ns), green
within 12.5 ns, red over (reported, not gated: ADR 0015), worst cell boxed."""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from style import BLUE, FILL_GREEN, FS, FS_S, FS_T, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

rows = list(csv.DictReader(open(os.path.join("data", "compare_pvt.csv"))))
bias = list(csv.DictReader(open(os.path.join("data", "compare_bias.csv"))))
C = json.load(open(os.path.join("data", "compare.json")))
CORNERS = ["typical", "ss", "ff", "sf", "fs"]
TEMPS = ["0.0", "27.0", "85.0"]
VDDS = ["3.0", "3.3", "3.6"]
COLS = [(t, v) for t in TEMPS for v in VDDS]
FILL_RED = "#F8DADA"
GATE = 12.5

fig = plt.figure(figsize=(17, 9.6))
for k, des in enumerate(("f003", "gp")):
    cell = {(r["corner"], r["temp"], r["vdd"]): r for r in rows if r["design"] == des}
    assert len(cell) == 45
    vals = {key: float(r["delay"]) * 1e9 for key, r in cell.items()}
    worst = max(vals, key=vals.get)
    ax = fig.add_axes([0.05, 0.56 - 0.50 * k, 0.50, 0.36])
    nover = 0
    for i, c in enumerate(CORNERS):
        for j, (t, v) in enumerate(COLS):
            x = vals[(c, t, v)]
            over = x > GATE
            nover += over
            ax.add_patch(Rectangle((j, i), 1, 1, facecolor=FILL_RED if over else FILL_GREEN, edgecolor="white", lw=1.5))
            ax.text(j + 0.5, i + 0.5, "%.2f" % x, ha="center", va="center", fontsize=FS_T)
    wi, wj = CORNERS.index(worst[0]), COLS.index((worst[1], worst[2]))
    ax.add_patch(Rectangle((wj, wi), 1, 1, facecolor="none", edgecolor=RED, lw=2.4))
    ax.set_xlim(0, 9)
    ax.set_ylim(5, 0)
    ax.set_yticks([q + 0.5 for q in range(5)])
    ax.set_yticklabels(CORNERS, fontsize=FS_S)
    ax.set_xticks([q + 0.5 for q in range(9)])
    ax.set_xticklabels(["%s V" % v for _, v in COLS], fontsize=FS_T)
    for q, tc in enumerate(TEMPS):
        ax.text(3 * q + 1.5, -0.12, "%s °C" % tc.split(".")[0], ha="center", va="bottom", fontsize=FS_S)
    for q in (3, 6):
        ax.axvline(q, color=INK, lw=1.2)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    pv = C["pvt"][des]
    name = "f003 (drawn)" if des == "f003" else "GP pick"
    ax.text(0, -0.75, "%s: delay from the static trip (ns), ideal bias" % name, fontsize=FS, va="bottom",
            color=ORANGE if des == "f003" else BLUE)
    ax.text(9, 5.5, "%d/45 within 12.5 ns; worst %s/%s °C/%s V %.2f ns;  fall > 6 ns at %d cells (max %.2f ns, "
            "waived);  noise max %.3f mV < 1.2" % (45 - nover, worst[0], worst[1].split(".")[0], worst[2], vals[worst],
                                                  pv["cells_fall_over_6"], pv["fall_max"] * 1e9, pv["noise_max"] * 1e3),
            ha="right", va="top", fontsize=FS_T + 0.5)
    assert nover == pv["cells_over_12p5"]

# ---- delay vs bias at the slowest cells
ax = fig.add_axes([0.63, 0.12, 0.35, 0.76])
for des, col in (("f003", ORANGE), ("gp", BLUE)):
    for cl, ls in (("typical_27_3.3", ":"), ("ss_85_3", "--"), ("ss_85_3.6", "-")):
        pts = sorted((float(r["scale"]), float(r["delay"]) * 1e9) for r in bias if r["design"] == des and r["cell"] == cl)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], ls, color=col, lw=1.8, marker="o", ms=4,
                label="%s, %s" % ("f003" if des == "f003" else "GP", cl.replace("_", "/")))
    req = C["bias"][des]
    ax.plot(req["worst_scale"], GATE, "v", color=col, ms=11, mec=INK)
    ax.text(req["worst_scale"], GATE + (0.35 if des == "gp" else -0.35),
            "%.2fx" % req["worst_scale"], color=col, fontsize=FS_S, ha="center", va="bottom" if des == "gp" else "top")
ax.axhline(GATE, color=RED, lw=1.4)
ax.axvline(1.0, color=GREY, lw=1, ls=":")
ax.text(1.77, GATE + 0.1, "12.5 ns", color=RED, fontsize=FS_T, ha="right", va="bottom")
ax.set_xlabel("bench bias / design bias (f003 1.931 µA, GP 3.598 µA)", fontsize=FS_S)
ax.set_ylabel("delay from the static trip (ns)", fontsize=FS_S)
ax.tick_params(labelsize=FS_T)
ax.legend(fontsize=FS_T - 1, frameon=False, loc="upper right")
ax.set_title("bias needed for 12.5 ns at the slowest cell (ss/85/3.6)", fontsize=FS_S)
save_fig(fig, "comparator_gp_10_pvt")
