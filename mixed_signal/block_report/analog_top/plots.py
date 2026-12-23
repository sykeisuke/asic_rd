#!/usr/bin/env python3
"""plots.py -- the plots and diagrams of the analog_top slides, drawn into a slide panel
(place(fig, plots.fig_x, x0, y0, x1, y1)).

Reads only ./data/ (written by extract.py) and ./fig/sch_*.png, ./fig/lay_*.png (prep_images.py).
Every figure is made at the size it has on the slide (1 pt = 1/72 in), so a font size here is the
size on the page. Colours: schematic blue, layout / post-layout orange, everywhere in the deck.
"""
import csv
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DATA, FIG = os.path.join(HERE, "data"), os.path.join(HERE, "fig")

SCH, LAY = "#0070C0", "#E36C09"          # schematic, layout: the deck's two colours
INK, GREY, RED, GREEN, PURPLE = "#222222", "#7F7F7F", "#C00000", "#00843D", "#7030A0"
CELLC = ["#0070C0", "#00843D", "#E36C09", "#7030A0"]     # cells 0..3 where four cells share an axis
C = json.load(open(os.path.join(DATA, "cases.json")))
W = {k: np.load(os.path.join(DATA, "wave_%s.npz" % k)) for k in C}
P = C["sch"]["p"]
VDD, LSB = P["p_vdd"], P["p_lsb"]
TS = [P["p_ts%d" % k] for k in range(4)]
TR, TE, TSTOP, T0 = P["p_tr"], P["p_te"], P["p_tstop"], P["p_t0"]


TARGET = None      # (figure, x0, y0, x1, y1): the box of the slide the next plot goes into


class _Box:
    """Stands in for a figure: fractions of the box become fractions of the slide."""

    def __init__(self, fig, x0, y0, x1, y1):
        self.fig, self.x0, self.y0, self.w, self.h = fig, x0, y0, x1 - x0, y1 - y0

    def add_axes(self, r, **kw):
        return self.fig.add_axes([self.x0 + r[0] * self.w, self.y0 + r[1] * self.h, r[2] * self.w, r[3] * self.h], **kw)

    def text(self, x, y, s, **kw):
        return self.fig.text(self.x0 + x * self.w, self.y0 + y * self.h, s, **kw)


def newfig(w_pt, h_pt):
    return _Box(*TARGET)


def save(fig, name):
    pass


def place(fig, func, x0, y0, x1, y1, *a, **kw):
    """Draw one of the plots below into the box (figure fractions) of a slide."""
    global TARGET
    TARGET = (fig, x0, y0, x1, y1)
    return func(*a, **kw)


def seg(w, t1, t2, key):
    t = w["t"]
    m = (t >= t1) & (t <= t2)
    return t[m], w[key][m].astype(float)


def digital(ax, t, v, row, color, label=None, vdd=VDD, scale=1e9, t0=0.0, lw=1.5, ls="-"):
    """a logic signal as a trace of height 0.7 on row `row`."""
    ax.plot((t - t0) * scale, row + 0.7 * v / vdd, color=color, lw=lw, ls=ls)
    if label:
        ax.text(-0.012, row + 0.35, label, transform=ax.get_yaxis_transform(), ha="right", va="center",
                color=color, fontsize=11)


def rows_axis(ax, n):
    ax.set_ylim(-0.15, n - 0.1)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)


# ------------------------------------------------------------------ chain of the chip
def fig_chain():
    fig = newfig(888, 190)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 888)
    ax.set_ylim(0, 190)
    ax.axis("off")

    def box(x, w, title, sub, ec, fc):
        ax.add_patch(FancyBboxPatch((x, 52), w, 84, boxstyle="round,pad=0,rounding_size=6", ec=ec, fc=fc, lw=1.6))
        ax.text(x + w / 2, 108, title, ha="center", va="center", fontsize=12.5, weight="bold", color=ec)
        ax.text(x + w / 2, 78, sub, ha="center", va="center", fontsize=11, color=INK, linespacing=1.25)

    def arrow(x1, x2, label, color=INK, y=94):
        ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="-|>", mutation_scale=14, lw=1.6, color=color))
        ax.text((x1 + x2) / 2, y + 9, label, ha="center", va="bottom", fontsize=11, color=color)

    ax.add_patch(Rectangle((112, 30), 452, 132, fill=False, ec=SCH, lw=1.6, ls=(0, (5, 3))))
    ax.text(118, 168, "analog macro (this report)", color=SCH, fontsize=12, weight="bold", va="bottom")
    ax.add_patch(Rectangle((582, 30), 226, 132, fill=False, ec=GREEN, lw=1.6, ls=(0, (5, 3))))
    ax.text(588, 168, "digital part", color=GREEN, fontsize=12, weight="bold", va="bottom")
    ax.text(8, 94, "input pin\n0.5 to 2.0 V", ha="left", va="center", fontsize=11.5, color=INK)
    arrow(74, 124, "")
    box(122, 124, "4 sampling cells", "one sample each,\n50 ns apart", SCH, "#EAF2FB")
    arrow(246, 266, "")
    box(266, 166, "ramp + 4 comparators", "all four converted\ntogether, ≤ 12.8 µs", SCH, "#EAF2FB")
    arrow(432, 452, "")
    box(452, 104, "4 latches", "decision on the\nnext clock edge", SCH, "#EAF2FB")
    arrow(556, 594, "")
    ax.text(575, 140, "4 lines", ha="center", va="bottom", fontsize=11, color=INK,
            bbox=dict(fc="white", ec="none", pad=1.5))
    box(594, 100, "counter", "4 × 8-bit\nnumbers", GREEN, "#E7F4EC")
    arrow(694, 716, "")
    box(716, 82, "serial out", "32 bits", GREEN, "#E7F4EC")
    arrow(798, 842, "")
    ax.text(846, 94, "output\npin", ha="left", va="center", fontsize=11.5, color=INK)
    ax.text(444, 12, "one 20 MHz clock times everything: the samples, the ramp and the counter", ha="center",
            fontsize=11.5, color=GREY)
    save(fig, "f_chain")


