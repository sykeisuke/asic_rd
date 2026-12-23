"""fig_f11_ic_stray -- failure 2, where and why: the stray capacitance on the switched capacitor node.
Circuit: mixed_signal/ic_source (unit MIM switched by two clock phases onto the regulated node). Build-up of the
error: data/f_ic.json "ablation" (analog_layout/ic_source/data/sens/ablation.json; its last stage is the single-contact
layout, +4.48 %; the final layout reads +4.83 %, check.txt). 45 cases: pvt.csv before / after layout."""
import fk
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

D = fk.load("f_ic.json")
ab = D["ablation"]
final = D["pex"]["nom_i_err_pct"]["value"]

fig = K.slide("Ramp current source, why: 2 fF of stray on 54.5 fF")
p1 = K.panel(fig, 0.025, 0.345, 1, "Where: the switched capacitor")
p2 = K.panel(fig, 0.360, 0.660, 2, "How the error builds up")
p3 = K.panel(fig, 0.675, 0.975, 3, "Over 45 conditions")
K.arrow(fig, 0.3525)
K.arrow(fig, 0.6675)

ax = fk.canvas(fig, p1.xl, 0.440, p1.xr, 0.790, w=100, h=72)
I, BAD = K.INK, K.RED
fk.lab(ax, 6, 62, "0.5 V", size=10.5, weight="bold")
fk.pin(ax, 6, 54)
fk.wire(ax, [(7, 54), (20, 54)])
fk.sw_h(ax, 24, 54, name="phase 1")
fk.wire(ax, [(28, 54), (60, 54)])
fk.sw_h(ax, 64, 54, name="phase 2")
fk.wire(ax, [(68, 54), (84, 54)])
fk.tri(ax, 84, 54, w=12, h=16)
fk.lab(ax, 90, 66, "loop", size=10)
fk.lab(ax, 90, 41, "current\nout", size=10)
fk.dot(ax, 38, 54)
fk.wire(ax, [(38, 54), (38, 38)])
fk.cap_v(ax, 38, 36.8, w=9)
fk.wire(ax, [(38, 35.6), (38, 22)])
fk.gnd(ax, 38, 22)
fk.lab(ax, 25, 36.5, "54.5 fF", size=10.5, weight="bold")
fk.dot(ax, 52, 54, color=BAD)
fk.wire(ax, [(52, 54), (52, 38)], color=BAD)
fk.cap_v(ax, 52, 36.8, w=7, color=BAD)
fk.wire(ax, [(52, 35.6), (52, 22)], color=BAD)
fk.gnd(ax, 52, 22, color=BAD)
fk.lab(ax, 57, 36.5, "stray\n~2 fF", size=10.5, color=BAD, weight="bold", ha="left")
fk.tag(ax, 45, 8, "switched node", size=10)
fk.steps(fig, p1, [
    ("1", "Each clock period the capacitor is charged\nand emptied once: current = C × V × f."),
    ("2", "Every fF on the switched node is charged\ntoo, and adds to the current."),
    ("3", "Extracted: 1.8 fF of wire and plate edge,\nplus the switch transistors' junctions,\nwhich the schematic had as zero."),
], y=0.425, dy=0.073, size=10.5, num_w=0.07)
K.bottom_takeaway(fig, p1, "2 fF of 54.5 fF = 3.7 % more current.", h=0.07, size=12.5)

stages = [("sche-\nmatic", ab["pre"]["i_err_pct"]), ("+ junc-\ntions", ab["drawn_sd"]["i_err_pct"]),
          ("+ unused\nfingers", ab["sd_dum"]["i_err_pct"]), ("+ wiring", ab["pex_magic"]["i_err_pct"]),
          ("final\nlayout", final)]
ax = fk.plot_axes(fig, p2.xl + 0.04, 0.375, p2.xr - 0.004, 0.735, ylabel="current above ideal (%)")
for i, (name, v) in enumerate(stages):
    ax.bar(i, v, width=0.6, color=K.RED if v > 1.5 else fk.SCH)
    ax.text(i, v + 0.08, "%.2f" % v, ha="center", va="bottom", fontsize=11, weight="bold", color=K.RED if v > 1.5 else K.INK)
ax.axhline(1.5, color=K.INK, lw=1.2, ls=(0, (4, 3)))
ax.text(-0.42, 1.56, "limit 1.5 %", fontsize=9, va="bottom")
ax.set_xticks(range(len(stages)))
ax.set_xticklabels([s[0] for s in stages], fontsize=9.5, linespacing=1.0)
ax.set_ylim(0, 5.6)
ax.tick_params(axis="x", length=0)
K.txt(fig, p2.xl, 0.300, "Junctions of the two switch transistors:\nzero in the schematic. With them alone the\nlimit is passed, before any wire.", size=11, color=K.INK)
K.bottom_takeaway(fig, p2, "A sizing assumption, not a\nlayout mistake.", h=0.095, size=12.5)

ax = fk.plot_axes(fig, p3.xl + 0.04, 0.400, p3.xr - 0.004, 0.735, ylabel="current above ideal (%)")
for j, (k, name, col) in enumerate((("pre", "schematic", fk.SCH), ("pex", "after layout", K.RED))):
    for r in D[k + "_pvt"]:
        c = r["case"]
        mim = 0 if "_ss_" in c else (2 if "_ff_" in c else 1)
        ax.plot(j + (mim - 1) * 0.13, r["i_err_pct"], "o", ms=5, color=col, alpha=0.75, mew=0)
    v = [r["i_err_pct"] for r in D[k + "_pvt"]]
    ax.text(j + 0.30, (min(v) + max(v)) / 2, "spread\n%.2f %%" % (max(v) - min(v)), fontsize=10.5, va="center", color=col, weight="bold")
ax.set_xticks([0, 1])
ax.set_xticklabels(["schematic", "after layout"], fontsize=11)
ax.set_xlim(-0.45, 1.75)
ax.set_ylim(0, 6.2)
ax.tick_params(axis="x", length=0)
fk.steps(fig, p3, [
    ("1", "The stray does not shrink or grow with\nthe capacitor from wafer to wafer, so\nthe spread widens from 0.4 to 1.2 %."),
    ("2", "That widening is what moves the\nslowest-case sum from 1.96 to 2.33 %."),
], y=0.345, dy=0.075, size=10.5, num_w=0.07)
K.bottom_takeaway(fig, p3, "One cause for both failing limits.", h=0.07, size=12.5)
K.footnote(fig, "Each dot is one of 45 process / temperature / supply cases of the block's own bench. "
           "The build-up stages were simulated on the first layout; the last bar is the final layout.")
fk.save(fig, "f11", "ic_stray")
