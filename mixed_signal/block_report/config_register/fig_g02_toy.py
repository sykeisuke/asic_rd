"""fig_g02_toy -- slide 2: a 4-bit register worked by hand (an illustration of the method;
the chip's chain is 96 bits and behaves the same: config_register.v). The table is computed
with the chain's own rule: shift toward bit 0, the new bit enters at the top, bit 0 sent first."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402

N = 4
WORD = 0b0101
fig = K.slide("A 4-bit example: how a word gets into the chip")
p1 = K.panel(fig, 0.025, 0.375, 1, "Two rows of flip-flops")
p2 = K.panel(fig, 0.390, 0.700, 2, "Send 0101, one bit per clock")
p3 = K.panel(fig, 0.715, 0.975, 3, "Three rules")
K.arrow(fig, 0.3825)
K.arrow(fig, 0.7075)

ax = gk.canvas(fig, p1.xl, 0.235, p1.xr, 0.765)
gk.lab(ax, 50, 96, "shift chain (clocked by SCK)", size=11.5, weight="bold")
for k in range(N):
    x = 16 + 18 * k
    gk.blk(ax, x, 72, 14, 14, "bit %d" % (N - 1 - k), size=11)
    if k:
        gk.arr(ax, (x - 4, 79), (x, 79))
    gk.arr(ax, (x + 7, 72), (x + 7, 54), color=K.PAIR)
    gk.blk(ax, x, 40, 14, 14, "bit %d" % (N - 1 - k), fc="white", size=11)
    gk.arr(ax, (x + 7, 40), (x + 7, 26), color=K.GD)
gk.arr(ax, (2, 79), (16, 79))
gk.lab(ax, 2, 84, "SDI", ha="left", size=11.5)
gk.arr(ax, (84, 79), (98, 79))
gk.lab(ax, 98, 84, "SDO", ha="right", size=11.5)
gk.lab(ax, 91, 63, "LOAD", color=K.PAIR, weight="bold", size=11.5)
gk.lab(ax, 3, 47, "active\nregister", ha="left", size=10.5, color=K.MUTED)
gk.lab(ax, 52, 20, "to the logic", size=12, weight="bold", color=K.GD)
gk.lab(ax, 50, 10, "The chain is a queue: each clock moves every\nbit one place to the right and takes one new\nbit from SDI on the left.",
       size=11, color=K.MUTED)
K.bottom_takeaway(fig, p1, "The top row moves the bits.\nThe bottom row is what the chip uses.", h=0.12, size=13.5)

# the table, by the rule of config_register.v
chain, active = 0, 0
rows = [[("start", {"color": K.MUTED}), "", "0000", "0000"]]
for n in range(N):
    b = (WORD >> n) & 1
    chain = (b << (N - 1)) | (chain >> 1)
    rows.append(["clock %d" % (n + 1), "%d" % b, format(chain, "04b"), format(active, "04b")])
active = chain
G = {"weight": "bold", "color": K.GD}
rows.append([("LOAD", {"weight": "bold", "color": K.PAIR}), "", format(chain, "04b"), (format(active, "04b"), G)])
assert chain == WORD
K.table(fig, p2.xl, p2.xr, p2.yc, rows,
        cols=[(0.0, "left"), (0.42, "center"), (0.68, "center"), (0.92, "center")], dy=0.058, size=13,
        header=["", "SDI", "chain", "active"])
K.txt(fig, p2.xl, 0.335, "Bit 0 goes first. After 4 clocks the chain\nholds the word; the chip still uses 0000.\n"
      "One clock with LOAD high copies it down.", size=12, color=K.MUTED)
K.bottom_takeaway(fig, p2, "4 clocks to shift, 1 to load.\nThe chip changes in one step.", h=0.12, size=13.5)

gk.steps(fig, p3, [
    ("1", "Shifting changes nothing\nin the chip"),
    ("2", "LOAD copies the whole\nword at one clock edge"),
    ("3", "CAP copies the active\nword back into the chain,\nto shift out and check"),
], dy=0.105, size=12.5, num_w=0.10)
K.bottom_takeaway(fig, p3, "Our chip: the same, with\n96 flip-flops instead of 4.", h=0.12, size=13.5)
K.footnote(fig, "Illustration of the method with 4 bits. The chip's chain is 96 bits: 64 settings that can be written "
           "and 32 status bits that can only be read.")
K.save(fig, "config_register_slide02_toy")
