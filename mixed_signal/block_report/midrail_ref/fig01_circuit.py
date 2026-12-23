"""midref_01_circuit -- midref_div + one midref_buf (class-AB flipped-voltage follower), the
one V_DD/2 output V_REF (S0' level and comparator input of every cell).

Devices: mixed_signal/midrail_ref/midref.spice. Currents: device Id at typical / 27 C / 3.3 V
with the ideal 12.36 uA bias (data/summary.json <- midrail_ref/data/op_devices.csv, opdev
phase of runs/midrail-ref/20261217T013936Z). R, C: PDK-model replicas (op_passives.csv).
"""
import json
import os

import schemdraw.elements as elm

import style
style.set_block(__file__)
from parts import DOT, PIN, T, W, isrc, new, nfet, pfet  # noqa: E402
from style import FS_S, FS_T, GREY, INK, ORANGE, PURPLE, save_drawing, sd_config  # noqa: E402

S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "summary.json")))
D, P = S["dev"], S["passives"]
ua = lambda k: "%.2f µA" % D[k]
G = 1.37

sd_config()
d = new()
YV, YS = 0.0, -12.0
W(d, (-12.0, YV), (8.0, YV))
W(d, (-12.0, YS), (12.6, YS))
T(d, (-12.2, YV), "$V_{DD}$", ha="right", size=FS_S)
T(d, (-12.2, YS), "$V_{SS}$", ha="right", size=FS_S)


def lab(x, y, s, color=INK, ha="left", size=FS_T):
    T(d, (x, y), s, size=size, color=color, ha=ha)


def gnd(xy):
    d.add(elm.Ground(lead=False).at(xy).theta(0))


def vdd(xy):
    d.add(elm.Vdd(lead=False).at(xy).theta(0))


# ------------------------------------------------ divider (midref_div)
XD = -11.0
W(d, (XD, YV), (XD, -0.8))
d.add(elm.Resistor().at((XD, -0.8)).down().length(3.2))
W(d, (XD, -4.0), (XD, -6.0))
d.add(elm.Resistor().at((XD, -6.0)).down().length(3.2))
W(d, (XD, -9.2), (XD, YS))
DOT(d, (XD, -5.0))
lab(XD - 0.45, -2.4, "%.1f kΩ" % (P["XRT"] / 1e3), ha="right", size=FS_S)
lab(XD - 0.45, -7.6, "%.1f kΩ" % (P["XRB"] / 1e3), ha="right", size=FS_S)
XC = -9.6
W(d, (XD, -5.0), (XC, -5.0))
DOT(d, (XC, -5.0))
d.add(elm.Capacitor().at((XC, -5.0)).down().length(1.5))
W(d, (XC, -6.5), (XC, YS))
lab(XC + 0.4, -5.75, "%.1f fF" % (P["XCT"] * 1e15), size=FS_S)
W(d, (XC, -5.0), (XC, -4.2), (-8.6, -4.2))
T(d, (-8.45, -4.2), "vin", size=FS_T, ha="left")
T(d, (-10.3, 1.0), "divider", size=FS_S, color=GREY, va="bottom")

# ------------------------------------------------ bias mirror (ideal I_B into ib)
XB1, XB2 = -6.5, -3.76
isrc(d, (XB1, YV), length=2.0, color=PURPLE)
lab(XB1 + 0.6, -1.0, "$I_B$ %.2f µA" % S["i_f_ua"], PURPLE, size=FS_S)
W(d, (XB1, -2.0), (XB1, -9.5))
nfet(d, XB1, -9.5, gate="R")
W(d, (XB1, -9.0), (XB1 + G, -9.0), (XB1 + G, -10.25))
DOT(d, (XB1, -9.0))
DOT(d, (XB1 + G, -10.25))
T(d, (XB1 - 0.15, -8.2), "ib", size=FS_T, ha="right")
W(d, (XB1, -11.0), (XB1, YS))
lab(XB1 - 0.25, -11.4, "XMBN", ha="right")
nfet(d, XB2, -9.5, gate="L")
W(d, (XB2, -11.0), (XB2, YS))
lab(XB2 + 0.25, -11.4, "XMBN2")
pfet(d, XB2, YV, gate="R")
W(d, (XB2 + G, -0.75), (XB2 + G, -1.9), (XB2, -1.9))
DOT(d, (XB2, -1.9))
W(d, (XB2, -1.5), (XB2, -9.5))
lab(XB2 + 0.25, -2.6, "XMBP")      # below the diode wire: clear of the gate symbol
T(d, (XB2 + 0.15, -5.0), "pb", size=FS_T, ha="left")
lab(XB2 + 0.25, -7.3, ua("xmbn2"), PURPLE, size=FS_S)
T(d, (-5.1, 1.0), "bias", size=FS_S, color=GREY, va="bottom")

