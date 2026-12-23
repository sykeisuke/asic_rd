"""fig06_librelane -- path B: what LibreLane sees and what it returns.
Left: row macro cmp_row_p1 as gdsfactory draws it (data/row_macros.json, the generator's
rectangles). Middle: the same macro as its LEF abstract (misc/librelane/build_pnr.py lef():
SIZE, one Metal3 pin per net, OBS over Metal1/Metal2 and over Metal3 except 0.3 um around
the pins). Right: comparator_pnr routed by OpenROAD inside LibreLane, KLayout render
(misc/assets/comparator_pnr.png, runs/comparator-layout/20261113T094127Z)."""
import style

style.set_block(__file__)
import matplotlib.image as mpimg  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

import lf  # noqa: E402
from style import FS_S, FS_T, GREY, INK, save_fig  # noqa: E402

M = lf.load("row_macros.json")["cmp_row_p1"]
w, h = M["size"]
fig = plt.figure(figsize=(20, 6.4))
gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 0.62], height_ratios=[1, 1], wspace=0.05,
                      hspace=0.32)
a1 = fig.add_subplot(gs[0, 0])
a2 = fig.add_subplot(gs[1, 0])
a3 = fig.add_subplot(gs[:, 1])

lf.paint(a1, M["rects"], lw=0.25)
a1.set_title("cmp_row_p1 in gdsfactory: every shape", fontsize=FS_S, loc="left")

# LEF abstract
a2.add_patch(Rectangle((0, 0), w, h, facecolor="#EEEEEE", edgecolor=INK, lw=1.0,
                       hatch="///", alpha=0.9))
for net, layer, x0, y0, x1, y1 in M["pins"]:
    a2.add_patch(Rectangle((x0 - 0.3, y0 - 0.3), x1 - x0 + 0.6, y1 - y0 + 0.6, facecolor="white",
                           edgecolor="none"))
    a2.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#FFB74D", edgecolor="#E65100",
                           lw=0.8))
    a2.text((x0 + x1) / 2, y0 - 0.25, net, ha="center", va="top", fontsize=FS_T, rotation=90)
a2.set_title("the same macro as LibreLane sees it: LEF abstract", fontsize=FS_S, loc="left")
a2.text(0, -2.6, f"SIZE {w:.2f} × {h:.2f} µm; hatched = OBS (Metal1, Metal2 everywhere, Metal3 except at pins); "
        f"orange = Metal3 pins", fontsize=FS_T, color=GREY, va="top")
for a in (a1, a2):
    a.set_xlim(-0.5, w + 0.5)
    a.set_ylim(-2.4 if a is a2 else -0.5, h + 0.5)
    a.set_aspect("equal")
    a.axis("off")

img = mpimg.imread("data/comparator_pnr.png")
lit = (img[:, :, :3].max(axis=2) > 0.05).nonzero()        # the drawing, without KLayout's black margin
r0, r1, c0, c1 = lit[0].min(), lit[0].max(), lit[1].min(), lit[1].max()
a3.imshow(img[max(r0 - 6, 0):r1 + 7, max(c0 - 6, 0):c1 + 7])
a3.axis("off")
a3.set_title("comparator_pnr: rows placed by script, wires by OpenROAD", fontsize=FS_S, loc="left")
save_fig(fig, "layout_flow_06_librelane")
