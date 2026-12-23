"""lc -- shared helpers of the layout_compare slides: the record and the layout renders."""
import json
import os

import matplotlib.image as mpimg
import numpy as np

R = json.load(open(os.path.join("data", "records.json")))
RUNS, DOC = R["runs"], R["doc"]

# one colour per flow, used on every slide
CA = "#8C5A1E"   # A  cicpy
CB = "#0F4C36"   # B  gdsfactory alone (slide_kit green)
CC = "#1F6FB2"   # C  gdsfactory + LibreLane


def m(run, key):
    return RUNS[run]["metrics"][key]


def path(run):
    return RUNS[run]["run"]


def render(fig, key, x0, y0, x1, y1, pad=6):
    """Show data/render_<key>.png cropped to its drawn extent, aspect kept, on black."""
    a = mpimg.imread(os.path.join("data", "render_%s.png" % key))
    lum = a[..., :3].max(axis=2)
    ys, xs = np.where(lum > 0.12)
    a = a[max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad]
    ax = fig.add_axes([x0, y0, x1 - x0, y1 - y0])
    ax.imshow(a, interpolation="lanczos")
    ax.set_facecolor("black")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_anchor("C")
    return ax
