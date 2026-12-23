"""fig11_macro -- the comparator in the four-cell Analog_top v9 (pre-layout). (a) where dout falls
relative to the plate's crossing of V_REF in the macro over 45 PVT cells (negative = before the
crossing: the cell's systematic trip offset, a per-cell pedestal), with the codes' shift from
typical; (b) one-cell VACASK transient noise by group at code 16 against the 0.25 LSB share.
Data: data/macro.json (runs/analog-top/20261217T014027Z, runs/analog-top-pvt/20261130T083549Z,
runs/cell-trannoise/20261130T083549Z and, with the extracted comparator_sk,
runs/cell-trannoise-pex-mars/20261222T063422Z)."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from style import BLUE, FILL_GREY, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

M = json.load(open(os.path.join("data", "macro.json")))
CORNERS = ["typical", "ss", "ff", "sf", "fs"]
TEMPS = ["0", "27", "85"]
VDDS = ["3", "3.3", "3.6"]
COLS = [(t, v) for t in TEMPS for v in VDDS]
cell = {(r["corner"], r["temp"], r["vdd"]): r for r in M["pvt"]}
assert len(cell) == 45

fig = plt.figure(figsize=(17, 6.2))
gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1], wspace=0.2, left=0.05, right=0.99, top=0.86, bottom=0.13)
ax = fig.add_subplot(gs[0, 0])
FILL = {-1: "#DCE9F7", 0: FILL_GREY, 1: "#FBE3CF"}
for i, c in enumerate(CORNERS):
    for j, (t, v) in enumerate(COLS):
        r = cell[(c, t, v)]
        dc = r["dcode"][0]
        ax.add_patch(Rectangle((j, i), 1, 1, facecolor=FILL.get(dc, "#F8DADA"), edgecolor="white", lw=1.5))
        ax.text(j + 0.5, i + 0.38, "%.1f" % ((r["cmp_delay_min_ns"] + r["cmp_delay_max_ns"]) / 2), ha="center",
                va="center", fontsize=FS_T + 0.5)
        ax.text(j + 0.5, i + 0.75, "%+d/%+d/%+d/%+d" % tuple(r["dcode"]), ha="center", va="center",
                fontsize=FS_T - 2.5, color=GREY)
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
ax.text(0, -0.75, "dout fall − plate crossing of V$_{REF}$ in the macro (ns); grey: codes − typical, cells 0..3",
        fontsize=FS, va="bottom")
lo = min(r["cmp_delay_min_ns"] for r in M["pvt"])
hi = max(r["cmp_delay_max_ns"] for r in M["pvt"])
ax.text(9, 5.55, "range %.1f .. %.1f ns; typical codes %s (ideal %s); blue −1, orange +1 code at cell 0"
        % (lo, hi, "/".join(map(str, M["codes"])), "/".join(map(str, M["codes_ideal"]))),
        ha="right", va="top", fontsize=FS_S)

a = fig.add_subplot(gs[0, 1])
G, X = M["noise_c16_groups"], M["noise_ext_c16_groups"]
items = [("switches", G["sw"], X["sw"], BLUE), ("comparator", G["cmp"], X["cmp"], GREEN),
         ("ramp", G["ramp"], X["ramp"], ORANGE), ("latch", G["ff"], X["ff"], PURPLE),
         ("total (all noisy)", M["noise_c16_total"], M["noise_ext_c16_total"], INK)]
SE = {"total (all noisy)": (M["noise_c16_se"], M["noise_ext_c16_se"])}
for k, (n, v, x, c) in enumerate(items):
    y = len(items) - 1 - k
    se = SE.get(n, (0, 0))
    for dy, val, alpha, e in ((0.19, v, 0.35, se[0]), (-0.19, x, 0.9, se[1])):
        a.barh(y + dy, val, 0.34, color=c, alpha=alpha)
        if e:
            a.errorbar(val, y + dy, xerr=e, color=GREY, capsize=3)
        a.text(val + e + 0.003, y + dy, "%.4f" % val, va="center", fontsize=FS_T)
a.axvline(0.25, color=RED, ls="--", lw=1.2)
a.text(0.247, len(items) - 0.5, "0.25 LSB share", color=RED, ha="right", va="center", fontsize=FS_T)
a.text(0.247, 1.5, "light: schematic\nsolid: extracted comparator", ha="right", va="center", fontsize=FS_S)
a.text(0.247, 0.0, "code 240 total:\n%.4f / %.4f LSB" % (M["noise_c240_total"], M["noise_ext_c240_total"]),
       ha="right", va="center", fontsize=FS_S)
a.set_yticks(range(len(items)))
a.set_yticklabels([n for n, *_ in items][::-1], fontsize=FS_S)
a.set_xlim(0, 0.27)
a.set_xlabel("transient noise of the code at 16.5 LSB (LSB rms), one group noisy")
a.set_title("one cell, VACASK transient noise", fontsize=FS_S, loc="left")
save_fig(fig, "comparator_11_macro")
