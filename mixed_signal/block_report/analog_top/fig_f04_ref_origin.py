"""fig_f04_ref_origin -- failure 1, how: what moves the reference between two samples. Found in the recorded
waveforms of the failing run (data/f_wave.npz, f_ref.json): the test bench steps the input 20 ns after each sample
(tb_analog_top.spice, VVIN ... TS_k + TSTEP), and the cells that still follow the input pass that step through
their capacitors onto the reference. The proportionality is computed in extract.py; it is this deck's reading of
the record, not a new simulation."""
import fk
import pages
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

R = fk.load("f_ref.json")
W = fk.wave()
T = fk.load("f_tests.json")
ss = R["lay_ss"]

fig = K.slide("How: an input step reaches the shared reference")
p1 = K.panel(fig, 0.025, 0.470, 1, "The failing run, full scale")
p2 = K.panel(fig, 0.485, 0.745, 2, "Size of each swing")
p3 = K.panel(fig, 0.760, 0.975, 3, "What it means")
K.arrow(fig, 0.4775)
K.arrow(fig, 0.7525)

t = W["lay_ss_t"]
x0, x1 = p1.xl + 0.052, p1.xr - 0.004
a1 = fk.plot_axes(fig, x0, 0.565, x1, 0.745, ylabel="input (V)")
a1.plot(t, W["lay_ss_vin"], color=K.INK, lw=1.6)
a1.set_xlim(-30, 200)
a1.set_ylim(0.3, 2.0)
a1.set_xticklabels([])
for k in range(3):
    a1.text(50 * k + 22, ss["vin"][k] + 0.02, "+%.2f V" % ss["step_v"][k], fontsize=10.5, color=K.INK, ha="left", va="top")
a2 = fk.plot_axes(fig, x0, 0.270, x1, 0.545, xlabel="time after cell 0 samples (ns)", ylabel="reference − settled (mV)")
a2.plot(t, W["lay_ss_vref"], color=K.RED, lw=1.7)
a2.axhline(0, color=K.INK, lw=0.8, ls=(0, (4, 3)))
a2.set_xlim(-30, 200)
a2.set_ylim(-18, 68)
for k in range(4):
    for a in (a1, a2):
        a.axvline(50 * k, color="#BBBBBB", lw=0.8, zorder=0)
    a1.text(50 * k, 2.03, "cell %d" % k, ha="center", va="bottom", fontsize=10.5)
for k in range(3):
    a2.text(50 * k + 27, ss["swing_mv"][k] + 1, "%.0f mV" % ss["swing_mv"][k], fontsize=10.5, color=K.RED, weight="bold",
            ha="left", va="top")
    a2.text(50 * k + 3, ss["dip_mv"][k] - 2.5, "%.0f" % ss["dip_mv"][k], fontsize=9.5, color=K.MUTED, ha="left", va="top")
K.txt(fig, p1.xl, 0.200, "After layout, slow case. Each sample gives a small dip (2 to 12 mV, gone in\n"
      "about 15 ns). The large swing comes 20 ns later, exactly when the test\nmoves the input to the next cell's level.",
      size=11, color=K.INK)

K.table(fig, p2.xl, p2.xr, p2.yc + 0.005, [
    ["0", "3", "%.2f" % ss["step_v"][0], ("%.0f" % ss["swing_mv"][0], fk.B), ("%.1f" % ss["low_mv"][1], fk.R)],
    ["1", "2", "%.2f" % ss["step_v"][1], ("%.0f" % ss["swing_mv"][1], fk.B), ("%.1f" % ss["low_mv"][2], fk.R)],
    ["2", "1", "%.2f" % ss["step_v"][2], ("%.0f" % ss["swing_mv"][2], fk.B), ("%.1f" % ss["low_mv"][3], fk.R)],
    ["3", "0", "none", ("%.1f" % ss["swing_mv"][3], fk.B), ("–", fk.M)],
], cols=[(0.0, "left"), (0.27, "center"), (0.52, "right"), (0.77, "right"), (1.0, "right")], dy=0.040, size=11.5,
    header=["cell", "cells", "step", "swing", "left"])
K.txt(fig, p2.xl, 0.548, "cells: still following the input. step in V.\nswing, left: of the reference, in mV.", size=10, color=K.MUTED)
fk.steps(fig, p2, [
    ("1", "After a cell samples, the others\nstill follow the input. Their S2 is\nclosed: each 54.5 fF capacitor\nlinks input and reference."),
    ("2", "Swing = about 50 mV per volt\nof (cells following × step), in\nall three rows."),
    ("3", "Left: what remains when the\nnext cell samples, 30 ns later:\n2 to 3 % of the swing."),
], y=0.490, dy=0.088, size=11, num_w=0.09)
K.bottom_takeaway(fig, p2, "The disturbance is the\ninput itself, not a fault\ninside one block.", h=0.105, size=12.5)

fk.steps(fig, p3, [
    ("1", "The error of a sample\ndepends on how the\ninput moved in the\n50 ns before it."),
    ("2", "So it is not a fixed\noffset per cell:\ncalibration cannot\nremove it."),
    ("3", "With a steady input\nonly the small dip\nremains, and it is\ngone in time."),
    ("4", "The test input jumps,\nthen rests. A 10 MHz\nsine never rests, so the\nreference never settles."),
], dy=0.123, size=11, num_w=0.12)
K.bottom_takeaway(fig, p3, "A 10 MHz sine is worse,\nnot milder: %.1f steps\n(page %d)." % (T["m"]["c_res_pp_lsb"], pages.page("f07")), h=0.125, size=12.5)
K.footnote(fig, "Points 1 to 4 of panel 3 are confirmed by runs with other inputs: pages %d to %d." % (pages.page("f05"), pages.page("f07")))
fk.save(fig, "f04", "ref_origin")
