"""gk -- helpers of the guide slides: the register's field map and word builder, small drawing parts.

The field map is mixed_signal/config_register/REGISTER_MAP.md (and adc_digital_top_cfg.v); every
word shown on a slide is built here, never typed.
"""
import json
import os

from matplotlib.patches import FancyArrowPatch, Rectangle

import slide_kit as K

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "data", "record.json")))
CHIP = R["chip"]

MONO = "DejaVu Sans Mono"

# name, lsb, width, default
FIELDS = [
    ("CMP_SRC", 0, 4, 0), ("ACQ_FORCE", 4, 2, 0), ("RST_FORCE", 6, 2, 0),
    ("CONNECT_CYCLES", 8, 6, 10), ("CNT_STOP", 14, 8, 255), ("DRAIN_CYCLES", 22, 3, 3),
    ("SER_PAT", 25, 1, 0), ("DMON0_SEL", 26, 4, 0), ("DMON1_SEL", 30, 4, 0),
    ("RAMP_SEL", 36, 1, 0), ("AMON_SEL", 37, 3, 0), ("AMON_DIRECT", 40, 1, 0),
    ("CMP_SA_EN", 41, 1, 0), ("REP_EN", 42, 1, 0),
]
STAT = [("ID", 0, 8), ("FSM", 8, 3), ("CAPTURED", 11, 4), ("TIMEOUT", 15, 4), ("Q", 19, 4),
        ("DATA_READY", 23, 1), ("COUNT", 24, 8)]


def word(**kw):
    w = 0
    names = [f[0] for f in FIELDS]
    for k in kw:
        assert k in names, k
    for name, lsb, width, default in FIELDS:
        v = kw.get(name, default)
        assert 0 <= v < (1 << width), (name, v)
        w |= v << lsb
    return w


def fmt(w):
    return "0x%04X_%04X_%04X_%04X" % ((w >> 48) & 0xFFFF, (w >> 32) & 0xFFFF, (w >> 16) & 0xFFFF, w & 0xFFFF)


def short(w):
    """Low 32 bits, the part that differs in the tier 1 examples."""
    return "…%04X_%04X" % ((w >> 16) & 0xFFFF, w & 0xFFFF)


def stat_fields(s):
    return {name: (s >> lsb) & ((1 << width) - 1) for name, lsb, width in STAT}


DEFAULT = word()
assert fmt(DEFAULT) == R["default_word"], fmt(DEFAULT)


def mono(fig, x, y, s, size=11.5, color=K.INK, weight="normal", ha="left", va="top"):
    return fig.text(x, y, s, fontsize=size, color=color, weight=weight, ha=ha, va=va, family=MONO)


def steps(fig, p, rows, y=None, dy=0.075, size=12, num_w=0.085):
    """Numbered list: rows of (number, text) or (number, text, colour)."""
    N = {"weight": "bold", "color": K.GD}
    out = []
    for r in rows:
        kw = {"color": r[2]} if len(r) > 2 else {}
        out.append([(r[0], N), (r[1], kw)])
    return K.table(fig, p.xl, p.xr, p.yc if y is None else y, out,
                   cols=[(0.0, "left"), (num_w, "left")], dy=dy, size=size)


def canvas(fig, x0, y0, x1, y1, w=100, h=100):
    ax = fig.add_axes([x0, y0, x1 - x0, y1 - y0])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return ax


def blk(ax, x, y, w, h, label="", fc=K.FILL, ec=K.GD, size=11.5, color=None, ls="-", lw=1.5,
        weight="bold", va="center", dy=0.0):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, ls=ls))
    if label:
        yy = y + h / 2 + dy if va == "center" else y + h - 1.2 + dy
        ax.text(x + w / 2, yy, label, ha="center", va=va, fontsize=size,
                color=color or ec, weight=weight)


def arr(ax, a, b, color=K.INK, ls="-", lw=1.3, style="-|>"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=10, color=color, lw=lw,
                                 ls=ls, shrinkA=0, shrinkB=0))


def lab(ax, x, y, s, size=10.5, color=K.INK, ha="center", va="center", weight="normal", mono_=False):
    kw = {"family": MONO} if mono_ else {}
    ax.text(x, y, s, ha=ha, va=va, fontsize=size, color=color, weight=weight, **kw)
