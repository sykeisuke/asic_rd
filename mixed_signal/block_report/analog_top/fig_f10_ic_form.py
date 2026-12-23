"""fig_f10_ic_form -- failure 2, form slide: the ramp current source after layout, current 4.8 % high at typical and
slowest-case sum 2.33 %. Numbers: data/f_ic.json (the block's bench before / after layout: check.txt, pvt.csv,
mc.json of mixed_signal/analog_layout/ic_source/data/{pre,pex}); macro slope: data/f_ref.json."""
import fk
import pages
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

D = fk.load("f_ic.json")
pre, pex = D["pre"], D["pex"]


def sp(k):
    v = [r["i_err_pct"] for r in D[k + "_pvt"]]
    return min(v), max(v)


fig = K.slide("Ramp current source: 4.8 % high after layout")
p1, p2, p3 = fk.form(fig)

fk.steps(fig, p1, [
    ("What", "A constant current charges the\nramp capacitors. The current sets\nthe ramp slope, so the size of\none code step."),
    ("How", "Current = capacitor × voltage ×\nclock rate: one 54.5 fF unit,\ncharged to 0.5 V, 20 million times\na second = 0.545 µA."),
    ("Limit a", "At typical conditions within\n1.5 % of that value (the block's\nown design tolerance)."),
    ("Limit b", "Slowest case at most 2.0 %\nbelow the mean (ramp's accuracy\nbudget: it must reach the top)."),
], dy=0.118, size=11.5, num_w=0.21)
K.bottom_takeaway(fig, p1, "Two limits on one current:\nhow far off, and how slow\nat worst.", h=0.135, size=13)

K.section(fig, p2.xl, p2.yc + 0.012, "Block alone, before and after layout")
bad = fk.R
y = K.table(fig, p2.xl, p2.xr, p2.yc - 0.022, [
    ["Current at typical", "+%.2f %%" % pre["nom_i_err_pct"]["value"], ("+%.2f %%" % pex["nom_i_err_pct"]["value"], bad), "1.5 %"],
    ["Slowest-case sum", "%.2f %%" % pre["slow_total_pct"]["value"], ("%.2f %%" % pex["slow_total_pct"]["value"], bad), "2.0 %"],
    [("of it: mismatch, 3 sigma", fk.M), "%.2f %%" % pre["mc_i_3sigma_pct"]["value"], "%.2f %%" % pex["mc_i_3sigma_pct"]["value"], ""],
    ["45 cases, lowest", "+%.2f %%" % sp("pre")[0], "+%.2f %%" % sp("pex")[0], ""],
    ["45 cases, highest", "+%.2f %%" % sp("pre")[1], "+%.2f %%" % sp("pex")[1], ""],
    ["Checks failing", "0 of 20", ("3 of 20", bad), ""],
], cols=[(0.0, "left"), (0.60, "right"), (0.82, "right"), (1.0, "right")], dy=0.043, size=11.5,
    header=["", "schematic", "after layout", "limit"])
K.section(fig, p2.xl, y - 0.028, "Inside the macro (ramp slope against ideal)")
K.table(fig, p2.xl, p2.xr, y - 0.060, [
    ["Typical", "+%.2f %%" % D["macro_ramp_gain_err_pct"]["sch"], ("+%.2f %%" % D["macro_ramp_gain_err_pct"]["lay_tt"], fk.B), "reported"],
    ["Slow case", "", ("+%.2f %%" % D["macro_ramp_gain_err_pct"]["lay_ss"], fk.B), "reported"],
], cols=[(0.0, "left"), (0.60, "right"), (0.82, "right"), (1.0, "right")], dy=0.043, size=11.5)
K.bottom_takeaway(fig, p2, "+4.83 % against 1.5 %, and\n2.33 % against 2.0 %.", h=0.105, size=13)

fk.steps(fig, p3, [
    ("Cause", "Shown by the record: about 2 fF of\nstray capacitance on the switched\ncapacitor, 3.7 %% of its 54.5 fF.\nPage %d." % pages.page("f11")),
    ("Effect", "Harmless direction: the current\nis above ideal in all 45 cases, so\nthe ramp is never too slow. The\nstep size shift calibrates out."),
    ("Fix", "Put the stray into the sizing and\ngive the unit capacitor the same\nsurroundings as the ramp's. One\nblock re-sized and laid out again."),
    ("Test", "The block's post-layout bench,\nthen the macro's."),
], dy=0.118, size=11.5, num_w=0.19)
K.bottom_takeaway(fig, p3, "Fails two limits; no effect on\nfunction; fix at the next revision.", h=0.105, size=13)
K.footnote(fig, "In the macro the ramp capacitors have the same kind of stray, which cancels part of the excess: "
           "the slope there is about as far from ideal after layout as in the schematic.")
fk.save(fig, "f10", "ic_form")
