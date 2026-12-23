"""Schemdraw parts and drawing helpers for the CPAD talk figures.

Absolute coordinates throughout (drawing units). Adapted from
mixed_signal/Analog_top_bkp/Analog_top_v4/isscc/sd_parts.py and sd_util.py, restyled for
slides: larger serif labels, fewer annotations.
"""
import schemdraw
import schemdraw.elements as elm
from schemdraw.segments import Segment, SegmentCircle, SegmentPoly

from style import BLUE, FS, FS_S, FS_T, GREY, INK, LW

FET_H = 1.5
GATE = 1.37


# ---------------------------------------------------------------- symbols
class Sw(elm.Element2Term):
    """Ideal switch, left to right; closed=True draws the blade flat."""

    def __init__(self, closed=False, **kw):
        super().__init__(**kw)
        w, r = 1.0, 0.07
        self.segments.append(Segment([(0, 0), (w, 0)], visible=False))
        self.segments.append(SegmentCircle((0, 0), r, fill="white", zorder=4))
        self.segments.append(SegmentCircle((w, 0), r, fill="white", zorder=4))
        if closed:
            self.segments.append(Segment([(0, 0), (w, 0)]))
        else:
            self.segments.append(Segment([(0.05, 0.05), (w * 0.92, 0.45)]))
        self.anchors["ctl"] = (w / 2, 0.5)


class TG(elm.Element2Term):
    """Transmission gate (bow tie); NMOS gate below, PMOS gate with bubble above."""

    def __init__(self, **kw):
        super().__init__(**kw)
        w, h, r = 0.9, 0.3, 0.075
        c = w / 2
        self.segments.append(Segment([(0, 0), (w, 0)], visible=False))
        self.segments.append(SegmentPoly([(0, h), (0, -h), (c, 0)]))
        self.segments.append(SegmentPoly([(w, h), (w, -h), (c, 0)]))
        self.segments.append(Segment([(c, 0), (c, -0.6)]))
        self.segments.append(SegmentCircle((c, 0.14 + r), r))
        self.segments.append(Segment([(c, 0.14 + 2 * r), (c, 0.6)]))
        self.anchors["ctl"] = (c, -0.6)
        self.anchors["ctlb"] = (c, 0.6)


class RampGlyph(elm.Element):
    """Small sawtooth/ramp icon centred on its anchor, for inside blocks."""

    def __init__(self, w=1.0, h=0.6, **kw):
        super().__init__(**kw)
        self.segments.append(Segment([(-w / 2, -h / 2), (w / 2, h / 2), (w / 2, -h / 2)]))


class ClockGlyph(elm.Element):
    def __init__(self, w=1.2, h=0.45, n=2, **kw):
        super().__init__(**kw)
        lo, hi = -h / 2, h / 2
        step = w / (2 * n)
        x, y = -w / 2, lo
        pts = [(x, y)]
        for _ in range(2 * n):
            y = hi if y == lo else lo
            pts.append((x, y))
            x += step
            pts.append((x, y))
        self.segments.append(Segment(pts))


# ---------------------------------------------------------------- helpers
def new(canvas=None):
    if canvas is None:
        return schemdraw.Drawing(show=False)
    return schemdraw.Drawing(canvas=canvas, show=False)


def T(d, xy, s, size=FS, color=INK, ha="center", va="center", rot=0, weight=None):
    """weight is accepted for call compatibility; schemdraw labels have no weight."""
    lab = elm.Label().at(xy).theta(0)
    lab.label(s, halign=ha, valign=va, color=color, fontsize=size, rotate=rot)
    d.add(lab)
    return lab


