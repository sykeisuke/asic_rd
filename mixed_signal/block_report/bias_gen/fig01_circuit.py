"""bias_gen_01_circuit -- the generator as drawn in mixed_signal/bias_gen/bias_gen.sch.

Devices and finger counts: mixed_signal/bias_gen/bias_gen.spice (every MOS L 0.9 um,
finger W 4 um). Currents: device Id at typical / 27 C / res_typical / 3.3 V with the
consumer diodes as loads (data/summary.json <- bias_gen/data/op_devices.csv, the
opdev phase of runs/bias-gen/20261222T015024Z). R, C: PDK-model replicas
(op_passives.csv, same run).
"""
import json
import os

import schemdraw.elements as elm

import style
style.set_block(__file__)
from parts import DOT, T, W, nfet, pfet  # noqa: E402
from style import FS, FS_S, FS_T, GREY, INK, ORANGE, PURPLE, save_drawing, sd_config  # noqa: E402

S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "summary.json")))
D, P = S["dev"], S["passives"]
ua = lambda k: "%.2f µA" % D[k]["id_ua"]

sd_config()
from parts import new  # noqa: E402
d = new()
YV, YS = 0.0, -10.0
G = 1.37                                     # gate offset (parts.GATE)

W(d, (-8.6, YV), (13.6, YV))
W(d, (-8.6, YS), (17.8, YS))
T(d, (-8.8, YV), "$V_{DD}$", ha="right", size=FS_S)
T(d, (-8.8, YS), "$V_{SS}$", ha="right", size=FS_S)


def lab(x, y, s, color=INK, ha="left", size=FS_T):
    T(d, (x, y), s, size=size, color=color, ha=ha)


def netlab(x, y, s, ha="right", color=INK):
    T(d, (x, y), s, size=FS_T, color=color, ha=ha)


# ------------------------------------------------ start-up: bleeder, disengage, kick
XS = -6.6
for k in range(4):
    top = -1.6 * k
    pfet(d, XS, top, gate="L", color=GREY)
    gx, gy = XS - G, top - 0.75
    W(d, (gx, gy), (gx, top - 1.55), (XS, top - 1.55), color=GREY)
    if k < 3:
        W(d, (XS, top - 1.5), (XS, top - 1.6), color=GREY)
lab(XS + 0.25, -0.5, "XSB1–4", GREY)
YSU = -6.5
W(d, (XS, -6.3), (XS, -6.9), color=GREY)
DOT(d, (XS, YSU), GREY)
netlab(XS - 0.15, YSU + 0.25, "su", ha="right", color=GREY)
nfet(d, XS, -6.9, gate="L", color=GREY)
W(d, (XS - G, -7.65), (XS - G - 0.35, -7.65), color=GREY)
netlab(XS - G - 0.45, -7.65, "nb", color=GREY)
lab(XS + 0.25, -8.75, "XSU4", GREY)
W(d, (XS, -8.4), (XS, YS), color=GREY)
XK = -3.4
W(d, (XS, YSU), (XK - G, YSU), (XK - G, -8.15), color=GREY)
nfet(d, XK, -7.4, gate="L", color=GREY)
W(d, (XK, -7.4), (XK, -6.9), color=GREY)
netlab(XK, -6.75, "pb", ha="center", color=GREY)
lab(XK + 0.25, -9.25, "XSU5", GREY)
W(d, (XK, -8.9), (XK, YS), color=GREY)
T(d, (-5.0, 1.0), "start-up", size=FS_S, color=GREY, va="bottom")