# ------------------------------------------------------------------ one real conversion (schematic, cell 1)
def fig_one_conversion(k=1):
    w, c = W["sch"], C["sch"]
    fig = newfig(888, 318)
    tq, td, tb = c["t_q"][k], c["t_dout"][k], c["t_bot"][k]
    # (a) taking the sample
    axa = fig.add_axes([0.065, 0.52, 0.245, 0.37])
    axd = fig.add_axes([0.065, 0.13, 0.245, 0.33], sharex=axa)
    t1, t2 = TS[k] - 0.4e-9, TS[k] + 2.4e-9
    for key, col, lab in (("top%d" % k, SCH, "input-side plate"), ("bot%d" % k, LAY, "floating plate")):
        t, v = seg(w, t1, t2, key)
        axa.plot((t - TS[k]) * 1e9, v, color=col)
    axa.text(0.03, 0.9, "floating plate", color=LAY, transform=axa.transAxes, fontsize=11)
    axa.text(0.03, 0.2, "input-side plate", color=SCH, transform=axa.transAxes, fontsize=11)
    axa.set_ylabel("V")
    axa.set_ylim(0.2, 2.0)
    axa.set_title("a  Taking the sample")
    plt.setp(axa.get_xticklabels(), visible=False)
    for i, (key, lab, col) in enumerate((("s1_%d" % k, "ramp switch", GREY), ("s0_%d" % k, "input switch", SCH),
                                         ("s2_%d" % k, "reference switch", LAY))):
        t, v = seg(w, t1, t2, key)
        digital(axd, t, v, i, col, None, t0=TS[k])
        axd.text(2.35, i + 0.36, lab, ha="right", va="center", color=col, fontsize=11,
                 bbox=dict(fc="white", ec="none", pad=1.0) if i else None)
    rows_axis(axd, 3)
    axd.set_xlabel("time after the clock edge (ns)")
    axd.set_xlim((t1 - TS[k]) * 1e9, (t2 - TS[k]) * 1e9)
    # (b) the conversion
    axb = fig.add_axes([0.395, 0.52, 0.25, 0.37])
    axe = fig.add_axes([0.395, 0.13, 0.25, 0.33], sharex=axb)
    t1, t2 = TR - 0.3e-6, tq + 1.2e-6
    t, v = seg(w, t1, t2, "vramp")
    axb.plot((t - TR) * 1e6, v, color=GREY)
    t, v = seg(w, t1, t2, "bot%d" % k)
    axb.plot((t - TR) * 1e6, v, color=LAY)
    axb.axhline(VDD / 2, color=INK, lw=0.8, ls=(0, (4, 3)))
    axb.text(0.02, VDD / 2 + 0.05, "reference V$_{DD}$/2 = 1.65 V", fontsize=11, color=INK)
    axb.text(2.2, 0.42, "ramp", color=GREY, fontsize=11)
    axb.text(2.2, 1.18, "floating plate", color=LAY, fontsize=11)
    axb.plot([(tb - TR) * 1e6], [VDD / 2], "o", ms=6, mfc="white", mec=RED, mew=1.6)
    axb.set_ylabel("V")
    axb.set_ylim(0.2, 2.0)
    axb.set_title("b  The ramp finds the stored value")
    plt.setp(axb.get_xticklabels(), visible=False)
    for i, (key, lab, col) in enumerate((("q%d" % k, "latch output", GREEN), ("dout%d" % k, "comparator output", PURPLE))):
        t, v = seg(w, t1, t2, key)
        digital(axe, t, v, i, col, None, scale=1e6, t0=TR)
        axe.text(0.3, i + 0.3, lab, color=col, fontsize=11, va="center")
    rows_axis(axe, 2)
    axe.set_xlabel("time after the ramp starts (µs)")
    axe.set_xlim((t1 - TR) * 1e6, (t2 - TR) * 1e6)
    # (c) the decision
    axc = fig.add_axes([0.73, 0.52, 0.255, 0.37])
    axf = fig.add_axes([0.73, 0.13, 0.255, 0.33], sharex=axc)
    t1, t2 = tb - 70e-9, tb + 70e-9
    t, v = seg(w, t1, t2, "bot%d" % k)
    t, v2 = seg(w, t1, t2, "vref")
    axc.plot((t - tb) * 1e9, (v - v2) * 1e3, color=LAY)
    axc.axhline(0, color=INK, lw=0.8, ls=(0, (4, 3)))
    axc.set_ylabel("plate - reference (mV)")
    axc.set_ylim(-10, 10)
    axc.text(-66, 6.6, "floating plate", color=LAY, fontsize=11)
    axc.text(20, -3.2, "reference", color=INK, fontsize=11)
    axc.set_title("c  The decision")
    plt.setp(axc.get_xticklabels(), visible=False)
    for i, (key, lab, col) in enumerate((("q%d" % k, "latch", GREEN), ("cnt_clk", "clock", GREY),
                                         ("dout%d" % k, "comparator", PURPLE))):
        t, v = seg(w, t1, t2, key)
        digital(axf, t, v, i, col, None, t0=tb)
        axf.text(110, i + 0.42, lab, color=col, fontsize=11, va="center", ha="right",
                 bbox=dict(fc="white", ec="none", pad=0.6))
    rows_axis(axf, 3)
    axf.set_xlabel("time around the crossing (ns)")
    axf.set_xlim(-70, 112)
    save(fig, "f_one_conversion")
    return {"cell": k, "code": c["codes"][k], "t_q_counts": (tq - TR) / P["p_tcount"],
            "dout_before_cross_ns": (tb - td) * 1e9}


# ------------------------------------------------------------------ timeline of one acquisition (schematic)
def fig_timeline():
    w, c = W["sch"], C["sch"]
    fig = newfig(888, 330)
    # power-up
    ax = fig.add_axes([0.06, 0.15, 0.245, 0.73])
    for key, col, lab, yy in (("avdd", GREY, "supply 3.3 V", 3.05), ("pbias0", PURPLE, "bias line", 2.52),
                              ("vref", LAY, "reference V$_{DD}$/2", 1.76), ("vramp", SCH, "ramp start level 0.42 V", 0.55)):
        t, v = seg(w, 0, T0, key)
        ax.plot(t * 1e6, v, color=col)
        ax.text(59, yy, lab, color=col, ha="right", fontsize=11, bbox=dict(fc="white", ec="none", pad=0.8))
    ax.set_xlabel("time after the supply is applied (µs)")
    ax.set_ylabel("V")
    ax.set_ylim(0, 3.5)
    ax.set_xlim(0, 60)
    ax.set_title("1  Power-up: levels settle")
    # sampling
    ax = fig.add_axes([0.375, 0.47, 0.255, 0.41])
    axd = fig.add_axes([0.375, 0.15, 0.255, 0.27], sharex=ax)
    t1, t2 = TS[0] - 45e-9, TS[3] + 70e-9
    t, v = seg(w, t1, t2, "vin")
    ax.plot((t - TS[0]) * 1e9, v, color=GREY, lw=1.6)
    ax.text(-42, 2.08, "input (test steps)", color=GREY, fontsize=11)
    for k in range(4):
        ax.plot([(TS[k] - TS[0]) * 1e9], [c["p"]["p_vin%d" % k]], "o", ms=6, color=CELLC[k])
        ax.text((TS[k] - TS[0]) * 1e9 + 5, c["p"]["p_vin%d" % k] - 0.24, "cell %d" % k, color=CELLC[k], fontsize=11)
        t, v = seg(w, t1, t2, "s0_%d" % k)
        digital(axd, t, v, 3 - k, CELLC[k], None, t0=TS[0], lw=1.3)
        axd.text(218, 3 - k + 0.42, "cell %d" % k, color=CELLC[k], fontsize=11, va="center", ha="right",
                 bbox=dict(fc="white", ec="none", pad=0.8))
    ax.set_ylabel("V")
    ax.set_ylim(0.15, 2.3)
    ax.set_title("2  Four samples, 50 ns apart")
    plt.setp(ax.get_xticklabels(), visible=False)
    rows_axis(axd, 4)
    axd.set_xlabel("time after the first sample (ns)")
    axd.set_xlim((t1 - TS[0]) * 1e9, (t2 - TS[0]) * 1e9)
    # conversion
    ax = fig.add_axes([0.705, 0.47, 0.28, 0.41])
    axd = fig.add_axes([0.705, 0.15, 0.28, 0.27], sharex=ax)
    t1, t2 = TR - 0.25e-6, TSTOP
    t, v = seg(w, t1, t2, "vramp")
    ax.plot((t - TR) * 1e6, v, color=GREY, lw=1.8)
    ax.text(10.6, 2.12, "ramp", color=GREY, fontsize=11, ha="right")
    ax.axhline(VDD / 2, color=INK, lw=0.8, ls=(0, (4, 3)))
    for k in range(4):
        t, v = seg(w, t1, c["t_q"][k] + 0.25e-6, "bot%d" % k)
        ax.plot((t - TR) * 1e6, v, color=CELLC[k], lw=1.2)
        t, v = seg(w, t1, t2, "q%d" % k)
        digital(axd, t, v, 3 - k, CELLC[k], None, scale=1e6, t0=TR, lw=1.3)
        axd.text((c["t_q"][k] - TR) * 1e6 + (0.25 if k < 3 else -0.25), 3 - k + (0.33 if k < 3 else 0.27), "code %d" % c["codes"][k],
                 color=CELLC[k], fontsize=11, va="center", ha="left" if k < 3 else "right")
    ax.text(0.3, 1.78, "plates reach the reference", fontsize=11, color=INK)
    ax.set_ylabel("V")
    ax.set_ylim(0.2, 2.3)
    ax.set_title("3  One ramp, four decisions")
    plt.setp(ax.get_xticklabels(), visible=False)
    rows_axis(axd, 4)
    axd.set_xlabel("time after the ramp starts (µs)")
    axd.set_xlim((t1 - TR) * 1e6, (t2 - TR) * 1e6)
    save(fig, "f_timeline")


