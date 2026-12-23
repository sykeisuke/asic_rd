"""fig05_buildup -- comparator_opt12 as the generator draws it, layer group by layer group:
devices (diffusion, poly, implants, n-well), then contacts + Metal1, then via1 + Metal2,
then via2/3 + Metal3 + Metal4 and the pins. Every rectangle is the generator's
(data/opt12_geometry.json, extract.py; the stub reproduces the recorded 26.57 x 19.49 um)."""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

import lf  # noqa: E402
from style import FS_S, FS_T, INK, save_fig  # noqa: E402

g = lf.load("opt12_geometry.json")
R = g["rects"]
w, h = g["info"]["size_um"]
STAGES = [
    ("1  devices", ["nwell", "pplus", "nplus", "comp", "poly2"]),
    ("2  + contacts, Metal1", ["nwell", "comp", "poly2", "contact", "metal1"]),
    ("3  + via1, Metal2", ["nwell", "comp", "poly2", "metal1", "via1", "metal2"]),
    ("4  + via2/3, Metal3, Metal4, pins", ["nwell", "comp", "poly2", "metal1", "metal2", "via2",
                                           "metal3", "via3", "metal4"]),
]
fig, axes = plt.subplots(1, 4, figsize=(20, 4.9), gridspec_kw=dict(wspace=0.04))
for ax, (title, layers) in zip(axes, STAGES):
    lf.paint(ax, R, layers, lw=0.25)
    ax.set_xlim(-0.3, w + 0.3)
    ax.set_ylim(-0.3, h + 0.3)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=FS_S, loc="left", pad=26)
for s, x, y, layer in g["labels"]:
    if layer == "metal3_label":
        axes[3].text(x, y + (0.5 if y > h / 2 else -0.5), s, ha="center",
                     va="bottom" if y > h / 2 else "top", fontsize=FS_T, color=INK,
                     fontweight="bold")
# row names on the first panel, at the diffusion heights
for name, y in (("N", 2.2), ("PB", 8.2), ("PA", 11.2), ("P2", 16.3)):
    axes[0].text(-0.6, y, name, ha="right", va="center", fontsize=FS_T + 1)
axes[0].text(0, -1.6, f"{w:.2f} × {h:.2f} µm", fontsize=FS_T)
save_fig(fig, "layout_flow_05_buildup")
