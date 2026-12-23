"""fig_g08_digital -- slide 8: test 2, the digital path alone (a pad replaces the four comparators).
Test set T2.2 / T2.3 of TEST_SETS.md. Waveform: data/wave.json window cmp_src_all.
Results: the CMP_SRC = 1111 check line of data/record.json."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402
import wavekit  # noqa: E402

WA = gk.word(CMP_SRC=0b1111)
line = [c for c in gk.R["checks"] if "CMP_SRC = 1111 codes follow" in c]
assert line and "0,1,16,128,254" in line[0] and line[0].startswith("PASS")

fig = K.slide("Test 2: the digital path alone")
p1 = K.panel(fig, 0.025, 0.330, 1, "A pad plays the comparators")
p2 = K.panel(fig, 0.345, 0.670, 2, "Simulated: pad falls at count 16")
p3 = K.panel(fig, 0.685, 0.975, 3, "Results")
K.arrow(fig, 0.3375)
K.arrow(fig, 0.6775)

y = gk.steps(fig, p1, [
    ("1", "Load CMP_SRC = 1111"),
    ("2", "Hold the ext_compare pad high"),
    ("3", "Pulse start"),
    ("4", "Drop ext_compare N clocks after\nthe ramp_reset pad falls"),
    ("5", "Read the frame: four codes = N"),
], dy=0.066, size=12)
gk.mono(fig, p1.xl, y - 0.02, gk.fmt(WA), size=11.5, weight="bold")
K.bottom_takeaway(fig, p1, "The counter, the four captures\nand the read-out, with no analog.", h=0.12, size=13.5)

aw = K.inset(fig, p2.xl + 0.085, 0.31, p2.xr - 0.004, 0.765)
wavekit.draw(aw, "cmp_src_all", [
    ("f_cmp_src", "pad select", "h", K.BIAS),
    ("acquire", "acquire", "b", K.INK),
    ("ramp_reset", "ramp_reset", "b", K.INK),
    ("ext_compare", "ext_compare", "b", K.BIAS),
    ("code0", "code 0", "d", K.GD),
    ("code1", "code 1", "d", K.GD),
    ("code2", "code 2", "d", K.GD),
    ("code3", "code 3", "d", K.GD),
    ("data_ready", "data_ready", "b", K.INK),
], z1=2.4)
K.bottom_takeaway(fig, p2, "All four codes are the count\nat the pad's falling edge.", h=0.12, size=13.5)

B = {"weight": "bold", "color": K.GD}
K.table(fig, p3.xl, p3.xr, p3.yc, [
    ["0", ("0, 0, 0, 0", B)],
    ["1", ("1, 1, 1, 1", B)],
    ["16", ("16 four times", B)],
    ["128", ("128 four times", B)],
    ["254", ("254 four times", B)],
    ["held high", ("255 four times,\nfour timeouts", B)],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.058, size=12, header=["Pad falls at count", "Codes read"])
K.bottom_takeaway(fig, p3, "After this test, every wrong\ncode is an analog fault.", h=0.12, size=13.5)
K.footnote(fig, "RTL simulation, earlier digital block. The present chip does this for all four cells with the test_mode pad; there the pad first passes "
           "two flip-flops, so a code is one count higher.")
K.save(fig, "config_register_slide08_digital")