# ------------------------------------------------------------------ schematic against post-layout, overlaid
def fig_overlay(k=1):
    fig = newfig(888, 372)
    ws, wl, cs, cl = W["sch"], W["lay_tt"], C["sch"], C["lay_tt"]
    # (a) switch controls of cell 0
    ax = fig.add_axes([0.075, 0.585, 0.40, 0.28])
    t1, t2 = TS[0] - 0.2e-9, TS[0] + 2.4e-9
    for i, (key, lab) in enumerate((("s1_0", "ramp switch"), ("s0_0", "input switch"), ("s2_0", "reference switch"))):
        for w, col in ((ws, SCH), (wl, LAY)):
            t, v = seg(w, t1, t2, key)
            digital(ax, t, v, i, col, None, t0=TS[0])
        ax.text(2.38, i + 0.36, lab, ha="right", va="center", fontsize=11, color=INK,
                bbox=dict(fc="white", ec="none", pad=0.8) if i else None)
    rows_axis(ax, 3)
    ax.set_xlim(-0.2, 2.4)
    ax.set_xlabel("time after the sampling clock edge of cell 0 (ns)")
    ax.set_title("a  The three switches of one cell")
    # (b) plate around the crossing
    ax = fig.add_axes([0.575, 0.585, 0.40, 0.28])
    tb = cs["t_bot"][k]
    t1, t2 = tb - 80e-9, tb + 130e-9
    for w, col in ((ws, SCH), (wl, LAY)):
        t, v = seg(w, t1, t2, "bot%d" % k)
        ax.plot((t - tb) * 1e9, (v - (cs if w is ws else cl)["vref_bot"][k]) * 1e3, color=col)
    ax.axhline(0, color=INK, lw=0.8, ls=(0, (4, 3)))
    ax.text(-78, 0.8, "reference level", fontsize=11, color=INK)
    ax.set_ylim(-10, 16)
    ax.set_xlim(-80, 130)
    ax.set_ylabel("plate − reference (mV)")
    ax.set_xlabel("time around the schematic's crossing, cell %d (ns)" % k)
    ax.set_title("b  The floating plate reaches the reference")
    # (c) comparator and latch outputs
    ax = fig.add_axes([0.075, 0.105, 0.40, 0.28])
    t1, t2 = tb - 80e-9, tb + 130e-9
    for i, (key, lab) in enumerate((("q%d" % k, "latch output"), ("cnt_clk", "clock"), ("dout%d" % k, "comparator output"))):
        for w, col in ((ws, SCH), (wl, LAY)):
            t, v = seg(w, t1, t2, key)
            digital(ax, t, v, i, col if key != "cnt_clk" else GREY, None, t0=tb)
        ax.text(128, i + 0.5, lab, ha="right", va="center", fontsize=11, color=INK,
                bbox=dict(fc="white", ec="none", pad=0.8))
    rows_axis(ax, 3)
    ax.set_xlim(-80, 130)
    ax.set_xlabel("time around the schematic's crossing, cell %d (ns)" % k)
    ax.set_title("c  Decision and the latched result")
    # (d) the whole ramp and the plate of cell 3
    ax = fig.add_axes([0.575, 0.105, 0.40, 0.28])
    t1, t2 = TR - 0.25e-6, TSTOP
    for w, col in ((ws, SCH), (wl, LAY)):
        t, v = seg(w, t1, t2, "vramp")
        ax.plot((t - TR) * 1e6, v, color=col)
        t, v = seg(w, t1, t2, "bot3")
        ax.plot((t - TR) * 1e6, v, color=col, ls=(0, (5, 2)))
    ax.text(3.0, 1.45, "ramp (solid)", fontsize=11, color=INK)
    ax.text(6.0, 0.62, "floating plate of cell 3 (dashed)", fontsize=11, color=INK)
    ax.set_xlim(-0.25, (TSTOP - TR) * 1e6)
    ax.set_ylim(0.1, 2.4)
    ax.set_ylabel("V")
    ax.set_xlabel("time after the ramp starts (µs)")
    ax.set_title("d  Whole conversion")
    fig.text(0.075, 0.962, "■ schematic", color=SCH, fontsize=12, weight="bold", va="center")
    fig.text(0.19, 0.962, "■ layout with extracted parasitics (typical case)", color=LAY, fontsize=12, weight="bold",
             va="center")
    save(fig, "f_overlay")
    return {"cross_shift_ns": [(cl["t_bot"][i] - cs["t_bot"][i]) * 1e9 for i in range(4)],
            "plate_max_sch": cs["vbot_max"], "plate_max_lay": cl["vbot_max"]}


# ------------------------------------------------------------------ plate error per cell, four cases
def fig_plate_error():
    fig = newfig(384, 216)
    ax = fig.add_axes([0.15, 0.13, 0.83, 0.76])
    cases = (("sch", "schematic, typical", SCH, "o", "-"), ("lay_tt", "layout, typical", LAY, "o", "-"),
             ("lay_ff", "layout, fast corner", LAY, "^", (0, (1, 1.5))),
             ("lay_ss", "layout, slow corner", RED, "s", (0, (5, 2))))
    for key, lab, col, mk, ls in cases:
        e = C[key]["bps_err"]
        ax.plot(range(4), e, color=col, marker=mk, ms=7, ls=ls, label="%s: %.2f" % (lab, max(e) - min(e)))
    ax.set_xticks(range(4))
    ax.set_xticklabels(["cell 0", "cell 1", "cell 2", "cell 3"])
    ax.set_ylabel("plate error (steps)")
    ax.set_ylim(0.6, 4.6)
    ax.legend(loc="upper left", frameon=False, handlelength=2.6, borderaxespad=0.1, labelspacing=0.3)
    ax.set_title("Plate error per cell, and its spread", fontsize=11.5)
    save(fig, "f_plate_error")


