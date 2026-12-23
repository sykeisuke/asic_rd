"""fig_o32_power -- the power of the macro schematic, typical, by block and by phase.
Data: data/pwr_windows.csv, data/power.json (extract.py)."""
import json
import os

import ok

K = ok.K
p = json.load(open(os.path.join(ok.DATA, "power.json")))
fig = K.slide("The macro draws 0.78 mW in a conversion, 1.13 mW while it waits")
assert round(p["pw_total_uw"]) == 777 and round(p["pwr_track_total_uw"]) == 1129
p1 = K.panel(fig, 0.025, 0.50, 1, "Power in each phase")
p2 = K.panel(fig, 0.515, 0.975, 2, "Which block takes it")
K.arrow(fig, 0.5075)
ok.plot(fig, ok.plots.fig_power, p1.xl, p1.y0 + 0.02, p1.xr, 0.80)


def row(name, a, b, **kw):
    return [(name, kw), ("%.0f" % (p[a] + 1e-3), kw), ("%.0f" % p[b], kw)]


K.table(fig, p2.xl, p2.xr, p2.yc + 0.02, [
    row("Four cells (comparators)", "pw_cells_idle_uw", "pw_cells_uw", **ok.B),
    row("V$_{DD}$/2 reference and its divider", "pw_ref_idle_uw", "pw_ref_uw"),
    row("Bias generator", "pw_bg_idle_uw", "pw_bg_uw"),
    row("Ramp start level", "pw_vrlo_idle_uw", "pw_vrlo_uw"),
    row("Ramp and its current source", "pw_ramp_idle_uw", "pw_ramp_uw"),
    row("Analog supply", "pw_avdd_idle_uw", "pw_avdd_uw", **ok.B),
    row("Digital supply (sequencer, latches)", "pw_dvdd_idle_uw", "pw_dvdd_uw"),
], cols=[(0.0, "left"), (0.80, "right"), (1.0, "right")], dy=0.047, size=12,
    header=["µW at 3.3 V", "following", "converting"])
ok.lines(fig, p2.xl, 0.375, [
    "While a cell follows the input its two comparator inputs are equal:\n"
    "the first output inverter sits half-way and conducts %.0f µA in each\ncell. It stops when the sample is taken." % p["pwr_br_c0_xinv1p_track_ua"],
    "A cell that has decided drops towards %.0f µW, so low inputs cost less." % p["pw_c0_post_uw"],
], size=11.5, gap=0.01)
K.bottom_takeaway(fig, p2, "The comparators are the largest consumer;\nno power limit is set for the macro alone.", h=0.095, size=13)
K.footnote(fig, "Macro schematic at 27 °C, 3.3 V, inputs at codes 16 / 79 / 158 / 237. After layout the converting power is "
           "%.0f + %.0f µW (analog + digital supply)." % (ok.C["lay_tt"]["reduce"]["pw_avdd_uw"], ok.C["lay_tt"]["reduce"]["pw_dvdd_uw"]))
ok.save(fig, 32, "power")
