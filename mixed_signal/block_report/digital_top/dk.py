"""dk -- helpers of the open-item slides of the digital part and the chip (fig_f*.py). The look is analog_top/slide_kit.py."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "analog_top")]      # style.py, slide_kit.py
import style  # noqa: E402

style.set_block(__file__)
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

import slide_kit as K  # noqa: E402

AMBER = "#9A6A00"
B = {"weight": "bold"}


def chip():
    """Numbers of the chip build: data/chip.json, written from the build's record by the owner of this folder."""
    return json.load(open(os.path.join(HERE, "data", "chip.json")))


def steps(fig, p, rows, y=None, dy=0.075, size=12, num_w=0.085):
    out = [[(r[0], {"weight": "bold", "color": K.GD}), r[1]] for r in rows]
    return K.table(fig, p.xl, p.xr, p.yc if y is None else y, out, cols=[(0.0, "left"), (num_w, "left")], dy=dy, size=size)


def canvas(fig, x0, y0, x1, y1, w=100, h=100):
    ax = fig.add_axes([x0, y0, x1 - x0, y1 - y0])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return ax


def blk(ax, x, y, w, h, label="", fc=K.FILL, ec=K.GD, size=11, lw=1.5):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw))
    if label:
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=size, color=ec, weight="bold")


def arr(ax, a, b, color=K.INK, lw=1.3):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, color=color, lw=lw, shrinkA=0, shrinkB=0))


def line(ax, pts, color=K.INK, lw=1.3):
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=lw, solid_capstyle="butt")


def lab(ax, x, y, s, size=10.5, color=K.INK, ha="center", va="center", weight="normal"):
    ax.text(x, y, s, ha=ha, va=va, fontsize=size, color=color, weight=weight)


def para(fig, x, y, s, size=12, color=K.INK, weight="normal"):
    """Text block; returns the y under it."""
    K.txt(fig, x, y, s, size=size, color=color, weight=weight)
    return y - (s.count("\n") + 1) * size * 1.33 / 72.0 / K.PH


def save(fig, key, name, links=()):
    """fig/<key>_<name>.png of the whole slide and the .json (title, links) that make_pdf.py reads."""
    out = os.path.join(HERE, "fig", "%s_%s" % (key, name))
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    bbs = [(t.get_window_extent(r), t.get_text()[:30]) for t in fig.texts if t.get_text().strip()]
    for i, (a, s) in enumerate(bbs):
        if a.x0 < 0 or a.x1 > W * 0.985 or a.y0 < 0 or a.y1 > H:
            print("CLIP %s: %r" % (key, s))
        for b, q in bbs[i + 1:]:
            if min(a.x1, b.x1) - max(a.x0, b.x0) > 3 and min(a.y1, b.y1) - max(a.y0, b.y0) > 3:
                print("OVERLAP %s: %r | %r" % (key, s, q))
    fig.savefig(out + ".png", dpi=K.DPI, facecolor="white")
    title = fig.texts[0].get_text()
    K.plt.close(fig)
    style._flatten(out + ".png")
    json.dump({"title": title, "links": [list(x) for x in links], "vectors": []}, open(out + ".json", "w"))
    print("wrote", os.path.basename(out))
