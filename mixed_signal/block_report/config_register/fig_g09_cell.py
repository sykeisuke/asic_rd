"""fig_g09_cell -- slide 9: test 3, one cell reads 255.
Waveforms: data/wave.json windows dead_cell (default word, the bench holds q[2] high) and
dead_cell_pad (CMP_SRC = 0100, ext_compare at count 100)."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402
import wavekit  # noqa: E402

WC = gk.word(CMP_SRC=0b0100)
fig = K.slide("Test 3: one cell reads 255")
p1 = K.panel(fig, 0.025, 0.330, 1, "What the board sees")
p2 = K.panel(fig, 0.345, 0.670, 2, "Give that one cell the pad")
p3 = K.panel(fig, 0.685, 0.975, 3, "What it tells us")
K.arrow(fig, 0.3375)
K.arrow(fig, 0.6775)

aw = K.inset(fig, p1.xl + 0.072, 0.31, p1.xr - 0.004, 0.765)
wavekit.draw(aw, "dead_cell", [
    ("ramp_reset", "ramp_reset", "b", K.INK),
    ("q[0]", "q[0]", "b", K.PAIR),
    ("q[1]", "q[1]", "b", K.PAIR),
    ("q[2]", "q[2]", "b", K.RED),
    ("q[3]", "q[3]", "b", K.PAIR),
    ("conversion_timeout", "timeout", "h", K.RED),
    ("code0", "code 0", "d", K.GD),
    ("code1", "code 1", "d", K.GD),
    ("code2", "code 2", "d", K.RED),
    ("code3", "code 3", "d", K.GD),
])
K.bottom_takeaway(fig, p1, "Cell 2 never decides: 255.\nThe other three are right.", h=0.12, size=13.5)

gk.mono(fig, p2.xl, p2.yc + 0.012, "CMP_SRC = 0100\n%s" % gk.fmt(WC), size=11, weight="bold")
aw = K.inset(fig, p2.xl + 0.082, 0.31, p2.xr - 0.004, 0.665)
wavekit.draw(aw, "dead_cell_pad", [
    ("ext_compare", "ext_compare", "b", K.BIAS),
    ("q[2]", "q[2]", "b", K.RED),
    ("compare_high[2]", "capture 2", "b", K.BIAS),
    ("conversion_timeout", "timeout", "h", K.GD),
    ("code0", "code 0", "d", K.GD),
    ("code1", "code 1", "d", K.GD),
    ("code2", "code 2", "d", K.BIAS),
    ("code3", "code 3", "d", K.GD),
], size=11)
K.bottom_takeaway(fig, p2, "Cell 2 reads 100 from the pad.\nIts counter channel works.", h=0.12, size=13.5)

gk.steps(fig, p3, [
    ("1", "The fault is in cell 2's switches,\ncomparator or latch, not in\nthe logic"),
    ("2", "The status word reads all four\ncomparator outputs with the\nclock stopped"),
    ("3", "Leave the bit set: the other\nthree cells go on measuring"),
], dy=0.115, size=12)
K.bottom_takeaway(fig, p3, "One bit separates \"cell\nbroken\" from \"logic broken\".", h=0.12, size=13.5)
K.footnote(fig, "RTL simulation: the bench holds q[2] high, which is what a cell that never decides looks like to the "
           "digital side. The pad falls at count 100.")
K.save(fig, "config_register_slide09_cell")
