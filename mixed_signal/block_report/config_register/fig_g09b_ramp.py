"""fig_g09b_ramp -- after slide 9: worked example, the ramp did not come.
Waveforms: data/wave.json windows no_ramp (no cell crosses, default word) and no_ramp_pad
(CMP_SRC = 1111, ext_compare at count 100). Steps 3 and 4 are the plan of
mixed_signal/config_register/TEST_SETS.md (T4, T7); they need the analog test circuits and are
not simulated."""
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import wavekit  # noqa: E402

fig = K.slide("Example: the ramp did not come")
p1 = K.panel(fig, 0.025, 0.330, 1, "What the board sees")
p2 = K.panel(fig, 0.345, 0.650, 2, "Is the digital side alive?")
p3 = K.panel(fig, 0.665, 0.975, 3, "Find it, and carry on")
K.arrow(fig, 0.3375)
K.arrow(fig, 0.6575)

aw = K.inset(fig, p1.xl + 0.072, 0.31, p1.xr - 0.004, 0.765)
wavekit.draw(aw, "no_ramp", [
    ("ramp_reset", "ramp_reset", "b", K.INK),
    ("q[0]", "q[0]", "b", K.PAIR),
    ("q[1]", "q[1]", "b", K.PAIR),
    ("q[2]", "q[2]", "b", K.PAIR),
    ("q[3]", "q[3]", "b", K.PAIR),
    ("conversion_timeout", "timeout", "h", K.RED),
    ("code0", "code 0", "d", K.RED),
    ("code1", "code 1", "d", K.RED),
    ("code2", "code 2", "d", K.RED),
    ("code3", "code 3", "d", K.RED),
])
K.bottom_takeaway(fig, p1, "No comparator ever decides:\nfour codes 255, four timeouts.", h=0.12, size=13.5)

aw = K.inset(fig, p2.xl + 0.082, 0.31, p2.xr - 0.004, 0.765)
wavekit.draw(aw, "no_ramp_pad", [
    ("f_cmp_src", "pad select", "h", K.BIAS),
    ("ramp_reset", "ramp_reset", "b", K.INK),
    ("ext_compare", "ext_compare", "b", K.BIAS),
    ("q[0]", "q[0]", "b", K.PAIR),
    ("conversion_timeout", "timeout", "h", K.GD),
    ("code0", "code 0", "d", K.GD),
    ("code1", "code 1", "d", K.GD),
    ("code2", "code 2", "d", K.GD),
    ("code3", "code 3", "d", K.GD),
], z1=9.0)
K.bottom_takeaway(fig, p2, "A pad replaces the comparators:\n100 four times. The fault is analog.", h=0.12, size=13.5)

N = {"weight": "bold", "color": K.GD}
y = K.table(fig, p3.xl, p3.xr, p3.yc, [
    [("3", N), "Hold the cells in track, release\nthe ramp alone, watch the AMON pad"],
    [("", N), ("flat: ramp current or reset switch", {"color": K.MUTED})],
    [("", N), ("ramps: look at bias and $V_{REF}$ next", {"color": K.MUTED})],
    [("4", N), "Select the external ramp pad and\nrun the conversions on it"],
], cols=[(0.0, "left"), (0.08, "left")], dy=0.085, size=12)
K.txt(fig, p3.xl, y - 0.03, "Steps 3 and 4 need the analog test\ncircuits. They are planned, not simulated.",
      size=11.5, color=K.MUTED, italic=True)
K.bottom_takeaway(fig, p3, "A dead ramp is found in four\nsteps and does not stop the test.", h=0.12, size=13.5)
K.footnote(fig, "Panels 1 and 2 are RTL simulation: the bench holds q[3:0] high, which is what a ramp that never rises "
           "looks like to the digital side.")
K.save(fig, "config_register_slide09b_ramp")
