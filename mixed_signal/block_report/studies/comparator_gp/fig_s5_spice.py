"""fig_s5_spice -- slide 5: ngspice check of the GP design against the reference, same benches.
Typical: data/design.json (spice, f003_spice); offset sigma: data/compare.json (paired MC, typical,
referred to the ADC input, LSB 1.5 V / 256); PVT delay: data/compare_pvt.csv (45 cells, constant
bias); bias needed for 12.5 ns at the slowest cell: data/compare_bias.csv (linear interpolation)."""
import csv
import json
import os

import numpy as np

import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

D = json.load(open(os.path.join("data", "design.json")))
C = json.load(open(os.path.join("data", "compare.json")))
S = json.load(open(os.path.join("data", "problem.json")))["spec"]
PV = list(csv.DictReader(open(os.path.join("data", "compare_pvt.csv"))))
BI = list(csv.DictReader(open(os.path.join("data", "compare_bias.csv"))))
LSB = S["lsb"] * 1e3
TD = S["delay_max"] * 1e9
sr, sg = D["f003_spice"], D["spice"]
mc_r = C["mc"]["f003"]["typical_27_3.3"]["sigma_lsb"] * LSB
mc_g = C["mc"]["gp"]["typical_27_3.3"]["sigma_lsb"] * LSB
n_mc = C["mc"]["gp"]["typical_27_3.3"]["n"]

pvt = {k: [r for r in PV if r["design"] == k] for k in ("f003", "gp")}
assert len(pvt["f003"]) == 45 and len(pvt["gp"]) == 45
dl = {k: np.array([float(r["delay"]) * 1e9 for r in v]) for k, v in pvt.items()}
ok = {k: int((v <= TD).sum()) for k, v in dl.items()}
worst = {k: max(v, key=lambda r: float(r["delay"]))["cell"] for k, v in pvt.items()}


def bias_need(design, cell):
    rr = sorted(((float(r["scale"]), float(r["delay"]) * 1e9) for r in BI
                 if r["design"] == design and r["cell"] == cell), key=lambda t: t[1])
    return float(np.interp(TD, [t[1] for t in rr], [t[0] for t in rr]))


wc = worst["gp"]
need = {k: bias_need(k, wc) for k in ("f003", "gp")}

fig = K.slide("Check with SPICE: typical specs met, offset at its limit")
p1 = K.panel(fig, 0.025, 0.395, 1, "Typical: 27 °C, 3.3 V")
p2 = K.panel(fig, 0.410, 0.700, 2, "Delay over 45 PVT corners")
p3 = K.panel(fig, 0.715, 0.975, 3, "What it costs")
K.arrow(fig, 0.4025)
K.arrow(fig, 0.7075)

# ---- 1: typical table
B = {"weight": "bold"}
M = {"color": K.MUTED}
y = K.table(fig, p1.xl, p1.xr, p1.yc, [
    ["Delay", "≤ %.1f ns" % TD, ("%.2f" % (sr["delay"] * 1e9), M), ("%.2f ns" % (sg["delay"] * 1e9), B)],
    ["Fall time", "≤ %.0f ns" % (S["fall_max"] * 1e9), ("%.2f" % (sr["fall"] * 1e9), M), ("%.2f ns" % (sg["fall"] * 1e9), B)],
    ["Noise", "< %.1f mV" % (S["noise_max"] * 1e3), ("%.3f" % (sr["noise"] * 1e3), M), ("%.3f mV" % (sg["noise"] * 1e3), B)],
    ["Offset σ (MC)", "≤ %.1f mV" % (S["sigma_cap_lsb"] * LSB), ("%.1f" % mc_r, M), ("%.1f mV" % mc_g, B)],
], cols=[(0.0, "left"), (0.50, "right"), (0.73, "right"), (1.0, "right")],
    header=["", "SPEC", "REF.", "GP"], dy=0.065, size=13.5)
K.txt(fig, p1.xl, y - 0.025, "Offset: %d Monte Carlo runs, the same random\ndraws for both designs: GP %.0f %% lower,"
      " right at the limit." % (n_mc, (1 - mc_g / mc_r) * 100),
      size=12, color=K.MUTED)
K.bottom_takeaway(fig, p1, "Same speed and offset as the\nreference with less power and area.",
                  h=0.11, size=13.5)

# ---- 2: PVT strip plot
ax = K.inset(fig, p2.xl + 0.055, 0.325, p2.xr - 0.01, p2.yc - 0.01)
CORN = ["ff", "fs", "typical", "sf", "ss"]
for k, (key, col, mk, dx) in enumerate((("f003", K.REFC, "o", -0.17), ("gp", K.GD, "o", 0.17))):
    for r in pvt[key]:
        x = CORN.index(r["corner"]) + dx + {0.0: -0.07, 27.0: 0.0, 85.0: 0.07}[float(r["temp"])]
        v = float(r["delay"]) * 1e9
        c = K.RED if v > TD else col
        ax.plot(x, v, mk, ms=6, mfc=c if key == "gp" else "white", mec=c, mew=1.3)
ax.axhline(TD, color=K.RED, lw=1.2, ls="--")
ax.text(-0.5, TD + 0.08, "%.1f ns" % TD, color=K.RED, ha="left", va="bottom", fontsize=12)
ax.set_xticks(range(5))
ax.set_xticklabels(["ff", "fs", "tt", "sf", "ss"], fontsize=13)
ax.set_ylabel("delay (ns)", fontsize=12)
ax.set_xlim(-0.6, 4.6)
ax.plot([], [], "o", mfc=K.GD, mec=K.GD, label="GP")
ax.plot([], [], "o", mfc="white", mec=K.REFC, label="reference")
ax.legend(fontsize=12, frameon=False, loc="lower right")
K.txt(fig, p2.xl, 0.255, "Fixed bias; 0 / 27 / 85 °C, 3.0 / 3.3 / 3.6 V.", size=12,
      color=K.MUTED)
K.bottom_takeaway(fig, p2, "%d / 45 within %.1f ns (reference: %d).\n"
                  "Slow-hot corners: %.0f %% more bias." % (ok["gp"], TD, ok["f003"], (need["gp"] - 1) * 100),
                  h=0.11, size=13)

# ---- 3: trade-offs
y = K.table(fig, p3.xl, p3.xr, p3.yc, [
    ["Bias current", ("%.2f → %.2f µA" % (sr["op"]["i_xrefp"] * 1e6, sg["op"]["i_xrefp"] * 1e6), B)],
    ["Slowest corner", ("%.2f → %.2f ns" % (dl["f003"].max(), dl["gp"].max()), B)],
    ["Noise", ("%+.0f %%" % ((sg["noise"] / sr["noise"] - 1) * 100), B)],
    ["Avg. power", ("%.1f → %.1f µW" % (sr["p_avg"] * 1e6, sg["p_avg"] * 1e6), B)],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.06, size=13)
K.section(fig, p3.xl, y - 0.035, "Outcome")
K.txt(fig, p3.xl, y - 0.075, "Not taken further: the chip uses\nthe 11-device cell of ADR 0033.",
      size=13, color=K.INK)
K.bottom_takeaway(fig, p3, "The bias generator must\ndeliver %.1f µA." % (sg["op"]["i_xrefp"] * 1e6),
                  h=0.1, size=13.5)
K.save(fig, "comparator_gp_s5_spice")
print("pvt ok", ok, "worst", worst, "bias need", need)