# ------------------------------------------------ upper follower: XM1 (input), XM3 (shunt), XM2 (diode)
X1, XO, X4 = 2.4, 6.0, 9.6
pfet(d, XO, YV, gate="L")                                    # XM3
lab(XO + 0.25, -0.45, "XM3")
lab(XO + 0.25, -1.2, ua("xm3"), PURPLE, size=FS_S)
W(d, (XO, -1.5), (XO, -2.0))
DOT(d, (XO, -1.75))
pfet(d, XO, -2.0, gate="L")                                  # XM2 diode
lab(XO + 0.25, -2.2, "XM2 ×20")
lab(XO + 0.25, -3.05, ua("xm2"), PURPLE, size=FS_S)
W(d, (XO - G, -2.75), (XO - G, -4.3), (XO, -4.3))
DOT(d, (XO, -4.3))
pfet(d, X1, -2.0, gate="L")                                  # XM1 input
W(d, (X1, -2.0), (X1, -1.75), (XO, -1.75))
T(d, (3.4, -1.55), "p", size=FS_T, va="bottom")
W(d, (X1 - G, -2.75), (X1 - G - 0.3, -2.75))
T(d, (X1 - G - 0.4, -2.75), "vin", size=FS_T, ha="right")
lab(X1 - 0.25, -2.2, "XM1 ×20", ha="right")
lab(X1 - G - 0.4, -3.45, ua("xm1"), PURPLE, ha="right", size=FS_S)
W(d, (X1, -3.5), (X1, -4.2))
DOT(d, (X1, -3.85))
T(d, (X1 - 0.3, -3.85), "b", size=FS_T, ha="right")
W(d, (XO - G, -0.75), (3.9, -0.75), (3.9, -3.85), (X1, -3.85))     # XM3 gate <- b (crosses p)
nfet(d, X1, -4.2, gate="L")                                  # XMIB
W(d, (X1 - G, -4.95), (X1 - G - 0.3, -4.95))
T(d, (X1 - G - 0.4, -4.95), "ib", size=FS_T, ha="right")
gnd((X1, -5.7))
lab(X1 + 0.25, -5.4, "XMIB")

# ------------------------------------------------ output
W(d, (XO, -3.5), (XO, -7.5))
DOT(d, (XO, -5.0))
W(d, (XO, -5.0), (13.2, -5.0), color=ORANGE)
DOT(d, (12.6, -5.0), ORANGE)
d.add(elm.Capacitor().at((12.6, -5.0)).down().length(1.5))
W(d, (12.6, -6.5), (12.6, YS))
lab(13.0, -5.75, "%.1f fF" % (P["XCD"] * 1e15), size=FS_S)
PIN(d, (13.3, -5.0), ORANGE)
T(d, (13.55, -5.0), "$V_{REF}$", color=ORANGE, ha="left")
T(d, (13.55, -4.55), "$S_0$′ level and\ncomparator input", color=ORANGE, ha="left", size=FS_T, va="bottom")

# ------------------------------------------------ lower follower: XM4 (input), XM6 (shunt), XM5 (diode)
nfet(d, XO, -7.5, gate="R")                                  # XM5 diode
W(d, (XO + G, -8.25), (XO + G, -7.2), (XO, -7.2))
DOT(d, (XO, -7.2))
lab(XO - 0.25, -7.9, "XM5 ×26", ha="right")
lab(XO - 0.25, -8.75, ua("xm5"), PURPLE, ha="right", size=FS_S)
W(d, (XO, -9.0), (XO, -9.5))
DOT(d, (XO, -9.25))
nfet(d, XO, -9.5, gate="R")                                  # XM6 shunt
W(d, (XO, -11.0), (XO, YS))
lab(XO - 0.25, -10.0, "XM6", ha="right")
lab(XO - 0.25, -10.85, ua("xm6"), PURPLE, ha="right", size=FS_S)
nfet(d, X4, -7.75, gate="R")                                 # XM4 input
W(d, (X4, -9.25), (XO, -9.25))
T(d, (8.0, -9.45), "n", size=FS_T, va="top")
W(d, (X4 + G, -8.5), (X4 + G + 0.3, -8.5))
T(d, (X4 + G + 0.4, -8.5), "vin", size=FS_T, ha="left")
lab(X4 + 0.25, -9.6, "XM4 ×26")
lab(X4 + 0.25, -10.45, ua("xm4"), PURPLE, size=FS_S)
pfet(d, X4, -6.1, gate="L")                                  # XMIT
vdd((X4, -6.1))
T(d, (X4 + 0.45, -5.75), "$V_{DD}$", size=FS_T, ha="left")
W(d, (X4 - G, -6.85), (X4 - G - 0.3, -6.85))
T(d, (X4 - G - 0.4, -6.85), "pb", size=FS_T, ha="right")
lab(X4 + 0.25, -6.5, "XMIT")
W(d, (X4, -7.6), (X4, -7.75))
DOT(d, (X4, -7.675))
T(d, (X4 + 0.15, -7.45), "a", size=FS_T, ha="left", va="bottom")
W(d, (XO + G, -10.25), (8.4, -10.25), (8.4, -7.675), (X4, -7.675))  # XM6 gate <- a (crosses n)
T(d, (6.0, 1.0), "class-AB flipped-voltage follower", size=FS_S, color=GREY, va="bottom")

T(d, (0.0, -13.0), "$L$ = 0.34 µm (shunts XM3, XM6 0.36 µm); XM1, XM2 ×20 fingers of 2 µm; XM4, XM5 ×26 of 0.5 µm; "
  "currents in purple at typical, 27 °C, 3.3 V, ideal $I_B$", size=FS_T, color=GREY, va="top")
save_drawing(d, "midref_01_circuit")