def W(d, *pts, color=INK, ls=None, lw=None, arrow=None):
    """Polyline; arrow='end' / 'both' puts heads on the last / both ends."""
    n = len(pts) - 1
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        head_end = arrow in ("end", "both") and i == n - 1
        head_start = arrow == "both" and i == 0
        if head_end or head_start:
            e = elm.Arrow(color=color, headwidth=0.25, headlength=0.32).at(a).to(b)
            if head_start and not head_end:
                e = elm.Arrow(color=color, headwidth=0.25, headlength=0.32).at(b).to(a)
            elif head_start and head_end:
                e = elm.Arrow(double=True, color=color, headwidth=0.25,
                              headlength=0.32).at(a).to(b)
        else:
            e = elm.Line(color=color).at(a).to(b)
        if ls:
            e.linestyle(ls)
        e.linewidth(lw if lw else LW)
        d.add(e)


def DOT(d, xy, color=INK, r=0.09):
    d.add(elm.Dot(radius=r).at(xy).color(color))


def PIN(d, xy, color=INK):
    d.add(elm.Dot(open=True, radius=0.11).at(xy).color(color))


def BOX(d, x0, y0, x1, y1, color=INK, fill=None, ls=None, lw=None, z=0.5):
    e = elm.Rect(corner1=(x0, y0), corner2=(x1, y1), color=color, fill=fill,
                 ls=ls, lw=lw if lw else LW)
    e.zorder(z)
    d.add(e.at((0, 0)).theta(0))
    return e


def HILITE(d, x0, y0, x1, y1, text=None, where="top", color=BLUE, size=FS_S, dx=0.0):
    """ISSCC-style dashed highlight box with an optional caption."""
    BOX(d, x0, y0, x1, y1, color=color, ls="--", lw=1.8, z=0.2)
    if text:
        if where == "top":
            T(d, ((x0 + x1) / 2 + dx, y1 + 0.15), text, size=size, color=color, va="bottom")
        elif where == "bottom":
            T(d, ((x0 + x1) / 2 + dx, y0 - 0.15), text, size=size, color=color, va="top")
        elif where == "left":
            T(d, (x0 - 0.2, (y0 + y1) / 2), text, size=size, color=color, ha="right")
        else:
            T(d, (x1 + 0.2, (y0 + y1) / 2), text, size=size, color=color, ha="left")


def BLOCK(d, x0, y0, x1, y1, text=None, size=FS, color=INK, fill="white", ls=None,
          lw=None, tcolor=None):
    BOX(d, x0, y0, x1, y1, color=color, fill=fill, ls=ls, lw=lw, z=1)
    if text:
        T(d, ((x0 + x1) / 2, (y0 + y1) / 2), text, size=size, color=tcolor or color)


def GND(d, xy, color=INK):
    d.add(elm.Ground(lead=False).at(xy).theta(0).color(color))


def VDD(d, xy, label=None, color=INK, size=FS_S):
    d.add(elm.Vdd(lead=False).at(xy).theta(0).color(color))
    if label:
        T(d, (xy[0], xy[1] + 0.55), label, size=size, color=color, va="bottom")


def sw(d, a, closed=False, color=INK, label=None, lpos="top", size=FS_S, lcolor=None):
    """Ideal switch from point a to the right (length 1.0). Returns end point."""
    e = d.add(Sw(closed=closed).at(a).right().length(1.0).color(color))
    if label:
        x = a[0] + 0.5
        y = a[1] + (0.7 if lpos == "top" else -0.45)
        T(d, (x, y), label, size=size, color=lcolor or color,
          va="bottom" if lpos == "top" else "top")
    return (a[0] + 1.0, a[1])


def sw_v(d, a, closed=False, color=INK, label=None, size=FS_S, side="right", down=True):
    """Vertical ideal switch from a, going down (or up), length 1.0."""
    e = Sw(closed=closed).at(a).length(1.0).color(color)
    e = e.down() if down else e.up()
    d.add(e)
    if label:
        y = a[1] - 0.5 if down else a[1] + 0.5
        x = a[0] + (0.7 if side == "right" else -0.7)
        T(d, (x, y), label, size=size, color=color, ha="left" if side == "right" else "right")
    return (a[0], a[1] - 1.0 if down else a[1] + 1.0)


