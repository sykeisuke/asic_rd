"""Shared helpers of the layout-flow figures: layer colours and a rectangle painter.

Geometry comes from data/opt12_geometry.json and data/row_macros.json, written
by extract.py from the generator itself (genstub)."""
import json
import os

from matplotlib.patches import Rectangle

# drawing order and look per layer: (face, edge, alpha, hatch)
LAYERS = [
    ("nwell", "#FFF4C2", "#C8A800", 0.55, None),
    ("pplus", "none", "#D9822B", 1.0, "//"),
    ("nplus", "none", "#3F8F3F", 1.0, "\\\\"),
    ("comp", "#9BD39B", "#2E7D32", 0.9, None),
    ("poly2", "#E57373", "#B71C1C", 0.85, None),
    ("contact", "#202020", "#000000", 1.0, None),
    ("metal1", "#64B5F6", "#1565C0", 0.55, None),
    ("via1", "#0D47A1", "#0D47A1", 1.0, None),
    ("metal2", "#BA68C8", "#6A1B9A", 0.55, None),
    ("via2", "#4A148C", "#4A148C", 1.0, None),
    ("metal3", "#FFB74D", "#E65100", 0.6, None),
    ("via3", "#BF360C", "#BF360C", 1.0, None),
    ("metal4", "#4DB6AC", "#00695C", 0.45, None),
]
NICE = dict(nwell="N-well", pplus="P+ implant", nplus="N+ implant", comp="diffusion (COMP)",
            poly2="poly (gates)", contact="contact", metal1="Metal1", via1="via1",
            metal2="Metal2", via2="via2", metal3="Metal3", via3="via3", metal4="Metal4")


def load(name):
    with open(os.path.join("data", name)) as f:
        return json.load(f)


def paint(ax, rects, layers=None, lw=0.4, box=None):
    """Draw rects [(layer, x0, y0, x1, y1)] for the given layers, in LAYERS order."""
    want = set(layers) if layers else None
    for name, face, edge, alpha, hatch in LAYERS:
        if want is not None and name not in want:
            continue
        for l, x0, y0, x1, y1 in rects:
            if l != name:
                continue
            if box and (x1 < box[0] or x0 > box[2] or y1 < box[1] or y0 > box[3]):
                continue
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=face, edgecolor=edge,
                                   linewidth=lw, alpha=alpha, hatch=hatch))
