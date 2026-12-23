"""fig05 -- how the pads, the digital block and the analog macro are wired in chip_integration/src/chip_core.sv."""
import style

style.set_block(__file__)
import dg  # noqa: E402
from dg import box, dot, flop, gate, text, wire  # noqa: E402
from style import BLUE, FILL_GREEN, FILL_ORANGE, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE  # noqa: E402

fig, ax = dg.canvas(13, 7.6, (-0.4, 26.4), (-0.4, 15.4))
box(ax, 12.0, 8.2, 20.0, 15.0, color=GREEN, fill=FILL_GREEN)
text(ax, 16.0, 14.3, "digital block", size=FS, color=GREEN)
box(ax, 12.0, 0.2, 20.0, 5.0, color=ORANGE, fill=FILL_ORANGE)
text(ax, 16.0, 2.0, "analog macro", size=FS, color=ORANGE)
text(ax, 16.0, 1.0, "sequencer, 4 cells, ramp", size=FS_S)


def pad(x0, y, name, col, w=3.6):
    box(ax, x0, y - 0.42, x0 + w, y + 0.42, name, color=col, size=FS_S, lw=1.2, tcolor=INK)


for n, y, port in (("CLK", 13.6, "clk"), ("RST_N", 12.6, "rst_n"), ("start", 11.6, "start"), ("shift_en", 10.6, "shift_en")):
    pad(0, y, n, GREEN)
    wire(ax, (3.6, y), (12.0, y), color=GREEN if n == "CLK" else INK, arrow=True)
    text(ax, 12.2, y, port, size=FS_S, ha="left")
# q path with the test multiplexer
pad(0, 8.0, "test_mode", GREEN)
pad(0, 6.6, "ext_compare", GREEN)
f1 = flop(ax, 5.0, 5.2, w=1.5, h=1.8, color=GREEN, size=FS_T)
f2 = flop(ax, 7.4, 5.2, w=1.5, h=1.8, color=GREEN, neg=True, size=FS_T)
wire(ax, (3.6, 6.6), f1["d"], color=GREEN, arrow=True)
wire(ax, f1["q"], f2["d"], color=GREEN, arrow=True)
g = gate(ax, 9.7, 6.35, kind="mux", w=0.9, h=1.3, color=BLUE)
wire(ax, f2["q"], (9.7, 6.6), color=GREEN)
text(ax, 9.95, 6.68, "1", size=FS_T, color=BLUE)
text(ax, 9.95, 6.02, "0", size=FS_T, color=BLUE)
wire(ax, (3.6, 8.0), (10.15, 8.0), (10.15, 7.0), color=GREEN, arrow=True)
wire(ax, g["out"], (11.2, 6.35), (11.2, 9.2), (12.0, 9.2), color=BLUE, lw=2.2, arrow=True)
text(ax, 12.2, 9.2, "q[3:0]", size=FS_S, ha="left", color=BLUE)
wire(ax, (13.0, 5.0), (13.0, 5.9), (11.6, 5.9), (11.6, 4.6), (9.2, 4.6), (9.2, 6.02), (9.7, 6.02), color=BLUE, lw=2.2)
text(ax, 13.0, 4.8, "q0..q3", size=FS_S, color=BLUE, va="top")
# digital -> macro
for x, n in ((15.0, "cnt_clk"), (16.9, "acq"), (18.8, "ramp_rst")):
    col = GREEN if n == "cnt_clk" else ORANGE
    wire(ax, (x, 8.2), (x, 5.0), color=col, lw=1.8, arrow=True)
    text(ax, x, 8.4, n, size=FS_S, color=col, va="bottom")
# outputs
for n, y in (("serial_data", 14.2), ("data_ready", 13.2), ("busy, done", 12.2), ("timeout ×4", 11.2)):
    pad(22.4, y, n, BLUE)
    wire(ax, (20.0, y), (22.4, y), arrow=True)
dot(ax, 16.9, 7.0, ORANGE)
dot(ax, 18.8, 6.2, ORANGE)
pad(22.4, 7.0, "acq", BLUE)
pad(22.4, 6.0, "ramp_rst", BLUE)
wire(ax, (16.9, 7.0), (22.4, 7.0), color=ORANGE, arrow=True)
wire(ax, (18.8, 6.2), (22.4, 6.2), color=ORANGE, arrow=True)
pad(22.4, 9.2, "q ×4", BLUE)
dot(ax, 11.2, 7.5, BLUE)
wire(ax, (11.2, 7.5), (21.2, 7.5), (21.2, 9.2), (22.4, 9.2), color=BLUE, arrow=True)
# analog
pad(0, 1.6, "VIN", ORANGE)
wire(ax, (3.6, 1.6), (12.0, 1.6), color=ORANGE, lw=1.8, arrow=True)
pad(22.4, 2.6, "3 analog", GREY)
pad(22.4, 1.4, "4 selects", GREY)
wire(ax, (22.4, 2.6), (20.0, 2.6), color=GREY, ls="--")
wire(ax, (22.4, 1.4), (20.0, 1.4), color=GREY, ls="--")
text(ax, 24.2, 0.5, "test access: not built", size=FS_T, color="#9A6A00")
dg.save(fig, "digital_05_connect")