# ------------------------------------------------------------------ 45 cases of the schematic macro + noise
def fig_pvt_noise():
    rows = list(csv.DictReader(open(os.path.join(DATA, "pvt_cells.csv"))))
    noise = json.load(open(os.path.join(DATA, "noise.json")))
    corners = ["ss", "sf", "typical", "fs", "ff"]
    cname = {"ss": "slow", "sf": "slow-fast", "typical": "typical", "fs": "fast-slow", "ff": "fast"}
    tcol = {"0": SCH, "27": GREEN, "85": RED}
    fig = newfig(888, 300)
    # (a) highest plate voltage against supply
    ax = fig.add_axes([0.065, 0.2, 0.25, 0.66])
    for r in rows:
        x = ["3", "3.3", "3.6"].index(r["vdd"]) + (corners.index(r["corner"]) - 2) * 0.12
        ax.plot(x, float(r["bot_max_v"]), "o", ms=5, color=tcol[r["temp"]], alpha=0.85)
    ax.axhline(3.3, color=RED, lw=1.2, ls=(0, (5, 3)))
    ax.text(-0.42, 3.315, "limit 3.3 V", color=RED, fontsize=11, va="bottom")
    ax.set_xticks(range(3))
    ax.set_xticklabels(["3.0 V", "3.3 V", "3.6 V"])
    ax.set_xlim(-0.5, 2.5)
    ax.set_ylim(2.65, 3.42)
    ax.set_xlabel("supply voltage")
    ax.set_ylabel("highest plate voltage (V)")
    ax.set_title("a  Highest plate voltage")
    # (b) plate error spread by corner
    ax = fig.add_axes([0.395, 0.2, 0.25, 0.66])
    for r in rows:
        x = corners.index(r["corner"]) + (["3", "3.3", "3.6"].index(r["vdd"]) - 1) * 0.2
        ax.plot(x, float(r["plate_spread_lsb"]), "o", ms=5, color=tcol[r["temp"]], alpha=0.85)
    ax.axhline(0.25, color=RED, lw=1.2, ls=(0, (5, 3)))
    ax.text(4.45, 0.255, "limit 0.25 step", color=RED, fontsize=11, va="bottom", ha="right")
    ax.set_xticks(range(5))
    ax.set_xticklabels([cname[c].replace("-", "-\n") for c in corners], fontsize=11)
    ax.set_ylim(0, 0.3)
    ax.set_ylabel("plate error spread (steps)")
    ax.set_title("b  Cell-to-cell spread: passes")
    for i, (tt, col) in enumerate((("0 °C", SCH), ("27 °C", GREEN), ("85 °C", RED))):
        ax.text(1.0 + i * 1.05, 0.215, "● " + tt, color=col, fontsize=11)
    # (c) code shift with temperature
    ax = fig.add_axes([0.722, 0.2, 0.125, 0.66])
    for ti, tt in enumerate(("0", "27", "85")):
        d = [int(r["dcode%d" % k]) for r in rows if r["temp"] == tt for k in range(4)]
        for val in (-1, 0, 1):
            n = d.count(val)
            if n:
                ax.text(ti, val, str(n), fontsize=13, weight="bold", va="center", ha="center", color=tcol[tt])
    ax.set_xticks(range(3))
    ax.set_xticklabels(["0", "27", "85"])
    ax.set_xlim(-0.6, 2.6)
    ax.set_ylim(-1.6, 1.6)
    ax.grid(axis="y", color="#DDDDDD", lw=0.8)
    ax.set_yticks([-1, 0, 1])
    ax.set_xlabel("temperature (°C)")
    ax.set_ylabel("code − typical code")
    ax.set_title("c  Code shift")
    ax.text(1.0, 1.42, "number of results", ha="center", fontsize=11, color=GREY)
    # (d) noise of one cell
    ax = fig.add_axes([0.915, 0.2, 0.075, 0.66])
    v = [noise["c16"]["sigma"], noise["c240"]["sigma"]]
    ax.bar([0, 1], v, color=SCH, width=0.6)
    ax.axhline(noise["share_lsb"], color=RED, lw=1.2, ls=(0, (5, 3)))
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["16", "240"])
    ax.set_xlabel("code")
    ax.set_ylim(0, 0.29)
    ax.set_ylabel("noise (steps rms)")
    ax.set_title("d  Noise")
    save(fig, "f_pvt_noise")
    v36 = [float(r["bot_max_v"]) for r in rows if r["vdd"] == "3.6"]
    return {"n_over": sum(x > 3.3 for x in v36), "n36": len(v36), "max": max(v36),
            "max33": max(float(r["bot_max_v"]) for r in rows if r["vdd"] == "3.3"),
            "spread_max": max(float(r["plate_spread_lsb"]) for r in rows),
            "res_max": max(float(r["res_max_lsb"]) for r in rows),
            "pw_min": min(float(r["pw_total_uw"]) for r in rows), "pw_max": max(float(r["pw_total_uw"]) for r in rows)}


# ------------------------------------------------------------------ the macro layout with its blocks named
BLOCKNAME = {"dig": "sampling sequencer + 4 latches", "midref": "V$_{DD}$/2\nreference", "ramp": "ramp (73 capacitors)",
             "ic": "ramp current source", "bias": "bias generator", "vrlo": "ramp start\nlevel"}


def fig_macro_layout(name="f_macro_layout", src="lay_analog_top", w_pt=470, labels=True):
    fp = json.load(open(os.path.join(DATA, "floorplan.json")))
    im = Image.open(os.path.join(FIG, src + ".png"))
    Wum, Hum = fp["width_um"], fp["height_um"]
    h_pt = w_pt * im.height / im.width
    fig = newfig(w_pt, h_pt)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(np.asarray(im), extent=(0, Wum, 0, Hum), interpolation="lanczos")
    ax.set_xlim(0, Wum)
    ax.set_ylim(0, Hum)
    ax.axis("off")
    if labels:
        for b in fp["blocks"]:
            n = b["name"]
            x, y, bw, bh = b["x"], b["y"], b["w"], b["h"]
            ax.add_patch(Rectangle((x, y), bw, bh, fill=False, ec=LAY, lw=1.8))
            if n in BLOCKNAME:
                ax.text(x + bw / 2, y + bh / 2, BLOCKNAME[n], ha="center", va="center", fontsize=11.5, weight="bold",
                        color=INK, bbox=dict(fc="white", ec=LAY, lw=1.0, alpha=0.93, boxstyle="round,pad=0.25"))
            elif n.startswith("cmp"):
                ax.text(x + bw / 2, y + bh + 2.5, "cell %s" % n[-1], ha="center", va="bottom", fontsize=11.5, weight="bold",
                        color=INK, bbox=dict(fc="white", ec=LAY, lw=1.0, alpha=0.93, boxstyle="round,pad=0.2"))
    save(fig, name)
    return h_pt


