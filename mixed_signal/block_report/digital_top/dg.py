"""Small matplotlib helpers for the digital slides: boxes, wires, pins.

Block diagrams here are drawn in plain matplotlib (data units = arbitrary
grid), with the block_report look from style.py: white, STIX, thin black
wiring, green for the digital domain, orange for analog/ramp nets, blue for
the idea of the figure, red only for a problem.
"""
import json
import os

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

import style
from style import FS, FS_S, FS_T, INK, LW

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def load(name):
    return json.load(open(os.path.join(DATA, name)))


def canvas(w, h, xlim, ylim):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def box(ax, x0, y0, x1, y1, text=None, color=INK, fill="white", size=FS, lw=LW, ls="-",
        round_=0.0, tcolor=None, va="center", ty=None, weight=None, z=2):
    if round_:
        p = FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=%g" % round_,
                           fc=fill, ec=color, lw=lw, ls=ls, zorder=z)
    else:
        p = Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fill, ec=color, lw=lw, ls=ls, zorder=z)
    ax.add_patch(p)
    if text is not None:
        yy = (y0 + y1) / 2 if ty is None else ty
        ax.text((x0 + x1) / 2, yy, text, ha="center", va=va, fontsize=size,
                color=tcolor or color, zorder=z + 1, fontweight=weight)
    return p


def wire(ax, *pts, color=INK, lw=LW, arrow=False, ls="-", z=1):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=z, solid_capstyle="butt")
    if arrow:
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        ax.annotate("", xy=(xb, yb), xytext=(xa + 0.6 * (xb - xa), ya + 0.6 * (yb - ya)),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, mutation_scale=12),
                    zorder=z)


def dot(ax, x, y, color=INK, r=0.07):
    ax.add_patch(plt.Circle((x, y), r, color=color, zorder=5))


def text(ax, x, y, s, size=FS_S, color=INK, ha="center", va="center", rot=0, z=6, **kw):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, rotation=rot, zorder=z, **kw)


def pin(ax, x, y, color=INK, s=0.12):
    ax.add_patch(Rectangle((x - s, y - s), 2 * s, 2 * s, fc="white", ec=color, lw=1.2, zorder=6))


def flop(ax, x0, y0, w=1.4, h=1.8, color=INK, neg=False, dlab="D", qlab="Q", clab=None,
         fill="white", size=FS_T):
    """D flip-flop: returns dict of pin coordinates."""
    box(ax, x0, y0, x0 + w, y0 + h, color=color, fill=fill)
    yc = y0 + 0.35
    tri = Polygon([(x0, yc - 0.18), (x0 + 0.22, yc), (x0, yc + 0.18)], closed=True,
                  fill=False, ec=color, lw=1.2, zorder=4)
    ax.add_patch(tri)
    if neg:
        ax.add_patch(plt.Circle((x0 - 0.09, yc), 0.09, fc="white", ec=color, lw=1.2, zorder=4))
    text(ax, x0 + 0.12, y0 + h - 0.4, dlab, size=size, color=color, ha="left")
    text(ax, x0 + w - 0.12, y0 + h - 0.4, qlab, size=size, color=color, ha="right")
    if clab:
        text(ax, x0 + w / 2, y0 - 0.25, clab, size=size, color=color, va="top")
    return {"d": (x0, y0 + h - 0.4), "q": (x0 + w, y0 + h - 0.4),
            "clk": (x0 - (0.18 if neg else 0), yc), "bot": (x0 + w / 2, y0)}


def gate(ax, x, y, kind="and", w=0.9, h=0.8, color=INK, label=None):
    """Simple AND / MUX / XOR outline; returns in1, in2, out."""
    import numpy as np
    if kind in ("and", "xor"):
        t = np.linspace(-np.pi / 2, np.pi / 2, 30)
        xs = [x] + list(x + w / 2 + (w / 2) * np.cos(t)) + [x]
        ys = [y - h / 2] + list(y + (h / 2) * np.sin(t)) + [y + h / 2]
        ax.add_patch(Polygon(list(zip(xs, ys)), closed=True, fc="white", ec=color, lw=1.3, zorder=4))
        if kind == "xor":
            tt = np.linspace(-np.pi / 2, np.pi / 2, 20)
            ax.plot(x - 0.12 + 0.12 * np.cos(tt), y + (h / 2) * np.sin(tt), color=color, lw=1.3, zorder=4)
        out = (x + w, y)
    elif kind == "mux":
        ax.add_patch(Polygon([(x, y - h / 2 - 0.15), (x + w, y - h / 4), (x + w, y + h / 4),
                              (x, y + h / 2 + 0.15)], closed=True, fc="white", ec=color, lw=1.3, zorder=4))
        out = (x + w, y)
    if label:
        text(ax, x + w / 2, y, label, size=FS_T - 1, color=color)
    return {"in1": (x, y + h / 4), "in2": (x, y - h / 4), "out": out}


def save(fig, name):
    style.save_fig(fig, name)
