"""fig_f05_tests_result -- failure 1, the confirming tests of the previous slide, run on 2026-12-18: what was run
and what each test gave. Numbers: data/f_tests.json (the record of `analog-top-pex-stim`: the post-layout macro
bench at ss / 85 C / 3.0 V with other inputs, and the bench's own input at the other slow cases)."""
import fk
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import fk_tests as X  # noqa: E402

M = X.M
D = X.d_cases()
n_over = sum(1 for d in D if d[2] is not None and d[2] > 0.25)
n_have = sum(1 for d in D if d[2] is not None)
rc = M.get("d_spread_lsb_rc_ss_85_3_0")
have_cs = "cs_res_pp_lsb" in M

fig = K.slide("Tests: steady inputs agree, a moving input does not")
p1, p2, p3 = fk.form(fig, heads=("What was run", "What each test gave", "What it means"),
                     xs=(0.025, 0.285, 0.300, 0.680, 0.695, 0.975))

fk.steps(fig, p1, [
    ("A", "Four equal, steady inputs,\nat each of the four test\nlevels. 4 runs."),
    ("B", "One full-range input step,\nup and down, then steady.\n2 runs."),
    ("C", "10 MHz sine of full range,\nfour phases: 16 samples.\n4 runs, and 4 on the\nschematic."),
    ("D", "The usual test input at the\n8 other slow cases, and with\nwire resistance. 9 runs."),
], dy=0.118, size=11.5, num_w=0.105)
K.bottom_takeaway(fig, p1, "23 simulations: 19 after\nlayout, 4 on the schematic.\nA, B, C at the failing slow\ncase: 85 °C, 3.0 V.", h=0.150, size=12.5)

G, R, B = fk.G, fk.R, fk.B
rows = [
    [("Usual test input (the failure)", fk.M), ("%.2f" % M["base_spread_lsb"], R), "0.25", ("fails", R)],
    [("A", G), "", "", ""],
    ["Cells differ by, at worst", ("%.3f" % M["a_spread_max_lsb"], G), "0.25", ("passes", G)],
    ["Same, over cells and levels", ("%.3f" % M["a_static_spread_lsb"], B), "", ""],
    [("B", G), "", "", ""],
    ["Sample 30 ns after the step", ("%+.2f" % M["b_up_leak1_lsb"], R), "", ("%.1f %% of step" % M["b_up_leak1_pct_of_step"], fk.M)],
    ["Samples 80, 130 ns after", ("%+.2f, %+.2f" % (M["b_up_leak2_lsb"], M["b_up_leak3_lsb"]), B), "", ("clean", fk.M)],
    [("C", G), "", "", ""],
    ["Samples off a pure sine by", ("%.1f" % M["c_res_pp_lsb"], R), "0.25", ("fails", R)],
    ["Same, schematic netlist", ("%.1f" % M["cs_res_pp_lsb"], R if M["cs_res_pp_lsb"] > 0.25 else G) if have_cs else ("not finished", fk.M),
     "0.25", (("fails", R) if M["cs_res_pp_lsb"] > 0.25 else ("passes", G)) if have_cs else ""],
    [("D", G), "", "", ""],
    ["Slow cases over the limit", ("%d of %d" % (n_over, n_have), R if n_over else G), "", ("worst %.2f" % max(d[2] for d in D if d[2] is not None), fk.M)],
    ["Failing case, wire resistance", ("%.2f" % rc, R if rc > 0.25 else G) if rc is not None else ("not finished", fk.M), "0.25",
     (("fails", R) if rc > 0.25 else ("passes", G)) if rc is not None else ""],
]
K.table(fig, p2.xl, p2.xr, p2.yc + 0.012, rows, cols=[(0.0, "left"), (0.66, "right"), (0.80, "right"), (1.0, "right")],
        dy=0.0375, size=11.5, header=["", "steps", "limit", ""])
K.bottom_takeaway(fig, p2, "C fails by a factor of %.0f%s." % (
    M["c_res_pp_lsb"] / 0.25, ", by %.0f on\nthe schematic: not a layout effect" % (M["cs_res_pp_lsb"] / 0.25) if have_cs else ""), h=0.095, size=12.5)

fk.steps(fig, p3, [
    ("1", "Nothing is wrong at rest: with a\nsteady input the four cells agree\nto %.3f step, at every level." % M["a_spread_max_lsb"]),
    ("2", "The whole 0.45 step is the input\nmoving while other cells still\nfollow it."),
    ("3", "A step disturbs the sample taken\n30 ns after it. 80 ns after it,\nnothing is left."),
    ("4", "A real 10 MHz signal is worse\nthan the test input, not milder:\nthe reference moves with the\ninput all the time."),
], dy=0.118, size=11.5, num_w=0.075)
K.bottom_takeaway(fig, p3, "The limit cannot be relaxed.\nNo fix is designed yet.", h=0.095, size=12.5)
K.footnote(fig, "One step = one code of the converter. A, B, D: spread over the four cells of (ramp voltage at the decision − input). "
           "C: distance of the 16 sampled values from the best-fit 10 MHz sine, peak to peak.")
fk.save(fig, "f05", "tests_result")