# ------------------------------------------------------------------ block diagram of the macro
def fig_blocks():
    fig = newfig(560, 348)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 560)
    ax.set_ylim(0, 348)
    ax.axis("off")
    SIG, RMP, REF, BIA, CLK = INK, PURPLE, RED, GREY, GREEN

    def box(x, y, w, h, text, ec=INK, fc="white", fs=11, z=3, weight="bold"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=4", ec=ec, fc=fc, lw=1.4, zorder=z))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight=weight, color=INK, zorder=z + 1,
                linespacing=1.15)

    def wire(pts, col, arrow=True, ls="-", z=2):
        xs, ys = zip(*pts)
        ax.plot(xs[:-1] if False else xs, ys, color=col, lw=1.6, ls=ls, zorder=z, solid_capstyle="round")
        if arrow:
            ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=12, lw=0, color=col, zorder=z,
                                         shrinkA=0, shrinkB=0))

    # the four cells (a stack)
    for d in (9, 6, 3):
        ax.add_patch(Rectangle((262 + d, 112 + d), 236, 118, ec=GREY, fc="white", lw=1.0, zorder=1))
    ax.add_patch(Rectangle((262, 112), 236, 118, ec=INK, fc="#F7F7F7", lw=1.4, zorder=2))
    ax.text(268, 216, "sampling cell (×4)", fontsize=11, weight="bold", color=INK, zorder=4)
    box(270, 140, 84, 58, "switches\n+ capacitor", fs=11)
    box(368, 146, 64, 46, "compa-\nrator", fs=11)
    box(444, 146, 46, 46, "latch", fs=11)
    wire([(354, 169), (368, 169)], SIG)
    wire([(432, 169), (444, 169)], SIG)
    # left column
    box(42, 146, 86, 46, "ramp current\nsource")
    box(146, 146, 76, 46, "ramp")
    box(146, 84, 76, 40, "ramp start\nlevel")
    box(146, 22, 76, 40, "V$_{DD}$/2\nreference")
    box(42, 22, 86, 40, "bias\ngenerator")
    box(300, 276, 160, 34, "sampling sequencer")
    wire([(128, 169), (146, 169)], RMP)
    wire([(222, 162), (270, 162)], RMP)
    wire([(183, 124), (183, 146)], RMP)
    wire([(222, 42), (240, 42), (240, 132), (312, 132), (312, 140)], REF)
    wire([(240, 132), (400, 132), (400, 146)], REF)
    wire([(312, 276), (312, 198)], CLK)
    ax.text(304, 252, "12 switch signals", fontsize=11, color=CLK, va="center", ha="right")
    # bias
    wire([(128, 42), (146, 42)], BIA, ls=(0, (4, 2)))
    wire([(85, 62), (85, 146)], BIA, ls=(0, (4, 2)))
    wire([(136, 42), (136, 104), (146, 104)], BIA, ls=(0, (4, 2)))
    wire([(85, 10), (410, 10), (410, 146)], BIA, ls=(0, (4, 2)))
    ax.plot([85, 85], [10, 22], color=BIA, lw=1.6, ls=(0, (4, 2)))
    # pins
    for y, name, col in ((293, "start", CLK), (262, "ramp reset", CLK), (176, "", SIG), (328, "clock 20 MHz", CLK)):
        ax.plot([6], [y], "o", ms=5, mfc="white", mec=col, mew=1.4, zorder=5)
        ax.text(26, y + 3, name, fontsize=11, color=col, va="bottom")
    ax.text(36, 209, "input", fontsize=11, color=SIG, va="bottom")
    wire([(6, 293), (300, 293)], CLK)
    wire([(6, 262), (183, 262), (183, 192)], CLK)
    wire([(6, 176), (30, 176), (30, 206), (254, 206), (254, 180), (270, 180)], SIG)
    wire([(6, 328), (480, 328), (480, 293), (460, 293)], CLK)
    wire([(480, 293), (480, 244), (467, 244), (467, 192)], CLK)
    wire([(20, 328), (20, 132), (60, 132), (60, 146)], CLK)
    wire([(490, 169), (540, 169)], SIG)
    ax.plot([544], [169], "o", ms=5, mfc="white", mec=SIG, mew=1.4, zorder=5)
    ax.text(556, 178, "Q0 to Q3", fontsize=11, color=SIG, ha="right", va="bottom", zorder=9, bbox=dict(fc="white", ec="none", pad=0.8))
    # legend
    for i, (name, col, ls) in enumerate((("signal", SIG, "-"), ("ramp", RMP, "-"), ("reference", REF, "-"),
                                         ("clock and logic", CLK, "-"), ("bias current", BIA, (0, (4, 2))))):
        y = 84 - i * 17
        ax.plot([440, 464], [y, y], color=col, lw=1.8, ls=ls)
        ax.text(470, y, name, fontsize=11, color=INK, va="center")
    save(fig, "f_blocks")


# ------------------------------------------------------------------ the reference at the four sampling instants
def fig_vref_sampling():
    fig = newfig(888, 262)
    ax = fig.add_axes([0.065, 0.19, 0.50, 0.62])
    cases = (("sch", "schematic, typical", SCH, 1.3), ("lay_tt", "layout, typical", LAY, 1.3),
             ("lay_ss", "layout, slow corner", RED, 1.9))
    out = {}
    for key, lab, col, lw in cases:
        c, w = C[key], W[key]
        ts = [c["p"]["p_ts%d" % k] for k in range(4)]
        t, v = seg(w, ts[0] - 70e-9, ts[3] + 230e-9, "vref")
        fin = c["vref_bot"][0]
        ax.plot((t - ts[0]) * 1e9, (v - fin) * 1e3, color=col, lw=lw, label=lab)
        ax.plot([(x - ts[0]) * 1e9 for x in ts], [(x - fin) * 1e3 for x in c["vref_ts"]], "o", ms=6, mfc="white", mec=col,
                mew=1.6, zorder=5)
        pk = []
        for k in range(4):
            tk, vk = seg(w, ts[k] + 10e-9, ts[k] + 45e-9, "vref")
            pk.append(float((vk - fin).max() * 1e3))
        out[key] = {"peak_after_mv": pk}
    for k in range(4):
        ax.text(k * 50, 2.32, "cell %d" % k, ha="center", va="bottom", fontsize=11, color=INK, clip_on=False)
        ax.axvline(k * 50, color="#BBBBBB", lw=0.8, zorder=0)
    ax.axhline(0, color=INK, lw=0.8, ls=(0, (4, 3)))
    ax.set_ylim(-4.0, 2.2)
    ax.set_xlim(-70, 380)
    ax.set_xlabel("time after cell 0 samples (ns)")
    ax.set_ylabel("reference − settled (mV)")
    ax.legend(loc="lower right", frameon=False, borderaxespad=0.2, labelspacing=0.25)
    ax.set_title("a  The reference voltage while the cells sample", pad=20)
    ax = fig.add_axes([0.655, 0.27, 0.335, 0.54])
    x0 = 0
    ticks, labs = [], []
    for key, lab, col in (("sch", "schematic\ntypical", SCH), ("lay_tt", "layout\ntypical", LAY), ("lay_ss", "layout\nslow corner", RED)):
        c = C[key]
        lsb = c["p"]["p_lsb"]
        low = [(c["vref_bot"][k] - c["vref_ts"][k]) for k in range(4)]
        pred = [(low[k] - low[0]) / (c["alpha"][k] * lsb) for k in range(4)]
        meas = [c["bps_err"][k] - c["bps_err"][0] for k in range(4)]
        for k in (1, 2, 3):
            ax.bar(x0 + (k - 1) * 0.9, meas[k], width=0.38, color=col)
            ax.bar(x0 + (k - 1) * 0.9 + 0.4, pred[k], width=0.38, color="white", ec=col, hatch="////", lw=1.0)
            ax.text(x0 + (k - 1) * 0.9 + 0.2, -0.02, str(k), ha="center", va="top", fontsize=11)
        ticks.append(x0 + 1.1)
        labs.append(lab)
        x0 += 3.4
        out[key].update({"low_mv": [x * 1e3 for x in low], "pred": pred, "meas": meas})
    ax.set_xticks(ticks)
    ax.set_xticklabels(labs)
    ax.tick_params(axis="x", length=0, pad=16)
    ax.set_ylim(0, 0.52)
    ax.set_ylabel("plate error − cell 0's (steps)")
    ax.bar([0], [0], color=GREY, label="measured")
    ax.bar([0], [0], color="white", ec=GREY, hatch="////", label="expected from the reference")
    ax.legend(loc="upper left", frameon=False, borderaxespad=0.1, labelspacing=0.25)
    ax.set_title("b  Cells 1, 2, 3 against cell 0", pad=20)
    save(fig, "f_vref_sampling")
    return out


