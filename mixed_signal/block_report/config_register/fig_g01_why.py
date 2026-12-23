"""fig_g01_why -- slide 1: what a configuration register is and why this chip wants one.
Chip facts: data/record.json "chip" (chip_integration/src/chip_core.sv, the
controller: 1 + 3 + 6 clocks, specification 5.4)."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402

C = gk.CHIP
fig = K.slide("A configuration register: settings we can change after fabrication")
p1 = K.panel(fig, 0.025, 0.345, 1, "The chip as it is today")
p2 = K.panel(fig, 0.360, 0.670, 2, "The idea")
p3 = K.panel(fig, 0.685, 0.975, 3, "What it gives us")
K.arrow(fig, 0.3525)
K.arrow(fig, 0.6775)

B = {"weight": "bold"}
y = K.table(fig, p1.xl, p1.xr, p1.yc, [
    ["Control inputs with a function", ("%d" % C["pads_in_used"], B)],
    ["Output pads", ("%d" % C["pads_out"], B)],
    ["Select pads that end on a stub", ("%d" % C["pads_select_stub"], B)],
    ["Pads that do nothing", ("%d" % C["pads_idle"], B)],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.052, size=12.5)
K.section(fig, p1.xl, y - 0.03, "Fixed in the silicon")
K.table(fig, p1.xl, p1.xr, y - 0.065, [
    ["Ramp-release delay", ("%d clocks" % C["connect_cycles_today"], B)],
    [("the least the analog macro needs (%d)" % C["connect_cycles_needed"], {"color": K.MUTED, "size": 11.5}), ""],
    ["Ramp end", ("count 255", B)],
    ["Comparator source", ("all four cells or none", B)],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.047, size=12.5)
K.bottom_takeaway(fig, p1, "Once fabricated, nothing can be\nadjusted and little can be seen.", h=0.12, size=13.5)

ax = gk.canvas(fig, p2.xl, 0.235, p2.xr, 0.765)
gk.lab(ax, 50, 96, "three wires from the board", size=11.5, color=K.MUTED)
for k, name in enumerate(("clock", "data", "load")):
    x = 26 + 24 * k
    gk.lab(ax, x, 89, name, size=12, weight="bold")
    gk.arr(ax, (x, 85), (x, 73))
gk.blk(ax, 8, 55, 84, 18, "shift register\n64 flip-flops", size=13)
for k in range(8):
    x = 14 + 10.3 * k
    gk.arr(ax, (x, 55), (x, 40), color=K.GD)
gk.lab(ax, 50, 34, "64 wires into the chip's logic", size=12, weight="bold", color=K.GD)
gk.blk(ax, 4, 6, 28, 20, "a delay\n10 clocks", fc="white", size=11)
gk.blk(ax, 36, 6, 28, 20, "a switch\npad or cell", fc="white", size=11)
gk.blk(ax, 68, 6, 28, 20, "a monitor\nwhich signal", fc="white", size=11)
K.bottom_takeaway(fig, p2, "A setting is a flip-flop whose\noutput is a wire in the logic.", h=0.12, size=13.5)

gk.steps(fig, p3, [
    ("1", "Change a timing on the bench\ninstead of in the next tape-out"),
    ("2", "Let a pad stand in for one\ncomparator, cell by cell"),
    ("3", "Put an internal signal on a pad\nand look at it with a scope"),
    ("4", "Read the chip's state back:\nan ID, the controller, the count"),
    ("5", "Touch nothing: with CFG_EN\nlow it is the normal chip"),
], dy=0.088, size=12)
K.bottom_takeaway(fig, p3, "8 of the %d idle pads become\n64 settings and 32 read-backs." % C["pads_idle"],
                  h=0.12, size=13.5)
K.footnote(fig, "Pad counts are those of the present chip (pad ring, digital block, wired analog macro). "
           "The register is written and was simulated with an earlier version of the digital block.")
K.save(fig, "config_register_slide01_why")
