"""fig_g03_where -- slide 3: where the register sits in the chip.
Blocks and nets: mixed_signal/config_register/adc_digital_top_cfg.v (the digital top with the
register) and chip_integration/src/chip_core.sv (pads, analog macro pins).
Counts: data/record.json."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402

C = gk.CHIP
R = gk.R
NEW = K.PAIR
fig = K.slide("Where it sits in our chip")
p1 = K.panel(fig, 0.025, 0.690, 1, "Pads, digital block, analog macro")
p2 = K.panel(fig, 0.705, 0.975, 2, "What changes")
K.arrow(fig, 0.6975)

ax = gk.canvas(fig, p1.xl, 0.135, p1.xr, 0.755, h=103)
W = "white"
# pads
gk.lab(ax, 8.5, 98.5, "pads", size=11, weight="bold", color=K.MUTED)
gk.blk(ax, 0, 87, 17, 8, "CLK   RST_N", fc=W, size=9.5)
gk.blk(ax, 0, 72, 17, 12, "start   shift_en\ntest_mode\next_compare", fc=W, size=9.5)
gk.blk(ax, 0, 46, 17, 22, "CFG_SCK\nCFG_SDI\nCFG_LOAD\nCFG_CAP\nCFG_EN", fc=W, ec=NEW, size=9.5)
gk.blk(ax, 0, 37, 17, 6, "CFG_SDO", fc=W, ec=NEW, size=9.5)
gk.blk(ax, 0, 27, 17, 7, "DMON0   DMON1", fc=W, ec=NEW, size=9.5)
gk.blk(ax, 0, 7, 17, 14, "serial_data\ndata_ready\nbusy, done,\ntimeout", fc=W, size=9.5)
for y in (91, 78, 62, 52):
    gk.arr(ax, (17, y), (24, y))
gk.arr(ax, (24, 40), (17, 40), color=NEW)
gk.arr(ax, (28, 30.5), (17, 30.5), color=NEW)
gk.arr(ax, (28, 14), (17, 14))

# digital top
gk.blk(ax, 24, 2, 42, 95, "", fc=W, ec=K.GD, lw=1.8)
gk.lab(ax, 45, 99.5, "digital block", size=11, weight="bold", color=K.GD)
gk.blk(ax, 28, 74, 15, 20, "controller\ndelay,\nramp end", size=10)
gk.blk(ax, 47, 74, 15, 10, "4 captures\n+ source mux", size=9.5)
gk.blk(ax, 28, 46, 34, 20, "configuration register\n96-bit chain,  64 settings", fc="#E6EEF7", ec=NEW, size=11)
gk.blk(ax, 28, 26, 34, 10, "monitor mux, 16 signals", fc="#E6EEF7", ec=NEW, size=10)
gk.blk(ax, 28, 8, 34, 12, "serial read-out, 32 bits", size=10)
gk.arr(ax, (35, 66), (35, 74), color=NEW)
gk.arr(ax, (54, 66), (54, 74), color=NEW)
gk.arr(ax, (45, 46), (45, 36), color=NEW)

# analog macro
gk.blk(ax, 78, 34, 22, 63, "", fc=W, ec=K.GD, lw=1.8)
gk.lab(ax, 89, 99.5, "analog macro", size=11, weight="bold", color=K.GD)
gk.lab(ax, 89, 84, "4 cells\nramp\nreferences\nbias\nsequencer", size=10, color=K.GD)
gk.arr(ax, (43, 91), (78, 91))
gk.lab(ax, 72, 93.5, "acq, ramp_rst", size=9)
gk.arr(ax, (78, 79), (62, 79))
gk.lab(ax, 72, 81.5, "q0 … q3", size=9)
gk.blk(ax, 80, 46, 18, 20, "4 select pins\n3 analog pins\nstubs:\nno circuit", fc="#F2F2F2", ec=K.REFC, size=9.5,
       color=K.MUTED, ls="--", lw=1.2, weight="normal")
gk.arr(ax, (62, 56), (80, 56), color=K.REFC, ls="--")
gk.lab(ax, 72, 58.5, "select bits", size=9, color=K.MUTED)
gk.blk(ax, 78, 7, 22, 14, "VIN   EXT_RAMP\nAMON   CMP_OUT", fc=W, size=9.5)
gk.lab(ax, 89, 23.5, "analog pads", size=10, weight="bold", color=K.MUTED)
gk.arr(ax, (89, 21 + 5), (89, 34))

K.txt(fig, p1.xl, 0.122, "blue: added with the register        dashed grey: reaches the macro and ends on a stub",
      size=11, color=K.MUTED)

B = {"weight": "bold"}
y = K.table(fig, p2.xl, p2.xr, p2.yc, [
    [("Digital block", B), "+%d flip-flops\n(%d without it)" % (R["synth_flops"] - C["flops_bench"], C["flops_today"])],
    [("Pads", B), "8 of the %d unused:\n6 register, 2 monitor" % C["pads_idle"]],
    [("4 select pads", B), "freed: register\nbits drive the lines"],
    [("Pad-or-cell mux", B), "one select per cell\ninstead of one for all"],
    [("Analog macro", B), "no change"],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.082, size=11.5)
K.bottom_takeaway(fig, p2, "Only the digital block is\nrebuilt. The analog macro\nstays as it is.", h=0.15, size=13.5)
K.footnote(fig, "The flip-flop increase was counted on the earlier digital block. Analog macro: %d × %d µm, %d pins, %d of them test-access stubs. "
           "Monitor taps from inside it do not exist."
           % (C["macro_size_um"][0], C["macro_size_um"][1], C["macro_pins"], C["macro_stub_pins"]))
K.save(fig, "config_register_slide03_where")
