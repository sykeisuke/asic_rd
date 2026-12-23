"""fig_f01_reset_select -- how ramp reset and ramp select are decided. States and clock counts:
digital/parallel_wilkinson_controller/parallel_wilkinson_controller.v (IDLE .. RETRACK, TR_CYCLES = 6). Test pins:
chip_integration/src/chip_core.sv (bidir_in[26:23] straight to the macro; seven stub pins)."""
import dk

K = dk.K

fig = K.slide("Ramp reset is decided by a count; ramp select by nothing")
p1 = K.panel(fig, 0.025, 0.455, 1, "Ramp reset: set by a count of clock periods")
p2 = K.panel(fig, 0.470, 0.975, 2, "Ramp select: a pad, and nothing behind it")
K.arrow(fig, 0.4625)

HI = ("high", {"weight": "bold", "color": K.GD})
LO = ("low", {"weight": "bold", "color": K.PAIR})
B = {"weight": "bold"}
y = K.table(fig, p1.xl, p1.xr, p1.yc + 0.015, [
    [("Idle", B), HI, HI, "start pad is high"],
    [("Sample", B), LO, HI, "4 periods: one cell each"],
    [("Wait", B), LO, HI, "6 periods"],
    [("Convert", B), LO, ("low: runs", {"weight": "bold", "color": K.PAIR}), "all 4 codes stored,\nor counter at 255"],
    [("Drain", B), LO, HI, "1 period, only after 255"],
    [("Retrack", B), LO, HI, "1 period; acquire then rises"],
], cols=[(0.0, "left"), (0.20, "left"), (0.36, "left"), (0.58, "left")], dy=0.051, size=11.5,
    header=["STATE", "ACQUIRE", "RAMP RESET", "LEAVES WHEN"])
y = dk.steps(fig, p1, [
    ("1", "Ramp reset is the output of one flip-flop on the\nrising clock edge. Only the state machine sets it."),
    ("2", "It drops once, 10 periods after acquire falls, on the\nsame edge that starts the counter from 0."),
    ("3", "It rises one period after the fourth code is stored,\nor 256 periods after it dropped."),
], y=y - 0.010, dy=0.060, size=11.5, num_w=0.06)
K.bottom_takeaway(fig, p1, "No setting can move it: only start, chip reset, the clock\ncount and the four decisions.", h=0.085, size=13)

# panel 2: drawing
ax = dk.canvas(fig, p2.xl, 0.455, p2.xr, 0.775, w=100, h=50)
W = "white"
dk.blk(ax, 0, 34, 16, 9, "ramp select\npad", fc=W, size=9.5)
dk.blk(ax, 0, 6, 16, 9, "external\nramp pad", fc=W, size=9.5)
dk.blk(ax, 24, 22, 16, 12, "digital part\n(controller)", fc=W, size=9.5)
dk.lab(ax, 32, 18.5, "does not drive it", size=9.5, color=K.MUTED)
dk.blk(ax, 52, 0, 48, 49, "", fc=W, lw=1.8)
dk.lab(ax, 76, 45, "analog macro", size=10.5, weight="bold", color=K.GD)
dk.line(ax, [(16, 38.5), (58, 38.5)], color=K.RED, lw=1.5)
dk.line(ax, [(16, 10.5), (58, 10.5)], color=K.RED, lw=1.5)
for yy in (38.5, 10.5):
    ax.plot([58], [yy], marker="x", ms=9, mew=2.2, color=K.RED)
    dk.lab(ax, 60.5, yy - 4.0, "ends here", size=9.5, color=K.RED, ha="left", weight="bold")
dk.blk(ax, 62, 19, 15, 10, "internal\nramp", size=9.5)
dk.blk(ax, 86, 15, 12, 18, "4 cells", size=9.5)
dk.arr(ax, (77, 24), (86, 24), color=K.GD, lw=2.0)
dk.lab(ax, 81.5, 27.5, "always", size=9.5, color=K.GD, weight="bold")

R = {"color": K.RED, "weight": "bold"}
K.table(fig, p2.xl, p2.xr, 0.438, [
    ["Ramp select", "pad IO23", "choose internal / external ramp", ("no switch", R)],
    ["Monitor select, 2 bits", "pads IO24, IO25", "choose what the monitor shows", ("no selector", R)],
    ["Comparator enable", "pad IO26", "switch on a spare comparator", ("no comparator", R)],
    ["External ramp", "analog pad", "feed a ramp from the board", ("no switch", R)],
    ["Monitor", "analog pad", "see the ramp or a reference", ("no buffer", R)],
    ["Comparator output", "analog pad", "see the spare comparator", ("no comparator", R)],
], cols=[(0.0, "left"), (0.27, "left"), (0.47, "left"), (1.0, "right")], dy=0.039, size=10.8,
    header=["PIN OF THE MACRO", "COMES FROM", "MEANT TO", "BEHIND IT"])
K.bottom_takeaway(fig, p2, "Ramp select is not decided at all: the internal ramp is always used.", h=0.06, size=13)
K.footnote(fig, "Seven test pins of the analog macro are wired to pads and each ends on a few micrometres of metal inside the macro. "
           "The four digital pads have no pull-down.")
dk.save(fig, "f01", "reset_select")
