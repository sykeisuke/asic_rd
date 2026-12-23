"""Shared style for the block report slides (mixed_signal/block_report).

Copied from mixed_signal/cpad_talk/style.py; the only change is set_block(),
which sends each block's figures to its own <block>/fig/ folder.

The look follows ISSCC 2026 session-32 slides: white background, thin black
wiring, Times-like labels with real subscripts (V$_{IN}$), one accent colour
(blue) for the idea a figure is about, drawn as a dashed box, and red only for
a problem. Figures carry no title; the slide gives it.

Run (host venv, from this folder):
    source /root/github/asic_rd/asic/bin/activate && python make_all.py
Outputs: fig/<name>.png (300 dpi), fig/<name>.svg and fig/<name>.pdf (the vector copy the slide decks place)
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fig")


def set_block(script_file):
    """Call first in every figure script: figures go to <block folder>/fig/."""
    global OUT
    OUT = os.path.join(os.path.dirname(os.path.abspath(script_file)), "fig")
    os.makedirs(OUT, exist_ok=True)
    return OUT

INK = "#000000"
BLUE = "#0070C0"       # the idea of the figure, signal path
RED = "#C00000"        # problem / limit
ORANGE = "#E36C09"     # ramp and references
GREEN = "#00843D"      # digital, done
PURPLE = "#7030A0"     # bias currents
GREY = "#7F7F7F"       # outside the block, off, ideal
LIGHT = "#D9D9D9"
FILL_BLUE = "#EAF2FB"
FILL_ORANGE = "#FDF0E6"
FILL_GREEN = "#E7F4EC"
FILL_PURPLE = "#F1EAF7"
FILL_GREY = "#F2F2F2"

FONT = "STIXGeneral"   # Times-like, ships with matplotlib
FS = 15                # labels in schematics
FS_S = 12.5            # secondary text
FS_T = 11              # footnotes
LW = 1.6

plt.rcParams.update({
    "font.family": FONT,
    "mathtext.fontset": "stix",
    "font.size": FS,
    "axes.linewidth": 1.0,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "text.color": INK,
    "svg.fonttype": "path",        # SVG renders identically without the font
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def sd_config():
    import schemdraw
    schemdraw.config(fontsize=FS, lw=LW, font=FONT, color=INK, bgcolor="white",
                     unit=2.5)


DPI = 300


def _flatten(png):
    """Every PNG leaves as opaque RGB on white (no alpha: some viewers show it black)."""
    from PIL import Image
    im = Image.open(png)
    if im.mode != "RGB":
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.convert("RGBA").split()[-1])
        bg.save(png, dpi=(DPI, DPI))


def save_drawing(d, name):
    # schemdraw saves transparent by default; force the white background
    d.save(os.path.join(OUT, name + ".svg"), transparent=False)
    try:                                   # vector copy for the slide PDFs (MuPDF's SVG reader drops clip paths)
        d.save(os.path.join(OUT, name + ".pdf"), transparent=False)
    except Exception as e:
        print("no pdf for", name, e)
    d.save(os.path.join(OUT, name + ".png"), dpi=DPI, transparent=False)
    _flatten(os.path.join(OUT, name + ".png"))
    print("wrote", name)


def save_fig(fig, name):
    fig.savefig(os.path.join(OUT, name + ".svg"), bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT, name + ".pdf"), bbox_inches="tight", facecolor="white")   # vector copy for the slide PDFs
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=DPI, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    _flatten(os.path.join(OUT, name + ".png"))
    print("wrote", name)
