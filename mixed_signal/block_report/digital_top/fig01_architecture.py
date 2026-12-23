"""fig01 -- the digital top: blocks, and how one decision is captured.
From digital/asic_digital_top/asic_digital_top.v, serial_readout.v and parallel_wilkinson_controller.v."""
import style

style.set_block(__file__)
import dg  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from dg import box, dot, flop, pin, text, wire  # noqa: E402
from style import BLUE, FILL_BLUE, FILL_GREEN, FILL_ORANGE, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE  # noqa: E402

fig, ax = dg.canvas(14, 8.0, (-5.0, 29.4), (-0.4, 13.8))
box(ax, 2.0, 1.6, 14.6, 12.6, color=GREY, ls="--", lw=1.2, fill="none", z=0)
text(ax, 2.3, 12.4, "controller", size=FS_S, color=GREY, ha="left", va="top")
box(ax, 3.0, 8.4, 9.0, 11.6, fill=FILL_GREEN, color=GREEN)
text(ax, 6.0, 10.7, "state machine", size=FS, color=GREEN)
text(ax, 6.0, 9.4, "6 states", size=FS_S)
box(ax, 3.0, 5.4, 7.2, 7.2, fill=FILL_GREEN, color=GREEN)
text(ax, 5.1, 6.3, "8-bit counter", size=FS_S)
wire(ax, (5.1, 8.4), (5.1, 7.2), color=GREEN, arrow=True)
for k in (3, 2, 1):
    o = 0.2 * k
    box(ax, 9.0 + o, 2.4 + o, 13.6 + o, 7.2 + o, color=GREY, fill="white", lw=1.0, z=0.5 + 0.1 * (3 - k))
box(ax, 9.0, 2.4, 13.6, 7.2, color=BLUE, fill=FILL_BLUE, lw=1.4, z=1)
text(ax, 11.3, 6.5, "cell $i$  (×4)", size=FS_S, color=BLUE)
text(ax, 11.3, 5.2, "code, 8 bits", size=FS_S)
text(ax, 11.3, 4.3, "captured", size=FS_S)
text(ax, 11.3, 3.3, "timeout", size=FS_S)
wire(ax, (7.2, 6.3), (9.0, 6.3), color=GREEN, lw=2.4, arrow=True)
wire(ax, (10.6, 7.8), (10.6, 9.0), (9.0, 9.0), color=GREEN, arrow=True)
text(ax, 10.8, 8.4, "all captured", size=FS_T, color=GREEN, ha="left")
box(ax, 16.6, 2.4, 21.2, 6.4, fill=FILL_GREEN, color=GREEN)
text(ax, 18.9, 5.5, "serial readout", size=FS_S, color=GREEN)
text(ax, 18.9, 4.4, "32-bit shift", size=FS_S)
text(ax, 18.9, 3.6, "register", size=FS_S)
wire(ax, (13.6, 4.4), (16.6, 4.4), color=GREEN, lw=2.4, arrow=True)
text(ax, 15.7, 4.65, "32", size=FS_T, color=GREEN, va="bottom")
XL, XR = -0.6, 22.6


def lpin(y, name, to, color=INK):
    pin(ax, XL, y, color)
    text(ax, XL - 0.35, y, name, size=FS_S, color=color, ha="right")
    wire(ax, (XL + 0.12, y), *to, color=color, arrow=True)


def rpin(y, name, frm, color=INK):
    pin(ax, XR, y, color)
    text(ax, XR + 0.35, y, name, size=FS_S, color=color, ha="left")
    wire(ax, *frm, (XR - 0.12, y), color=color, arrow=True)


