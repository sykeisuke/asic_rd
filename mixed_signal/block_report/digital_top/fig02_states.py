"""fig02 -- the controller's states, and its outputs in each state.
From digital/parallel_wilkinson_controller/parallel_wilkinson_controller.v."""
from matplotlib.patches import Ellipse

import style

style.set_block(__file__)
import dg  # noqa: E402
from dg import box, text  # noqa: E402
from style import FILL_GREEN, FS, FS_S, GREEN, GREY, INK, ORANGE, RED  # noqa: E402

fig, ax = dg.canvas(11, 6.2, (-0.4, 25.4), (0.0, 14.0))
S = {"IDLE": (3.4, 11.4, "follow the input"), "SAMPLE": (12.5, 11.4, "4 clocks"), "WAIT": (21.6, 11.4, "6 clocks"),
     "CONVERT": (21.6, 3.6, "count 0 … 255"), "DRAIN": (12.5, 1.8, "1 clock"), "RETRACK": (3.4, 3.6, "1 clock")}
for n, (x, y, s) in S.items():
    col = RED if n == "DRAIN" else GREEN
    ax.add_patch(Ellipse((x, y), 6.4, 3.4, fc="#FBE5E5" if n == "DRAIN" else FILL_GREEN, ec=col, lw=1.6, zorder=2))
    text(ax, x, y + 0.45, n, size=FS, color=col)
    text(ax, x, y - 0.6, s, size=FS_S, color=INK)


def arc(a, b, lab="", at=(0, 0), color=INK, ha="center"):
    ax.annotate("", xy=b, xytext=a, zorder=3, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6, mutation_scale=15))
    if lab:
        text(ax, *at, lab, size=FS_S, color=color, ha=ha)


arc((6.6, 11.4), (9.3, 11.4), "start", (7.95, 12.0))
arc((15.7, 11.4), (18.4, 11.4))
arc((21.6, 9.7), (21.6, 5.3), "ramp released,\ncounter starts", (21.2, 7.5), ha="right")
arc((18.5, 4.2), (6.5, 4.2), "all four cells decided", (12.5, 4.8), color=GREEN)
arc((18.9, 2.7), (15.6, 2.0), "count 255", (18.4, 1.4), color=RED)
arc((9.4, 2.0), (6.1, 2.7), color=RED)
arc((3.4, 5.3), (3.4, 9.7), "done", (3.8, 7.5), ha="left")
dg.save(fig, "digital_02_states")

fig, ax = dg.canvas(11, 4.2, (0, 25.4), (0, 6.4))
cols = ["IDLE", "SAMPLE", "WAIT", "CONVERT", "DRAIN", "RETRACK"]
rows = [("acq", "1 0 0 0 0 0".split(), ORANGE), ("ramp_rst", "1 1 1 0 1 1".split(), ORANGE),
        ("conversion_busy", "0 1 1 1 1 1".split(), INK), ("counter", ["held", "held", "held", "+1", "held", "held"], GREEN)]
X0, CW, RH = 5.6, 3.25, 1.2
for i, c in enumerate(cols):
    box(ax, X0 + i * CW, 5.0, X0 + (i + 1) * CW, 6.2, c, color=GREEN, fill=FILL_GREEN, size=FS_S)
for j, (sig, vals, col) in enumerate(rows):
    y = 5.0 - (j + 1) * RH
    box(ax, 0.2, y, X0, y + RH, None, color=GREY, fill="white", lw=0.8)
    text(ax, 0.45, y + RH / 2, sig, size=FS_S, color=col, ha="left")
    for i, v in enumerate(vals):
        box(ax, X0 + i * CW, y, X0 + (i + 1) * CW, y + RH, v, color=GREY, size=FS_S, lw=0.8, tcolor=col,
            fill="#FDF0E6" if v == "1" and col == ORANGE else "white")
dg.save(fig, "digital_02b_outputs")
