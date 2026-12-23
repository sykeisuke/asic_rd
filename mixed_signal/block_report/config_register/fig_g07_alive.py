"""fig_g07_alive -- slide 7: test 1, is the chip alive (register alone, then the fixed frame).
Test sets T1 and T2.1 of mixed_signal/config_register/TEST_SETS.md. Waveform: data/wave.json
window ser_pat. Checks: data/record.json (ID, default word, SER_PAT frame)."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402
import wavekit  # noqa: E402

ID = 0xA5
id_bits = " ".join("%d" % ((ID >> i) & 1) for i in range(8))
WS = gk.word(SER_PAT=1)

fig = K.slide("Test 1: is the chip alive?")
p1 = K.panel(fig, 0.025, 0.330, 1, "Read the ID")
p2 = K.panel(fig, 0.345, 0.670, 2, "Ask for the fixed frame")
p3 = K.panel(fig, 0.685, 0.975, 3, "What each answer proves")
K.arrow(fig, 0.3375)
K.arrow(fig, 0.6775)

y = gk.steps(fig, p1, [
    ("1", "CAP high for one register clock"),
    ("2", "Read 8 bits on SDO, one per clock"),
    ("3", "Expect, first bit first:"),
], dy=0.058, size=12)
gk.mono(fig, p1.xl + 0.025, y - 0.02, "%s  = 0x%02X" % (id_bits, ID), size=12.5, weight="bold", color=K.GD)
gk.steps(fig, p1, [
    ("4", "Read all 96 bits: the word is\n%s" % gk.fmt(gk.DEFAULT)),
], y=y - 0.075, dy=0.085, size=12)
K.txt(fig, p1.xl, 0.335, "Needs no 20 MHz clock, no write and\nno working analog side.", size=12, color=K.MUTED)
K.bottom_takeaway(fig, p1, "The first thing to read from\na new chip.", h=0.12, size=13.5)

gk.mono(fig, p2.xl, p2.yc + 0.01, "SER_PAT = 1\n%s" % gk.fmt(WS), size=11, weight="bold")
aw = K.inset(fig, p2.xl + 0.085, 0.31, p2.xr - 0.004, 0.655)
wavekit.draw(aw, "ser_pat", [
    ("f_ser_pat", "SER_PAT", "b", K.BIAS),
    ("start", "start", "b", K.INK),
    ("data_ready", "data_ready", "b", K.INK),
    ("shift_en", "shift_en", "b", K.INK),
    ("serial_data", "serial_data", "b", K.GD),
    ("ramp_reset", "ramp_reset", "b", K.MUTED),
])
K.bottom_takeaway(fig, p2, "The frame is 0xA5C33C5A.\nNo conversion runs.", h=0.12, size=13.5)

B = {"weight": "bold"}
K.table(fig, p3.xl, p3.xr, p3.yc, [
    [("ID is 0xA5", B), "register pads,\nchain, read path"],
    [("Default word", B), "the presets"],
    [("Read = written", B), "the load path"],
    [("Frame correct", B), "20 MHz clock in the\ncore, serial port,\nbit order"],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.092, size=12)
K.bottom_takeaway(fig, p3, "No ID? Lower CFG_EN: the\nchip still runs normally.", h=0.12, size=13.5)
K.footnote(fig, "Panel 2 is RTL simulation: start loads the fixed frame, the ramp reset stays high. "
           "The serial frame comes out bit 0 first, like the result frame.")
K.save(fig, "config_register_slide07_alive")
