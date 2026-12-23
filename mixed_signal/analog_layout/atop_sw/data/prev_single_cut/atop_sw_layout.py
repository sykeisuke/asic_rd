"""atop_sw -- sampling switches, control inverters and hold MIM of one sampling cell (gf180mcuD).

Circuit: the part of `atop_cell` (mixed_signal/Analog_top/analog_top.spice) that is neither
the comparator nor the latch: three inverters (s0b, s1b, s2b), S0 / S1 transmission gates,
the S2 NMOS switch and the 5 x 5 um hold MIM. 11 MOS + 1 MIM, no dummies.
Ports: vfe vramp s0 s1 s2 vref bot vdd vss (top, s0b, s1b, s2b internal, labelled).

Floorplan (drawing coordinates, um; the cell is shifted by +0.30 in x at the end):

    y 16.8 +-- vfe  vramp vref (M3, north) ---- vdd M4 -- vss M4 --+
           |  vdd n-tap rail (M1) inside the n-well                 |
           |  s0b / s1b M2 tracks, TG PMOS gate contacts            |
           |  PMOS row:  I0P I1P | S0P S1P | I2P                    |
           |  NMOS row:  I0N I1N | S0N S1N | I2N                    |
           |  s0 / s1 / s2 M2 tracks, gate contacts                 |
           |  S2 (vref | s2 | bot) + bot stack     vss stack        |
           |  vss p-tap rail (M1)                                   |
           |  M3  +----------------------------+                    |
           |  s0  | 5 x 5 um MIM (M4 = top,    |-- bot M5 -> M3 pin |
           |  s1  | FuseTop / M5 = bot)        |   (east edge)      |
           |  s2  +----------------------------+                    |
    y 0    +-- s0 s1 s2 (M3, south) ------------------------------- +

`bot` (floating plate) is the MIM top plate (FuseTop / M5), shielded from below by the M4
plate (`top`). It leaves the plate on two short M5 bridges only: north to the S2 drain
(one 1x2 stack, vss M1 column on its east side) and east to the M3 pin. s0 / s1 and their
complements stay west of x = 5.6; the s2 M2 track ends on the S2 gate.
No device, Via2 or Via3 lies under the M4 plate.
"""

from __future__ import annotations

import gdsfactory as gf
from gf180mcu import LAYER

GRID = 0.005


def _snap(v: float) -> float:
    return round(round(v / GRID) * GRID, 4)


def _rect(c: gf.Component, layer, x0: float, y0: float, x1: float, y1: float):
    xa, xb = _snap(min(x0, x1)), _snap(max(x0, x1))
    ya, yb = _snap(min(y0, y1)), _snap(max(y0, y1))
    if xb - xa < GRID or yb - ya < GRID:
        return
    c.add_polygon([(xa, ya), (xb, ya), (xb, yb), (xa, yb)], layer=layer)


# ---- gf180mcuD 3.3 V DRC constants (um), same values as the other block generators
CON = 0.22              # CO.1
CON_PITCH = 0.47        # CO.2a 0.25 space
ENC = 0.07              # CO.3 / CO.4
COL = 0.34              # M1 S/D column width
VIA = 0.26              # Vn.1
VSP = 0.36              # via array spacing
PAD = 0.38              # via landing square (0.1444 um^2 = Mn.3)
HEAD = 0.36             # poly contact head
ENDCAP = 0.24           # PL.4 >= 0.22
GC = 0.40               # gate centre to S/D contact centre (CO.7 0.15)
SD_E = 0.18             # S/D contact centre to COMP end (CO.4 0.07)
TAP_W = 0.40
RAIL = 0.60
IMP_X = 0.18
IMP_Y = 0.30
NW_ENC = 0.50           # DF.4c >= 0.43
TRK_W = 0.38            # M2 track
M3_W = 0.44             # M3 pin / trunk
STRAP_W = 1.20          # M4 supply strap
L_G = 0.28

MIM_SIDE = 5.00
MIM_OV = 0.60           # MIMTM.3
MIM_VENC = 0.40         # MIMTM.4 / MIMTM.5
MIM_V4SP = 0.50         # MIMTM.9
MIM_TOPM5 = 0.35
M5_ENC = 0.12
MIM_CLR = 1.20          # MIMTM.1

LYR_FUSET = (75, 0)
LYR_CAPMK = (117, 5)
LYR_MIMLMK = (117, 10)
LYR_PR = (0, 0)
LYR_M1_LBL = (34, 10)
LYR_M2_LBL = (36, 10)

