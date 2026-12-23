"""fig_f02_test_access -- the mandatory test access (docs/PROTOTYPE_SPECIFICATION.md 7.3; the ramp item is split in two)
against the chip: chip_integration/src/chip_core.sv (pads, test_mode, outputs), chip_top.sv (avdd_pad)."""
import dk

K = dk.K

fig = K.slide("Five of nine required test features are not built")
p = K.panel(fig, 0.025, 0.975, "", "The specification's mandatory test access, item by item")

H = {"weight": "bold"}
NO = ("MISSING", {"weight": "bold", "color": K.RED})
PART = ("PARTLY", {"weight": "bold", "color": dk.AMBER})
YES = ("PRESENT", {"weight": "bold", "color": K.GD})
rows = [
    [("See one storage node through a buffer", H), "monitor pad is wired to a macro pin with nothing behind it", NO],
    [("Feed an external ramp", H), "pad wired to a macro pin that ends on metal; no switch to choose it", NO],
    [("See the internal ramp through a buffer", H), "the same monitor pad: no selector, no buffer", NO],
    [("Run one comparator on its own and see its output", H), "enable pad and output pad end on metal; no spare comparator.\nThe four cells' latched decisions are visible on four pads", NO],
    [("A replica transistor / capacitor to characterise", H), "none", NO],
    [("Clock input, divided-clock and status monitor", H), "clock pad; busy, done, four no-decision flags, acquire and ramp reset\non pads; no divided clock", PART],
    [("Digital test mode that does not need the analog part", H), "test-mode pad: all four captures follow the external-compare pad,\nthrough two flip-flops", YES],
    [("Access to all captured codes", H), "32-bit serial read-out of the four 8-bit codes", YES],
    [("Analog, digital and I/O supply currents measurable apart", H), "analog supply on its own pad, isolated from the core supply; core and\nI/O supplies on their own pads; grounds are common (as built, not measured)", YES],
]
y = K.table(fig, p.xl, p.xr, p.yc + 0.024, rows, cols=[(0.0, "left"), (0.385, "left"), (0.915, "left")],
            dy=0.052, size=11.3, header=["REQUIRED", "IN THE CHIP TODAY", "STATUS"])
xm = 0.50
K.section(fig, p.xl, y - 0.012, "effect if left")
dk.para(fig, p.xl, y - 0.038, "The conversion itself is not affected. But if a returned chip gives wrong codes,\nthe fault cannot be narrowed to the ramp, a reference or a comparator.", size=11.5)
K.section(fig, xm, y - 0.012, "what to do")
dk.para(fig, xm, y - 0.038, "New circuits in the analog macro (ramp switch pair, monitor selector + buffer, a fifth\ncomparator, a replica), then its simulation, layout and checks again. A design decision.", size=11.5)
K.takeaway(fig, p.xl, p.y0 + 0.012, p.xr, p.y0 + 0.072,
           "The digital test features are in the chip. The analog ones are, at most, a pad and a wire that stop inside the macro.", size=13)
K.footnote(fig, "The specification ranks test access above extra depth or resolution: a silicon failure that can be isolated still counts as a successful first tape-out.")
dk.save(fig, "f02", "test_access")
