"""fig_f03_ref_wave -- failure 1, where: the shared reference while the four cells sample (real waveforms) and the
circuit around it. Waveforms: data/f_wave.npz (post-layout macro bench: schematic netlist, extracted layout at
typical and at the slow case). Values at the sampling instants: data/f_ref.json (the runs' own measures)."""
import fk
import pages
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

R = fk.load("f_ref.json")
W = fk.wave()
CASES = (("sch", "schematic, typical", fk.SCH, 1.3), ("lay_tt", "after layout, typical", fk.LAY, 1.3),
         ("lay_ss", "after layout, slow case", K.RED, 1.9))

fig = K.slide("Where: the shared reference between two samples")
p1 = K.panel(fig, 0.025, 0.600, 1, "The reference voltage while the four cells sample")
p2 = K.panel(fig, 0.615, 0.975, 2, "The circuit around it")
K.arrow(fig, 0.6075)

ax = fk.plot_axes(fig, p1.xl + 0.045, 0.300, p1.xr - 0.005, 0.715, xlabel="time after cell 0 samples (ns)",
                  ylabel="reference − its settled value (mV)")
for key, name, col, lw in CASES:
    ax.plot(W[key + "_t"], W[key + "_vref"], color=col, lw=lw, label=name)
    ax.plot([50 * k for k in range(4)], [-x for x in R[key]["low_mv"]], "o", ms=6.5, mfc="white", mec=col, mew=1.7, zorder=5)
for k in range(4):
    ax.axvline(50 * k, color="#BBBBBB", lw=0.8, zorder=0)
    ax.text(50 * k, 2.32, "cell %d" % k, ha="center", va="bottom", fontsize=10.5, color=K.INK, linespacing=1.0)
ax.axhline(0, color=K.INK, lw=0.8, ls=(0, (4, 3)))
ax.set_ylim(-4.0, 2.2)
ax.set_xlim(-40, 300)
ax.legend(loc="lower right", frameon=False, fontsize=11, borderaxespad=0.2, labelspacing=0.25)
ax.annotate("1.6 mV low when\ncell 1 samples", xy=(50, -R["lay_ss"]["low_mv"][1]), xytext=(178, -1.75), fontsize=10.5,
            color=K.RED, weight="bold", ha="left", va="center",
            arrowprops=dict(arrowstyle="-", color=K.RED, lw=1.0, shrinkA=2, shrinkB=5))
K.table(fig, p1.xl, p1.xr, 0.222, [
    ["Reference below its settled value at the sample of cell (mV)", "0", "1", "2", "3"],
    ["Schematic, typical"] + ["%.2f" % v for v in R["sch"]["low_mv"]],
    ["After layout, typical"] + ["%.2f" % v for v in R["lay_tt"]["low_mv"]],
    ["After layout, slow case"] + ["%.2f" % R["lay_ss"]["low_mv"][0]] + [("%.2f" % v, fk.R) for v in R["lay_ss"]["low_mv"][1:]],
], cols=[(0.0, "left"), (0.70, "right"), (0.80, "right"), (0.90, "right"), (1.0, "right")], dy=0.031, size=10.5,
    last_rule=False)

# ---- circuit sketch: one cell, the shared reference
ax = fk.canvas(fig, p2.xl, 0.425, p2.xr, 0.785, w=100, h=70)
I, REF, RMP = K.INK, K.RED, K.BIAS
fk.pin(ax, 3, 52)
fk.lab(ax, 3, 58, "input", size=10.5)
fk.wire(ax, [(4, 52), (12, 52)])
fk.sw_h(ax, 16, 52, name="S0", color=I)
fk.wire(ax, [(20, 52), (37, 52)])
fk.dot(ax, 28, 52)
fk.lab(ax, 31, 58, "top", size=10)
fk.cap_h(ax, 38.2, 52, h=9)
fk.lab(ax, 38.2, 62, "54.5 fF", size=10.5, weight="bold")
fk.wire(ax, [(39.4, 52), (66, 52)])
fk.dot(ax, 50, 52)
fk.lab(ax, 53.5, 58, "plate", size=10)
# ramp switch
fk.wire(ax, [(28, 52), (28, 40)])
fk.sw_v(ax, 28, 36, name="S1", color=RMP, dx=-10)
fk.wire(ax, [(28, 32), (28, 24)], color=RMP)
fk.lab(ax, 28, 20, "ramp", size=10.5, color=RMP, weight="bold")
# reference switch
fk.wire(ax, [(50, 52), (50, 40)])
fk.sw_v(ax, 50, 36, name="S2", color=REF, dx=3.5)
fk.wire(ax, [(50, 32), (50, 12), (66, 12)], color=REF)
# comparator
fk.tri(ax, 66, 44, w=16, h=24)
fk.lab(ax, 76, 60, "comparator", size=10)
fk.wire(ax, [(60, 36), (66, 36)], color=REF)
fk.wire(ax, [(60, 36), (60, 12)], color=REF)
fk.dot(ax, 60, 12, color=REF)
fk.wire(ax, [(82, 44), (92, 44)])
fk.lab(ax, 98, 39, "to latch", size=9.5, ha="right")
# reference buffer
fk.tri(ax, 86, 12, w=-14, h=16, label="", color=REF)
fk.lab(ax, 79, 24, "buffer", size=10, color=REF)
fk.wire(ax, [(66, 12), (72, 12)], color=REF)
fk.wire(ax, [(86, 12), (97, 12)], color=REF)
fk.lab(ax, 98, 7, "V$_{DD}$/2", size=10, color=REF, ha="right")
fk.tag(ax, 50, 3, "reference: one net for all 4 cells", size=10)
fk.wire(ax, [(40, 12), (50, 12)], color=REF, ls=(0, (2, 2)))
fk.lab(ax, 22, 12, "cells 1, 2, 3", size=10, color=REF)

fk.steps(fig, p2, [
    ("1", "While a cell follows the input, S2 holds\nits plate on the reference."),
    ("2", "A cell samples when its S2 opens: the\nplate keeps the reference of that instant."),
    ("3", "The comparator later compares the\nplate with the same reference, settled."),
], y=0.412, dy=0.062, size=11, num_w=0.07)
K.bottom_takeaway(fig, p2, "A reference 1 mV low at the sample\nshifts that cell by about 0.2 step.", h=0.09, size=12.5)
K.footnote(fig, "Circles: the reference at the four sampling instants, as recorded by the runs. The larger swings between "
           "samples leave the scale; page %d shows them in full." % pages.page("f04"))
fk.save(fig, "f03", "ref_wave")