# ------------------------------------------------------------------ who controls what: digital part and macro
def fig_digital():
    fig = newfig(888, 236)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 888)
    ax.set_ylim(0, 236)
    ax.axis("off")
    WB = dict(fc="white", ec="none", pad=1.0)

    def box(x, y, w, h, text):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=4", ec=INK, fc="white", lw=1.4, zorder=3))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=11, weight="bold", color=INK, zorder=4,
                linespacing=1.15)

    def path(pts, col, lw=1.7, head=True):
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=col, lw=lw, zorder=2, solid_joinstyle="miter")
        if head:
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            d = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
            ax.add_patch(FancyArrowPatch((x2 - 9 * (x2 - x1) / d, y2 - 9 * (y2 - y1) / d), (x2, y2), arrowstyle="-|>",
                                         mutation_scale=13, lw=0, color=col, zorder=2, shrinkA=0, shrinkB=0))

    def pad(y, name, col):
        ax.plot([10], [y], "o", ms=5, mfc="white", mec=col, mew=1.4, zorder=5)
        ax.text(18, y + 3, name, fontsize=11, color=col, va="bottom")

    ax.add_patch(Rectangle((150, 34), 300, 194, fill=False, ec=GREEN, lw=1.6, ls=(0, (5, 3))))
    ax.text(156, 211, "digital part and chip logic", color=GREEN, fontsize=12, weight="bold")
    ax.add_patch(Rectangle((596, 34), 284, 194, fill=False, ec=SCH, lw=1.6, ls=(0, (5, 3))))
    ax.text(602, 211, "analog macro", color=SCH, fontsize=12, weight="bold")
    box(166, 140, 110, 56, "controller\n(6 states)")
    box(166, 60, 60, 56, "serial\nreadout")
    box(246, 60, 110, 56, "8-bit counter\n+ 4 result\nregisters")
    box(380, 60, 58, 56, "test\nselector")
    box(612, 140, 110, 56, "sampling\nsequencer")
    box(746, 140, 120, 56, "4 sampling\ncells")
    box(746, 60, 120, 56, "ramp + its\ncurrent source")
    box(612, 60, 110, 56, "4 comparators\n+ latches")
    path([(722, 168), (746, 168)], SCH)
    ax.text(806, 199, "12 switch signals", ha="center", va="bottom", fontsize=11, color=SCH)
    # three control lines to the macro
    path([(276, 184), (612, 184)], GREEN)
    ax.text(284, 187, "start of sampling", fontsize=11, color=GREEN, va="bottom")
    path([(276, 154), (500, 154), (500, 128), (806, 128), (806, 116)], GREEN)
    ax.text(284, 157, "ramp reset", fontsize=11, color=GREEN, va="bottom")
    # four lines back
    path([(612, 88), (438, 88)], INK)
    ax.text(525, 92, "Q0 to Q3", ha="center", va="bottom", fontsize=11, color=INK, bbox=WB, zorder=1)
    path([(380, 88), (356, 88)], INK)
    path([(246, 88), (226, 88)], INK)
    path([(262, 140), (262, 116)], INK)
    # pads on the left
    pad(184, "start", INK)
    path([(14, 184), (166, 184)], INK)
    pad(154, "shift enable", INK)
    path([(14, 154), (130, 154), (130, 88), (166, 88)], INK)
    pad(62, "test mode", GREY)
    path([(14, 62), (142, 62), (142, 48), (420, 48), (420, 60)], GREY, lw=1.4)
    pad(40, "external compare", GREY)
    path([(14, 40), (398, 40), (398, 60)], GREY, lw=1.4)
    pad(12, "clock, 20 MHz (shared)", GREEN)
    path([(14, 12), (667, 12), (667, 60)], GREEN)
    path([(667, 116), (667, 140)], GREEN)
    path([(667, 12), (806, 12), (806, 60)], GREEN)
    path([(236, 12), (236, 140)], GREEN)
    # serial output
    path([(196, 60), (196, 24), (470, 24)], INK, head=False)
    ax.plot([474], [24], "o", ms=5, mfc="white", mec=INK, mew=1.4)
    ax.text(482, 24, "serial data, 32 bits", fontsize=11, color=INK, va="center", bbox=WB)
    save(fig, "f_digital")


# ------------------------------------------------------------------ the controller's sequence over the real waveforms
def fig_ctrl():
    w, c = W["sch"], C["sch"]
    tper = P["p_tcount"]
    tacq = TS[0] - tper                      # the clock edge on which the controller starts the sampling
    fig = newfig(888, 262)
    ax = fig.add_axes([0.115, 0.19, 0.40, 0.70])
    t1, t2 = tacq - 60e-9, TR + 110e-9
    rows = [("ramp_rst", "ramp reset", GREEN)] + [("s0_%d" % k, "input switch %d" % k, CELLC[k]) for k in (3, 2, 1, 0)] + \
           [("cnt_clk", "clock", GREY)]
    for i, (key, lab, col) in enumerate(rows):
        t, v = seg(w, t1, t2, key)
        digital(ax, t, v, i + 2, col, lab, t0=tacq, lw=1.3)
    rows_axis(ax, 8)
    ax.axvline(0, color=INK, lw=1.0, ls=(0, (4, 3)))
    ax.annotate("", xy=((TR - tacq) * 1e9, 0.1), xytext=(0, 0.1), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.0))
    ax.text((TR - tacq) * 0.5e9, 0.3, "10 clock periods, as in the controller", ha="center", va="bottom", fontsize=11, color=INK,
            bbox=dict(fc="white", ec="none", pad=0.8))
    ax.set_xlim((t1 - tacq) * 1e9, (t2 - tacq) * 1e9)
    ax.set_xlabel("time after the controller starts the sampling (ns)")
    ax.set_title("a  Sampling, then the wait")
    ax2 = fig.add_axes([0.61, 0.66, 0.38, 0.23])
    axd = fig.add_axes([0.61, 0.19, 0.38, 0.42], sharex=ax2)
    t1, t2 = TR - 0.6e-6, TSTOP
    t, v = seg(w, t1, t2, "vramp")
    ax2.plot((t - TR) * 1e6, v, color=PURPLE)
    ax2.text(5.6, 1.5, "ramp", color=PURPLE, fontsize=11, ha="right")
    ax2.set_ylabel("V")
    ax2.set_ylim(0.2, 2.4)
    plt.setp(ax2.get_xticklabels(), visible=False)
    ax2.set_title("b  Conversion: the counter runs while reset is low")
    t, v = seg(w, t1, t2, "ramp_rst")
    digital(axd, t, v, 4, GREEN, None, scale=1e6, t0=TR, lw=1.3)
    axd.text(0.25, 4.38, "ramp reset", color=GREEN, fontsize=11, va="center")
    for k in range(4):
        t, v = seg(w, t1, t2, "q%d" % k)
        digital(axd, t, v, 3 - k, CELLC[k], None, scale=1e6, t0=TR, lw=1.3)
        tq = (c["t_q"][k] - TR) * 1e6
        axd.text(tq + 0.2 if k < 3 else tq - 0.2, 3 - k + 0.34, "Q%d: count %d" % (k, c["codes"][k]),
                 color=CELLC[k], fontsize=11, va="center", ha="left" if k < 3 else "right")
    rows_axis(axd, 5)
    axd.set_xlim((t1 - TR) * 1e6, (t2 - TR) * 1e6)
    axd.set_xlabel("time after the ramp is released (µs)")
    save(fig, "f_ctrl")
    return {"wait_periods_simulated": (TR - tacq) / tper}