def cap_h(d, a, length=1.4, color=INK, label=None, size=FS_S, lpos="top"):
    """Horizontal capacitor from a to the right."""
    e = d.add(elm.Capacitor().at(a).right().length(length).color(color))
    if label:
        T(d, (a[0] + length / 2, a[1] + (0.55 if lpos == "top" else -0.55)), label,
          size=size, color=color, va="bottom" if lpos == "top" else "top")
    return (a[0] + length, a[1])


def cap_v(d, a, length=1.4, color=INK, label=None, size=FS_S, side="right"):
    """Vertical capacitor from a downwards."""
    d.add(elm.Capacitor().at(a).down().length(length).color(color))
    if label:
        T(d, (a[0] + (0.45 if side == "right" else -0.45), a[1] - length / 2), label,
          size=size, color=color, ha="left" if side == "right" else "right")
    return (a[0], a[1] - length)


def tg(d, a, color=INK):
    """Transmission gate from a to the right, 0.9 long, no leads.
    Returns the element (absolute anchors .start .end .ctl .ctlb)."""
    return d.add(TG().at(a).right().length(0.9).color(color))


def comparator(d, at, color=INK, flip=False, size=1.0):
    """Comparator triangle; in1 = (-) top, in2 = (+) bottom unless flip."""
    e = elm.Opamp(leads=False).right().at(at).anchor("in1").color(color)
    if flip:
        e = e.flip()
    if size != 1.0:
        e = e.scale(size)
    return d.add(e)


def dff(d, at, w=1.6, h=1.8, color=INK, neg=True, dlab="D", qlab="Q", fill="white",
        size=FS_S):
    """D flip-flop box with clock wedge (bubble = falling edge). at = lower-left."""
    x, y = at
    BOX(d, x, y, x + w, y + h, color=color, fill=fill, z=1)
    pd = (x, y + h * 0.72)
    pc = (x, y + h * 0.28)
    pq = (x + w, y + h * 0.72)
    W(d, (x, pc[1] + 0.22), (x + 0.3, pc[1]), (x, pc[1] - 0.22), color=color)
    T(d, (x + 0.15, pd[1]), dlab, size=size, color=color, ha="left")
    T(d, (x + w - 0.15, pq[1]), qlab, size=size, color=color, ha="right")
    cin = (x, pc[1])
    if neg:
        r = 0.12
        bub = elm.Element()
        bub.segments.append(SegmentCircle((0, 0), r, fill="white"))
        d.add(bub.at((x - r, pc[1])).theta(0).color(color))
        cin = (x - 2 * r, pc[1])
    return {"d": pd, "clk": cin, "q": pq, "top": (x + w / 2, y + h),
            "bot": (x + w / 2, y)}


def nmos_sw(d, at, color=INK, gate="up"):
    """Horizontal NMOS switch symbol between at and at+(1.5,0); gate stub up."""
    x, y = at
    W(d, (x, y), (x + 0.45, y), color=color)
    W(d, (x + 1.05, y), (x + 1.5, y), color=color)
    W(d, (x + 0.45, y), (x + 0.45, y + 0.3), (x + 1.05, y + 0.3), (x + 1.05, y), color=color)
    W(d, (x + 0.4, y + 0.48), (x + 1.1, y + 0.48), color=color)
    W(d, (x + 0.75, y + 0.48), (x + 0.75, y + 0.95), color=color)
    return {"a": (x, y), "b": (x + 1.5, y), "g": (x + 0.75, y + 0.95)}


def isrc(d, top, length=1.6, color=INK, label=None, size=FS_S, side="right"):
    """Current source pointing down from top."""
    d.add(elm.SourceI().at(top).down().length(length).color(color))
    if label:
        T(d, (top[0] + (0.6 if side == "right" else -0.6), top[1] - length / 2), label,
          size=size, color=color, ha="left" if side == "right" else "right")
    return (top[0], top[1] - length)


def pfet(d, x, y, gate="L", color=INK):
    e = elm.PFet().right()
    if gate == "L":
        e = e.reverse()
    return d.add(e.at((x, y)).color(color))