PORTS = ("vfe", "vramp", "s0", "s1", "s2", "vref", "bot", "vdd", "vss")
INTERNAL_NETS = ("top", "s0b", "s1b", "s2b")

# (name, model, drain, gate, source, L, W) exactly as drawn; build.py checks it against
# the flattened schematic.
DEVICES = [
    ("XI0P", "pfet_03v3", "s0b", "s0", "vdd", 0.28, 0.88),
    ("XI0N", "nfet_03v3", "s0b", "s0", "vss", 0.28, 0.44),
    ("XI1P", "pfet_03v3", "s1b", "s1", "vdd", 0.28, 0.88),
    ("XI1N", "nfet_03v3", "s1b", "s1", "vss", 0.28, 0.44),
    ("XI2P", "pfet_03v3", "s2b", "s2", "vdd", 0.28, 0.88),
    ("XI2N", "nfet_03v3", "s2b", "s2", "vss", 0.28, 0.44),
    ("XS2.XN", "nfet_03v3", "bot", "s2", "vref", 0.28, 0.36),
    ("XS0.XN", "nfet_03v3", "top", "s0", "vfe", 0.28, 0.50),
    ("XS0.XP", "pfet_03v3", "top", "s0b", "vfe", 0.28, 1.00),
    ("XS1.XN", "nfet_03v3", "top", "s1", "vramp", 0.28, 0.50),
    ("XS1.XP", "pfet_03v3", "top", "s1b", "vramp", 0.28, 1.00),
]
MIMS = [("XCS", "bot", "top", MIM_SIDE, MIM_SIDE)]      # terminal 1 = FuseTop / M5 plate

X_SHIFT = 0.30
WIDTH = 11.30
HEIGHT = 16.80