lpin(11.0, "clk", [(3.0, 11.0)], GREEN)
lpin(10.0, "rst_n", [(3.0, 10.0)])
lpin(9.0, "start", [(3.0, 9.0)])
lpin(3.6, "q[3:0]", [(9.0, 3.6)], BLUE)
lpin(0.4, "shift_en", [(18.9, 0.4), (18.9, 2.4)])
dot(ax, 1.2, 11.0, GREEN)
rpin(13.2, "cnt_clk", [(1.2, 11.0), (1.2, 13.2)], GREEN)
rpin(11.3, "acq", [(9.0, 11.3)], ORANGE)
rpin(10.6, "ramp_rst", [(9.0, 10.6)], ORANGE)
rpin(9.8, "conversion_busy", [(9.0, 9.8)])
rpin(7.7, "conversion_done", [(9.0, 9.4), (15.6, 9.4), (15.6, 7.7)])
dot(ax, 18.9, 7.7)
wire(ax, (18.9, 7.7), (18.9, 6.4), arrow=True)
text(ax, 19.1, 7.1, "load", size=FS_T, ha="left")
rpin(5.4, "serial_data", [(21.2, 5.4)], GREEN)
rpin(4.0, "data_ready", [(21.2, 4.0)], GREEN)
rpin(1.2, "conversion_timeout[3:0]", [(11.3, 2.4), (11.3, 1.2)])
dg.save(fig, "digital_01_architecture")

# ---------------------------------------------------------------- one decision, from the comparator to the code
fig, ax = dg.canvas(13, 5.2, (-3.2, 25.6), (-1.6, 8.6))
box(ax, -3.0, -1.4, 6.9, 8.4, color=ORANGE, fill=FILL_ORANGE, lw=1.0, z=0)
box(ax, 7.9, -1.4, 25.4, 8.4, color=GREEN, fill=FILL_GREEN, lw=1.0, z=0)
text(ax, 1.9, 7.7, "analog macro, cell $i$", size=FS, color=ORANGE)
text(ax, 16.6, 7.7, "digital block", size=FS, color=GREEN)
ax.add_patch(plt.Polygon([(-2.0, 3.4), (-2.0, 6.0), (0.6, 4.7)], closed=True, fc="white", ec=ORANGE, lw=1.4, zorder=4))
text(ax, -0.9, 3.0, "comparator", size=FS_S, color=ORANGE, va="top")
f1 = flop(ax, 3.2, 3.0, w=2.2, h=2.4, color=ORANGE, neg=True, size=FS_S)
wire(ax, (0.6, 4.7), (1.8, 4.7), (1.8, f1["d"][1]), f1["d"], color=ORANGE, arrow=True)
text(ax, 4.3, 6.1, "latch", size=FS_S, color=ORANGE)
box(ax, 13.0, 3.9, 17.4, 6.4, color=GREEN, fill="white")
text(ax, 15.2, 5.6, "q low for the", size=FS_S)
text(ax, 15.2, 4.7, "first time?", size=FS_S)
wire(ax, f1["q"], (13.0, 5.0), color=BLUE, lw=2.0, arrow=True)
text(ax, 10.5, 5.2, "q[$i$]", size=FS, color=BLUE, va="bottom")
box(ax, 20.0, 3.4, 24.6, 6.4, color=GREEN, fill="white")
text(ax, 22.3, 5.5, "code[$i$]", size=FS_S)
text(ax, 22.3, 4.3, "flip-flops", size=FS_S, color=GREY)
wire(ax, (17.4, 5.0), (20.0, 5.0), color=GREEN, arrow=True)
text(ax, 18.7, 5.2, "store", size=FS_S, color=GREEN, va="bottom")
box(ax, 13.0, 0.9, 17.4, 2.5, "counter", color=GREEN, fill="white", size=FS_S)
wire(ax, (17.4, 1.7), (21.4, 1.7), (21.4, 3.4), color=GREEN, lw=2.4, arrow=True)
wire(ax, (23.8, -0.6), (2.4, -0.6), (2.4, f1["clk"][1]), f1["clk"], arrow=True)
dot(ax, 15.2, -0.6)
wire(ax, (15.2, -0.6), (15.2, 0.9), arrow=True)
wire(ax, (15.2, -0.6), (23.8, -0.6), (23.8, 3.4), arrow=True)
text(ax, 8.2, -0.45, "20 MHz clock", size=FS_S, ha="left", va="bottom")
text(ax, 2.6, 1.4, "falling edge", size=FS_S, ha="left", color=ORANGE)
text(ax, 23.6, 0.9, "rising\nedge", size=FS_S, ha="right", color=GREEN)
dg.save(fig, "digital_01b_capture")
