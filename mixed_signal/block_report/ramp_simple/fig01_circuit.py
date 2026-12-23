"""fig01_circuit -- ramp_simple (Ramp): 73 unit MIMs and the reset switch, with its source and loads.

Cell: mixed_signal/ramp_simple/ramp_simple.spice (XCR 5 x 5 um MIM m=73, XRST nfet 0.5 / 0.28 um).
Surroundings as in Analog_top v6+: ic_source into vramp, vrlo_ref on vrlo, four cells' S1.
Values: data/record.json (sizing record of runs/ramp-simple/20261118T211331Z): C_unit 54.52 fF [P],
the cells' 19 fF each [M adc4], I = 0.5452 uA [D], slope 134.03 mV/us [D].
"""
import json
import os

import style

style.set_block(__file__)
import schemdraw.elements as elm  # noqa: E402

from parts import BLOCK, DOT, PIN, T, W, cap_v, new, nmos_sw  # noqa: E402
from style import BLUE, FS_S, GREEN, GREY, INK, ORANGE, PURPLE, save_drawing, sd_config  # noqa: E402

R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "record.json")))
sd_config()
d = new()
YV, YR, YS = 3.5, 0.0, -3.0
XI, XC = 1.9, 4.5

# the I/C source from AVDD into vramp
W(d, (0.0, YV), (3.8, YV))
T(d, (-0.2, YV), "$AV_{DD}$", ha="right", size=FS_S)
BLOCK(d, 0.4, 1.4, 3.4, 2.9, None, color=BLUE)
T(d, (XI, 2.45), "ic_source", size=FS_S, color=BLUE)
T(d, (XI, 1.85), "$C_U V_{REF} f_{CLK}$", size=FS_S, color=BLUE)
W(d, (XI, YV), (XI, 2.9))
W(d, (XI, 1.4), (XI, YR + 0.05), color=BLUE, arrow="end")
T(d, (XI + 0.25, 0.7), "$I$ = %.4f µA" % R["size_i_ramp_ua"], size=FS_S, color=PURPLE, ha="left")

# vrlo_ref and the reset switch
BLOCK(d, -7.0, -0.8, -4.0, 0.8, None, color=ORANGE)
T(d, (-5.5, 0.3), "vrlo_ref", size=FS_S, color=ORANGE)
T(d, (-5.5, -0.3), "$V_{RLO}$ 0.420 V", size=FS_S, color=ORANGE)
W(d, (-5.5, -0.8), (-5.5, YS))
sw = nmos_sw(d, (-2.6, YR))
W(d, (-4.0, YR), sw["a"], color=ORANGE)
W(d, sw["b"], (13.2, YR), color=ORANGE)
W(d, sw["g"], (sw["g"][0], 1.6), color=GREEN)
PIN(d, (sw["g"][0], 1.7), GREEN)
T(d, (sw["g"][0] - 0.25, 1.75), "$rst$", size=FS_S, color=GREEN, ha="right")
T(d, (sw["g"][0], -0.45), "$X_{RST}$ 0.5/0.28", size=FS_S - 1, color=GREY, va="top")
T(d, (-3.3, 0.25), "vrlo", size=FS_S - 1, color=ORANGE, va="bottom")

# the ramp capacitor
DOT(d, (XI, YR), ORANGE)
DOT(d, (XC, YR), ORANGE)
cap_v(d, (XC, YR), length=1.6)
W(d, (XC, -1.6), (XC, YS))
T(d, (XC - 0.45, -0.55), "$C_R$ 73 × 54.52 fF", size=FS_S, ha="right")
T(d, (XC - 0.45, -1.15), "= %.2f pF" % R["size_c_ramp_pf"], size=FS_S, ha="right")
T(d, (6.8, YR + 0.25), "vramp", size=FS_S, color=ORANGE, va="bottom")

# the cells: S1 onto vramp, their load
xs = (9.0, 10.4, 11.8, 13.2)
for i, x in enumerate(xs):
    if i < 3:
        DOT(d, (x, YR), ORANGE)
    W(d, (x, YR), (x, -0.5), color=GREY)
    d.add(elm.Capacitor().at((x, -0.5)).down().length(1.3).color(GREY))
    W(d, (x, -1.8), (x, YS), color=GREY)
T(d, (11.1, 0.3), "S1 of 4 cells", size=FS_S, color=GREY, va="bottom")
T(d, (13.6, -1.15), "≈ 19 fF each", size=FS_S - 1, color=GREY, ha="left")
W(d, (-7.0, YS), (13.6, YS))
T(d, (-7.2, YS), "$AV_{SS}$", ha="right", size=FS_S)

T(d, (3.3, YS - 0.55),
  "slope = $V_{REF} f_{CLK}$ / 73 = %.2f mV/µs = 1 LSB (%.3f mV) per 50 ns count"
  % (R["size_slope_mv_us"], R["size_lsb_mv"]), size=FS_S, color=INK, va="top")
save_drawing(d, "ramp_simple_01_circuit")