def atop_sw() -> gf.Component:
    c = gf.Component("atop_sw")
    cuts = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0}
    ML = {1: LAYER.metal1, 2: LAYER.metal2, 3: LAYER.metal3, 4: LAYER.metal4, 5: LAYER.metal5}
    VL = {1: LAYER.via1, 2: LAYER.via2, 3: LAYER.via3, 4: LAYER.via4}

    def contact(x: float, y: float):
        _rect(c, LAYER.contact, x - CON / 2, y - CON / 2, x + CON / 2, y + CON / 2)
        cuts[0] += 1

    def via(k: int, x: float, y: float):
        _rect(c, VL[k], x - VIA / 2, y - VIA / 2, x + VIA / 2, y + VIA / 2)
        _rect(c, ML[k], x - PAD / 2, y - PAD / 2, x + PAD / 2, y + PAD / 2)
        _rect(c, ML[k + 1], x - PAD / 2, y - PAD / 2, x + PAD / 2, y + PAD / 2)
        cuts[k] += 1

    def stack(x: float, y: float, k_lo: int, k_hi: int, nx: int = 1, ny: int = 2):
        step = VIA + VSP
        xs = [_snap(x - (nx - 1) * step / 2 + i * step) for i in range(nx)]
        ys = [_snap(y - (ny - 1) * step / 2 + i * step) for i in range(ny)]
        hx = (nx - 1) * step / 2 + PAD / 2
        hy = (ny - 1) * step / 2 + PAD / 2
        for k in range(k_lo, k_hi + 1):
            for vx in xs:
                for vy in ys:
                    _rect(c, VL[k], vx - VIA / 2, vy - VIA / 2, vx + VIA / 2, vy + VIA / 2)
                    cuts[k] += 1
            _rect(c, ML[k], x - hx, y - hy, x + hx, y + hy)
            if k == 4:
                px = (nx - 1) * step / 2 + VIA / 2 + M5_ENC
                py = (ny - 1) * step / 2 + VIA / 2 + M5_ENC
                _rect(c, ML[5], x - px, y - py, x + px, y + py)
            else:
                _rect(c, ML[k + 1], x - hx, y - hy, x + hx, y + hy)

    def sd_col(x: float, y0: float, y1: float, m1_y0: float | None = None,
               m1_y1: float | None = None):
        """S/D contacts on COMP y0..y1 at x, with the M1 column (optionally extended)."""
        w = y1 - y0
        n = max(1, int(round((w - 2 * ENC - CON) / CON_PITCH + 1e-6, 6) // 1) + 1)
        yc0 = (y0 + y1) / 2 - (n - 1) * CON_PITCH / 2
        for k in range(n):
            contact(x, yc0 + k * CON_PITCH)
        a = y0 - 0.06 if m1_y0 is None else m1_y0
        b = y1 + 0.06 if m1_y1 is None else m1_y1
        _rect(c, LAYER.metal1, x - COL / 2, a, x + COL / 2, b)

    def gate(xc: float, y0: float, y1: float):
        _rect(c, LAYER.poly2, xc - L_G / 2, y0, xc + L_G / 2, y1)

    def gate_pad(xc: float, y: float):
        """Poly head + contact + M1 pad + Via1 (M2 pad)."""
        _rect(c, LAYER.poly2, xc - HEAD / 2, y - HEAD / 2, xc + HEAD / 2, y + HEAD / 2)
        contact(xc, y)
        via(1, xc, y)

    def tap(imp, x0: float, y0: float, x1: float, y1: float) -> int:
        _rect(c, LAYER.comp, x0, y0, x1, y1)
        _rect(c, imp, x0 - 0.18, y0 - 0.18, x1 + 0.18, y1 + 0.18)
        yc = (y0 + y1) / 2
        n = int((x1 - x0 - 2 * ENC - CON) // CON_PITCH) + 1
        xc0 = (x0 + x1) / 2 - (n - 1) * CON_PITCH / 2
        for k in range(n):
            contact(xc0 + k * CON_PITCH, yc)
        return n

    def pin(name: str, layer_lbl, x0: float, y0: float, x1: float, y1: float):
        _rect(c, layer_lbl, x0, y0, x1, y1)
        c.add_label(name, position=(_snap((x0 + x1) / 2), _snap((y0 + y1) / 2)), layer=layer_lbl)
        pins[name] = (layer_lbl, _snap((x0 + x1) / 2 + X_SHIFT), _snap((y0 + y1) / 2))

    pins: dict = {}

    # -----------------------------------------------------------------
    # y levels
    # -----------------------------------------------------------------
    Y_VSS = 7.20                        # vss p-tap rail centre
    S2_Y0, S2_Y1 = 8.27, 8.63           # S2 COMP (W = 0.36)
    Y_BOT = 8.45                        # S2 contact row / bot + top stack centre
    YC, YB, YA = 9.45, 10.15, 10.85     # south M2 tracks: s2, s1, s0
    YN = 11.35                          # NMOS row COMP bottom
    YP = 12.85                          # PMOS row COMP bottom
    YD, YE = 14.35, 15.05               # north M2 tracks: s1b, s0b
    Y_VDD = 15.90                       # vdd n-tap rail centre
    H = HEIGHT

    wn_i, wn_s, wp_i, wp_s = 0.44, 0.50, 0.88, 1.00

    # x of gates / columns
    X_S0B, XG_I0, X_V01, XG_I1, X_S1B = 0.78, 1.18, 1.98, 2.78, 3.18     # I0 | I1 (shared source)
    X_VFE, XG_T0, X_TOP, XG_T1, X_VRAMP = 4.14, 4.54, 4.94, 5.34, 5.74   # S0 | S1 (shared top)
    X_S2B, XG_2, X_BOT, X_V2 = 6.80, 7.20, 7.60, 8.30                    # I2 over S2
    X_VREF = X_S2B
    XCH_S0, XCH_S1, XCH_S2 = 0.45, 1.25, 2.05                            # south M3 channel

    # -----------------------------------------------------------------
    # 1. Hold MIM (5 x 5 um).  M4 plate = top, FuseTop / M5 = bot
    # -----------------------------------------------------------------
    fx0, fy0 = 3.40, 1.00
    fx1, fy1 = fx0 + MIM_SIDE, fy0 + MIM_SIDE
    _rect(c, LYR_FUSET, fx0, fy0, fx1, fy1)
    _rect(c, LYR_CAPMK, fx0 - 0.20, fy0 - 0.20, fx1 + 0.20, fy1 + 0.20)
    _rect(c, LYR_MIMLMK, fx0, fy0, fx1, fy1)
    n4 = int((MIM_SIDE - 2 * MIM_VENC - VIA) // (VIA + MIM_V4SP)) + 1
    o4 = (MIM_SIDE - (n4 * VIA + (n4 - 1) * MIM_V4SP)) / 2
    for ix in range(n4):
        for iy in range(n4):
            vx = _snap(fx0 + o4 + ix * (VIA + MIM_V4SP))
            vy = _snap(fy0 + o4 + iy * (VIA + MIM_V4SP))
            _rect(c, LAYER.via4, vx, vy, vx + VIA, vy + VIA)
            cuts[4] += 1
    tm5 = (fx0 + MIM_TOPM5, fy0 + MIM_TOPM5, fx1 - MIM_TOPM5, fy1 - MIM_TOPM5)
    _rect(c, LAYER.metal5, *tm5)

    # bottom plate with a west Via4 arm (MIMTM.10b: plate reached through Via4 only)
    ax1 = _snap(fx0 - MIM_VENC)                 # 3.00
    ax0 = _snap(ax1 - VIA)                      # 2.74
    pl = (_snap(ax0 - MIM_OV), _snap(fy0 - MIM_OV), _snap(fx1 + MIM_OV), _snap(fy1 + MIM_OV))
    _rect(c, LAYER.metal4, *pl)                 # 2.14, 0.40, 9.00, 6.60
    ay0, ay1 = _snap(pl[1] + MIM_VENC), _snap(pl[3] - MIM_VENC)
    na = int((ay1 - ay0 - VIA) // (VIA + MIM_V4SP)) + 1
    oa = (ay1 - ay0 - (na * VIA + (na - 1) * MIM_V4SP)) / 2
    for k in range(na):
        vy = _snap(ay0 + oa + k * (VIA + MIM_V4SP))
        _rect(c, LAYER.via4, ax0, vy, ax1, vy + VIA)
        cuts[4] += 1
    x_arm = _snap((ax0 + ax1) / 2)              # 2.87
    # arm M5 continues north to the top stack (M5 -> M4 pad -> M3), 1.35 um clear of the plate
    _rect(c, LAYER.metal5, x_arm - 0.25, ay0 - M5_ENC, x_arm + 0.25, Y_BOT + 0.56)
    stack(x_arm, Y_BOT, 3, 4, 1, 2)

    # top: M3 from the arm stack east, then north onto the shared S0 / S1 column
    _rect(c, LAYER.metal3, x_arm - PAD / 2, Y_BOT - M3_W / 2, X_TOP + M3_W / 2, Y_BOT + M3_W / 2)
    y_top_via = YN + wn_s / 2                   # 11.60
    _rect(c, LAYER.metal3, X_TOP - M3_W / 2, Y_BOT - M3_W / 2, X_TOP + M3_W / 2,
          y_top_via + PAD / 2)
    via(1, X_TOP, y_top_via)
    via(2, X_TOP, y_top_via)
    c.add_label("top", position=(3.90, Y_BOT), layer=LAYER.metal3_label)

    # bot: north M5 bridge to the S2 drain stack (M5 .. M1)
    _rect(c, LAYER.metal5, X_BOT - 0.25, tm5[3] - 0.50, X_BOT + 0.25, Y_BOT + 0.56)
    stack(X_BOT, Y_BOT, 1, 4, 1, 2)
    # bot: east M5 bridge to the pin stack (M5 .. M3), M3 pin on the east edge
    x_pin, y_pin = 10.45, 1.85
    _rect(c, LAYER.metal5, tm5[2] - 0.50, y_pin - 0.56, x_pin + 0.25, y_pin + 0.56)
    stack(x_pin, y_pin, 3, 4, 1, 2)
    x_east = WIDTH - X_SHIFT                    # 11.00
    _rect(c, LAYER.metal3, x_pin - PAD / 2, y_pin - 0.50, x_east, y_pin + 0.50)
    pin("bot", LAYER.metal3_label, x_east - 0.60, y_pin - 0.50, x_east, y_pin + 0.50)

    # -----------------------------------------------------------------
    # 2. vss p-tap rail, S2, vss stack
    # -----------------------------------------------------------------
    n_tap = tap(LAYER.pplus, 0.40, Y_VSS - TAP_W / 2, 10.60, Y_VSS + TAP_W / 2)
    _rect(c, LAYER.metal1, 0.30, Y_VSS - RAIL / 2, 10.70, Y_VSS + RAIL / 2)

    # S2: vref | s2 | bot
    _rect(c, LAYER.comp, X_VREF - SD_E, S2_Y0, X_BOT + SD_E, S2_Y1)
    _rect(c, LAYER.nplus, X_VREF - SD_E - IMP_X, S2_Y0 - IMP_Y, X_BOT + SD_E + IMP_X, S2_Y1 + IMP_Y)
    contact(X_VREF, Y_BOT)
    contact(X_BOT, Y_BOT)
    via(1, X_VREF, Y_BOT)
    via(2, X_VREF, Y_BOT)

    # -----------------------------------------------------------------
    # 3. NMOS / PMOS rows
    # -----------------------------------------------------------------
    # COMP
    _rect(c, LAYER.comp, X_S0B - SD_E, YN, X_S1B + SD_E, YN + wn_i)        # I0N I1N
    _rect(c, LAYER.comp, X_VFE - SD_E, YN, X_VRAMP + SD_E, YN + wn_s)      # S0N S1N
    _rect(c, LAYER.comp, X_S2B - SD_E, YN, X_V2 + SD_E, YN + wn_i)         # I2N
    _rect(c, LAYER.comp, X_S0B - SD_E, YP, X_S1B + SD_E, YP + wp_i)        # I0P I1P
    _rect(c, LAYER.comp, X_VFE - SD_E, YP, X_VRAMP + SD_E, YP + wp_s)      # S0P S1P
    _rect(c, LAYER.comp, X_S2B - SD_E, YP, X_V2 + SD_E, YP + wp_i)         # I2P
    ix0, ix1 = X_S0B - SD_E - IMP_X, X_V2 + SD_E + IMP_X
    _rect(c, LAYER.nplus, ix0, YN - IMP_Y, ix1, YN + wn_s + IMP_Y)
    _rect(c, LAYER.pplus, ix0, YP - IMP_Y, ix1, YP + wp_s + IMP_Y)

    y_rail_n = Y_VSS + RAIL / 2
    y_rail_p = Y_VDD - RAIL / 2
    # inverter drains: one M1 column NMOS -> PMOS (-> north track)
    for x, y_end in ((X_S0B, YE + PAD / 2), (X_S1B, YD + PAD / 2), (X_S2B, YP + wp_i + 0.06)):
        sd_col(x, YN, YN + wn_i, m1_y1=YP)
        sd_col(x, YP, YP + wp_i, m1_y0=YP - 0.06, m1_y1=y_end)
    # inverter sources: vss columns south, vdd columns north
    for x in (X_V01, X_V2):
        sd_col(x, YN, YN + wn_i, m1_y0=y_rail_n)
        sd_col(x, YP, YP + wp_i, m1_y1=y_rail_p + 0.10)
    # transmission gates: vfe | top | vramp columns NMOS -> PMOS
    for x in (X_VFE, X_TOP, X_VRAMP):
        sd_col(x, YN, YN + wn_s, m1_y1=YP)
        sd_col(x, YP, YP + wp_s, m1_y0=YP - 0.06)

    # gates.  Inverters: one poly through both rows, contact on the south track.
    y_inv_top = YP + wp_i + ENDCAP
    gate(XG_I0, YA - HEAD / 2, y_inv_top)
    gate_pad(XG_I0, YA)
    gate(XG_I1, YB - HEAD / 2, y_inv_top)
    gate_pad(XG_I1, YB)
    gate(XG_2, S2_Y0 - ENDCAP, y_inv_top)                  # S2 + I2N + I2P on one poly
    gate_pad(XG_2, YC)
    # TG NMOS gates from the south tracks, TG PMOS gates from the north tracks
    gate(XG_T0, YA - HEAD / 2, YN + wn_s + ENDCAP)
    gate_pad(XG_T0, YA)
    gate(XG_T1, YB - HEAD / 2, YN + wn_s + ENDCAP)
    gate_pad(XG_T1, YB)
    gate(XG_T0, YP - ENDCAP, YE + HEAD / 2)
    gate_pad(XG_T0, YE)
    gate(XG_T1, YP - ENDCAP, YD + HEAD / 2)
    gate_pad(XG_T1, YD)

    # -----------------------------------------------------------------
    # 4. control wiring: south M3 channel -> M2 tracks; complements on north M2 tracks
    # -----------------------------------------------------------------
    for name, xch, ytr, x_end in (("s0", XCH_S0, YA, XG_T0), ("s1", XCH_S1, YB, XG_T1),
                                  ("s2", XCH_S2, YC, XG_2)):
        _rect(c, LAYER.metal3, xch - M3_W / 2, 0.0, xch + M3_W / 2, ytr + PAD / 2)
        via(2, xch, ytr)
        _rect(c, LAYER.metal2, xch - PAD / 2, ytr - TRK_W / 2, x_end + PAD / 2, ytr + TRK_W / 2)
        pin(name, LAYER.metal3_label, xch - M3_W / 2, 0.0, xch + M3_W / 2, 0.60)
    for name, xcol, ytr, x_end in (("s0b", X_S0B, YE, XG_T0), ("s1b", X_S1B, YD, XG_T1)):
        via(1, xcol, ytr)
        _rect(c, LAYER.metal2, xcol - PAD / 2, ytr - TRK_W / 2, x_end + PAD / 2, ytr + TRK_W / 2)
        c.add_label(name, position=(_snap(xcol + 1.00), ytr), layer=LYR_M2_LBL)
    c.add_label("s2b", position=(X_S2B, _snap(YP - 0.40)), layer=LYR_M1_LBL)

    # -----------------------------------------------------------------
    # 5. analog pins on the north edge (M3)
    # -----------------------------------------------------------------
    y_tg_via = YP + wp_s / 2                    # 13.35
    for name, x, y_from in (("vfe", X_VFE, y_tg_via), ("vramp", X_VRAMP, y_tg_via),
                            ("vref", X_VREF, Y_BOT)):
        if name != "vref":
            via(1, x, y_from)
            via(2, x, y_from)
        _rect(c, LAYER.metal3, x - M3_W / 2, y_from - PAD / 2, x + M3_W / 2, H)
        pin(name, LAYER.metal3_label, x - M3_W / 2, H - 0.60, x + M3_W / 2, H)

    # -----------------------------------------------------------------
    # 6. vdd n-tap rail, n-well, M4 supply straps (reachable from the north edge)
    # -----------------------------------------------------------------
    n_tap += tap(LAYER.nplus, 0.80, Y_VDD - TAP_W / 2, 8.40, Y_VDD + TAP_W / 2)
    _rect(c, LAYER.metal1, 0.30, Y_VDD - RAIL / 2, 9.00, Y_VDD + RAIL / 2)
    nw = (_snap(X_S0B - SD_E - NW_ENC), _snap(YP - NW_ENC),
          _snap(X_V2 + SD_E + NW_ENC + 0.02), _snap(Y_VDD + TAP_W / 2 + NW_ENC))
    _rect(c, LAYER.nwell, *nw)

    x_vdd, x_vss = 8.50, 10.10
    y_strap_vss0 = _snap(pl[3] + MIM_CLR + 0.10)            # 7.90
    _rect(c, LAYER.metal4, x_vdd - STRAP_W / 2, 15.00, x_vdd + STRAP_W / 2, H)
    stack(x_vdd, Y_VDD, 1, 3, 2, 2)
    pin("vdd", LAYER.metal4_label, x_vdd - STRAP_W / 2, 15.00, x_vdd + STRAP_W / 2, H)
    _rect(c, LAYER.metal4, x_vss - STRAP_W / 2, y_strap_vss0, x_vss + STRAP_W / 2, H)
    y_vss_stk = _snap(y_strap_vss0 + 0.50)                  # 8.40
    stack(x_vss, y_vss_stk, 1, 3, 2, 2)
    _rect(c, LAYER.metal1, x_vss - 0.50, Y_VSS - RAIL / 2, x_vss + 0.50, y_vss_stk + 0.50)
    pin("vss", LAYER.metal4_label, x_vss - STRAP_W / 2, y_strap_vss0, x_vss + STRAP_W / 2, H)

    # -----------------------------------------------------------------
    # 7. PR boundary, origin shift
    # -----------------------------------------------------------------
    _rect(c, LYR_PR, -X_SHIFT, 0.0, WIDTH - X_SHIFT, H)
    import klayout.db as kdb
    c.kdb_cell.transform(kdb.DTrans(X_SHIFT, 0.0))

    def sh(b):
        return [_snap(b[0] + X_SHIFT), b[1], _snap(b[2] + X_SHIFT), b[3]]

    c.info["size_um"] = [WIDTH, H]
    c.info["area_um2"] = round(WIDTH * H, 1)
    c.info["mos"] = len(DEVICES)
    c.info["mims"] = len(MIMS)
    c.info["tap_contacts"] = n_tap
    c.info["cuts"] = [cuts[0], cuts[1], cuts[2], cuts[3], cuts[4]]
    c.info["pins"] = {k: [str(v[0]), v[1], v[2]] for k, v in pins.items()}
    c.info["fusetop_box"] = sh((fx0, fy0, fx1, fy1))
    c.info["mim_m4_box"] = sh(pl)
    c.info["nwell_box"] = sh(nw)
    return c


if __name__ == "__main__":
    import gf180mcu
    gf180mcu.PDK.activate()
    comp = atop_sw()
    print(f"Built {comp.name}: {comp.info['size_um']} um")
