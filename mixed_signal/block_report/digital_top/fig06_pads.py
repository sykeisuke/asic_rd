"""fig06 -- the gf180mcu_ocd_io pad cells this chip uses: what is inside, and their timing.

(a) cell function from the PDK behavioural models (libs.ref/gf180mcu_ocd_io/verilog/gf180mcu_ocd_io.v):
    in_c / in_s: Y = PAD;  bi_24t: PAD = OE ? A : (PU / PD weak), Y = IE & PAD;
    bi_a: as bi_t plus PDRV0/1 and ANA connected to PAD when OE = 0 and IE = 0;
    asig_5p0: the bond pad is the core net. ESD/series-R details: chip_top.sv comment and
    PDK_PAD_SUPPLY_FREEZE.md (HBM diodes only on asig; bi_a pad -> ppolyf series R -> ANA).
(b) delays from data/pads_lib.json: liberty tt_025C_3v30 (bar), ss_125C_2v97 / ff_n40C_3v63 (whiskers),
    1 ns input transition, 10 pF on PAD, 50 fF on Y [A].
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

import style

style.set_block(__file__)
import dg  # noqa: E402
from dg import box, dot, text, wire  # noqa: E402
from style import (BLUE, FILL_BLUE, FILL_GREEN, FILL_ORANGE, FS, FS_S, FS_T, GREEN, GREY,  # noqa: E402
                   INK, ORANGE, PURPLE, RED)

TEAL = "#00838F"


def bondpad(ax, x, y, name):
    box(ax, x - 0.6, y - 0.6, x + 0.6, y + 0.6, None, color=INK, fill="#FFF4CC", lw=1.4)
    text(ax, x, y, "PAD", size=FS_T)
    text(ax, x, y - 0.85, name, size=FS_T, color=GREY, va="top")


def esd(ax, x, y, h=1.1, color=RED):
    """two diodes PAD node -> DVDD (up) and DVSS (down)"""
    for s in (1, -1):
        y0 = y + s * 0.15
        y1 = y + s * h
        wire(ax, (x, y0), (x, y1), color=color, lw=1.1)
        yc = y + s * h * 0.55
        tri = [(x - 0.22, yc - s * 0.15), (x + 0.22, yc - s * 0.15), (x, yc + s * 0.15)]
        ax.add_patch(Polygon(tri, closed=True, fc="white", ec=color, lw=1.1, zorder=4))
        wire(ax, (x - 0.22, yc + s * 0.15), (x + 0.22, yc + s * 0.15), color=color, lw=1.1)
    text(ax, x, y + h + 0.15, "DVDD", size=FS_T - 1, color=color, va="bottom")
    text(ax, x, y - h - 0.15, "DVSS", size=FS_T - 1, color=color, va="top")


def buf(ax, x, y, color=INK, w=0.9, h=0.8, label=None, tri_en=False):
    ax.add_patch(Polygon([(x, y - h / 2), (x, y + h / 2), (x + w, y)], closed=True, fc="white", ec=color,
                         lw=1.3, zorder=4))
    if label:
        text(ax, x + w * 0.35, y, label, size=FS_T - 1, color=color)
    return (x + w, y)


fig, axs = plt.subplots(2, 2, figsize=(14, 7.6))
for ax in axs.flat:
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-1.2, 12.2)
    ax.set_ylim(-3.0, 4.2)

# ---------------------------------------------------------------- in_c / in_s
ax = axs[0, 0]
text(ax, -1.0, 3.9, "in_c / in_s   (CLK, RST_N, IN0–IN3)", size=FS_S, color=GREEN, ha="left")
bondpad(ax, 0.2, 0.6, "")
wire(ax, (0.8, 0.6), (5.0, 0.6))
esd(ax, 2.0, 0.6)
dot(ax, 2.0, 0.6)
dot(ax, 3.4, 0.6)
wire(ax, (3.4, 0.6), (3.4, -1.0))
box(ax, 2.6, -1.9, 4.2, -1.0, "PU/PD", size=FS_T - 1, color=GREY)
o = buf(ax, 5.0, 0.6, color=GREEN, w=1.1, h=1.0, label="")
wire(ax, o, (8.0, 0.6), color=GREEN, arrow=True)
text(ax, 8.2, 0.6, "Y → core", size=FS_T, color=GREEN, ha="left")
text(ax, 5.5, 1.35, "in_s: Schmitt", size=FS_T, color=GREEN)
text(ax, 5.5, -0.3, "in_c: CMOS", size=FS_T, color=GREEN)
text(ax, 3.4, -2.2, "tied 0 here", size=FS_T - 1, color=GREY, va="top")

# ---------------------------------------------------------------- bi_24t
ax = axs[0, 1]
text(ax, -1.0, 3.9, "bi_24t   (IO0–IO43)", size=FS_S, color=BLUE, ha="left")
bondpad(ax, 0.2, 0.6, "")
wire(ax, (0.8, 0.6), (5.6, 0.6))
esd(ax, 1.8, 0.6)
dot(ax, 1.8, 0.6)
# output driver (pointing left)
ax.add_patch(Polygon([(6.4, 1.9), (6.4, 2.9), (5.4, 2.4)], closed=True, fc="white", ec=BLUE, lw=1.3, zorder=4))
wire(ax, (5.4, 2.4), (3.0, 2.4), (3.0, 0.6), color=BLUE)
dot(ax, 3.0, 0.6, BLUE)
wire(ax, (8.6, 2.4), (6.4, 2.4), color=BLUE, arrow=True)
text(ax, 8.7, 2.4, "A", size=FS_T, color=BLUE, ha="left")
wire(ax, (5.9, 3.4), (5.9, 2.65), color=BLUE)
text(ax, 5.9, 3.5, "OE  ·  SL (slew)", size=FS_T, color=BLUE, va="bottom")
# receiver
o = buf(ax, 5.6, 0.6, color=GREEN, w=1.0, h=0.9)
box(ax, 7.0, 0.2, 7.9, 1.0, "&", color=GREEN, size=FS_T)
wire(ax, o, (7.0, 0.6), color=GREEN)
wire(ax, (7.9, 0.6), (9.0, 0.6), color=GREEN, arrow=True)
text(ax, 9.2, 0.6, "Y", size=FS_T, color=GREEN, ha="left")
wire(ax, (7.45, -0.4), (7.45, 0.2), color=GREEN)
text(ax, 7.45, -0.5, "IE", size=FS_T, color=GREEN, va="top")
text(ax, 6.0, -0.1, "CS: Schmitt", size=FS_T - 1, color=GREEN, va="top")
dot(ax, 4.2, 0.6)
wire(ax, (4.2, 0.6), (4.2, -1.0))
box(ax, 3.4, -1.9, 5.0, -1.0, "PU/PD", size=FS_T - 1, color=GREY)
text(ax, 9.0, -1.5, "Y = IE · PAD\nPAD = A when OE", size=FS_T, color=GREY, ha="left")

# ---------------------------------------------------------------- bi_a
ax = axs[1, 0]
text(ax, -1.0, 3.9, "bi_a   (EXT_RAMP, AMON, CMP_OUT)", size=FS_S, color=ORANGE, ha="left")
bondpad(ax, 0.2, 0.6, "")
wire(ax, (0.8, 0.6), (3.0, 0.6))
esd(ax, 1.8, 0.6)
dot(ax, 1.8, 0.6)
box(ax, 3.0, 2.0, 7.0, 3.0, "driver: off", color=GREY, size=FS_T, ls="--")
box(ax, 3.0, -1.6, 7.0, -0.6, "receiver: off", color=GREY, size=FS_T, ls="--")
wire(ax, (2.5, 0.6), (2.5, 2.5), (3.0, 2.5), color=GREY, ls="--")
wire(ax, (2.5, 0.6), (2.5, -1.1), (3.0, -1.1), color=GREY, ls="--")
dot(ax, 2.5, 0.6)
# series R zigzag
xs = np.linspace(3.0, 6.2, 13)
ys = 0.6 + 0.22 * np.array([0, 1, -1, 1, -1, 1, -1, 1, -1, 1, -1, 1, 0])
ax.plot(xs, ys, color=ORANGE, lw=1.4)
text(ax, 4.6, 1.15, "4 × ppolyf series R", size=FS_T, color=ORANGE)
wire(ax, (3.0, 0.6), (3.0, 0.6))
wire(ax, (6.2, 0.6), (9.0, 0.6), color=ORANGE, lw=1.6, arrow=True)
esd(ax, 7.9, 0.6, h=0.9, color=RED)
dot(ax, 7.9, 0.6)
text(ax, 9.2, 0.6, "ANA → macro", size=FS_T, color=ORANGE, ha="left")
text(ax, 7.9, -1.0, "secondary", size=FS_T - 1, color=RED, va="top")
text(ax, 9.3, -1.9, "ANA–PAD path on\nwhen OE = IE = 0", size=FS_T, color=GREY, ha="left")

# ---------------------------------------------------------------- asig_5p0
ax = axs[1, 1]
text(ax, -1.0, 3.9, "asig_5p0   (VIN)", size=FS_S, color=ORANGE, ha="left")
bondpad(ax, 0.2, 0.6, "")
wire(ax, (0.8, 0.6), (9.0, 0.6), color=ORANGE, lw=1.8, arrow=True)
esd(ax, 2.6, 0.6)
dot(ax, 2.6, 0.6)
text(ax, 9.2, 0.6, "ASIG5V = macro vin", size=FS_T, color=ORANGE, ha="left")
text(ax, 5.6, 1.0, "no buffer, no series R", size=FS_T, color=GREY, va="bottom")
box(ax, 3.4, -2.2, 9.0, -1.0, "2nd stage: not drawn", color=RED, size=FS_T, ls="--")
dg.save(fig, "digital_06a_padcells")

# ====================================================================== (b) timing + capacitance
L = dg.load("pads_lib.json")["corners"]


def arc(corner, cell, pin, rel, cond):
    for a in L[corner]["cells"]["gf180mcu_ocd_io__" + cell]["pins"][pin].get("arcs", []):
        w = a["when"] or ""
        if a["related_pin"] == rel and all(c in w.split("&") for c in cond) and a.get("cell_rise"):
            return max(a["cell_rise"], a["cell_fall"] or 0)
    return np.nan


items_in = [("in_c", "in_c", "Y", "PAD", []), ("in_s", "in_s", "Y", "PAD", [])]
items_out = [("bi_24t", "bi_24t", "PAD", "A", ["OE", "!SL"])]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.4, 4.2), gridspec_kw={"width_ratios": [2, 1.2]})
for ax, items, col, title in [(a1, items_in, GREEN, "input pads"),
                              (a2, items_out, BLUE, "output pad")]:
    x = np.arange(len(items))
    t = np.array([arc("typ", c, p, r, w) for _, c, p, r, w in items])
    s = np.array([arc("slow", c, p, r, w) for _, c, p, r, w in items])
    f = np.array([arc("fast", c, p, r, w) for _, c, p, r, w in items])
    ax.bar(x, t, color=col, alpha=0.75, width=0.6)
    ax.errorbar(x, t, yerr=[t - f, s - t], fmt="none", ecolor=INK, capsize=4, lw=1.0)
    for xi, ti, si in zip(x, t, s):
        ax.text(xi, si + 0.15, "%.2f" % ti, ha="center", va="bottom", fontsize=FS_S)
    ax.set_xticks(x)
    ax.set_xticklabels([i[0] for i in items], fontsize=FS_S)
    ax.set_ylabel("delay, worse edge (ns)", fontsize=FS_S)
    ax.set_title(title, fontsize=FS_S, color=col)
    ax.tick_params(axis="y", labelsize=FS_T)
a1.set_ylim(0, 5)
a2.set_ylim(0, 8)
fig.tight_layout()
dg.save(fig, "digital_06b_pad_timing")