# ------------------------------------------------------------------ the four samples and the 12 switch signals
SWN = (("s2", "reference", LAY), ("s0", "input", SCH), ("s1", "ramp", GREY))


def fig_sampling():
    w = W["sch"]
    fig = newfig(530, 380)
    t1, t2 = TS[0] - 45e-9, TS[3] + 70e-9
    ax = fig.add_axes([0.16, 0.63, 0.83, 0.31])
    axd = fig.add_axes([0.16, 0.11, 0.83, 0.49], sharex=ax)
    t, v = seg(w, t1, t2, "vin")
    ax.plot((t - TS[0]) * 1e9, v, color=INK, lw=1.0, ls=(0, (4, 2)))
    for k in range(4):
        t, v = seg(w, t1, t2, "top%d" % k)
        ax.plot((t - TS[0]) * 1e9, v, color=CELLC[k], lw=1.6)
        ax.plot([(TS[k] - TS[0]) * 1e9], [P["p_vin%d" % k]], "o", ms=6, mfc="white", mec=CELLC[k], mew=1.6, zorder=5)
        ax.text((TS[k] - TS[0]) * 1e9 - 4, P["p_vin%d" % k] + 0.10, "cell %d" % k, color=CELLC[k], fontsize=11, ha="right")
    ax.set_ylabel("driven plate (V)")
    ax.set_ylim(0.2, 2.5)
    ax.text(0.0, 1.03, "dashed: input.  circles: the samples", transform=ax.transAxes, fontsize=11, color=INK, va="bottom")
    plt.setp(ax.get_xticklabels(), visible=False)
    n = 0
    for k in range(3, -1, -1):
        for s, lab, _ in SWN[::-1]:
            t, v = seg(w, t1, t2, "%s_%d" % (s, k))
            digital(axd, t, v, n, CELLC[k], None, t0=TS[0], lw=1.3)
            axd.text(-0.012, n + 0.35, lab, transform=axd.get_yaxis_transform(), ha="right", va="center",
                     color=CELLC[k], fontsize=9.5)
            n += 1
        axd.text(-0.145, n - 1.5, "cell %d" % k, transform=axd.get_yaxis_transform(), ha="center", va="center",
                 color=CELLC[k], fontsize=10, weight="bold", rotation=90)
        n += 0.35
    for k in range(4):
        for a in (ax, axd):
            a.axvline((TS[k] - TS[0]) * 1e9, color=GREY, lw=0.8, ls=(0, (2, 2)), zorder=0)
    rows_axis(axd, n)
    axd.set_xlim((t1 - TS[0]) * 1e9, (t2 - TS[0]) * 1e9)
    axd.set_xlabel("time after the first sampling clock edge (ns)")


def fig_switch_order(k=0):
    w, c = W["sch"], C["sch"]
    fig = newfig(320, 175)
    ax = fig.add_axes([0.02, 0.20, 0.96, 0.78])
    ap, g20, g01 = c["seq_ap"][k] * 1e9, c["seq_g20"][k] * 1e9, c["seq_g01"][k] * 1e9
    for i, (s, lab, col) in enumerate(SWN[::-1]):
        t, v = seg(w, TS[k] - 0.4e-9, TS[k] + 2.4e-9, "%s_%d" % (s, k))
        digital(ax, t, v, i, col, None, t0=TS[k])
        ax.text(2.38, i + 0.36, lab + " switch", color=col, fontsize=11, ha="right", va="center",
                bbox=dict(fc="white", ec="none", pad=0.6) if i else None)
    x = [0, ap, ap + g20, ap + g20 + g01]
    for i, xx in enumerate(x):
        ax.axvline(xx, color=INK if i == 0 else GREY, lw=0.9, ls=(0, (3, 2)), ymax=0.86, zorder=0)
    for a, b, n in ((x[0], x[1], "1"), (x[1], x[2], "2"), (x[2], x[3], "3")):
        ax.annotate("", xy=(b, 3.02), xytext=(a, 3.02), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.0, shrinkA=0, shrinkB=0))
        ax.text((a + b) / 2, 3.10, n, ha="center", va="bottom", fontsize=11, weight="bold", color=INK)
    rows_axis(ax, 3.65)
    ax.set_xlim(-0.4, 2.4)
    ax.set_xlabel("time after the sampling clock edge of cell 0 (ns)")


# ------------------------------------------------------------------ power by block and phase
def fig_power():
    rows = {r["column"]: r for r in csv.DictReader(ln for ln in open(os.path.join(DATA, "pwr_windows.csv")) if ln[0] != "#")}
    phases = [("track", "following\nthe input"), ("sample", "sampling"), ("hold", "waiting\nfor the ramp"), ("ramp", "converting"),
              ("end", "after\nthe ramp")]
    parts = [(["amm_c%d" % k for k in range(4)], "four cells", SCH), (["amm_ref"], "V$_{DD}$/2 reference", LAY),
             (["amm_bg"], "bias generator", PURPLE), (["amm_vrlo", "amm_ramp"], "ramp, its source and start level", GREY),
             (["sup_dvdd"], "digital supply", GREEN)]
    fig = newfig(440, 360)
    ax = fig.add_axes([0.11, 0.12, 0.87, 0.72])
    for i, (ph, lab) in enumerate(phases):
        y = 0.0
        for cols_, name, col in parts:
            h = sum(float(rows[c][ph]) for c in cols_) * VDD
            ax.bar(i, h, 0.62, bottom=y, color=col, ec="white", lw=1.0, label=name if i == 0 else None)
            if h > 90:
                ax.text(i, y + h / 2, "%.0f" % h, ha="center", va="center", fontsize=11, color="white", weight="bold")
            y += h
        ax.text(i, y + 12, "%.0f" % y, ha="center", va="bottom", fontsize=12, weight="bold", color=INK)
    ax.set_xticks(range(len(phases)))
    ax.set_xticklabels([p[1] for p in phases])
    ax.set_ylabel("power (µW)")
    ax.set_ylim(0, 1230)
    ax.set_xlim(-0.5, len(phases) - 0.5)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2, frameon=False, handlelength=1.0, columnspacing=1.2,
              labelspacing=0.25, borderaxespad=0.0)


