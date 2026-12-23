"""ok -- helpers of the overview slides on top of slide_kit (the look of config_register_guide):
short text lines, numbered steps, pictures in a panel, small block drawings, the data of the deck.

Every fig_oNN_*.py: import ok; K = ok.K; fig = K.slide(...); ...; ok.save(fig, NN, "name").
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))          # block_report/style.py
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

import style  # noqa: E402

style.set_block(__file__)
import slide_kit as K  # noqa: E402

plt.rcParams.update({
    "font.size": 11.5, "axes.labelsize": 11.5, "xtick.labelsize": 11, "ytick.labelsize": 11, "legend.fontsize": 11,
    "axes.linewidth": 0.8, "lines.linewidth": 1.5, "axes.titlesize": 12.5, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "figure.facecolor": "white",
})
import plots  # noqa: E402

DATA, FIG = os.path.join(HERE, "data"), os.path.join(HERE, "fig")
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
C = json.load(open(os.path.join(DATA, "cases.json")))
SCH, LAY = plots.SCH, plots.LAY                     # schematic blue, layout orange, in the whole deck
OKC = {"color": K.LOAD, "weight": "bold"}           # a pass
BAD = {"color": K.RED, "weight": "bold"}            # a miss
OPEN = {"color": "#9A6A00", "weight": "bold"}       # open / not done
B = {"weight": "bold"}
M = {"color": K.MUTED}
PT = 1.0 / 540.0
DECK, TAG = "overview", "o"                         # file names: fig/<DECK>_slideNN_<name>.png from fig_<TAG>NN[x]_<name>.py
BR = os.path.dirname(HERE)                          # block_report/
VECTORS = []                                        # vector figures of the slide being drawn (make_pdf.py puts the SVGs on the page)                                    # one point as a fraction of the slide height


def lines(fig, x, y, items, size=12, gap=0.014, color=K.INK):
    """Short text lines from y downwards; an item is a str or (str, {color, weight}). Returns the y below."""
    for it in items:
        s, kw = (it, {}) if isinstance(it, str) else it
        K.txt(fig, x, y, s, size=kw.get("size", size), color=kw.get("color", color), weight=kw.get("weight", "normal"))
        y -= (s.count("\n") + 1) * kw.get("size", size) * 1.22 * PT + gap
    return y


def steps(fig, p, rows, y=None, dy=0.075, size=12, num_w=0.085, x0=None, x1=None):
    """Numbered list: rows of (number, text) or (number, text, colour)."""
    N = {"weight": "bold", "color": K.GD}
    out = []
    for r in rows:
        kw = {"color": r[2]} if len(r) > 2 else {}
        out.append([(r[0], N), (r[1], kw)])
    return K.table(fig, p.xl if x0 is None else x0, p.xr if x1 is None else x1, p.yc if y is None else y, out,
                   cols=[(0.0, "left"), (num_w, "left")], dy=dy, size=size)


def img(fig, path, x0, y0, x1, y1, crop=None, frame=None, valign="c", halign="c", maxpx=1700):
    """A picture fitted into the box (figure fractions), aspect kept. crop = fractions (l, t, r, b).
    Returns the box it takes (x0, y0, x1, y1)."""
    if not os.path.isabs(path):
        path = os.path.join(FIG, path if path.endswith(".png") else path + ".png")
    im = Image.open(path).convert("RGB")
    if crop:
        w, h = im.size
        im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    if max(im.size) > maxpx:
        f = maxpx / float(max(im.size))
        im = im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS)
    bw, bh = (x1 - x0) * K.PW, (y1 - y0) * K.PH
    s = min(bw / im.width, bh / im.height)
    w, h = im.width * s / K.PW, im.height * s / K.PH
    xa = x0 if halign == "l" else x1 - w if halign == "r" else (x0 + x1 - w) / 2
    ya = y1 - h if valign == "t" else y0 if valign == "b" else (y0 + y1 - h) / 2
    ax = fig.add_axes([xa, ya, w, h])
    ax.imshow(np.asarray(im), interpolation="lanczos", aspect="auto")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(bool(frame))
        if frame:
            sp.set_edgecolor(frame)
            sp.set_linewidth(1.4)
    return ax, (xa, ya, xa + w, ya + h)


def canvas(fig, x0, y0, x1, y1, w=100, h=100):
    ax = fig.add_axes([x0, y0, x1 - x0, y1 - y0])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return ax


def blk(ax, x, y, w, h, label="", fc=K.FILL, ec=K.GD, size=11.5, color=None, ls="-", lw=1.5, weight="bold"):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, ls=ls))
    if label:
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=size, color=color or ec, weight=weight)


def arr(ax, a, b, color=K.INK, ls="-", lw=1.3, style_="-|>"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style_, mutation_scale=10, color=color, lw=lw, ls=ls,
                                 shrinkA=0, shrinkB=0))


def plot(fig, func, x0, y0, x1, y1, *a, **kw):
    return plots.place(fig, func, x0, y0, x1, y1, *a, **kw)


def strip(fig, p, s, h=0.075, size=13.5):
    """Take-away box across the foot of a wide panel."""
    K.takeaway(fig, p.xl, p.y0 + 0.022, p.xr, p.y0 + 0.022 + h, s, size=size)
    return p.y0 + 0.022 + h


def label(fig, x, y, s, color="#555555"):
    """Small bold muted heading inside a panel."""
    K.txt(fig, x, y, s, size=11.5, color=color, weight="bold")


def _check(fig, tag):
    """Report slide texts that leave the page or run into each other (figure-level texts only)."""
    r = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    bbs = []
    for t in fig.texts:
        if not t.get_text().strip():
            continue
        bb = t.get_window_extent(r)
        if bb.x0 < 0 or bb.x1 > W * 0.985 or bb.y0 < 0 or bb.y1 > H:
            print("CLIP %s: %r" % (tag, t.get_text()[:50]))
        bbs.append((bb, t.get_text()[:30]))
    for i in range(len(bbs)):
        for j in range(i + 1, len(bbs)):
            a, b = bbs[i][0], bbs[j][0]
            if min(a.x1, b.x1) - max(a.x0, b.x0) > 3 and min(a.y1, b.y1) - max(a.y0, b.y0) > 3:
                print("OVERLAP %s: %r | %r" % (tag, bbs[i][1], bbs[j][1]))


def save(fig, nn, name, links=()):
    """PNG of the whole slide; links = [(x0, y0, x1, y1, uri)] in figure fractions, added to the PDF page."""
    tag = "%02d" % nn if isinstance(nn, int) else nn        # 9 or "09b"
    png = os.path.join(FIG, "%s_slide%s_%s.png" % (DECK, tag, name))
    for f in os.listdir(FIG):                                # the same slide under an older name
        if f.startswith("%s_slide%s_" % (DECK, tag)) and not f.startswith(os.path.basename(png)[:-4] + "."):
            os.remove(os.path.join(FIG, f))
    fig.canvas.draw()
    _check(fig, tag)
    fig.savefig(png, dpi=K.DPI, facecolor="white")
    title = fig.texts[0].get_text()
    plt.close(fig)
    style._flatten(png)
    json.dump({"title": title, "links": [list(x) for x in links], "vectors": VECTORS[:]}, open(png[:-4] + ".json", "w"))
    del VECTORS[:]
    print("wrote", os.path.basename(png))


def block(nn, name, title, what, sch, lay, lay_size, rows, take, foot, split=(0.345, 0.625), sch_crop=None,
          lay_crop=None, sch_note="", lay_note=(), heads=("What it does", "Layout", "Result against its limit"),
          dy=0.062, tsize=11.5, th=0.13, tcols=((0.0, "left"), (0.73, "right"), (1.0, "right")), formula=None):
    """A block slide: 1 what it does + schematic, 2 layout, 3 results against limits."""
    fig = K.slide(title)
    a, b = split
    p1 = K.panel(fig, 0.025, a, 1, heads[0])
    p2 = K.panel(fig, a + 0.015, b, 2, heads[1])
    p3 = K.panel(fig, b + 0.015, 0.975, 3, heads[2])
    K.arrow(fig, a + 0.0075)
    K.arrow(fig, b + 0.0075)
    y = lines(fig, p1.xl, p1.yc + 0.012, what, size=12)
    if formula:
        K.box(fig, p1.xl, y - 0.038, p1.xr, y + 0.006)
        K.txt(fig, (p1.xl + p1.xr) / 2, y - 0.016, formula, size=12.5, ha="center", va="center", weight="bold")
        y -= 0.056
    label(fig, p1.xl, y - 0.002, "Schematic" + (": " + sch_note if sch_note else ""), color=SCH)
    img(fig, sch, p1.xl, p1.y0 + 0.02, p1.xr, y - 0.035, crop=sch_crop, frame=SCH, valign="t")
    label(fig, p2.xl, p2.yc + 0.012, lay_size, color=LAY)
    n = sum(s.count("\n") + 1 for s in lay_note)
    hn = n * 12 * 1.22 * PT + len(lay_note) * 0.014 if lay_note else 0
    ax, bx = img(fig, lay, p2.xl, p2.y0 + 0.025 + hn, p2.xr, p2.yc - 0.025, crop=lay_crop, frame=LAY, valign="t")
    if lay_note:
        lines(fig, p2.xl, bx[1] - 0.02, list(lay_note), size=12)
    K.table(fig, p3.xl, p3.xr, p3.yc + 0.012, rows, cols=list(tcols), dy=dy, size=tsize, header=["", "value", "limit"])
    K.bottom_takeaway(fig, p3, take, h=th, size=13)
    K.footnote(fig, foot)
    save(fig, nn, name)


def cols(fig, p, y, columns, size=12, gap=0.012, widths=None):
    """Columns of short lines under a wide figure. columns: list of lists of lines."""
    n = len(columns)
    widths = widths or [1.0 / n] * n
    x = p.xl
    for c, w in zip(columns, widths):
        lines(fig, x, y, c, size=size, gap=gap)
        x += w * (p.xr - p.xl)


def vec(fig, rel, x0, y0, x1, y1, crop=None, valign="t", halign="c"):
    """A block figure (block_report/<rel>.png with its .svg and .pdf twins, all written by style.save_fig)
    fitted into the box. The PNG goes into the slide picture; make_pdf.py lays the vector copy over it.
    crop = fractions (l, t, r, b)."""
    ax, bx = img(fig, os.path.join(BR, rel + ".png"), x0, y0, x1, y1, crop=crop, valign=valign, halign=halign, maxpx=2400)
    assert os.path.exists(os.path.join(BR, rel + ".svg")) and os.path.exists(os.path.join(BR, rel + ".pdf")), rel
    VECTORS.append([bx[0], bx[1], bx[2], bx[3], rel + ".pdf", list(crop) if crop else None])
    return bx


def figpanel(fig, x0, x1, n, head, rel, notes=(), crop=None, y0=K.Y_BOT, y1=K.Y_TOP, take=None, th=0.10, size=11.5,
             hsize=15, maxh=None):
    """A panel that is one figure with short lines under it (and an optional take-away at its foot)."""
    p = K.Panel(x0, x1, y0, y1)
    fig.add_artist(Rectangle((x0, y0), x1 - x0, y1 - y0, transform=fig.transFigure, fill=False, ec="#A8A8A8", lw=1.0))
    fig.add_artist(Rectangle((x0, y1 - 0.011), x1 - x0, 0.011, transform=fig.transFigure, fc=K.GD, ec="none"))
    K.txt(fig, p.xl, y1 - 0.030, "%s  %s" % (n, head) if n else head, size=hsize, weight="bold", color=K.GD)
    n_lines = sum((s if isinstance(s, str) else s[0]).count("\n") + 1 for s in notes)
    hn = n_lines * size * 1.22 * PT + len(notes) * 0.012 + (0.012 if notes else 0)
    foot = y0 + 0.02 + ((th + 0.012) if take else 0)
    top = y1 - 0.075
    bot = foot + hn
    if maxh:
        bot = max(bot, top - maxh)
    bx = vec(fig, rel, p.xl, bot, p.xr, top, crop=crop)
    if notes:
        lines(fig, p.xl, bx[1] - 0.016, list(notes), size=size, gap=0.012)
    if take:
        K.takeaway(fig, p.xl, y0 + 0.02, p.xr, y0 + 0.02 + th, take, size=12.5)
    return p


def pair(nn, name, title, left, right, foot, split=0.5):
    """A slide of two figure panels. left / right: dict(head, fig, notes, crop, take, th)."""
    fig = K.slide(title)
    for i, (d, xa, xb) in enumerate(((left, 0.025, split - 0.006), (right, split + 0.006, 0.975))):
        figpanel(fig, xa, xb, i + 1, d["head"], d["fig"], d.get("notes", ()), d.get("crop"), take=d.get("take"),
                 th=d.get("th", 0.10), maxh=d.get("maxh"))
    K.footnote(fig, foot)
    save(fig, nn, name)