# ------------------------------------------------ core: NMOS-defined beta multiplier
X1, X2 = 0.0, 3.0
pfet(d, X1, YV, gate="R")
pfet(d, X2, YV, gate="L")
W(d, (X1 + G, -0.75), (X2 - G, -0.75))
DOT(d, (1.5, -0.75))
W(d, (1.5, -0.75), (1.5, -2.2), (X2, -2.2))
DOT(d, (X2, -2.2))
W(d, (X1, -1.5), (X1, -4.0))
W(d, (X2, -1.5), (X2, -4.0))
nfet(d, X1, -4.0, gate="R")
nfet(d, X2, -4.0, gate="L")
W(d, (X1 + G, -4.75), (X2 - G, -4.75))
DOT(d, (1.5, -4.75))
W(d, (X1, -3.4), (1.5, -3.4), (1.5, -4.75))
DOT(d, (X1, -3.4))
W(d, (X1, -5.5), (X1, YS))
netlab(X1 - 0.15, -2.8, "nb")
netlab(X2 + 0.15, -2.8, "pb", ha="left")
lab(X1 - 0.25, -0.5, "XMP1 ×14", ha="right")
lab(X2 + 0.25, -0.5, "XMP2 ×14")
lab(X1 - 0.25, -4.25, "XMN1 ×10", ha="right")
lab(X2 + 0.25, -4.25, "XMN2 ×80")
lab(X1 - 0.25, -1.2, ua("xmp1"), PURPLE, ha="right", size=FS_S)
lab(X2 + 0.25, -1.2, ua("xmp2"), PURPLE, size=FS_S)
# degeneration: 5 ppolyf_u unit strips
d.add(elm.Resistor().at((X2, -5.5)).down().length(4.5))
netlab(X2 + 0.15, -5.75, "ns", ha="left")
T(d, (X2 + 0.55, -7.4), "5 × %.2f kΩ" % (P["XR1"] / 1e3), size=FS_S, ha="left")
T(d, (X2 + 0.55, -8.1), "= %.1f kΩ" % (P["XR_string"] / 1e3), size=FS_S, ha="left")
T(d, (1.5, 1.0), "constant-$g_m$ core", size=FS_S, color=GREY, va="bottom")

# decaps (MIM over the rows)
XC = 6.0
W(d, (X2, -2.2), (XC, -2.2))
d.add(elm.Capacitor().at((XC, YV)).down().length(1.6))
W(d, (XC, -1.6), (XC, -2.2))
DOT(d, (XC, -2.2))
T(d, (XC - 0.45, -0.8), "%.2f pF" % (P["XCP"] * 1e12), size=FS_S, ha="right")
d.add(elm.Capacitor().at((XC, -7.6)).down().length(1.6))
W(d, (XC, -9.2), (XC, YS))
W(d, (XC, -7.6), (XC, -7.2))
netlab(XC, -7.0, "nb", ha="center")
T(d, (XC + 0.45, -8.4), "%.2f pF" % (P["XCN"] * 1e12), size=FS_S, ha="left")

# ------------------------------------------------ sources (gate pb) -> V_DD/2 buffer bias
for x, name, key, col, pin in ((9.4, "XOV ×44", "xov", PURPLE, "ivref"), (12.6, "XOB ×44", "xob", GREY, "not in macro")):
    pfet(d, x, YV, gate="L", color=INK if col == PURPLE else GREY)
    W(d, (x - G, -0.75), (x - G - 0.35, -0.75), color=INK if col == PURPLE else GREY)
    netlab(x - G - 0.45, -0.75, "pb", color=INK if col == PURPLE else GREY)
    W(d, (x, -1.5), (x, -3.3), color=col, arrow="end")
    lab(x + 0.25, -0.5, name, INK if col == PURPLE else GREY)
    lab(x + 0.25, -2.0, ua(key), col, size=FS_S)
    T(d, (x, -3.55), pin, size=FS_S, color=col, va="top")

# ------------------------------------------------ sinks (gate nb) <- comparators, ramp
YK = -7.0
for k, (x, name, key, pin) in enumerate(((8.6, "XOC0", "xoc0", "icmp0"), (10.9, "XOC1", "xoc1", "icmp1"),
                                         (13.2, "XOC2", "xoc2", "icmp2"), (15.5, "XOC3", "xoc3", "icmp3"),
                                         (17.8, "XOR", "xor", "iramp"))):
    nfet(d, x, YK, gate="L")
    W(d, (x - G, YK - 0.75), (x - G - 0.3, YK - 0.75))
    T(d, (x - G - 0.3, YK - 0.45), "nb", size=FS_T, ha="center", va="bottom")
    W(d, (x, YK - 1.5), (x, YS))
    W(d, (x, -4.9), (x, YK), color=PURPLE, arrow="end")
    T(d, (x, -4.7), pin, size=FS_S, color=PURPLE, va="bottom")
    lab(x + 0.2, -5.85, ua(key), PURPLE, size=FS_S)
    lab(x + 0.25, YK - 1.95, name + " ×8")
T(d, (13.2, 1.0), "outputs: one mirror leg per consumer", size=FS_S, color=GREY, va="bottom")

T(d, (4.6, -11.0), "every MOS $L$ = 0.9 µm, finger $W$ = 4 µm; ×n = fingers; currents in purple "
  "(typical, 27 °C, 3.3 V)", size=FS_T, color=GREY, va="top")
save_drawing(d, "bias_gen_01_circuit")
