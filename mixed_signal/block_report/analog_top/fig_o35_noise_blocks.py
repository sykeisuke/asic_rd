"""fig_o35_noise_blocks -- which block makes the noise. Data: data/noise.json (extract.py)."""
import json
import os

import ok

K = ok.K
x = json.load(open(os.path.join(ok.DATA, "noise.json")))["pex"]
fig = K.slide("The sampling switches make most of the noise, then the comparator")
p1 = K.panel(fig, 0.025, 0.60, 1, "Each block noisy alone")
p2 = K.panel(fig, 0.615, 0.975, 2, "Reading it")
K.arrow(fig, 0.6075)
ok.plot(fig, ok.plots.fig_noise_groups, p1.xl, p1.y0 + 0.02, p1.xr, 0.80)
pw = {c: {g: x[c]["groups"][g] ** 2 for g in x[c]["groups"]} for c in ("c16", "c240")}
sh = [100 * pw[c]["sw"] / sum(pw[c].values()) for c in ("c16", "c240")]
ok.steps(fig, p2, [
    ("1", "Noise adds as squares: the switches make\n%.0f %% and %.0f %% of the noise power" % tuple(sh)),
    ("2", "The switch noise is frozen on the capacitor\nat the sample; a larger capacitor lowers it"),
    ("3", "The comparator adds %.3f and %.3f step;\nramp and latch are negligible" % (x["c16"]["groups"]["cmp"], x["c240"]["groups"]["cmp"])),
    ("4", "Cross-check: the four blocks added up give\n%.2f and %.2f times the total" % (x["c16"]["rss"], x["c240"]["rss"])),
], y=p2.yc + 0.015, dy=0.088, size=12, num_w=0.08)
ok.lines(fig, p2.xl, 0.325, ["\"Ramp\" is only the ramp's reset switch: the noise\nof the ramp's current source is a separate result\n(about 0.02 step at the top of the ramp)."], size=11.5)
K.bottom_takeaway(fig, p2, "A quieter comparator would gain little;\nthe noise of the sample itself dominates.", h=0.1, size=13)
K.footnote(fig, "Run with the comparator extracted from its layout; the other blocks from the schematic. Whiskers: 95 % range. "
           "Typical transistors, 27 °C, 3.3 V.")
ok.save(fig, 35, "noise_blocks")
