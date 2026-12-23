"""fig03_finger -- how one diffusion is drawn: the load segment of the N row of comparator_opt12
(vss D vss XLOADD left D vss XLOADM outa D vss), cropped from the generator's own rectangles,
with the dimensions the generator computes from gf180mcu.drc numbers (comparator_d.py constants).
Data: data/opt12_geometry.json (extract.py)."""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

import lf  # noqa: E402
from style import BLUE, FS_S, FS_T, INK, RED, save_fig  # noqa: E402

g = lf.load("opt12_geometry.json")
K = g["consts"]
seg = g["rows"]["N"]["segs"][0]
L, W = seg["L"], seg["W"]
# the N-row load diffusion: the lowest COMP strip that is not a tap (taps are 0.4 um wide strips)
comps = sorted([r for r in g["rects"] if r[0] == "comp" and (r[3] - r[1]) > 1 and (r[4] - r[2]) < 1.2
                and r[2] > 1.0], key=lambda r: (r[2], r[1]))
_, cx0, cy0, cx1, cy1 = comps[0]
assert abs((cx1 - cx0) - (2 * K["SD_END"] + 5 * L + 4 * K["SD"])) < 1e-6
box = (cx0 - 0.8, -0.1, cx1 + 1.0, cy1 + 3.3)

fig, ax = plt.subplots(figsize=(15, 8.2))
lf.paint(ax, [r for r in g["rects"] if r[2] < cy1 + 2.0],
         ["comp", "poly2", "contact", "metal1", "via1", "metal2"], lw=0.6, box=box)
ax.set_xlim(box[0], box[2])
ax.set_ylim(box[1], box[3])
ax.set_aspect("equal")
ax.axis("off")

seq = seg["seq"]
gx = [cx0 + K["SD_END"] + i * (L + K["SD"]) for i in range(5)]
for i, x in enumerate(gx):
    dev = seq[2 * i + 1][0]
    ax.text(x + L / 2, cy1 + 2.75, "D" if dev == "DUMMY" else dev, ha="center", fontsize=FS_T + 1,
            rotation=0, color=INK, fontweight="bold" if dev != "DUMMY" else "normal")
    ax.plot([x, x], [cy1, cy1 + 2.3], color=RED, lw=0.5, ls=":")
    ax.plot([x + L, x + L], [cy1, cy1 + 2.3], color=RED, lw=0.5, ls=":")
dx = [cx0 + K["ENC"] + K["CON"] / 2] + [x + L + K["SD"] / 2 for x in gx[:-1]] + [cx1 - K["ENC"] - K["CON"] / 2]
for x, net in zip(dx, seq[0::2]):
    ax.text(x, cy0 - 0.12, net, ha="center", va="top", fontsize=FS_T, color=BLUE)


def dim(x0, x1, y, text, above=True):
    ax.annotate("", xy=(x0, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="<|-|>", color=RED, lw=1.0, mutation_scale=9,
                                shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2, y + (0.06 if above else -0.06), text, ha="center",
            va="bottom" if above else "top", fontsize=FS_T, color=RED)


ytop = cy1 + 2.2
ax.plot([cx0, cx0], [cy1, ytop + 0.1], color=RED, lw=0.5, ls=":")
dim(cx0, gx[0], ytop, f"{K['SD_END']:.2f}")
dim(gx[0], gx[0] + L, ytop, f"L {L:.2f}")
dim(gx[0] + L, gx[1], ytop, f"{K['SD']:.2f}")
dim(gx[1], gx[1] + L, ytop, f"L {L:.2f}")
ax.text(cx1 + 0.1, cy0 + W / 2, f"W {W:.1f}", va="center", fontsize=FS_T, color=RED)
# the gate straps of this row and the level the generator gave each (level_calls[0])
lv = g["level_calls"][0]["lv"]
for net in ("vss", "left", "outa"):
    ys = cy1 + K["G0"] + K["LEVEL"] * lv[net]
    ax.text(box[0] + 0.05, ys, f"{net} strap", va="center", fontsize=FS_T, color=BLUE)
ax.text(box[0] + 0.05, box[3] - 0.15, "N row, load diffusion of comparator_opt12", fontsize=FS_S,
        va="top")
save_fig(fig, "layout_flow_03_finger")
