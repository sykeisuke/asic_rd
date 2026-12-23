"""sample_seq_05_clkgen -- one seq_clkgen, gate level: B. Murmann's EE628 template_clkgen
(input inverters, cross-coupled NAND pair, four-inverter chains, early phases) with one
delay stage D = seq_dly (4 x inv_2, ADR 0031) added in three paths (blue).

Source: mixed_signal/sample_seq/sample_seq.spice, .subckt seq_clkgen (gate for gate, net
names as in the deck); drawing arrangement after seq_clkgen.sch (two rows, b1 / b2
crossed between them). Mapping: p1e = S2 (slides S0'), p1 = S0, p2e = S1.
"""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import schemdraw.elements as elm  # noqa: E402
from schemdraw.segments import Segment, SegmentArc, SegmentCircle  # noqa: E402

from parts import BLOCK, DOT, PIN, T, W, finish, new  # noqa: E402
from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, LW, save_fig, sd_config  # noqa: E402

sd_config()
fig = plt.figure(figsize=(17, 6.4))
ax = fig.add_axes([0, 0, 1, 1])
d = new(ax)
GAP = 1.0                     # wire between gates
Y1, Y2 = 0.0, -4.4
R = 0.09                      # bubble


def inv(x, y, cell="inv_4", color=INK):
    """Inverter with its input at (x, y); returns the output point."""
    e = elm.Element()
    e.segments.append(Segment([(0, 0.32), (0.62, 0), (0, -0.32), (0, 0.32)]))
    e.segments.append(SegmentCircle((0.62 + R, 0), R))
    d.add(e.at((x, y)).theta(0).color(color))
    T(d, (x + 0.35, y + 0.42), cell, size=FS_T, color=GREY, va="bottom")
    return (x + 0.62 + 2 * R, y)


def nand(x, y, top_label=True):
    """2-input NAND with its inputs at (x, y + 0.25) and (x, y - 0.25); returns the output."""
    e = elm.Element()
    e.segments.append(Segment([(0.45, 0.45), (0, 0.45), (0, -0.45), (0.45, -0.45)]))
    e.segments.append(SegmentArc((0.45, 0), 0.9, 0.9, theta1=-90, theta2=90))
    e.segments.append(SegmentCircle((0.9 + R, 0), R))
    d.add(e.at((x, y)).theta(0))
    T(d, (x + 0.45, y + 0.55), "nand2_2", size=FS_T, color=GREY, va="bottom")
    return (x + 0.9 + 2 * R, y)


def dly(x, y):
    """seq_dly box, input at (x, y); returns output point."""
    w, h = 1.6, 0.8
    BLOCK(d, x, y - h / 2, x + w, y + h / 2, "D", color=BLUE, size=FS_S)
    T(d, (x + w / 2, y + h / 2 + 0.1), "4 × inv_2", size=FS_T, color=GREY, va="bottom")
    return (x + w, y)


def lab(x, y, s, color=INK, ha="center", dy=0.12):
    T(d, (x, y + dy), s, size=FS_T, color=color, ha=ha, va="bottom")


def chain(p, n, first_label=None):
    for k in range(n):
        q = inv(p[0] + GAP, p[1])
        W(d, p, (p[0] + GAP, p[1]))
        if k == 0 and first_label:
            lab(p[0] + GAP / 2, p[1], first_label)
        p = q
    return p