def nfet(d, x, y, gate="L", color=INK):
    e = elm.NFet().right()
    if gate == "L":
        e = e.reverse()
    return d.add(e.at((x, y)).color(color))


def gate_xy(x, y, gate):
    return (x - GATE if gate == "L" else x + GATE, y - FET_H / 2)


def _zigzag(d, x, y0, y1, color, n=3, a=0.13):
    """Vertical resistor zigzag from y0 down to y1 at x."""
    h = (y0 - y1) / (2 * n)
    pts = [(x, y0)]
    for i in range(2 * n):
        pts.append((x + (a if i % 2 == 0 else -a), y0 - h * (i + 0.5)))
    pts.append((x, y1))
    W(d, *pts, color=color, lw=1.3)


def _gnd_mini(d, x, y, color):
    for k, half in enumerate((0.2, 0.12, 0.05)):
        W(d, (x - half, y - 0.08 * k), (x + half, y - 0.08 * k), color=color, lw=1.3)


def divider_buffer_icon(d, cx, cy, color=INK):
    """Resistor divider whose tap runs straight into a unity-gain follower.

    Centred on (cx, cy), about 1.6 x 1.0 units. Returns the output point (right end).
    """
    xr, xt, w, h = cx - 0.7, cx - 0.15, 0.5, 0.27
    yt = cy + 0.1                       # triangle centre: (+) input at cy, (-) at cy + 0.2
    W(d, (xr - 0.15, cy + 0.5), (xr + 0.15, cy + 0.5), color=color, lw=1.3)
    _zigzag(d, xr, cy + 0.5, cy + 0.04, color, n=2, a=0.1)
    _zigzag(d, xr, cy - 0.04, cy - 0.5, color, n=2, a=0.1)
    W(d, (xr, cy + 0.04), (xr, cy - 0.04), color=color, lw=1.3)
    _gnd_mini(d, xr, cy - 0.5, color)
    W(d, (xr, cy), (xt, cy), color=color, lw=1.3)                       # tap -> (+)
    W(d, (xt, yt + h), (xt + w, yt), (xt, yt - h), (xt, yt + h), color=color, lw=1.3)
    xo = xt + w + 0.12
    W(d, (xt + w, yt), (cx + 0.8, yt), color=color, lw=1.3)
    W(d, (xo, yt), (xo, cy + 0.5), (xt - 0.12, cy + 0.5), (xt - 0.12, cy + 0.2),
      (xt, cy + 0.2), color=color, lw=1.1)                             # out -> (-)
    return (cx + 0.8, yt)


def current_sources_icon(d, cx, cy, color=INK, n=3, r=0.24, gap=0.75):
    """n current sources hanging from one rail, arrows pointing down; ~2.4 x 1.3."""
    x0 = cx - gap * (n - 1) / 2
    W(d, (x0 - 0.3, cy + 0.6), (x0 + gap * (n - 1) + 0.3, cy + 0.6), color=color, lw=1.3)
    for i in range(n):
        x = x0 + i * gap
        W(d, (x, cy + 0.6), (x, cy + r), color=color, lw=1.3)
        c = elm.Element()
        c.segments.append(SegmentCircle((0, 0), r, lw=1.3))
        d.add(c.at((x, cy)).theta(0).color(color))
        d.add(elm.Arrow(color=color, headwidth=0.12, headlength=0.14, lw=1.1)
              .at((x, cy + 0.14)).to((x, cy - 0.15)))
        W(d, (x, cy - r), (x, cy - 0.6), color=color, lw=1.3, arrow="end")


def finish(ax, d, pad=0.3):
    """Draw a canvas-bound Drawing and tidy the axes."""
    d.draw()
    ax.set_aspect("equal")
    ax.axis("off")
    bb = d.get_bbox()
    ax.set_xlim(bb.xmin - pad, bb.xmax + pad)
    ax.set_ylim(bb.ymin - pad, bb.ymax + pad)


__all__ = [n for n in dir() if not n.startswith("_")]
