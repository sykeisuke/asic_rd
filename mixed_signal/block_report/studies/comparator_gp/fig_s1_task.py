"""fig_s1_task -- slide 1: the comparator to be designed, what it must meet, the goal.
Spec values: data/problem.json (spec); reference design: data/design.json (f003_model power/area,
f003_spice delay). The waveform is a sketch (no data)."""
import json
import os

import numpy as np

import style

style.set_block(__file__)
import schemdraw  # noqa: E402

import slide_kit as K  # noqa: E402
from parts import PIN, T, W, cap_h, comparator, dff, finish, new  # noqa: E402

S = json.load(open(os.path.join("data", "problem.json")))["spec"]
D = json.load(open(os.path.join("data", "design.json")))
ref_m, ref_s = D["f003_model"], D["f003_spice"]
sig_mv = S["sigma_cap_lsb"] * S["lsb"] * 1e3

fig = K.slide("The task: a fast, low-power comparator for the ADC cell")
p1 = K.panel(fig, 0.025, 0.385, 1, "What it does")
p2 = K.panel(fig, 0.400, 0.690, 2, "What it must meet")
p3 = K.panel(fig, 0.705, 0.975, 3, "Where we start")
K.arrow(fig, 0.3925)
K.arrow(fig, 0.6975)

# ---- 1: the comparator in the cell, and its job as a sketch
schemdraw.config(fontsize=13, lw=1.5, font="Liberation Sans", color=K.INK, bgcolor="white", unit=2.5)
ax = K.inset(fig, p1.xl, 0.50, p1.xr, 0.765)
d = new(ax)
PIN(d, (0, 0), K.INK)
T(d, (0, 0.45), "$V_{RAMP}$", size=13, va="bottom")
W(d, (0.1, 0), (0.6, 0))
cap_h(d, (0.6, 0), length=1.2)
T(d, (1.2, -0.55), "$C_S$ 54.5 fF", size=12, va="top")
W(d, (1.8, 0), (3.2, 0), color=K.PAIR)
T(d, (2.35, 0.15), "plate", size=12, va="bottom", color=K.PAIR)
c = comparator(d, (3.2, 0), color=K.GD)
i2, o = c.in2, c.out
W(d, (2.7, i2[1]), (i2[0], i2[1]), color=K.INK)
T(d, (2.6, i2[1]), "$V_{DD}/2$", size=12, ha="right")
ff = dff(d, (o[0] + 1.7, o[1] - 1.8 * 0.72), color=K.INK, size=11)
W(d, o, ff["d"], color=K.GD)
T(d, ((o[0] + ff["d"][0]) / 2, o[1] + 0.12), "dout", size=12, va="bottom", color=K.GD)
ck = ff["clk"]
W(d, (ck[0] - 0.5, ck[1] - 0.9), (ck[0] - 0.5, ck[1]), ck)
T(d, (ck[0] - 0.5, ck[1] - 1.0), "20 MHz", size=11, va="top")
W(d, ff["q"], (ff["q"][0] + 0.6, ff["q"][1]))
T(d, (ff["q"][0] + 0.65, ff["q"][1]), "stop\ncount", size=11, ha="left")
finish(ax, d)

aw = K.inset(fig, p1.xl + 0.03, 0.205, p1.xr - 0.01, 0.425)
t = np.linspace(0, 10, 200)
plate = 0.15 + 0.07 * t
aw.plot(t, plate, color=K.PAIR, lw=2)
aw.axhline(0.55, color=K.MUTED, ls="--", lw=1)
tc, td = 5.0, 1.6
dout = np.where(t < tc + td, 1.35, 1.0)
aw.plot(t, dout, color=K.GD, lw=2)
aw.annotate("", xy=(tc + td, 1.17), xytext=(tc, 1.17), arrowprops=dict(arrowstyle="<->", color=K.RED, lw=1.3))
aw.text(tc + td / 2, 1.2, "$t_d$", color=K.RED, ha="center", va="bottom", fontsize=14)
aw.axvline(tc, color=K.MUTED, lw=0.8, ls=":")
aw.text(9.8, 0.58, "$V_{DD}/2$", color=K.MUTED, ha="right", va="bottom", fontsize=12)
aw.text(0.2, 0.30, "plate", color=K.PAIR, fontsize=12, va="bottom")
aw.text(0.2, 1.40, "dout", color=K.GD, fontsize=12, va="bottom")
aw.set_xlim(0, 10)
aw.set_ylim(0, 1.6)
aw.set_xticks([])
aw.set_yticks([])
aw.set_xlabel("time  (sketch)", fontsize=11.5, color=K.MUTED)
K.txt(fig, p1.xl, 0.155, "The ramp lifts the plate through $V_{DD}/2$; dout falls\n"
      "$t_d$ later and the latch stops the count: that is the code.", size=12.5, color=K.INK)

# ---- 2: requirements
y = K.table(fig, p2.xl, p2.xr, p2.yc, [
    ["Delay after the crossing", ("≤ %.1f ns" % (S["delay_max"] * 1e9), {"weight": "bold"})],
    ["Output fall time", ("≤ %.0f ns" % (S["fall_max"] * 1e9), {"weight": "bold"})],
    ["Input-referred noise", ("< %.1f mV rms" % (S["noise_max"] * 1e3), {"weight": "bold"})],
    ["Offset σ, cell to cell", ("≤ %.1f mV" % sig_mv, {"weight": "bold"})],
    ["Tail stays saturated at", ("%.1f V, 1.77× bias" % S["vdd_min"], {"weight": "bold"})],
    ["Channel length", ("0.28 – 0.36 µm", {"weight": "bold"})],
    ["Supply / devices", ("%.1f V, GF180 3.3 V" % S["vdd"], {"weight": "bold"})],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.058, size=13.5)
K.bottom_takeaway(fig, p2, "12.5 ns is a quarter of one\n50 ns count at 20 MHz.", h=0.12, size=13.5)

# ---- 3: reference design and goal
K.section(fig, p3.xl, p3.yc + 0.01, "Reference design")
y = K.table(fig, p3.xl, p3.xr, p3.yc - 0.03, [
    ["Topology", ("5T OTA + 2 inverters", {"weight": "bold", "size": 12.5})],
    ["Transistors", ("10", {"weight": "bold"})],
    ["Power (static)", ("%.1f µW" % (ref_m["power"] * 1e6), {"weight": "bold"})],
    ["Area (transistors)", ("%.1f µm²" % ref_m["area"], {"weight": "bold"})],
    ["Delay, SPICE", ("%.1f ns" % (ref_s["delay"] * 1e9), {"weight": "bold"})],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.052)
K.section(fig, p3.xl, y - 0.03, "Goal")
K.box(fig, p3.xl, y - 0.20, p3.xr, y - 0.07)
K.txt(fig, p3.xl + 0.012, y - 0.088, "minimize  power + area", size=15, weight="bold", color=K.INK)
K.txt(fig, p3.xl + 0.012, y - 0.140, "same circuit, same specs", size=13, color=K.MUTED)
K.bottom_takeaway(fig, p3, "Let an optimizer choose every\nwidth, length and bias.", h=0.12, size=13.5)
K.save(fig, "comparator_gp_s1_task")
