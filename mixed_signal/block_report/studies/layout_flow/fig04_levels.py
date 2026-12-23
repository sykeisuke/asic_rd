"""fig04_levels -- how the generator places the gate straps: interval colouring.
Each net's strap runs from its first to its last gate contact (and to its M3 vertical);
two nets share a level only if their straps are at least GAP apart. Levels a person fixed
in the generator (BUF_STRAPS / PAIR_STRAPS of comparator_opt12.py) are dashed.
Data: data/opt12_geometry.json level_calls 0 (N row straps) and 2 (PB row straps),
recorded by wrapping the generator's own _levels() (extract.py)."""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

import lf  # noqa: E402
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

g = lf.load("opt12_geometry.json")
calls = g["level_calls"]
GAP, LEVEL = g["consts"]["GAP"], g["consts"]["LEVEL"]
COL = dict(vss=GREY, left=GREEN, outa=BLUE, outb=PURPLE, outc="#B48AD8", inn=RED, inp="#0070C0",
           tie_l="#9E9E9E", tie_r="#9E9E9E")
PANELS = [(0, "N row: gate straps"), (2, "PB row: gate straps (pair + buffers)")]

fig, axes = plt.subplots(1, 2, figsize=(18, 4.8), gridspec_kw=dict(wspace=0.12))
for ax, (ci, title) in zip(axes, PANELS):
    c = calls[ci]
    forced = c["forced"]
    x_lo = min(it[1] for it in c["items"])
    for net, x0, x1 in c["items"]:
        k = c["lv"][net]
        is_forced = net in forced and k == forced[net]
        ax.add_patch(Rectangle((x0 - x_lo, k * LEVEL - 0.19), x1 - x0, 0.38,
                               facecolor=COL.get(net, INK), alpha=0.75,
                               edgecolor=ORANGE if is_forced else "none",
                               linestyle="--", linewidth=2.0))
        ax.text((x0 + x1) / 2 - x_lo, k * LEVEL + 0.26, net, ha="center", va="bottom",
                fontsize=FS_T + 1)
    n = c["n"]
    for k in range(n):
        ax.axhline(k * LEVEL, color=GREY, lw=0.4, ls=":", zorder=0)
    ax.set_yticks([k * LEVEL for k in range(n)])
    ax.set_yticklabels([f"level {k}" for k in range(n)])
    xmax = max(it[2] for it in c["items"]) - x_lo
    ax.set_xlim(-0.4, xmax + 0.4)
    ax.set_ylim(-0.5, (n - 1) * LEVEL + 0.75)
    ax.set_xlabel("x along the row (µm)")
    ax.set_title(title, fontsize=FS_S, loc="left")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
axes[0].text(0.0, -0.36, f"same level only if ≥ {GAP:.2f} µm apart; levels {LEVEL:.2f} µm pitch from the diffusion",
             transform=axes[0].transAxes, fontsize=FS_T, color=GREY)
axes[1].text(0.0, -0.36, "dashed orange: level fixed by a person in the generator",
             transform=axes[1].transAxes, fontsize=FS_T, color=ORANGE)
save_fig(fig, "layout_flow_04_levels")
