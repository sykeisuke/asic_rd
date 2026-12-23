"""fk -- helpers of the open-item slides (fig_f*.py): data loading, numbered steps, small drawing
parts for block diagrams and circuit sketches. The look is slide_kit's; nothing here changes it.

Circuit sketches follow the repository's drawing rule: devices, net labels, values. Explanations go in
the panel text beside them.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))          # style.py of block_report

import numpy as np  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle  # noqa: E402

import slide_kit as K  # noqa: E402

DATA = os.path.join(HERE, "data")
MONO = "DejaVu Sans Mono"
B = {"weight": "bold"}
G = {"weight": "bold", "color": K.GD}
M = {"color": K.MUTED}
R = {"weight": "bold", "color": K.RED}
SCH, LAY = K.PAIR, "#C77700"        # schematic, after layout (typical); a miss is K.RED


def load(name):
    return json.load(open(os.path.join(DATA, name)))


def wave():
    return np.load(os.path.join(DATA, "f_wave.npz"))


def steps(fig, p, rows, y=None, dy=0.075, size=12, num_w=0.085, x0=None, x1=None):
    """Numbered list: rows of (number, text) or (number, text, colour)."""
    N = {"weight": "bold", "color": K.GD}
    out = []
    for r in rows:
        kw = {"color": r[2]} if len(r) > 2 else {}
        out.append([(r[0], N), (r[1], kw)])
    return K.table(fig, p.xl if x0 is None else x0, p.xr if x1 is None else x1, p.yc if y is None else y, out,
                   cols=[(0.0, "left"), (num_w, "left")], dy=dy, size=size)


def canvas(fig, x0, y0, x1, y1, w=100, h=100):
    ax = fig.add_axes([x0, y0, x1 - x0, y1 - y0])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return ax


def blk(ax, x, y, w, h, label="", fc=K.FILL, ec=K.GD, size=11.5, color=None, ls="-", lw=1.5, weight="bold"):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, ls=ls, zorder=2))
    if label:
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=size, color=color or ec,
                weight=weight, zorder=3, linespacing=1.1)


def arr(ax, a, b, color=K.INK, ls="-", lw=1.3, style="-|>"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=10, color=color, lw=lw, ls=ls,
                                 shrinkA=0, shrinkB=0, zorder=4))


def lab(ax, x, y, s, size=10.5, color=K.INK, ha="center", va="center", weight="normal", mono=False):
    kw = {"family": MONO} if mono else {}
    ax.text(x, y, s, ha=ha, va=va, fontsize=size, color=color, weight=weight, zorder=6, **kw)


def wire(ax, pts, color=K.INK, lw=1.4, ls="-", z=3):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=z, solid_capstyle="round", solid_joinstyle="miter")


def dot(ax, x, y, color=K.INK, r=0.9):
    ax.add_patch(Circle((x, y), r, fc=color, ec=color, zorder=5))


def pin(ax, x, y, color=K.INK, r=1.0):
    ax.add_patch(Circle((x, y), r, fc="white", ec=color, lw=1.3, zorder=5))


def cap_h(ax, x, y, gap=2.0, h=7.0, color=K.INK, lw=1.8):
    """capacitor in a horizontal wire, plates vertical, centred on (x, y)."""
    for dx in (-gap / 2, gap / 2):
        ax.plot([x + dx, x + dx], [y - h / 2, y + h / 2], color=color, lw=lw, zorder=4)


def cap_v(ax, x, y, gap=2.4, w=6.0, color=K.INK, lw=1.8):
    """capacitor in a vertical wire, plates horizontal, centred on (x, y)."""
    for dy in (-gap / 2, gap / 2):
        ax.plot([x - w / 2, x + w / 2], [y + dy, y + dy], color=color, lw=lw, zorder=4)


def gnd(ax, x, y, color=K.INK, w=5.0):
    for i, f in enumerate((1.0, 0.62, 0.26)):
        ax.plot([x - w * f / 2, x + w * f / 2], [y - i * 1.5, y - i * 1.5], color=color, lw=1.4, zorder=4)


def sw_h(ax, x, y, w=8.0, closed=False, color=K.INK, name=None, size=10.5, dy=5.5):
    """switch in a horizontal wire between x - w/2 and x + w/2."""
    a, b = x - w / 2, x + w / 2
    pin(ax, a, y, color, r=0.8)
    pin(ax, b, y, color, r=0.8)
    ax.plot([a, b - 0.6], [y, y if closed else y + w * 0.42], color=color, lw=1.5, zorder=4)
    if name:
        lab(ax, x, y + dy, name, size=size, color=color, weight="bold")


def sw_v(ax, x, y, h=8.0, closed=False, color=K.INK, name=None, size=10.5, dx=5.0):
    a, b = y - h / 2, y + h / 2
    pin(ax, x, a, color, r=0.8)
    pin(ax, x, b, color, r=0.8)
    ax.plot([x, x if closed else x + h * 0.42], [b, a + 0.6], color=color, lw=1.5, zorder=4)
    if name:
        lab(ax, x + dx, y, name, size=size, color=color, weight="bold", ha="left")


def tri(ax, x, y, w=12.0, h=14.0, label="", color=K.INK, size=10, fc="white"):
    """amplifier / buffer pointing right, tip at (x + w, y)."""
    ax.add_patch(Polygon([(x, y - h / 2), (x, y + h / 2), (x + w, y)], closed=True, fc=fc, ec=color, lw=1.5, zorder=3))
    if label:
        lab(ax, x + w * 0.36, y, label, size=size, color=color, weight="bold")


def tag(ax, x, y, s, color=K.RED, size=10.5, ha="center"):
    """a marked node or a failure pin."""
    ax.text(x, y, s, ha=ha, va="center", fontsize=size, color="white", weight="bold", zorder=8,
            bbox=dict(boxstyle="round,pad=0.25", fc=color, ec="none"))


def plot_axes(fig, x0, y0, x1, y1, xlabel=None, ylabel=None, size=10.5):
    ax = fig.add_axes([x0, y0, x1 - x0, y1 - y0])
    ax.tick_params(labelsize=size, length=3, colors=K.INK)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#555555")
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=size, color=K.MUTED, labelpad=2)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=size, color=K.MUTED, labelpad=3)
    return ax


def form(fig, heads=("The requirement", "What was measured", "Why, and what to do"), xs=(0.025, 0.300, 0.315, 0.660, 0.675, 0.975)):
    """the fixed three-panel form of a failure slide."""
    p1 = K.panel(fig, xs[0], xs[1], 1, heads[0])
    p2 = K.panel(fig, xs[2], xs[3], 2, heads[1])
    p3 = K.panel(fig, xs[4], xs[5], 3, heads[2])
    K.arrow(fig, (xs[1] + xs[2]) / 2)
    K.arrow(fig, (xs[3] + xs[4]) / 2)
    return p1, p2, p3


def para(fig, x, y, s, size=12, color=K.INK, weight="normal"):
    return K.txt(fig, x, y, s, size=size, color=color, weight=weight)


def _check(fig, tag):
    """Report slide texts that leave the page or run into each other (figure-level texts only)."""
    r = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    bbs = []
    for t in fig.texts:
        if t.get_text().strip():
            bb = t.get_window_extent(r)
            if bb.x0 < 0 or bb.x1 > W * 0.985 or bb.y0 < 0 or bb.y1 > H:
                print("CLIP %s: %r" % (tag, t.get_text()[:50]))
            bbs.append((bb, t.get_text()[:30]))
    for i in range(len(bbs)):
        for j in range(i + 1, len(bbs)):
            a, b = bbs[i][0], bbs[j][0]
            if min(a.x1, b.x1) - max(a.x0, b.x0) > 3 and min(a.y1, b.y1) - max(a.y0, b.y0) > 3:
                print("OVERLAP %s: %r | %r" % (tag, bbs[i][1], bbs[j][1]))


def save(fig, key, name, links=()):
    """fig/<key>_<name>.png of the whole slide and the .json (title, links) that make_pdf.py reads."""
    out = os.path.join(HERE, "fig", "%s_%s" % (key, name))
    fig.canvas.draw()
    _check(fig, key)
    fig.savefig(out + ".png", dpi=K.DPI, facecolor="white")
    title = fig.texts[0].get_text()
    K.plt.close(fig)
    K.style._flatten(out + ".png")
    json.dump({"title": title, "links": [list(x) for x in links], "vectors": []}, open(out + ".json", "w"))
    print("wrote", os.path.basename(out))
