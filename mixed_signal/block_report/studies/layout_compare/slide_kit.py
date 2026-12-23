"""slide_kit -- the look of the comparator_gp slides (fig_s*.py).

Each figure is a whole 16:9 slide: a title, two or three numbered panels with a
green top rule, small arrows between panels, tables with thin rules, a grey
formula box and a green take-away box. Saved at the full page size (no crop).

Every script: import style; style.set_block(__file__); import slide_kit as K.
"""
import os

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrow, Rectangle

import style

GD = "#0F4C36"        # title, panel rule, take-away, the GP design
FILL = "#EDF2EE"      # formula / take-away box
INK = "#222222"
MUTED = "#6B6B6B"
RULE = "#C8C8C8"
RED = "#B3261E"       # a miss
REFC = "#9A9A9A"      # the reference design
PAIR = "#1F6FB2"      # device classes
LOAD = "#2E7D4F"
BIAS = "#7A3E9D"

PW, PH = 13.333, 7.5
Y_TOP, Y_BOT = 0.855, 0.085
DPI = 200

plt.rcParams.update({
    "font.family": ["Liberation Sans", "DejaVu Sans"],
    "mathtext.fontset": "stix",
    "font.size": 13,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": "#555555",
    "xtick.color": INK,
    "ytick.color": INK,
    "xtick.labelsize": 12,
    "ytick.labelsize": 12,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "svg.fonttype": "path",
})


class Panel:
    def __init__(self, x0, x1, y0, y1):
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.xl, self.xr = x0 + 0.017, x1 - 0.017     # content margins
        self.yc = y1 - 0.105                          # first content line


def slide(title):
    fig = plt.figure(figsize=(PW, PH))
    fig.text(0.025, 0.957, title, fontsize=28, weight="bold", color=GD, va="top")
    fig.text(0.975, 0.985, "Study, not the chip's cell", fontsize=12, weight="bold", color=RED, ha="right", va="top")
    return fig


def panel(fig, x0, x1, n, head, y0=Y_BOT, y1=Y_TOP):
    fig.add_artist(Rectangle((x0, y0), x1 - x0, y1 - y0, transform=fig.transFigure,
                             fill=False, ec="#A8A8A8", lw=1.0))
    fig.add_artist(Rectangle((x0, y1 - 0.011), x1 - x0, 0.011, transform=fig.transFigure,
                             fc=GD, ec="none"))
    fig.text(x0 + 0.017, y1 - 0.045, "%s  %s" % (n, head) if n else head, fontsize=17,
             weight="bold", color=GD, va="top")
    return Panel(x0, x1, y0, y1)


def arrow(fig, x, y=0.55):
    fig.add_artist(FancyArrow(x - 0.007, y, 0.011, 0, width=0.0016, head_width=0.012,
                              head_length=0.005, length_includes_head=True,
                              transform=fig.transFigure, color=GD, lw=0))


def txt(fig, x, y, s, size=13, color=INK, weight="normal", ha="left", va="top", italic=False):
    return fig.text(x, y, s, fontsize=size, color=color, weight=weight, ha=ha, va=va,
                    style="italic" if italic else "normal")


def rule(fig, x0, x1, y, color=RULE, lw=0.8):
    fig.add_artist(Line2D([x0, x1], [y, y], transform=fig.transFigure, color=color, lw=lw))


def box(fig, x0, y0, x1, y1, fc=FILL):
    fig.add_artist(Rectangle((x0, y0), x1 - x0, y1 - y0, transform=fig.transFigure,
                             fc=fc, ec="none", zorder=0))


def section(fig, x, y, s):
    """Small upper-case muted heading inside a panel (like 'GP SOLUTION')."""
    txt(fig, x, y, s.upper(), size=11.5, color="#555555", weight="bold")


def table(fig, x0, x1, y, rows, cols=None, dy=0.05, size=13.5, header=None, last_rule=True):
    """rows: list of rows; a cell is a str or (str, {color, weight}).
    cols: list of (x fraction of [x0, x1], ha). Default: first left, rest right-aligned.
    Returns the y below the table."""
    n = max(len(r) for r in rows)
    if cols is None:
        cols = [(0.0, "left")] + [(1.0 - (n - 1 - i) * (0.9 / max(n - 1, 1)) * 0.5, "right")
                                  for i in range(n - 1)]
    span = x1 - x0
    if header:
        for (fx, ha), h in zip(cols, header):
            txt(fig, x0 + fx * span, y, h, size=11, color=MUTED, weight="bold", ha=ha)
        y -= 0.035
    for k, r in enumerate(rows):
        yc = y - dy / 2
        for (fx, ha), cell in zip(cols, r):
            s, kw = (cell, {}) if isinstance(cell, str) else cell
            txt(fig, x0 + fx * span, yc, s, size=kw.get("size", size), color=kw.get("color", INK),
                weight=kw.get("weight", "normal"), ha=ha, va="center")
        y -= dy
        if last_rule or k < len(rows) - 1:
            rule(fig, x0, x1, y)
    return y


def takeaway(fig, x0, y0, x1, y1, s, size=14.5):
    box(fig, x0, y0, x1, y1)
    txt(fig, x0 + 0.012, y1 - 0.022, s, size=size, color=GD, weight="bold", va="top")


def bottom_takeaway(fig, p, s, h=0.13, size=14.5):
    """Take-away box at the foot of panel p, fixed height."""
    takeaway(fig, p.xl, p.y0 + 0.025, p.xr, p.y0 + 0.025 + h, s, size=size)
    return p.y0 + 0.025 + h


def footnote(fig, s, y=0.045):
    txt(fig, 0.025, y, s, size=10.5, italic=True, va="center", color="#444444")


def inset(fig, x0, y0, x1, y1):
    ax = fig.add_axes([x0, y0, x1 - x0, y1 - y0])
    ax.tick_params(labelsize=12, length=3)
    return ax


def save(fig, name):
    png = os.path.join(style.OUT, name + ".png")
    fig.savefig(os.path.join(style.OUT, name + ".svg"), facecolor="white")
    fig.savefig(png, dpi=DPI, facecolor="white")
    plt.close(fig)
    style._flatten(png)
    print("wrote", name)
