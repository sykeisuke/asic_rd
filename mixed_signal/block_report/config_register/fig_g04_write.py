"""fig_g04_write -- slide 4: one real write, clock by clock.
Waveform: data/wave.json window cfg_write (bench write + read-back, CONNECT_CYCLES 10 -> 2).
Protocol: mixed_signal/config_register/README.md section 4, cfg_tasks.vh."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402
import wavekit  # noqa: E402

W2 = gk.word(CONNECT_CYCLES=2)
N_CLK = 32 + 64 + 1 + 1 + 96

fig = K.slide("One real write: set the ramp-release delay to 2 clocks")
p1 = K.panel(fig, 0.025, 0.400, 1, "What the board does")
p2 = K.panel(fig, 0.415, 0.975, 2, "The same write, simulated")
K.arrow(fig, 0.4075)

y = gk.steps(fig, p1, [
    ("1", "CFG_EN high: the register is in control"),
    ("2", "Build the word: the default with delay = 2"),
    ("3", "32 clocks with SDI = 0\n(they end in the read-only status places)"),
    ("4", "64 clocks: SDI = bit 0, bit 1 … bit 63"),
    ("5", "LOAD high for one clock: the chip uses it"),
    ("6", "CAP high for one clock: copy it back"),
    ("7", "96 clocks reading SDO:\nID 0xA5, status, then the word. Compare."),
], dy=0.064, size=11.5, num_w=0.07)
gk.mono(fig, p1.xl, y - 0.02, "default  %s\ndelay 2  %s" % (gk.fmt(gk.DEFAULT), gk.fmt(W2)), size=11.5)
K.bottom_takeaway(fig, p1, "%d clocks in all:\n0.2 ms at a 1 MHz register clock." % N_CLK, h=0.11, size=13.5)

ROWS = [
    ("cfg_sck", "CFG_SCK", "b", K.MUTED),
    ("cfg_sdi", "CFG_SDI", "b", K.INK),
    ("cfg_load", "CFG_LOAD", "b", K.PAIR),
    ("cfg_cap", "CFG_CAP", "b", K.BIAS),
    ("cfg_sdo", "CFG_SDO", "b", K.INK),
    ("f_connect", "delay field", "d", K.GD),
]
xw = p2.xl + 0.075
K.section(fig, p2.xl, 0.762, "whole write and read-back")
aw = K.inset(fig, xw, 0.475, p2.xr - 0.005, 0.735)
wavekit.draw(aw, "cfg_write", ROWS, size=10.5, xlabel=False)
K.section(fig, p2.xl, 0.425, "zoom on the load")
az = K.inset(fig, xw, 0.150, p2.xr - 0.005, 0.400)
wavekit.draw(az, "cfg_write", ROWS, z0=18.3, z1=21.3, size=10.5)
K.txt(fig, p2.xr, 0.762, "shift in 96          load, capture          shift out 96", size=11, color=K.MUTED,
      ha="right")
K.footnote(fig, "RTL simulation with a 5 MHz register clock. The zoom starts 18.3 µs into the write. "
           "The delay field changes at the LOAD edge and at no other time.")
K.save(fig, "config_register_slide04_write")