# ------------------------------------------------------------------ noise of one cell
def _noise():
    return json.load(open(os.path.join(DATA, "noise.json"))), np.load(os.path.join(DATA, "noise_waves.npz"))


def fig_noise_waves():
    n, z = _noise()
    fig = newfig(500, 370)
    x, w, late = z["grid_minus_tclk"] * 1e9, z["waves"], z["waves_class_clk1"]
    axs = [fig.add_axes([0.14, y, 0.84, h]) for y, h in ((0.60, 0.33), (0.43, 0.13), (0.27, 0.13), (0.11, 0.13))]
    for i in np.argsort(late, kind="stable"):
        col = LAY if late[i] else SCH
        axs[0].plot(x, w[i, 3] * 1e3, color=col, lw=0.35, alpha=0.25)
        axs[2].plot(x, w[i, 1], color=col, lw=0.8, alpha=0.6)
        axs[3].plot(x, w[i, 0], color=col, lw=1.2, alpha=0.8)
    axs[1].plot(x, w[0, 2], color=INK, lw=1.2)
    axs[0].plot(z["qgrid_minus_tclk"] * 1e9, z["qwave"][3] * 1e3, color=INK, lw=1.4, ls="--")
    axs[0].axhline(0, color=INK, lw=0.7)
    axs[0].set_ylim(-4.5, 4.5)
    axs[0].set_ylabel("plate − ref.\n(mV)")
    axs[0].text(-73, 3.2, "dashed: without noise", fontsize=11, color=INK)
    for a, lab in zip(axs[1:], ("clock", "comparator", "latch")):
        a.set_ylabel(lab, rotation=0, ha="right", va="center", labelpad=6)
        a.set_yticks([])
        a.set_ylim(-0.4, 3.9)
    for a in axs:
        a.set_xlim(-75, 105)
        a.axvline(0, color=SCH, lw=0.9, ls=":")
        a.axvline(50, color=LAY, lw=0.9, ls=":")
    for a in axs[:-1]:
        plt.setp(a.get_xticklabels(), visible=False)
    nl = int(late.sum())
    axs[3].text(-3, 1.0, "code 17: %d times" % (len(late) - nl), color=SCH, fontsize=11, ha="right", va="center")
    axs[3].text(47, 1.0, "code 18: %d times" % nl, color=LAY, fontsize=11, ha="right", va="center")
    axs[-1].set_xlabel("time around the clock edge (ns); 50 ns = one code step")
    axs[0].set_title("Blue: captured on this clock edge.  Orange: on the next", fontsize=12)


def fig_noise_hist():
    n, z = _noise()
    fig = newfig(490, 370)
    lsb = n["tcount_ns"] * 1e-9
    xx = np.linspace(-0.6, 0.6, 600)
    for i, lv in enumerate(("c16", "c240")):
        ax = fig.add_axes([0.03, 0.58 - i * 0.46, 0.95, 0.35])
        d = z["td_minus_tclk_" + lv] / lsb
        late = z["clk1_" + lv].astype(bool)
        wt = 1.0 / (len(d) * 0.02)
        ax.hist([d[~late], d[late]], bins=np.arange(-0.6, 0.6001, 0.02), stacked=True,
                weights=[np.full((~late).sum(), wt), np.full(late.sum(), wt)],
                color=["#7FB4DE", "#F2B27F"], label=["captured on this edge", "captured on the next edge"])
        s, m = n[lv]["sigma"], d.mean()
        for sg, col, ls, lab in ((s, INK, "-", "spread %.3f step" % s),
                                 (n["share_lsb"], RED, (0, (5, 2)), "allowed: %.2f step" % n["share_lsb"])):
            ax.plot(xx, np.exp(-0.5 * ((xx - m) / sg) ** 2) / (sg * np.sqrt(2 * np.pi)), color=col, ls=ls, lw=1.6, label=lab)
        ax.set_xlim(-0.6, 0.6)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.legend(loc="upper left", frameon=False, borderaxespad=0.0, labelspacing=0.3, handlelength=1.6)
        ax.set_title("Code %s, %d conversions (schematic run)" % (lv[1:], len(d)), fontsize=12)
        if i:
            ax.set_xlabel("decision time from the clock edge (code steps)")


def fig_noise_groups():
    n, _ = _noise()
    x = n["pex"]
    fig = newfig(530, 360)
    ax = fig.add_axes([0.10, 0.10, 0.89, 0.86])
    names = [("sw", "sampling\nswitches"), ("cmp", "comparator"), ("ramp", "ramp"), ("ff", "latch"), (None, "all together")]
    for j, (lv, col, lab) in enumerate((("c16", LAY, "code 16"), ("c240", "#F6C9A3", "code 240"))):
        for i, (g, _n) in enumerate(names):
            v = x[lv]["groups"][g] if g else x[lv]["sigma"]
            e = 1.96 * x[lv]["groups_se"][g] if g else x[lv]["ci95"]
            xp = i + (j - 0.5) * 0.36
            ax.bar(xp, v, 0.34, color=col, label=lab if i == 0 else None)
            ax.errorbar(xp, v, yerr=e, color=INK, lw=1.0, capsize=3)
            ax.text(xp, v + e + 0.004, "%.3f" % v, ha="center", va="bottom", fontsize=11, color=INK)
    ax.axhline(n["share_lsb"], color=RED, lw=1.6, ls=(0, (5, 2)))
    ax.text(-0.45, n["share_lsb"] - 0.006, "allowed for all of it: %.2f step" % n["share_lsb"], color=RED, fontsize=12, va="top")
    ax.axvline(3.5, color=GREY, lw=0.8, ls=":")
    ax.set_xticks(range(5))
    ax.set_xticklabels([a[1] for a in names])
    ax.set_ylabel("noise (code steps, rms)")
    ax.set_ylim(0, 0.275)
    ax.legend(loc="center left", bbox_to_anchor=(0.0, 0.62), frameon=False)


# ------------------------------------------------------------------ flow strip
def fig_flow():
    fig = newfig(888, 70)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 888)
    ax.set_ylim(0, 70)
    ax.axis("off")
    steps = [("Specification", GREY), ("Schematic", SCH), ("Simulation", SCH), ("Layout", LAY), ("Layout checks", LAY),
             ("Extraction", LAY), ("Post-layout\nsimulation", LAY)]
    bw, gap = 110, 18.6
    for i, (s, col) in enumerate(steps):
        x = 2 + i * (bw + gap)
        ax.add_patch(FancyBboxPatch((x, 12), bw, 46, boxstyle="round,pad=0,rounding_size=6", ec=col, fc="white", lw=1.8))
        ax.text(x + bw / 2, 35, s, ha="center", va="center", fontsize=12, weight="bold", color=col, linespacing=1.1)
        if i < len(steps) - 1:
            ax.add_patch(FancyArrowPatch((x + bw + 1, 35), (x + bw + gap - 1, 35), arrowstyle="-|>", mutation_scale=13,
                                         lw=1.5, color=INK))
    save(fig, "f_flow")


