"""fig_o25_pins -- slide 25: where each macro pin goes on the chip. Source:
chip_integration/src/chip_core.sv (claims.py)."""
import ok

K = ok.K
fig = K.slide("Every macro pin reaches a pad or the digital part; seven wait")
p1 = K.panel(fig, 0.025, 0.675, 1, "Where each macro pin goes")
p2 = K.panel(fig, 0.690, 0.975, 2, "What it means")
K.arrow(fig, 0.6825)
C_ = ("connected", ok.OKC)
P_ = ("pin only", ok.OPEN)
K.table(fig, p1.xl, p1.xr, p1.yc + 0.012, [
    [("Input voltage", ok.B), "in", "analog pad, direct, no buffer", C_],
    [("Clock, 20 MHz", ok.B), "in", "the chip's clock, shared with the digital part", C_],
    [("Start of sampling", ok.B), "in", "digital controller", C_],
    [("Ramp reset", ok.B), "in", "digital controller", C_],
    [("Q0 to Q3, one per cell", ok.B), "out", "digital counter, through a test-mode selector", C_],
    [("Analog supply and ground", ok.B), "", "own supply pads; ground shared with the core", C_],
    [("Digital supply and ground", ok.B), "", "the chip's core supply", C_],
    [("External ramp input", ok.B), "in", "analog pad", P_],
    [("Analog monitor output", ok.B), "out", "analog pad", P_],
    [("Comparator test output", ok.B), "out", "analog pad", P_],
    [("4 test-select inputs", ok.B), "in", "digital pads", P_],
], cols=[(0.0, "left"), (0.30, "left"), (0.37, "left"), (1.0, "right")], dy=0.0475, size=11.5,
    header=["Macro pin", "", "Connected to", "State"])
ok.lines(fig, p2.xl, p2.yc + 0.012, [
    "The chip has 72 pads; four of\nthem are analog.",
    "The analog supply has its own\npad: its current can be measured\nalone. The macro's digital supply\nis shared with the digital part.",
    ("Pin only", ok.B),
    "The pin exists and is wired to\nits pad, but no circuit inside\nthe macro is connected to it.\nTest access is not designed.",
], size=12)
K.bottom_takeaway(fig, p2, "12 of 19 pins connected;\n7 wait for test access.", h=0.1, size=13)
K.footnote(fig, "Test access planned: external ramp, monitor buffer, stand-alone comparator. None of these circuits is designed yet.")
ok.save(fig, 25, "pins")
