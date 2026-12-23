"""fig_g04b_pins -- after slide 4: what each pin of the register does, and the moment of a load, zoomed.
Pins: mixed_signal/config_register/README.md section 3 and 4. Waveform: data/wave.json window
cfg_write, zoomed around the load and capture clocks."""
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import wavekit  # noqa: E402

fig = K.slide("The pins: six for the register, two to look inside")
p1 = K.panel(fig, 0.025, 0.585, 1, "What each pin does")
p2 = K.panel(fig, 0.600, 0.975, 2, "The load, zoomed in")
K.arrow(fig, 0.5925)

B = {"weight": "bold"}
M = {"color": K.MUTED}
K.table(fig, p1.xl, p1.xr, p1.yc, [
    [("CFG_SCK", B), ("in", M), "Shift clock. Each rising edge moves the chain one bit."],
    [("CFG_SDI", B), ("in", M), "Data in: the next bit to enter the chain."],
    [("CFG_LOAD", B), ("in", M), "High for one clock: the chain becomes the active word."],
    [("CFG_CAP", B), ("in", M), "High for one clock: active word and status go into the chain."],
    [("CFG_SDO", B), ("out", M), "Data out: the bit leaving the chain."],
    [("CFG_EN", B), ("in", M), "Low: default word. High: the register is in control."],
    [("DMON0, DMON1", B), ("out", M), "Monitor pads. The register selects the signal they show."],
], cols=[(0.0, "left"), (0.215, "left"), (0.285, "left")], dy=0.062, size=12,
    header=["Pin", "", "What it does"])
K.bottom_takeaway(fig, p1, "Every input rests low. With pull-downs on the pads an\nunconnected chip would do nothing unexpected.",
                  h=0.12, size=13.5)

aw = K.inset(fig, p2.xl + 0.085, 0.31, p2.xr - 0.005, 0.765)
wavekit.draw(aw, "cfg_write", [
    ("cfg_sck", "CFG_SCK", "b", K.MUTED),
    ("cfg_sdi", "CFG_SDI", "b", K.INK),
    ("cfg_load", "CFG_LOAD", "b", K.PAIR),
    ("cfg_cap", "CFG_CAP", "b", K.BIAS),
    ("cfg_sdo", "CFG_SDO", "b", K.INK),
    ("f_connect", "delay field", "d", K.GD),
], z0=18.3, z1=21.3)
K.bottom_takeaway(fig, p2, "Last bits shift in, one LOAD edge changes\nthe word, one CAP edge starts the read-back.",
                  h=0.12, size=13)
K.footnote(fig, "3.3 V CMOS levels. The time axis starts 18.3 µs into the write of the previous slide. "
           "The pad pull-downs are part of the chip integration, which is not done.")
K.save(fig, "config_register_slide04b_pins")
