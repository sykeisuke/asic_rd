"""latch_01_circuit -- the clocked latch in the cell: the comparator's dout into one
gf180mcu_as_sc_mcu7t3v3__dfxtn_2 (negative-edge D flip-flop, the library's only one), clocked
by the 20 MHz count clock, q into the 50 fF of the Gray capture (its capture clock).

Sources: mixed_signal/latch/latch.spice (XFF ... dfxtn_2, VNW = vdd, VPW = vss), SPEC.md
(q load 50 fF [U]), ADR 0019. Grey: outside the block.
"""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from parts import BLOCK, DOT, GND, PIN, T, W, cap_v, comparator, dff, finish, new  # noqa: E402
from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE, save_fig, sd_config  # noqa: E402

sd_config()
fig = plt.figure(figsize=(13, 4.6))
ax = fig.add_axes([0, 0, 1, 1])
d = new(ax)

# comparator (outside the block)
c = comparator(d, (0, 0), color=GREY)
# the 11-device comparator (ADR 0033): V_REF on inn (-), the sensed plate on inp (+); dout falls at the decision
T(d, (c.in1.x - 0.25, c.in1.y), "$V_{REF}$", ha="right", size=FS_S, color=GREY)
T(d, (c.in2.x - 0.25, c.in2.y), "bot", ha="right", size=FS_S, color=GREY)
T(d, (c.center.x - 0.2, c.center.y - 1.3), "comparator", size=FS_S, color=GREY, va="top")
yd = c.out.y

# the latch
X0, Y0, WF, HF = 4.4, yd - 0.72 * 2.2, 2.4, 2.2
f = dff(d, (X0, Y0), w=WF, h=HF, neg=True, color=BLUE, size=FS_S)
W(d, c.out, f["d"], color=INK)
T(d, ((c.out.x + f["d"][0]) / 2, yd + 0.15), "dout", va="bottom", size=FS_S)
T(d, (X0 + WF / 2, Y0 + HF + 0.15), "dfxtn_2", va="bottom", size=FS_S, color=BLUE)
T(d, (X0 + WF / 2, Y0 - 0.25), "DVDD", va="top", size=FS_T, color=GREY)

# count clock into the clock pin (bubble: falling edge)
xc = X0 - 1.6
yc = f["clk"][1]
W(d, (xc, yc - 1.4), (xc, yc), f["clk"], color=GREEN)
PIN(d, (xc, yc - 1.5), GREEN)
T(d, (xc, yc - 1.75), "clk  20 MHz count clock", va="top", size=FS_S, color=GREEN)

# q into the capture load
xq = f["q"][0] + 1.8
W(d, f["q"], (xq, f["q"][1]))
DOT(d, (xq, f["q"][1]))
T(d, ((f["q"][0] + xq) / 2, f["q"][1] + 0.15), "q", va="bottom", size=FS_S)
end = cap_v(d, (xq, f["q"][1]), length=1.3, label="$C_Q$ 50 fF", size=FS_S)
GND(d, end)
xg = xq + 1.6
W(d, (xq, f["q"][1]), (xg, f["q"][1]))
BLOCK(d, xg, f["q"][1] - 0.9, xg + 3.2, f["q"][1] + 0.9, None, color=GREY, fill="white")
T(d, (xg + 1.6, f["q"][1] + 0.3), "Gray capture", size=FS_S, color=GREY)
T(d, (xg + 1.6, f["q"][1] - 0.3), "(capture clock)", size=FS_T, color=GREY)
finish(ax, d)
save_fig(fig, "latch_01_circuit")
