"""fig_g13_setup -- slide 13: the bench set-up for the returned chip (a proposal).
Pads: chip_integration/src/chip_core.sv (existing) and
mixed_signal/config_register/README.md section 3 (proposed register pads, <= 1 MHz assumed).
60 us after power-up: specification section 4. The evaluation board is not designed."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402

fig = K.slide("On the bench: the set-up when the chip comes back")
p1 = K.panel(fig, 0.025, 0.610, 1, "What is connected to what")
p2 = K.panel(fig, 0.625, 0.975, 2, "The wires")
K.arrow(fig, 0.6175)

ax = gk.canvas(fig, p1.xl, 0.11, p1.xr, 0.775)
W = "white"
gk.blk(ax, 74, 4, 26, 92, "", fc=W, lw=1.8)
gk.lab(ax, 87, 88, "evaluation\nboard", size=11.5, weight="bold", color=K.GD)
gk.blk(ax, 79, 38, 16, 28, "the chip\non its\ncarrier", size=11)
gk.blk(ax, 0, 78, 13, 14, "PC\nscript", fc=W, size=11)
gk.arr(ax, (13, 85), (21, 85))
gk.blk(ax, 21, 70, 26, 26, "controller board\nFPGA or\nmicrocontroller\n3.3 V pins", size=11)
gk.arr(ax, (47, 91), (74, 91), color=K.PAIR)
gk.lab(ax, 60.5, 93.5, "5 register wires", size=10, color=K.PAIR, weight="bold")
gk.arr(ax, (74, 84.5), (47, 84.5), color=K.PAIR)
gk.lab(ax, 60.5, 87, "register data out", size=10, color=K.PAIR, weight="bold")
gk.arr(ax, (47, 78), (74, 78))
gk.lab(ax, 60.5, 80.5, "clock, reset, start, pad", size=10)
gk.arr(ax, (74, 72), (47, 72))
gk.lab(ax, 60.5, 74.5, "serial frame, ready", size=10)

gk.blk(ax, 21, 48, 26, 13, "oscilloscope", fc=W, size=11)
gk.arr(ax, (74, 54.5), (47, 54.5), color=K.PAIR)
gk.lab(ax, 60.5, 57, "2 monitor pads", size=10, color=K.PAIR, weight="bold")
gk.blk(ax, 21, 27, 26, 13, "DC source or\nsignal generator", fc=W, size=11)
gk.arr(ax, (47, 33.5), (74, 33.5))
gk.lab(ax, 60.5, 36, "analog input", size=10)
gk.blk(ax, 21, 6, 26, 13, "3 supplies with\ncurrent read-out", fc=W, size=11)
gk.arr(ax, (47, 12.5), (74, 12.5))
gk.lab(ax, 60.5, 15, "analog, core, pad ring", size=10)

B = {"weight": "bold"}
K.table(fig, p2.xl, p2.xr, p2.yc, [
    [("Register, to the chip", B), "CFG_SCK  CFG_SDI\nCFG_LOAD  CFG_CAP\nCFG_EN"],
    [("Register, from the chip", B), "CFG_SDO"],
    [("Monitors", B), "DMON0  DMON1"],
    [("Already on the chip", B), "CLK  RST_N  start\nshift_en  ext_compare\nserial_data  data_ready"],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.092, size=11.5)
K.txt(fig, p2.xl, 0.335, "3.3 V logic levels. Register clock up to 1 MHz,\nany slower rate works: it is not tied to the 20 MHz clock.\n"
      "First conversion at least 60 µs after power-up.", size=11.5, color=K.MUTED)
K.bottom_takeaway(fig, p2, "With the pull-downs added, the chip\nruns normally with these wires off.", h=0.12, size=13.5)
K.footnote(fig, "A proposal: the evaluation board is not designed, and the register pads (8 of the unused ones) are not assigned "
           "in the chip. The 1 MHz figure is an assumption, not a timing result.")
K.save(fig, "config_register_slide13_setup")
