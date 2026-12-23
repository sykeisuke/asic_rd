"""fig01_circuit -- comparator_d: the 11-device comparator of ADR 0033 (PMOS 5T OTA + three
skewed inverters INV1 strong N / INV2 strong P / INV3 strong N) and its bias diode XREFP;
plate on inp, V_REF on inn. Net names and design currents at the macro bias (data/circuit.json
<- comparator/intent.py MACRO_UA; * = during tracking only; a device with no design current
above 0.1 uA carries no marker). Strong device of each inverter green, weak device grey."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from parts import DOT, PIN, T, W, finish, gate_xy, new, nfet, pfet  # noqa: E402
from style import BLUE, FS, FS_S, GREEN, GREY, INK, ORANGE, PURPLE, save_fig, sd_config  # noqa: E402

C = json.load(open(os.path.join("data", "circuit.json")))
U = C["macro_ua"]
IB = C["macro_i_b_ua"]
TRACK = tuple(C["tracking_only"])


def ua(dev):
    return ("%g µA" % U[dev]) + ("*" if dev in TRACK else "")


sd_config()
fig = plt.figure(figsize=(16.0, 7.0))
ax = fig.add_axes([0, 0, 1, 1])
d = new(ax)

YV, YS = 0.0, -8.4
XREF, XP, XN, XT = -5.6, 0.0, 4.0, 2.0
XI1, XI2, XI3 = 9.0, 12.4, 15.8
YPAIR, YLOAD, YOUT = -2.2, -6.1, -4.75
NET = GREY

W(d, (-7.4, YV), (XI3 + 0.2, YV))
W(d, (-7.4, YS), (XI3 + 0.2, YS))
T(d, (-7.55, YV), "$AV_{DD}$", ha="right", size=FS_S)
T(d, (-7.55, YS), "$AV_{SS}$", ha="right", size=FS_S)

# bias diode XREFP; bias_gen sinks I_CMP from ibias
pfet(d, XREF, YV, gate="R", color=PURPLE)
g = gate_xy(XREF, YV, "R")
W(d, (XREF, YV - 1.5), (XREF, -2.4), (g[0], -2.4), g, color=PURPLE)
DOT(d, g, PURPLE)
DOT(d, (XREF, -2.4), PURPLE)
W(d, (XREF, -2.4), (XREF, -3.4), color=PURPLE, arrow="end")
T(d, (XREF, -3.6), "$I_{CMP}$ = %g µA" % IB, color=PURPLE, va="top", size=FS_S)
W(d, g, gate_xy(XT, YV, "L"), color=PURPLE)
T(d, (-2.0, -0.45), "ibias", size=FS_S, color=PURPLE)

# tail and input pair: plate on inp (left device, drain = mirror diode), V_REF on inn
pfet(d, XT, YV, gate="L")
T(d, (XT + 0.3, -0.75), ua("xtail"), size=FS_S, ha="left", color=PURPLE)
W(d, (XT, YV - 1.5), (XT, YPAIR))
W(d, (XP, YPAIR), (XN, YPAIR))
DOT(d, (XT, YPAIR))
T(d, (XT + 0.15, YPAIR + 0.3), "tail", size=FS_S, color=NET, ha="left", va="bottom")
pfet(d, XP, YPAIR, gate="L", color=BLUE)
pfet(d, XN, YPAIR, gate="R", color=BLUE)
T(d, (XP + 0.3, -3.0), ua("xinp"), size=FS_S, ha="left", color=PURPLE)
T(d, (XN - 0.3, -3.0), ua("xinn"), size=FS_S, ha="right", color=PURPLE)
gp = gate_xy(XP, YPAIR, "L")
W(d, gp, (gp[0] - 0.9, gp[1]), color=BLUE)
PIN(d, (gp[0] - 1.0, gp[1]), BLUE)
T(d, (gp[0] - 1.25, gp[1] + 0.05), "inp = $V_{BOT}$", color=BLUE, ha="right")
gn = gate_xy(XN, YPAIR, "R")
W(d, gn, (gn[0] + 0.9, gn[1]), color=ORANGE)
PIN(d, (gn[0] + 1.0, gn[1]), ORANGE)
T(d, (gn[0] + 1.0, gn[1] + 0.4), "inn = $V_{REF}$", color=ORANGE, va="bottom")

# NMOS mirror
W(d, (XP, YPAIR - 1.5), (XP, YLOAD))
W(d, (XN, YPAIR - 1.5), (XN, YLOAD))
nfet(d, XP, YLOAD, gate="R")
nfet(d, XN, YLOAD, gate="L")
gl, gm = gate_xy(XP, YLOAD, "R"), gate_xy(XN, YLOAD, "L")
W(d, gl, gm)
W(d, (XT, gl[1]), (XT, -5.35), (XP, -5.35))
DOT(d, (XT, gl[1]))
DOT(d, (XP, -5.35))
T(d, (XP - 0.2, -5.0), "left", size=FS_S, color=NET, ha="right")
T(d, (XP - 0.3, -6.85), ua("xloadd"), size=FS_S, ha="right", color=PURPLE)
T(d, (XN + 0.3, -6.85), ua("xloadm"), size=FS_S, ha="left", color=PURPLE)
W(d, (XP, YLOAD - 1.5), (XP, YS))
W(d, (XN, YLOAD - 1.5), (XN, YS))
DOT(d, (XN, YOUT))


def inverter(x, xin, strong, dev_n, dev_p):
    """CMOS inverter at x, input from xin on the YOUT line; strong device green, weak grey."""
    pc, nc = (GREEN, GREY) if strong == "P" else (GREY, GREEN)
    W(d, (xin, YOUT), (x - 1.37, YOUT))
    W(d, (x, YV), (x, -2.2))
    pfet(d, x, -2.2, gate="L", color=pc)
    nfet(d, x, YLOAD, gate="L", color=nc)
    gpp, gnn = gate_xy(x, -2.2, "L"), gate_xy(x, YLOAD, "L")
    W(d, gpp, gnn)
    DOT(d, (gpp[0], YOUT))
    W(d, (x, -3.7), (x, YLOAD))
    W(d, (x, YLOAD - 1.5), (x, YS))
    DOT(d, (x, YOUT))
    for dev, y in ((dev_p, -2.95), (dev_n, -6.85)):
        if U.get(dev, 0) > 0.1:
            T(d, (x + 0.3, y), ua(dev), size=FS_S, ha="left", color=PURPLE)


inverter(XI1, XN, "N", "xinv1n", "xinv1p")
inverter(XI2, XI1, "P", "xinv2n", "xinv2p")
inverter(XI3, XI2, "N", "xinv3n", "xinv3p")
T(d, (XN + 1.6, YOUT + 0.15), "outa", size=FS_S, color=NET, va="bottom")
T(d, (XI1 + 1.0, YOUT + 0.15), "outb", size=FS_S, color=NET, va="bottom")
T(d, (XI2 + 1.0, YOUT + 0.15), "outc", size=FS_S, color=NET, va="bottom")
W(d, (XI3, YOUT), (XI3 + 1.2, YOUT), color=GREEN)
PIN(d, (XI3 + 1.3, YOUT), GREEN)
T(d, (XI3 + 1.3, YOUT - 0.45), "dout", color=GREEN, va="top")

for x, s in ((XT, "PMOS 5T OTA"), (XI1, "INV1 strong N"), (XI2, "INV2 strong P"), (XI3, "INV3 strong N")):
    T(d, (x, YS - 0.4), s, size=FS, color=INK, va="top")
T(d, (XI3 + 1.6, YS - 1.2), "* tracking only", size=FS_S, color=PURPLE, ha="right", va="top")
finish(ax, d)
save_fig(fig, "comparator_01_circuit")