# ---------------- phase-1 row
xin = -2.0
PIN(d, (xin, Y1), GREEN)
T(d, (xin - 0.35, Y1), "clkin = $t_k$", ha="right", color=GREEN)
W(d, (xin + 0.11, Y1), (-1.0, Y1), color=GREEN)
p = inv(-1.0, Y1, "inv_2")
x_clkinb = p[0] + GAP * 0.35
W(d, p, (p[0] + 1.6, Y1))
lab(x_clkinb + 0.08, Y1, "clkinb", ha="left")
p = inv(p[0] + 1.6, Y1, "inv_2")
xn1 = p[0] + GAP + 0.4
W(d, p, (xn1, Y1))
lab((p[0] + xn1) / 2, Y1, "clkinbb")
p = nand(xn1, Y1 - 0.25)                                   # in1 (A) = clkinbb top, in2 (B) = b2 bottom
p = chain(p, 4, "n1")
a1 = (p[0] + GAP * 0.3, p[1])
lab(a1[0] + 0.1, p[1], "a1", ha="left")
W(d, p, (p[0] + GAP, p[1]))
p = inv(p[0] + GAP, p[1])
p1e = (p[0] + GAP * 0.3, p[1])
lab(p1e[0] + 0.1, p[1], "p1e", ha="left", color=BLUE)
W(d, p, (p[0] + GAP, p[1]))
p = dly(p[0] + GAP, p[1])
W(d, p, (p[0] + GAP, p[1]))
lab(p[0] + GAP / 2, p[1], "x1")
p = inv(p[0] + GAP, p[1])
b1 = (p[0] + GAP * 0.3, p[1])
xn3 = p[0] + GAP + 0.4
W(d, p, (xn3, p[1]))
lab(b1[0] + 0.1, p[1], "b1", ha="left", dy=-0.45)
p = nand(xn3, Y1)                                   # in1 (A) = a1 top, in2 (B) = b1 bottom
p = chain(p, 1, "y1")
W(d, p, (p[0] + GAP, p[1]))
p = inv(p[0] + GAP, p[1], "inv_8")
XOUT = p[0] + 1.3
W(d, p, (XOUT, p[1]))
PIN(d, (XOUT + 0.11, p[1]))
T(d, (XOUT + 0.35, p[1]), "p1 = $S_{0,k}$", ha="left")
ya1, yp1e = Y1 + 1.4, Y1 + 2.1
W(d, a1, (a1[0], ya1), (xn3 - 0.5, ya1), (xn3 - 0.5, Y1 + 0.25), (xn3, Y1 + 0.25))
DOT(d, a1)
W(d, p1e, (p1e[0], yp1e), (XOUT, yp1e), color=BLUE)
DOT(d, p1e, BLUE)
PIN(d, (XOUT + 0.11, yp1e), BLUE)
T(d, (XOUT + 0.35, yp1e), "p1e = $S_{0,k}$′", ha="left", color=BLUE)

# ---------------- phase-2 row
xn2 = xn1
W(d, (x_clkinb, Y1), (x_clkinb, Y2 - 0.25), (xn2, Y2 - 0.25))   # A = clkinb bottom
DOT(d, (x_clkinb, Y1))
p = nand(xn2, Y2)                                   # B = b1 top
W(d, p, (p[0] + GAP, p[1]))
lab(p[0] + GAP / 2, p[1], "n2")
p = dly(p[0] + GAP, p[1])
p = chain(p, 4, "n2d")
lab(p[0] + GAP / 2, p[1], "a2")
W(d, p, (p[0] + GAP, p[1]))
p = inv(p[0] + GAP, p[1])
p2e = (p[0] + GAP * 0.3, p[1])
lab(p2e[0] + 0.1, p[1], "p2e", ha="left")
W(d, p, (p[0] + GAP, p[1]))
p = dly(p[0] + GAP, p[1])
W(d, p, (p[0] + GAP, p[1]))
lab(p[0] + GAP / 2, p[1], "x2")
p = inv(p[0] + GAP, p[1])
xb2 = p[0] + GAP * 0.7
W(d, p, (xb2, p[1]))
lab(xb2 - 0.1, p[1], "b2", ha="right")
ys1 = Y2 - 1.4
W(d, p2e, (p2e[0], ys1), (XOUT, ys1))
DOT(d, p2e)
PIN(d, (XOUT + 0.11, ys1))
T(d, (XOUT + 0.35, ys1), "p2e = $S_{1,k}$", ha="left")

# ---------------- cross-coupling: b1 -> N2 (B, top), b2 -> N1 (B, bottom)
yc1, yc2 = Y1 - 1.7, Y1 - 2.6
W(d, b1, (b1[0], yc1), (xn2 - 0.7, yc1), (xn2 - 0.7, Y2 + 0.25), (xn2, Y2 + 0.25))
DOT(d, b1)
W(d, (xb2, Y2), (xb2, yc2), (xn1 - 0.35, yc2), (xn1 - 0.35, Y1 - 0.5), (xn1, Y1 - 0.5))

finish(ax, d)
save_fig(fig, "sample_seq_05_clkgen")
