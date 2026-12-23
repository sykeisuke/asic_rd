"""fig04 -- the 1x0p5 pad map to scale.
Positions: data/padring.json (ring of the template slot). Signals: padmap.py (chip_core.sv).
Macro sizes: digital from data/phys.json (metrics.csv), analog 260 x 198 um."""
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle

import style

style.set_block(__file__)
import dg  # noqa: E402
from padmap import CAT, classify  # noqa: E402
from style import BLUE, FILL_GREEN, FS_S, FS_T, GREEN, GREY, INK, ORANGE  # noqa: E402

P = dg.load("padring.json")
X1, Y1 = P["die"][2], P["die"][3]
SZ = P["pad_sizes"]
PH = dg.load("phys.json")
MAC = {"i_chip_core.u_digital": (PH["die_um"][0], PH["die_um"][1], "digital", GREEN, FILL_GREEN),
       "i_chip_core.u_analog": (260.0, 198.0, "analog", ORANGE, "#FDF0E6")}


def rect(p):
    """placed footprint of a pad from its origin, orientation and LEF size"""
    w, h = SZ[p["cell"]]
    x, y, o = p["x"], p["y"], p["orient"]
    if o in ("N", "FN", "S", "FS"):
        return x, y, w, h
    return x, y, h, w


def side(p):
    x, y, w, h = rect(p)
    if y < 100 and w <= 100:
        return "S"
    if y > Y1 - 500 and w <= 100:
        return "N"
    if x < 100:
        return "W"
    return "E"


def draw(full=True):
    fig, ax = plt.subplots(figsize=(15, 15 * (Y1 + 420) / X1))
    ax.set_xlim(-20, X1 + 20)
    ax.set_ylim(-440, Y1 + 20)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), X1, Y1, fc="white", ec=INK, lw=1.4))
    ax.add_patch(Rectangle((442, 442), 3490 - 442, 2089 - 442, fc="none", ec=GREY, lw=0.8, ls="--"))
    centers = {}
    for p in P["pads"]:
        c = classify(p["inst"], p["cell"])
        if c is None:
            continue
        lab, cat, dest = c
        _, ec, fc = CAT[cat]
        x, y, w, h = rect(p)
        ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=0.9 if cat != "brk" else 0.0, zorder=2))
        if not lab:
            continue
        s = side(p)
        if s in ("N", "S"):
            ax.text(x + w / 2, y + h / 2, lab, rotation=90, ha="center", va="center", fontsize=10,
                    color=INK if cat != "unused" else GREY, zorder=3)
        else:
            ax.text(x + w / 2, y + h / 2, lab, ha="center", va="center", fontsize=10, color=INK, zorder=3)
        # inner (core-side) edge midpoint for fly lines
        centers[p["inst"]] = ({"S": (x + w / 2, y + h), "N": (x + w / 2, y), "W": (x + w, y + h / 2),
                               "E": (x, y + h / 2)}[s], dest, cat)
    # macros
    boxes = {}
    for inst, (w, h, name, ec, fc) in MAC.items():
        m = P["macros"][inst]
        ax.add_patch(Rectangle((m["x"], m["y"]), w, h, fc=fc, ec=ec, lw=1.4, zorder=3))
        ax.text(m["x"] + w / 2, m["y"] + h / 2, name, ha="center", va="center", fontsize=FS_T - 2,
                color=ec, zorder=4, rotation=0)
        boxes[inst] = (m["x"], m["y"], w, h)
    bb = dict(fc="white", ec="none", pad=1.5)
    ax.text(boxes["i_chip_core.u_digital"][0] + 10, boxes["i_chip_core.u_digital"][1] - 25,
            "digital block  %.0f × %.0f µm" % tuple(PH["die_um"]), fontsize=FS_T - 1, color=GREEN, ha="left", va="top",
            zorder=5, bbox=bb)
    ax.text(boxes["i_chip_core.u_analog"][0] + 275, boxes["i_chip_core.u_analog"][1] + 80,
            "analog macro  260 × 198 µm", fontsize=FS_T - 1, color=ORANGE, ha="left",
            va="bottom", zorder=5, bbox=bb)
    # provider ID cells
    for k, m in P["macros"].items():
        if k.startswith("i_chip_core"):
            continue
        ax.plot([m["x"]], [m["y"]], "s", ms=3, color=GREY)
    # fly lines (logical, not the routed wires)
    if full:
        for inst, (pt, dest, cat) in centers.items():
            if not dest:
                continue
            col = CAT[cat][1]
            for d in dest:
                if d == "G":
                    d = "D"
                bx, by, bw, bh = boxes["i_chip_core.u_digital" if d == "D" else "i_chip_core.u_analog"]
                tgt = (bx + bw / 2, by + bh / 2)
                ax.plot([pt[0], tgt[0]], [pt[1], tgt[1]], color=col, lw=0.5, alpha=0.55, zorder=1)
    ax.text(X1 - 10, -14, "die 3932 × 2531 µm  (wafer.space 1x0p5)", ha="right", va="top", fontsize=FS_S)
    return fig, ax


fig, ax = draw()
order = ["core", "io", "avdd", "clkin", "out", "in", "unused", "analog"]
handles = [Patch(fc=CAT[k][2], ec=CAT[k][1], label=CAT[k][0]) for k in order]
ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.115), fontsize=FS_T,
          frameon=False, ncol=3)
dg.save(fig, "digital_04_padmap")

from collections import Counter  # noqa: E402

cnt = Counter(c[1] for c in (classify(p["inst"], p["cell"]) for p in P["pads"]) if c and c[1] not in ("brk", "cor"))
want = {"core": 2, "io": 14, "avdd": 2, "clkin": 6, "out": 14, "in": 4, "unused": 26, "analog": 4}      # the table on slide 10
assert dict(cnt) == want, cnt
