"""ic_source -- Rev 2 compact matched gdsfactory layout for gf180mcuD.

Circuit: mixed_signal/ic_source/ic_source.spice (switched-capacitor I/C ramp
current source, 7 ports: iout ibias clk avdd avss dvdd dvss).

Rev 2 Closed-Loop PEX Optimizations (vs Rev 1 baseline):
  1. Pass-cascode isolation (fixes R4 ripple 215 nA -> ~25 nA): XM1C (a) placed
     strictly west (x=[86.3..90.7], exiting west to xv["a"]=85.6) and XMOC (iout)
     strictly east (x=[92.1..96.5], exiting east to xv["iout"]=95.8) with zero
     M2 overlap or M3 crossing -> C(a, iout) collapses from 0.63 fF to ~0.01 fF.
  2. Folded-cascode & OTA pole reduction (fixes R6 loopff PM 56.8 -> >60 deg):
     - Swapped NMOS rows so XN1:XN2 (N3/N4) sit directly beneath XIA:XIR (P0/P1),
       slashing fh1/fh2 vertical M3 length from 27 um to 13 um.
     - 14-14 2D common-centroid on XN1:XN2 & XIA:XIR (still exact 0.0000 um X & Y
       centroid error!) eliminates parallel fh1-fh2 M2 overlap (cutting differential
       Miller C(fh1, fh2) from 8.91 fF to <0.5 fF), widens fh1/fh2-to-ts pitch to
       1.50 um, and halves XIA (a) & XIR (vref) gate bus lengths.
  3. Isolated XCU (ct) & zero a-phi1 parallel run (cuts R1 systematic shift ~5.8% -> ~3.3%):
     - XCU shifted onto a dedicated M4 pad with 2.45-4.30 um empty oxide clearance
       from XCF (a) and 9.95 um from XCG (vg) -> C(ct, vg) -> ~0.00 fF, C(ct, a) -> ~0.05 fF.
     - phi1 routed vertically east of SW (x=83.20) with 0.00 um parallel run against
       a (x=79.67) -> C(a, phi1) collapses from 0.79 fF to ~0.04 fF.
"""

from __future__ import annotations

import os
from collections import defaultdict

import gdsfactory as gf
import klayout.db as kdb
from gf180mcu import LAYER

# ---- manufacturing grid & gf180mcuD 3.3 V (LV) DRC constants (um)
GRID = 0.005


def _snap(v: float) -> float:
    return round(round(v / GRID) * GRID, 4)


def _rect(c: gf.Component, layer, x0: float, y0: float, x1: float, y1: float):
    xa, xb = _snap(min(x0, x1)), _snap(max(x0, x1))
    ya, yb = _snap(min(y0, y1)), _snap(max(y0, y1))
    if xb - xa < GRID or yb - ya < GRID:
        return
    c.add_polygon([(xa, ya), (xb, ya), (xb, yb), (xa, yb)], layer=layer)


CON = 0.22              # CO.1 contact size
CON_PITCH = 0.47        # CO.2a 0.25 space
ENC = 0.07              # CO.3 / CO.4 poly / COMP enclosure of contact
SD = 0.52               # S/D between gates: CO.7 0.15 + 0.22 + 0.15
SD_END = 0.44           # end S/D: CO.7 0.15 + 0.22 + CO.4 0.07
COL = 0.34              # M1 S/D column width (avoids CO.6a < 0.34 EoL)
VIA = 0.26              # V1.1..V4.1 via cut size
VSP = 0.36              # via array spacing
PAD = 0.38              # via1..via3 landing square (0.06 enc)
HEAD = 0.36             # poly contact head: 0.22 + 2*0.07
ENDCAP = 0.24           # PL.4 >= 0.22
HEAD2 = 0.83            # poly head holding two contacts: 0.47 pitch + 0.22 + 2*0.07
VSTEP = 0.62            # two-cut via bar pitch (VIA + VSP)
MLN = {1: (34, 0), 2: (36, 0), 3: (42, 0), 4: (46, 0), 5: (81, 0)}
VLN = {1: (35, 0), 2: (38, 0), 3: (40, 0), 4: (41, 0)}
MSPACE = {1: 0.23, 2: 0.28, 3: 0.28, 4: 0.28, 5: 0.46}   # Mn.2a
VIA_DIRS = {
    'h': ((-VSTEP / 2, 0.0), (VSTEP / 2, 0.0)),
    'v': ((0.0, -VSTEP / 2), (0.0, VSTEP / 2)),
    'e': ((0.0, 0.0), (VSTEP, 0.0)),
    'w': ((0.0, 0.0), (-VSTEP, 0.0)),
    'n': ((0.0, 0.0), (0.0, VSTEP)),
    's': ((0.0, 0.0), (0.0, -VSTEP)),
    # tight bars for standard-cell pins: cuts 0.26 apart (V1.2a), lower pad flush at the bar ends
    'H': ((-0.26, 0.0), (0.26, 0.0)),
    'V': ((0.0, -0.26), (0.0, 0.26)),
    'N': ((0.0, 0.0), (0.0, 0.52)),
    'S': ((0.0, 0.0), (0.0, -0.52)),
}
ORDER_BUS = ('h', 'v', 'e', 'w', 'n', 's')    # along a horizontal bus / track
ORDER_SD = ('v', 'n', 's', 'h', 'e', 'w')     # along an S/D Metal1 column (no Metal1 over the gates)
# rows whose S/D vias must take one common bar direction (both devices of a pair sit in them)
SD_GROUP = {"P2_M1": "P2", "P2_MO": "P2", "P3_MO": "P3", "P3_M1": "P3",
            "P2_M1C": "P2C", "P2_MOC": "P2C", "P3_M1C": "P3C", "P3_MOC": "P3C"}
# rows whose tracks leave room for a bar along the column (no Metal1 pad over the gates of the
# OTA pair / fold sinks): one group per track; both devices of the pair get the same kind of bar
SD_SPLIT = {"P0": {"fh1": "fh", "fh2": "fh", "ts": "ts"}, "N4": {"fh2": "lo", "fh1": "hi"}}
CT_PITCH = 0.52         # cut pitch of the XCU (ct) exit column (0.26 cut space)
# The column runs toward the phi1 (XSA) side. Per cycle node a supplies C(ct,phi2) x (Va + 3.3 V)
# and gets back C(ct,phi1) x (3.3 V - Va): coupling to phi2 raises the current 7.6 x as much as
# the same capacitance to ground, coupling to phi1 lowers it 5.6 x. North (phi2 side) measured
# I + 0.74 %; south keeps C(ct,phi2) at its Rev 2 value.
CT_DIR = -1

# Filled by ic_source(): every via request with the direction the resolver chose, single-contact
# exceptions and the standard-cell box, in final (shifted) GDS coordinates. Read by cut_census.py.
CUT_TAGS: dict = {}
TAP_W = 0.40            # substrate / well tap COMP height
RAIL = 0.60             # M1 supply rail width over tap
IMP_X = 0.18            # NP.5b / PP.5b >= 0.16
IMP_Y = 0.30            # NP.5a / PP.5a >= 0.23
NW_ENC = 0.50           # DF.4c >= 0.43
TRK_W = 0.38            # M2 signal track width (= PAD: zero notch M2.2a)
M3_W = 0.38             # M3 vertical width
M3_NARROW = 0.28        # minimum-C M3 width on high-impedance OTA pole trunks (fh1, fh2, a, dl)
STRAP_W = 1.20          # M4 power strap width

# Dog-bone constants (narrow W < 0.36 um devices: XSU1/XSU2 W=0.22, XSA/XSG W=0.30)
DOG_HEAD = 0.36
DOG_GAP = 0.12
DOG_SD = 2 * DOG_GAP + DOG_HEAD   # 0.60 um
DOG_END = DOG_GAP + DOG_HEAD      # 0.48 um

# ---- ppolyf_u_3k high-R poly resistor constants (hres.rb)
RES_W = 1.00
RES_L = 20.00
RES_SP = 0.50
RES_PITCH = RES_W + RES_SP        # 1.50 um
RES_SAB_OV_W = 0.30
RES_SAB_OV_L = 0.10               # EXACT 0.10 HRES.10
RES_POLY_EXT = 0.64
RES_CON_OFF = 0.45
RES_PP_EXT = 0.84
RES_PP_OV_W = 0.30
RES_RESIS_OV = 0.40

# ---- MIM option B (5LM: Metal4 / FuseTop / Via4 / Metal5, mim_b.rb)
MIM_SIDE = 5.00
MIM_PITCH = 6.00
MIM_OV = 0.60
MIM_VENC = 0.40
MIM_V4SP = 0.50
MIM_TOPM5 = 0.35
M5_ENC = 0.12

# Extra GDS layers
LYR_DNWELL = (12, 0)
LYR_LVPWELL = (204, 0)
LYR_FUSET = (75, 0)
LYR_CAPMK = (117, 5)
LYR_MIMLMK = (117, 10)
LYR_RESMK = (110, 5)
LYR_RESIS = (62, 0)
LYR_SAB = (49, 0)
LYR_PR = (0, 0)

STD_GDS_PATHS = (
    "/foss/pdk_libs/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/gds/gf180mcu_as_sc_mcu7t3v3.gds",
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
                 ".eda-tools/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/gds/gf180mcu_as_sc_mcu7t3v3.gds"),
)
STD_COPY_LAYERS = {(21, 0), (204, 0), (22, 0), (32, 0), (31, 0), (30, 0), (33, 0), (34, 0)}

PORTS = ("iout", "ibias", "clk", "avdd", "avss", "dvdd", "dvss")
DUM = "DUMMY"

MIMS = [
    ("XCT", "vref", "avss", MIM_SIDE, MIM_SIDE, 8),
    ("XCU", "ct",   "avss", MIM_SIDE, MIM_SIDE, 1),
    ("XCF", "a",    "avss", MIM_SIDE, MIM_SIDE, 4),
    ("XCG", "vg",   "avss", MIM_SIDE, MIM_SIDE, 79),
]


# =============================================================================
# MOS Row / Island Definitions (exact match to mixed_signal/ic_source/ic_source.spice)
# =============================================================================

def _quad_seq(rail: str, a_dev: str, a_g: str, a_d: str,
              b_dev: str, b_g: str, b_d: str, flip: bool = False) -> list:
    """30-finger 2D common-centroid row: D | A6 | B8 | A8 | B6 | D (for bias core XNB:XNCS)."""
    blocks = [(b_dev, b_g, b_d, 6), (a_dev, a_g, a_d, 8),
              (b_dev, b_g, b_d, 8), (a_dev, a_g, a_d, 6)] if flip else \
             [(a_dev, a_g, a_d, 6), (b_dev, b_g, b_d, 8),
              (a_dev, a_g, a_d, 8), (b_dev, b_g, b_d, 6)]
    seq = [rail, (DUM, rail), rail]
    for dev, g, d, n in blocks:
        for k in range(n):
            seq += [(dev, g), d if k % 2 == 0 else rail]
    seq += [(DUM, rail), rail]
    return seq


def _quad14_seq(src_net: str, dum_rail: str, a_dev: str, a_g: str, a_d: str,
                b_dev: str, b_g: str, b_d: str, flip: bool = False) -> list:
    """30-finger 14-14 2D common-centroid row: D | A14 | B14 | D (or flipped).

    Exact 0.0000 um 2D centroid across the row pair while completely eliminating
    parallel M2 overlap between a_d and b_d (e.g. fh1 and fh2) and halving gate bus length!
    """
    blocks = [(b_dev, b_g, b_d, 14), (a_dev, a_g, a_d, 14)] if flip else \
             [(a_dev, a_g, a_d, 14), (b_dev, b_g, b_d, 14)]
    seq = [src_net, (DUM, dum_rail), src_net]
    for dev, g, d, n in blocks:
        for k in range(n):
            seq += [(dev, g), d if k % 2 == 0 else src_net]
    seq += [(DUM, dum_rail), src_net]
    return seq


def _uniform_seq(rail: str, dev: str, g: str, s: str, d: str, nf: int,
                 start_with_s: bool = True) -> list:
    n0 = s if start_with_s else d
    n1 = d if start_with_s else s
    seq = [n0, (DUM, rail), n0]
    for k in range(nf):
        seq += [(dev, g), n1 if k % 2 == 0 else n0]
    last = seq[-1]
    seq += [(DUM, rail), last]
    return seq


def _build_rows() -> dict:
    # Rev 2 NMOS order:
    #   N0, N1 (bottom): XNB(28) : XNCS(28) 2D common-centroid quad
    #   N2 (middle):     XNB(14) + XNC1 + XNC2 + XND1 + XND2(W=4u)
    #   N3, N4 (top, directly below P0/P1!): XN1(28) : XN2(28) 14-14 2D common-centroid!
    n0_seq = _quad_seq("avss", "XNB", "nb", "nb", "XNCS", "nb", "vcasp", flip=False)
    n1_seq = _quad_seq("avss", "XNB", "nb", "nb", "XNCS", "nb", "vcasp", flip=True)

    n2a_seq = _uniform_seq("avss", "XNB",  "nb",    "avss",  "nb",    14, start_with_s=True)
    n2c_seq = _uniform_seq("avss", "XNC1", "vcasn", "fh1",   "dl",    1)
    n2d_seq = _uniform_seq("avss", "XNC2", "vcasn", "fh2",   "vg",    1)
    n2e_seq = _uniform_seq("avss", "XND1", "vcasn", "vcasn", "ncm",   1)
    n2f_seq = _uniform_seq("avss", "XND2", "ncm",   "ncm",   "avss",  1)

    n3_seq = _quad14_seq("avss", "avss", "XN1", "nb", "fh1", "XN2", "nb", "fh2", flip=False)
    n4_seq = _quad14_seq("avss", "avss", "XN1", "nb", "fh1", "XN2", "nb", "fh2", flip=True)

    # P0, P1: XIA(28, a) : XIR(28, vref) 14-14 2D common-centroid + dual-sided isolated gates!
    p0_seq = _quad14_seq("ts", "avdd", "XIA", "a", "fh1", "XIR", "vref", "fh2", flip=False)
    p1_seq = _quad14_seq("ts", "avdd", "XIA", "a", "fh1", "XIR", "vref", "fh2", flip=True)

    # P2, P3: XM1:XMO 2x2 common-centroid quad; XM1C strictly left (a west), XMOC strictly right (iout east)!
    p2_m1  = _uniform_seq("avdd", "XM1",  "vg",    "s1", "d1",   8)
    p2_mo  = _uniform_seq("avdd", "XMO",  "vg",    "s2", "d2",   8)
    p3_mo  = _uniform_seq("avdd", "XMO",  "vg",    "s2", "d2",   8)
    p3_m1  = _uniform_seq("avdd", "XM1",  "vg",    "s1", "d1",   8)
    p2_m1c = _uniform_seq("avdd", "XM1C", "vcasp", "d1", "a",    2)
    p3_m1c = _uniform_seq("avdd", "XM1C", "vcasp", "d1", "a",    2)
    p2_moc = _uniform_seq("avdd", "XMOC", "vcasp", "d2", "iout", 2)
    p3_moc = _uniform_seq("avdd", "XMOC", "vcasp", "d2", "iout", 2)

    # P4A: XPL1(4) : XPL2(4) exact mirror-symmetric palindrome
    p4a_seq = [
        "avdd", (DUM, "avdd"), "avdd",
        ("XPL1", "dl"), "sl1", ("XPL1", "dl"), "avdd",
        ("XPL2", "dl"), "sl2", ("XPL2", "dl"), "avdd",
        ("XPL2", "dl"), "sl2", ("XPL2", "dl"), "avdd",
        ("XPL1", "dl"), "sl1", ("XPL1", "dl"), "avdd",
        (DUM, "avdd"), "avdd",
    ]
    p4b_seq = ["ts", (DUM, "avdd"), "ts", ("XPT", "ibias"), "avdd"]
    for k in range(10):
        p4b_seq += [("XPB", "ibias"), "ibias" if k % 2 == 0 else "avdd"]
    p4b_seq += [("XPNB", "ibias"), "nb", (DUM, "avdd"), "nb"]
    p4c_seq = _uniform_seq("avdd", "XPNC", "ibias", "vcasn", "avdd", 1)

    p5a_seq = _uniform_seq("avdd", "XPLC1", "vcasp", "sl1", "dl",    1)
    p5b_seq = _uniform_seq("avdd", "XPLC2", "vcasp", "sl2", "vg",    1)
    p5d_seq = _uniform_seq("avdd", "XPD2",  "vcasp", "vcasp", "pcm", 1)
    p5c_seq = _uniform_seq("avdd", "XPD1",  "pcm",   "avdd",  "pcm", 4)

    p5e_seq = ["avdd", ("XSU1", "su"), "su", ("XSU2", "vg"), "vg"]
    sw_seq  = ["a", ("XSA", "phi1"), "ct", ("XSG", "phi2"), "avss"]

    return {
        "N0":     dict(kind="n", gates="up",   rail="avss", L=1.00, W=2.00, seq=n0_seq, dog=False),
        "N1":     dict(kind="n", gates="down", rail="avss", L=1.00, W=2.00, seq=n1_seq, dog=False),
        "N2A":    dict(kind="n", gates="up",   rail="avss", L=1.00, W=2.00, seq=n2a_seq, dog=False),
        "N2C":    dict(kind="n", gates="up",   rail="avss", L=0.50, W=1.00, seq=n2c_seq, dog=False),
        "N2D":    dict(kind="n", gates="up",   rail="avss", L=0.50, W=1.00, seq=n2d_seq, dog=False),
        "N2E":    dict(kind="n", gates="up",   rail="avss", L=0.50, W=1.00, seq=n2e_seq, dog=False),
        "N2F":    dict(kind="n", gates="up",   rail="avss", L=0.50, W=4.00, seq=n2f_seq, dog=False),
        "N3":     dict(kind="n", gates="up",   rail="avss", L=1.00, W=2.00, seq=n3_seq, dog=False),
        "N4":     dict(kind="n", gates="down", rail="avss", L=1.00, W=2.00, seq=n4_seq, dog=False),
        "P0":     dict(kind="p", gates="dual", rail="avdd", L=1.00, W=2.00, seq=p0_seq, dog=False),
        "P1":     dict(kind="p", gates="dual", rail="avdd", L=1.00, W=2.00, seq=p1_seq, dog=False),
        "P2_M1":  dict(kind="p", gates="up",   rail="avdd", L=1.00, W=2.00, seq=p2_m1, dog=False),
        "P2_MO":  dict(kind="p", gates="up",   rail="avdd", L=1.00, W=2.00, seq=p2_mo, dog=False),
        "P3_MO":  dict(kind="p", gates="down", rail="avdd", L=1.00, W=2.00, seq=p3_mo, dog=False),
        "P3_M1":  dict(kind="p", gates="down", rail="avdd", L=1.00, W=2.00, seq=p3_m1, dog=False),
        "P2_M1C": dict(kind="p", gates="up",   rail="avdd", L=0.50, W=2.00, seq=p2_m1c, dog=False),
        "P2_MOC": dict(kind="p", gates="up",   rail="avdd", L=0.50, W=2.00, seq=p2_moc, dog=False),
        "P3_M1C": dict(kind="p", gates="down", rail="avdd", L=0.50, W=2.00, seq=p3_m1c, dog=False),
        "P3_MOC": dict(kind="p", gates="down", rail="avdd", L=0.50, W=2.00, seq=p3_moc, dog=False),
        "P4A":    dict(kind="p", gates="up",   rail="avdd", L=1.00, W=2.00, seq=p4a_seq, dog=False),
        "P4B":    dict(kind="p", gates="up",   rail="avdd", L=1.00, W=2.00, seq=p4b_seq, dog=False),
        "P4C":    dict(kind="p", gates="up",   rail="avdd", L=1.00, W=2.00, seq=p4c_seq, dog=False),
        "P5A":    dict(kind="p", gates="down", rail="avdd", L=0.50, W=2.00, seq=p5a_seq, dog=False),
        "P5B":    dict(kind="p", gates="down", rail="avdd", L=0.50, W=2.00, seq=p5b_seq, dog=False),
        "P5D":    dict(kind="p", gates="down", rail="avdd", L=0.50, W=2.00, seq=p5d_seq, dog=False),
        "P5C":    dict(kind="p", gates="down", rail="avdd", L=0.50, W=2.00, seq=p5c_seq, dog=False),
        "P5E":    dict(kind="p", gates="down", rail="avdd", L=0.36, W=0.22, seq=p5e_seq, dog=True),
        "SW":     dict(kind="n", gates="dual", rail="avss", L=0.28, W=0.30, seq=sw_seq, dog=True),
    }


ROWS = _build_rows()


def _build_resistors() -> list[tuple[str, int, int, str, str]]:
    """49 active ppolyf_u_3k strips + 7 grounded dummies across 2 x 28-strip rows."""
    out = []
    out.append(("XRDUM_T0", 1, 0,  "avss", "avss"))
    out.append(("XRDUM_T1", 1, 9,  "avss", "avss"))
    out.append(("XRDUM_T2", 1, 26, "avss", "avss"))
    out.append(("XRDUM_T3", 1, 27, "avss", "avss"))

    for step in range(8):
        idx = 27 - step
        k = 8 - step
        n_in = "avdd" if idx == 27 else f"ru[{idx}]"
        n_out = f"ru[{idx - 1}]"
        if step % 2 == 0:
            out.append((f"XRU[{idx}]", 1, k, n_in, n_out))
        else:
            out.append((f"XRU[{idx}]", 1, k, n_out, n_in))

    tm_seq = [
        ("A", 7), ("B", 7), ("B", 6), ("A", 6),
        ("B", 5), ("A", 5), ("A", 4), ("B", 4),
        ("B", 3), ("A", 3), ("A", 2), ("B", 2),
        ("A", 1), ("B", 1), ("B", 0), ("A", 0),
    ]
    for pos, (ch, idx) in enumerate(tm_seq):
        k = 10 + pos
        step = 7 - idx
        p = "s1" if ch == "A" else "s2"
        rname = f"XRS1[{idx}]" if ch == "A" else f"XRS2[{idx}]"
        n_in = "avdd" if idx == 7 else f"{p}r[{idx}]"
        n_out = p if idx == 0 else f"{p}r[{idx - 1}]"
        if step % 2 == 0:
            out.append((rname, 1, k, n_in, n_out))
        else:
            out.append((rname, 1, k, n_out, n_in))

    out.append(("XRDUM_B0", 0, 0,  "avss", "avss"))
    out.append(("XRDUM_B1", 0, 26, "avss", "avss"))
    out.append(("XRDUM_B2", 0, 27, "avss", "avss"))

    for step in range(25):
        k = 1 + step
        if step < 20:
            idx = 19 - step
            rname = f"XRU[{idx}]"
            n_in = f"ru[{idx}]"
            n_out = "vref" if idx == 0 else f"ru[{idx - 1}]"
        else:
            idx = 4 - (step - 20)
            rname = f"XRL[{idx}]"
            n_in = "vref" if idx == 4 else f"rl[{idx}]"
            n_out = "avss" if idx == 0 else f"rl[{idx - 1}]"
        if step % 2 == 0:
            out.append((rname, 0, k, n_out, n_in))
        else:
            out.append((rname, 0, k, n_in, n_out))
    return out


RESISTORS = _build_resistors()


def fingers():
    for rname, row in ROWS.items():
        seq = row["seq"]
        for k in range(1, len(seq), 2):
            dev, g = seq[k]
            yield rname, dev, g, seq[k - 1], seq[k + 1], row["L"], row["W"]


def dummies():
    out = []
    for rname, dev, g, nl, nr, L, W in fingers():
        if dev == DUM:
            m = "nfet_03v3" if ROWS[rname]["kind"] == "n" else "pfet_03v3"
            b = "avss" if ROWS[rname]["kind"] == "n" else "avdd"
            out.append((nl, g, nr, b, m, L, W))
    return out


# =============================================================================
# Geometry Helpers
# =============================================================================

def _seg_width(nf: int, L: float) -> float:
    return _snap(2 * SD_END + nf * L + (nf - 1) * SD)


def _seg_xs(x0: float, nf: int, L: float) -> dict:
    gx = [_snap(x0 + SD_END + k * (L + SD)) for k in range(nf)]
    dx = [_snap(x0 + ENC + CON / 2)]
    for k in range(nf - 1):
        dx.append(_snap(gx[k] + L + SD / 2))
    dx.append(_snap(gx[-1] + L + SD_END - ENC - CON / 2))
    return dict(x0=x0, x1=_snap(x0 + _seg_width(nf, L)), gx=gx, dx=dx)


def _dog_xs(x0: float, nf: int, L: float) -> dict:
    gx = [_snap(x0 + DOG_END + k * (L + DOG_SD)) for k in range(nf)]
    dx = [_snap(x0 + DOG_HEAD / 2)]
    for k in range(nf - 1):
        dx.append(_snap(gx[k] + L + DOG_SD / 2))
    dx.append(_snap(gx[-1] + L + DOG_GAP + DOG_HEAD / 2))
    x1 = _snap(gx[-1] + L + DOG_END)
    return dict(x0=x0, x1=x1, gx=gx, dx=dx)


def _sd_contact_ys(cy0: float, cy1: float) -> list[float]:
    h = cy1 - cy0
    n = int((h - 2 * ENC - CON) // CON_PITCH) + 1
    y_mid = (cy0 + cy1) / 2
    y_bot = y_mid - (n - 1) * CON_PITCH / 2
    return [_snap(y_bot + i * CON_PITCH) for i in range(n)]


def _draw_tap(c: gf.Component, imp, x0: float, y0: float, x1: float, y1: float) -> int:
    _rect(c, LAYER.comp, x0, y0, x1, y1)
    _rect(c, imp, x0 - 0.18, y0 - 0.18, x1 + 0.18, y1 + 0.18)
    yc = (y0 + y1) / 2
    n = int((x1 - x0 - 2 * ENC - CON) // CON_PITCH) + 1
    xc0 = (x0 + x1) / 2 - (n - 1) * CON_PITCH / 2
    for k in range(n):
        xc = xc0 + k * CON_PITCH
        _rect(c, LAYER.contact, xc - CON / 2, yc - CON / 2, xc + CON / 2, yc + CON / 2)
    return n


def _via_grid(x0: float, y0: float, x1: float, y1: float,
              enc_x: float, enc_y: float, sp: float = VSP) -> list[tuple[float, float]]:
    w = x1 - x0 - 2 * enc_x
    h = y1 - y0 - 2 * enc_y
    nx = max(1, int((w - VIA) // (VIA + sp)) + 1)
    ny = max(1, int((h - VIA) // (VIA + sp)) + 1)
    gx = nx * VIA + (nx - 1) * sp
    gy = ny * VIA + (ny - 1) * sp
    ox = (x0 + x1 - gx) / 2
    oy = (y0 + y1 - gy) / 2
    return [(_snap(ox + ix * (VIA + sp)), _snap(oy + iy * (VIA + sp)))
            for ix in range(nx) for iy in range(ny)]


def _find_std_gds() -> str:
    for p in STD_GDS_PATHS:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"Could not find gf180mcu_as_sc_mcu7t3v3.gds in {STD_GDS_PATHS}")


def _stamp_stdcell(c: gf.Component, std_lay: kdb.Layout, cell_name: str,
                   ox: float, oy: float, flip_y: bool = False):
    sc = std_lay.cell(cell_name)
    if sc is None:
        raise ValueError(f"Cell {cell_name} not found in standard-cell GDS")
    trans = kdb.DCplxTrans(1.0, 0.0, flip_y, ox, oy)
    for li in std_lay.layer_indexes():
        info = std_lay.get_info(li)
        if (info.layer, info.datatype) not in STD_COPY_LAYERS:
            continue
        dst_li = c.kcl.layout.layer(info.layer, info.datatype)
        for sh in sc.shapes(li).each():
            if sh.is_text():
                continue
            if sh.is_box():
                poly = kdb.DPolygon(sh.dbox).transformed(trans)
            elif sh.is_polygon():
                poly = sh.dpolygon.transformed(trans)
            elif sh.is_path():
                poly = sh.dpath.polygon().transformed(trans)
            else:
                continue
            c.kdb_cell.shapes(dst_li).insert(poly)


# =============================================================================
# Main Layout Builder (Rev 2)
# =============================================================================

def ic_source() -> gf.Component:
    c = gf.Component("ic_source")

    cuts = {1: 0, 2: 0, 3: 0, 4: 0}
    ML = {1: LAYER.metal1, 2: LAYER.metal2, 3: LAYER.metal3, 4: LAYER.metal4, 5: LAYER.metal5}
    VL = {1: LAYER.via1, 2: LAYER.via2, 3: LAYER.via3, 4: LAYER.via4}

    via_reqs: list = []
    via_seen: set = set()
    net_ctx = ['']

    def via(k: int, x: float, y: float, order: tuple = ORDER_BUS, net: str = '', lo_enc: float = 0.06,
            group: str | None = None, margin: float = 0.02, optional: bool = False):
        """Two-cut via. The single-cut landing pads of the previous revision are drawn here (same
        connectivity); the cuts are placed by _resolve_vias() once every shape exists: the first
        direction of order whose 2-cut bar touches only its own net on both metals and adds no
        spacing / notch error."""
        x, y = _snap(x), _snap(y)
        p_lo = VIA / 2 + lo_enc
        _rect(c, ML[k], x - p_lo, y - p_lo, x + p_lo, y + p_lo)
        p_top = (VIA / 2 + M5_ENC) if k == 4 else PAD / 2
        _rect(c, ML[k + 1], x - p_top, y - p_top, x + p_top, y + p_top)
        key = (k, x, y)
        if key in via_seen:
            return
        via_seen.add(key)
        via_reqs.append(dict(k=k, x=x, y=y, order=tuple(order), net=net or net_ctx[0], lo_enc=lo_enc,
                             group=group, margin=margin, optional=optional))

    def _resolve_vias():
        ly = c.kcl.layout
        dbu = ly.dbu

        def d2i(v):
            return int(round(v / dbu))

        def ibox(x0, y0, x1, y1):
            return kdb.Box(d2i(x0), d2i(y0), d2i(x1), d2i(y1))

        mreg = {m: kdb.Region(c.kdb_cell.shapes(ly.layer(*MLN[m]))).merged() for m in MLN}
        placed = {k: [] for k in VLN}         # cut centres already fixed (all generators)
        for k in VLN:
            for sh in c.kdb_cell.shapes(ly.layer(*VLN[k])).each():
                b = sh.bbox()
                placed[k].append(((b.left + b.right) / 2 * dbu, (b.bottom + b.top) / 2 * dbu))
        pending = {k: {} for k in VLN}
        for i, r in enumerate(via_reqs):
            pending[r['k']][i] = (r['x'], r['y'])
        cut_min = VIA + 0.30                  # centre distance on one axis: 0.30 cut space (V.2a 0.26)
        mg = [0.02]

        def cut_clear(k, i, pts):
            for (px, py) in pts:
                for (qx, qy) in placed[k]:
                    if abs(px - qx) < cut_min - 1e-6 and abs(py - qy) < cut_min - 1e-6:
                        return False
                for j, (qx, qy) in pending[k].items():
                    if j != i and abs(px - qx) < cut_min - 1e-6 and abs(py - qy) < cut_min - 1e-6:
                        return False
            return True

        def pad_box(m, pts, d, lo_enc, is_top):
            if m == 5:
                ea = ep = M5_ENC
            elif d in ('H', 'V', 'N', 'S'):
                ea = 0.06 if is_top else 0.01
                ep = 0.06
            else:
                ea = 0.06
                ep = 0.06 if is_top else lo_enc
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            horiz = d in ('h', 'e', 'w', 'H')
            ex, ey = (ea, ep) if horiz else (ep, ea)
            return (min(xs) - VIA / 2 - ex, min(ys) - VIA / 2 - ey,
                    max(xs) + VIA / 2 + ex, max(ys) + VIA / 2 + ey)

        def metal_ok(m, bx):
            e = kdb.Region(ibox(*bx))
            if mreg[m].interacting(e).count() != 1:
                return False
            sp = d2i(MSPACE[m] + mg[0])
            win = kdb.Region(ibox(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5))
            loc = mreg[m] & win
            other = loc.not_interacting(e)                    # other nets (or far same-net pieces)
            if e.separation_check(other, sp).count():
                return False
            own = loc.interacting(e)                          # no new notch on the own polygon
            return (own + e).merged().space_check(sp).count() <= own.space_check(sp).count()

        def try_place(i, r, d):
            """Check direction d for request i; on success commit it to mreg / placed."""
            k, x, y = r['k'], r['x'], r['y']
            mg[0] = r['margin']
            pts = [(_snap(x + dx), _snap(y + dy)) for dx, dy in VIA_DIRS[d]]
            if not cut_clear(k, i, pts):
                return None
            b_lo = pad_box(k, pts, d, r['lo_enc'], False)
            b_hi = pad_box(k + 1, pts, d, r['lo_enc'], True)
            if not (metal_ok(k, b_lo) and metal_ok(k + 1, b_hi)):
                return None
            for m, bx in ((k, b_lo), (k + 1, b_hi)):
                mreg[m] = (mreg[m] + kdb.Region(ibox(*bx))).merged()
            placed[k].extend(pts)
            return (d, pts, b_lo, b_hi)

        def draw(i, r, res):
            k = r['k']
            pending[k].pop(i, None)
            if res is None and r['optional']:
                pts = []                              # a Metal1 bridge carries this column instead
                r['dir'] = '-'
            elif res is None:
                pts = [(r['x'], r['y'])]
                placed[k].extend(pts)
                r['dir'] = '1'
            else:
                d, pts, b_lo, b_hi = res
                r['dir'] = d
                _rect(c, ML[k], *b_lo)
                _rect(c, ML[k + 1], *b_hi)
            for (px, py) in pts:
                _rect(c, VL[k], px - VIA / 2, py - VIA / 2, px + VIA / 2, py + VIA / 2)
                cuts[k] += 1

        def single(i, r):
            res = None
            for d in r['order']:
                res = try_place(i, r, d)
                if res:
                    break
            draw(i, r, res)

        # groups first: every S/D via of one row (matched devices share rows) takes the same bar
        # direction, the first one that passes for all of them, so partners get identical metal
        groups: dict = {}
        for i, r in enumerate(via_reqs):
            if r.get('group'):
                groups.setdefault(r['group'], []).append(i)
        for gname, idx in groups.items():
            done = False
            for d in via_reqs[idx[0]]['order']:
                snap_m = {m: mreg[m].dup() for m in mreg}
                snap_p = {k: len(placed[k]) for k in placed}
                results = []
                for i in idx:
                    res = try_place(i, via_reqs[i], d)
                    if res is None:
                        break
                    results.append(res)
                if len(results) == len(idx):
                    for i, res in zip(idx, results):
                        draw(i, via_reqs[i], res)
                    done = True
                    break
                for m in snap_m:
                    mreg[m] = snap_m[m]
                for k in snap_p:
                    del placed[k][snap_p[k]:]
            if not done:
                for i in idx:
                    via_reqs[i]['group'] = None
                    via_reqs[i]['split'] = gname
        for i, r in enumerate(via_reqs):
            if 'dir' not in r:
                single(i, r)

    def gate_head(xc: float, yg_f: float, L: float, mode: str = 'c', dog: bool = False,
                  x_span: tuple | None = None) -> list:
        """Poly contact head with >= 2 contacts and its Metal1 landing. A gate of L >= 0.83 um takes
        two contacts in its own head; a narrower one gets a 0.83 um head ('c' centred, 'l' / 'r'
        grown away from the neighbour) or the strap x_span across the fingers of one device."""
        hw0 = max(L, HEAD) / 2
        if x_span is not None:
            hx0, hx1 = x_span
        elif 2 * hw0 >= HEAD2 - 1e-9:
            hx0, hx1 = xc - hw0, xc + hw0
        elif mode == 'c':
            hx0, hx1 = xc - HEAD2 / 2, xc + HEAD2 / 2
        elif mode == 'l':
            hx0, hx1 = xc + hw0 - HEAD2, xc + hw0
        else:
            hx0, hx1 = xc - hw0, xc - hw0 + HEAD2
        _rect(c, LAYER.poly2, hx0, yg_f - HEAD / 2, hx1, yg_f + HEAD / 2)
        n = int((hx1 - hx0 - 2 * ENC - CON + 1e-6) // CON_PITCH) + 1
        xm = (hx0 + hx1) / 2
        cxs = [_snap(xm + (j - (n - 1) / 2) * CON_PITCH) for j in range(n)]
        for cx in cxs:
            _rect(c, LAYER.contact, cx - CON / 2, yg_f - CON / 2, cx + CON / 2, yg_f + CON / 2)
        hm = COL / 2 if dog else PAD / 2
        _rect(c, LAYER.metal1, cxs[0] - COL / 2, yg_f - hm, cxs[-1] + COL / 2, yg_f + hm)
        gate_cons.append(n)
        return cxs

    gate_cons: list = []

    def via_stack_grid(x: float, y: float, k_lo: int, k_hi: int, nx: int = 2, ny: int = 2):
        step = VIA + VSP
        ox = -(nx - 1) * step / 2
        oy = -(ny - 1) * step / 2
        xs = [_snap(x + ox + ix * step) for ix in range(nx)]
        ys = [_snap(y + oy + iy * step) for iy in range(ny)]
        hx = (nx - 1) * step / 2 + PAD / 2
        hy = (ny - 1) * step / 2 + PAD / 2
        for k in range(k_lo, k_hi + 1):
            for vx in xs:
                for vy in ys:
                    _rect(c, VL[k], vx - VIA / 2, vy - VIA / 2, vx + VIA / 2, vy + VIA / 2)
                    cuts[k] += 1
            _rect(c, ML[k], x - hx, y - hy, x + hx, y + hy)
            p_top = ((nx - 1) * step / 2 + VIA / 2 + M5_ENC) if k == 4 else hx
            q_top = ((ny - 1) * step / 2 + VIA / 2 + M5_ENC) if k == 4 else hy
            _rect(c, ML[k + 1], x - p_top, y - q_top, x + p_top, y + q_top)

    # -----------------------------------------------------------------
    # 1. Bottom-Left: 2 x 28-strip ppolyf_u_3k Resistor Array + Guard Ring
    # -----------------------------------------------------------------
    x_gr_l0, x_gr_l1 = 3.00, 3.40
    x_r0_c = 5.10
    res_cx = [_snap(x_r0_c + k * RES_PITCH) for k in range(28)]
    x_res_min = _snap(res_cx[0] - RES_W / 2)
    x_res_max = _snap(res_cx[-1] + RES_W / 2)
    x_gr_r0, x_gr_r1 = 47.30, 47.70

    res_row_y0 = {0: 2.20, 1: 26.90}
    res_yc_bot = {r: _snap(y0 - RES_CON_OFF) for r, y0 in res_row_y0.items()}
    res_yc_top = {r: _snap(y0 + RES_L + RES_CON_OFF) for r, y0 in res_row_y0.items()}

    y_gr_b0, y_gr_b1 = 0.00, 0.40
    y_gr_t0, y_gr_t1 = 48.70, 49.10

    for r_idx, y0 in res_row_y0.items():
        y1 = _snap(y0 + RES_L)
        y_poly0 = _snap(y0 - RES_POLY_EXT)
        y_poly1 = _snap(y1 + RES_POLY_EXT)
        _rect(c, LYR_RESIS, x_res_min - RES_RESIS_OV, y_poly0 - RES_RESIS_OV,
              x_res_max + RES_RESIS_OV, y_poly1 + RES_RESIS_OV)
        _rect(c, LYR_SAB, x_res_min - RES_SAB_OV_W, y0 - RES_SAB_OV_L,
              x_res_max + RES_SAB_OV_W, y1 + RES_SAB_OV_L)
        _rect(c, LAYER.pplus, x_res_min - RES_PP_OV_W, y0 - RES_PP_EXT,
              x_res_max + RES_PP_OV_W, y0)
        _rect(c, LAYER.pplus, x_res_min - RES_PP_OV_W, y1,
              x_res_max + RES_PP_OV_W, y1 + RES_PP_EXT)
        yc_b, yc_t = res_yc_bot[r_idx], res_yc_top[r_idx]
        for k in range(28):
            xc = res_cx[k]
            _rect(c, LAYER.poly2, xc - RES_W / 2, y_poly0, xc + RES_W / 2, y_poly1)
            _rect(c, LYR_RESMK, xc - RES_W / 2, y0, xc + RES_W / 2, y1)
            for yc in (yc_b, yc_t):
                for dx in (-0.24, 0.24):
                    _rect(c, LAYER.contact, xc + dx - CON / 2, yc - CON / 2,
                          xc + dx + CON / 2, yc + CON / 2)
                _rect(c, LAYER.metal1, xc - 0.45, yc - 0.18, xc + 0.45, yc + 0.18)

    tap_cuts = 0
    tap_cuts += _draw_tap(c, LAYER.pplus, x_gr_l0, y_gr_b0, x_gr_r1, y_gr_b1)
    tap_cuts += _draw_tap(c, LAYER.pplus, x_gr_l0, y_gr_t0, x_gr_r1, y_gr_t1)
    for vx0, vx1 in ((x_gr_l0, x_gr_l1), (x_gr_r0, x_gr_r1)):
        _rect(c, LAYER.comp, vx0, y_gr_b0, vx1, y_gr_t1)
        _rect(c, LAYER.pplus, vx0 - 0.18, y_gr_b0 - 0.18, vx1 + 0.18, y_gr_t1 + 0.18)
        _rect(c, LAYER.metal1, vx0, y_gr_b0, vx1, y_gr_t1)
        xc_v = (vx0 + vx1) / 2
        nv = int((y_gr_t0 - y_gr_b1 - 0.60 - CON) // CON_PITCH) + 1
        yc0_v = (y_gr_b1 + y_gr_t0) / 2 - (nv - 1) * CON_PITCH / 2
        for kv in range(nv):
            yc_v = yc0_v + kv * CON_PITCH
            _rect(c, LAYER.contact, xc_v - CON / 2, yc_v - CON / 2,
                  xc_v + CON / 2, yc_v + CON / 2)
            tap_cuts += 1
    _rect(c, LAYER.metal1, x_gr_l0, y_gr_b0 - 0.10, x_gr_r1, y_gr_b1 + 0.10)
    _rect(c, LAYER.metal1, x_gr_l0, y_gr_t0 - 0.10, x_gr_r1, y_gr_t1 + 0.10)

    # Dummy ties
    _rect(c, LAYER.metal1, res_cx[0] - 0.20, res_yc_top[1] - 0.18, res_cx[0] + 0.20, y_gr_t1)
    _rect(c, LAYER.metal1, x_gr_l0, res_yc_bot[1] - 0.18, res_cx[0] + 0.45, res_yc_bot[1] + 0.18)
    _rect(c, LAYER.metal1, res_cx[9] - 0.20, res_yc_top[1] - 0.18, res_cx[9] + 0.20, y_gr_t1)
    _rect(c, LAYER.metal1, res_cx[9] - 0.20, 24.35, res_cx[9] + 0.20, res_yc_bot[1] + 0.18)
    _rect(c, LAYER.metal1, res_cx[9] - 0.20, 24.35, x_gr_r1, 24.75)
    for k in (26, 27):
        _rect(c, LAYER.metal1, res_cx[k] - 0.20, res_yc_top[1] - 0.18, res_cx[k] + 0.20, y_gr_t1)
    _rect(c, LAYER.metal1, res_cx[26] - 0.45, res_yc_bot[1] - 0.18, x_gr_r1, res_yc_bot[1] + 0.18)
    _rect(c, LAYER.metal1, res_cx[0] - 0.20, y_gr_b0, res_cx[0] + 0.20, res_yc_bot[0] + 0.18)
    _rect(c, LAYER.metal1, x_gr_l0, res_yc_top[0] - 0.18, res_cx[0] + 0.45, res_yc_top[0] + 0.18)
    for k in (26, 27):
        _rect(c, LAYER.metal1, res_cx[k] - 0.20, y_gr_b0, res_cx[k] + 0.20, res_yc_bot[0] + 0.18)
    _rect(c, LAYER.metal1, res_cx[26] - 0.45, res_yc_top[0] - 0.18, x_gr_r1, res_yc_top[0] + 0.18)

    # Reference divider pure-M1 serpentine
    for step in range(7):
        k_hi = 8 - step
        k_lo = k_hi - 1
        yc = res_yc_top[1] if step % 2 == 0 else res_yc_bot[1]
        _rect(c, LAYER.metal1, res_cx[k_lo] - 0.45, yc - 0.18, res_cx[k_hi] + 0.45, yc + 0.18)
    _rect(c, LAYER.metal1, res_cx[1] - 0.20, res_yc_top[0] - 0.18, res_cx[1] + 0.20, res_yc_bot[1] + 0.18)
    for step in range(24):
        k_lo = 1 + step
        k_hi = k_lo + 1
        yc = res_yc_bot[0] if step % 2 == 0 else res_yc_top[0]
        _rect(c, LAYER.metal1, res_cx[k_lo] - 0.45, yc - 0.18, res_cx[k_hi] + 0.45, yc + 0.18)
    _rect(c, LAYER.metal1, res_cx[25] - 0.20, y_gr_b0, res_cx[25] + 0.20, res_yc_bot[0] + 0.18)

    # Order-2 Thue-Morse XRS1/XRS2
    for k_lo in (11, 15, 19, 23):
        _rect(c, LAYER.metal1, res_cx[k_lo] - 0.45, res_yc_top[1] - 0.18,
              res_cx[k_lo + 1] + 0.45, res_yc_top[1] + 0.18)
    for k_lo, k_hi in ((10, 13), (14, 17), (18, 21), (22, 25)):
        via(1, res_cx[k_lo], res_yc_top[1])
        via(1, res_cx[k_hi], res_yc_top[1])
        _rect(c, LAYER.metal2, res_cx[k_lo] - PAD / 2, res_yc_top[1] - TRK_W / 2,
              res_cx[k_hi] + PAD / 2, res_yc_top[1] + TRK_W / 2)
    for k_lo in (10, 17):
        _rect(c, LAYER.metal1, res_cx[k_lo] - 0.45, res_yc_bot[1] - 0.18,
              res_cx[k_lo + 1] + 0.45, res_yc_bot[1] + 0.18)
    y_res_b1 = 27.25
    for k_lo, k_hi in ((12, 14), (16, 19), (20, 22)):
        for kx in (k_lo, k_hi):
            via(1, res_cx[kx], res_yc_bot[1])
            _rect(c, LAYER.metal2, res_cx[kx] - TRK_W / 2, res_yc_bot[1] - PAD / 2,
                  res_cx[kx] + TRK_W / 2, y_res_b1 + TRK_W / 2)
        _rect(c, LAYER.metal2, res_cx[k_lo] - TRK_W / 2, y_res_b1 - TRK_W / 2,
              res_cx[k_hi] + TRK_W / 2, y_res_b1 + TRK_W / 2)
    y_res_b2 = 25.65
    for k_lo, k_hi in ((13, 15), (21, 23)):
        for kx in (k_lo, k_hi):
            via(1, res_cx[kx], res_yc_bot[1])
            _rect(c, LAYER.metal2, res_cx[kx] - TRK_W / 2, y_res_b2 - TRK_W / 2,
                  res_cx[kx] + TRK_W / 2, res_yc_bot[1] + PAD / 2)
        _rect(c, LAYER.metal2, res_cx[k_lo] - TRK_W / 2, y_res_b2 - TRK_W / 2,
              res_cx[k_hi] + TRK_W / 2, y_res_b2 + TRK_W / 2)

    # -----------------------------------------------------------------
    # 2. Dedicated Conflict-Free M3 Vertical Lanes (Rev 2 Low-C Pole Placement!)
    # -----------------------------------------------------------------
    xv = {
        "vref":    48.70,
        "s1":      49.55,
        "s2":      50.35,
        "avdd_r":  51.15,
        "sl1":     53.00,
        "sl2":     57.20,
        "dl":      59.00,
        "vg":      61.40,
        "nb":      69.50,
        "ts":      70.80,
        "fh1":     74.40,     # centered right at 14-14 boundary -> zero fh1-fh2 overlap!
        "fh2":     75.50,     # centered right at 14-14 boundary -> short 13 um run to XN1/XN2!
        "d1":      76.80,
        "d2":      78.40,
        "vcasp":   83.20,
        "a":       85.60,     # strictly west of XMOC & iout (10.2 um from iout -> C(a,iout) ~ 0!)
        "ibias":   87.20,
        "vcasn":   91.60,
        "iout":    95.80,     # strictly east of XM1C & a!
    }

    # --- Resistor escapes to channel M3 lanes ---
    y_s1_m2 = res_yc_bot[1]                           # 26.45
    via(1, res_cx[25], y_s1_m2)
    x_s1_up = xv["avdd_r"]                            # 51.15: free Metal3 above the avdd_r stub
    _rect(c, LAYER.metal2, res_cx[25] - PAD / 2, y_s1_m2 - TRK_W / 2,
          x_s1_up + PAD / 2, y_s1_m2 + TRK_W / 2)
    via(2, x_s1_up, y_s1_m2, ('s', 'v', 'n', 'e', 'w', 'h'), net="s1")
    _rect(c, LAYER.metal3, x_s1_up - M3_W / 2, y_s1_m2 - PAD / 2, x_s1_up + M3_W / 2, 32.70 + PAD / 2)
    via(2, x_s1_up, 32.70, ('s', 'v', 'n', 'e', 'w', 'h'), net="s1")

    y_s2_m2 = y_res_b2                                # 25.65
    via(1, res_cx[24], res_yc_bot[1])
    _rect(c, LAYER.metal2, res_cx[24] - TRK_W / 2, y_s2_m2 - TRK_W / 2,
          res_cx[24] + TRK_W / 2, res_yc_bot[1] + PAD / 2)
    _rect(c, LAYER.metal2, res_cx[24] - TRK_W / 2, y_s2_m2 - TRK_W / 2,
          xv["s2"] + PAD / 2, y_s2_m2 + TRK_W / 2)
    via(2, xv["s2"], y_s2_m2)

    y_avdd_m2 = 24.85
    for kx in (8, 10):
        via(1, res_cx[kx], res_yc_bot[1])
        _rect(c, LAYER.metal2, res_cx[kx] - TRK_W / 2, y_avdd_m2 - TRK_W / 2,
              res_cx[kx] + TRK_W / 2, res_yc_bot[1] + PAD / 2)
    _rect(c, LAYER.metal2, res_cx[8] - TRK_W / 2, y_avdd_m2 - TRK_W / 2,
          xv["avdd_r"] + PAD / 2, y_avdd_m2 + TRK_W / 2)
    via(2, xv["avdd_r"], y_avdd_m2)

    y_vref_m2 = 23.45
    for kx in (20, 21):
        via(1, res_cx[kx], res_yc_top[0])
        _rect(c, LAYER.metal2, res_cx[kx] - TRK_W / 2, res_yc_top[0] - PAD / 2,
              res_cx[kx] + TRK_W / 2, y_vref_m2 + TRK_W / 2)
    _rect(c, LAYER.metal2, res_cx[20] - TRK_W / 2, y_vref_m2 - TRK_W / 2,
          xv["vref"] + PAD / 2, y_vref_m2 + TRK_W / 2)
    via(2, xv["vref"], y_vref_m2)

    # Grounded avss M3 Faraday shields over vref, s1, s2 escapes
    _rect(c, LAYER.metal3, res_cx[20] - 0.70, y_vref_m2 - 0.55, x_gr_r1, y_vref_m2 + 0.55)
    _rect(c, LAYER.metal3, res_cx[24] - 0.70, y_s2_m2 - 0.35, x_gr_r1, y_s1_m2 + 0.55)
    _rect(c, LAYER.metal3, 47.50 - PAD / 2, 22.65 - PAD / 2, 47.50 + PAD / 2, 27.40 + PAD / 2)
    for y_sh in (22.65, 27.40):
        via(1, 47.50, y_sh)
        via(2, 47.50, y_sh)

    # -----------------------------------------------------------------
    # 3. Bottom-Right: ALL 28 Analog MOSFETs (Rev 2 Swapped NMOS & Isolated Cascodes)
    # -----------------------------------------------------------------
    x_mos0 = 52.00

    y_avss_rails = [0.20, 7.50, 13.80, 21.10]         # T_N0..T_N3
    y_avdd_rails = [22.80, 31.60, 38.90, 46.20]       # T_P0..T_P3

    row_spec = {
        # N0, N1 (XNB:XNCS) at bottom
        "N0":     dict(x0=x_mos0, cy0=1.00,  cy1=3.00,  yg=3.50,  yr=y_avss_rails[0]),
        "N1":     dict(x0=x_mos0, cy0=4.70,  cy1=6.70,  yg=4.20,  yr=y_avss_rails[1]),
        # N2 (XNB14 + XNC1/XNC2/XND1/XND2) in middle
        "N2A":    dict(x0=x_mos0, cy0=8.30,  cy1=10.30, yg=10.80, yr=y_avss_rails[1]),
        "N2C":    dict(x0=78.00,  cy0=8.30,  cy1=9.30,  yg=9.85,  yr=y_avss_rails[1]),
        "N2D":    dict(x0=82.60,  cy0=8.30,  cy1=9.30,  yg=9.85,  yr=y_avss_rails[1]),
        "N2E":    dict(x0=87.20,  cy0=8.30,  cy1=9.30,  yg=9.85,  yr=y_avss_rails[1]),
        "N2F":    dict(x0=92.40,  cy0=8.30,  cy1=12.30, yg=12.85, yr=y_avss_rails[1]),
        # N3, N4 (XN1:XN2 14-14) right beneath P0/P1!
        "N3":     dict(x0=x_mos0, cy0=14.60, cy1=16.60, yg=17.10, yr=y_avss_rails[2]),
        "N4":     dict(x0=x_mos0, cy0=18.30, cy1=20.30, yg=17.80, yr=y_avss_rails[3]),
        # P0, P1 (XIA:XIR 14-14, dual-sided isolated gates!)
        "P0":     dict(x0=x_mos0, cy0=24.20, cy1=26.20, yg=23.65, yr=y_avdd_rails[0]),
        "P1":     dict(x0=x_mos0, cy0=28.00, cy1=30.00, yg=30.55, yr=y_avdd_rails[1]),
        # P2, P3 (XM1:XMO 2x2 quad; XM1C left [86.3..90.74], XMOC right [92.1..96.54]!)
        "P2_M1":  dict(x0=x_mos0, cy0=32.40, cy1=34.40, yg=34.90, yr=y_avdd_rails[1]),
        "P2_MO":  dict(x0=69.00,  cy0=32.40, cy1=34.40, yg=34.90, yr=y_avdd_rails[1]),
        "P3_MO":  dict(x0=x_mos0, cy0=36.10, cy1=38.10, yg=35.60, yr=y_avdd_rails[2]),
        "P3_M1":  dict(x0=69.00,  cy0=36.10, cy1=38.10, yg=35.60, yr=y_avdd_rails[2]),
        "P2_M1C": dict(x0=86.30,  cy0=32.40, cy1=34.40, yg=34.90, yr=y_avdd_rails[1]),
        "P2_MOC": dict(x0=92.10,  cy0=32.40, cy1=34.40, yg=34.90, yr=y_avdd_rails[1]),
        "P3_M1C": dict(x0=86.30,  cy0=36.10, cy1=38.10, yg=35.60, yr=y_avdd_rails[2]),
        "P3_MOC": dict(x0=92.10,  cy0=36.10, cy1=38.10, yg=35.60, yr=y_avdd_rails[2]),
        # P4, P5
        "P4A":    dict(x0=x_mos0, cy0=39.70, cy1=41.70, yg=42.20, yr=y_avdd_rails[2]),
        "P4B":    dict(x0=69.00,  cy0=39.70, cy1=41.70, yg=42.20, yr=y_avdd_rails[2]),
        "P4C":    dict(x0=92.00,  cy0=39.70, cy1=41.70, yg=42.20, yr=y_avdd_rails[2]),
        "P5A":    dict(x0=x_mos0, cy0=43.40, cy1=45.40, yg=42.90, yr=y_avdd_rails[3]),
        "P5B":    dict(x0=56.80,  cy0=43.40, cy1=45.40, yg=42.90, yr=y_avdd_rails[3]),
        "P5D":    dict(x0=61.60,  cy0=43.40, cy1=45.40, yg=42.90, yr=y_avdd_rails[3]),
        "P5C":    dict(x0=66.40,  cy0=43.40, cy1=45.40, yg=42.90, yr=y_avdd_rails[3]),
        "P5E":    dict(x0=74.50,  cy0=44.29, cy1=44.51, yg=43.65, yr=y_avdd_rails[3]),
        # SW (XSA+XSG) right east of isolated XCU (x_ct = 80.55, y_ct = 65.00; x0 = 79.49!)
        "SW":     dict(x0=79.49,  cy0=64.85, cy1=65.15, yg=64.20, yr=47.75),
    }

    geo = {}
    dev_pts = defaultdict(list)
    for rname, row in ROWS.items():
        sp = row_spec[rname]
        seq = row["seq"]
        nf = len(seq) // 2
        g = _dog_xs(sp["x0"], nf, row["L"]) if row["dog"] else _seg_xs(sp["x0"], nf, row["L"])
        geo[rname] = g
        y_mid = (sp["cy0"] + sp["cy1"]) / 2
        for k in range(nf):
            dev, _gn = seq[2 * k + 1]
            if dev != DUM:
                dev_pts[dev].append((g["gx"][k] + row["L"] / 2, y_mid))

    # Centroid check on all 6 matched precision pairs (XM1C/XMOC are cascodes with 1/(gm*ro) sensitivity)
    centroid_err = {}
    matched_groups = (
        ("OTA_NMOS_sinks", ("XN1", "XN2")),
        ("Bias_NMOS_core", ("XNB", "XNCS")),
        ("OTA_PMOS_pair",  ("XIA", "XIR")),
        ("Pass_mirror",    ("XM1", "XMO")),
        ("OTA_PMOS_load",  ("XPL1", "XPL2")),
    )
    for _gname, devs in matched_groups:
        pts_map = {d: [p for p in dev_pts[d] if p[1] < 7.2] for d in devs} \
                  if devs == ("XNB", "XNCS") else {d: dev_pts[d] for d in devs}
        all_pts = [p for d in devs for p in pts_map[d]]
        gx0 = sum(p[0] for p in all_pts) / len(all_pts)
        gy0 = sum(p[1] for p in all_pts) / len(all_pts)
        for d in devs:
            cx = sum(p[0] for p in pts_map[d]) / len(pts_map[d])
            cy = sum(p[1] for p in pts_map[d]) / len(pts_map[d])
            centroid_err[d] = (round(cx - gx0, 4), round(cy - gy0, 4))

    r_pts = {"XRS1": [], "XRS2": []}
    for rname, r_idx, col, _nb, _nt in RESISTORS:
        if rname.startswith("XRS1"):
            r_pts["XRS1"].append((res_cx[col], res_row_y0[r_idx] + RES_L / 2))
        elif rname.startswith("XRS2"):
            r_pts["XRS2"].append((res_cx[col], res_row_y0[r_idx] + RES_L / 2))
    all_rp = r_pts["XRS1"] + r_pts["XRS2"]
    rgx = sum(p[0] for p in all_rp) / len(all_rp)
    rgy = sum(p[1] for p in all_rp) / len(all_rp)
    for d in ("XRS1", "XRS2"):
        cx = sum(p[0] for p in r_pts[d]) / len(r_pts[d])
        cy = sum(p[1] for p in r_pts[d]) / len(r_pts[d])
        centroid_err[d] = (round(cx - rgx, 4), round(cy - rgy, 4))

    # Rev 2 over-diffusion M2 tracks: wide 1.40-1.50 um pitch on fh1/fh2/ts, zero a-iout overlap!
    TRK_Y = {
        "N0":     {"nb":  1.65, "vcasp": 2.35},
        "N1":     {"nb":  5.35, "vcasp": 6.05},
        "N2A":    {"nb":  9.90},
        "N2C":    {"fh1": 8.45, "dl":  9.15},
        "N2D":    {"fh2": 8.45, "vg":  9.15},
        "N2E":    {"ncm": 8.45, "vcasn": 9.15},
        "N2F":    {"ncm": 8.45},
        # N3 (14-14): fh1 left [53..74.4], fh2 right [75.5..97] -> SAME Y track, zero overlap!
        "N3":     {"fh1": 15.60, "fh2": 15.60},
        # N4 (14-14): fh2 left [53..75.5] @ 18.60, fh1 right [74.4..97] @ 20.00 -> 1.40 um pitch!
        "N4":     {"fh2": 18.60, "fh1": 20.00},
        # P0 (14-14): fh1 left & fh2 right share 24.45; ts at 25.95 -> 1.50 um pitch (1.12 um gap)!
        "P0":     {"fh1": 24.45, "fh2": 24.45, "ts": 25.95},
        # P1 (14-14): fh2 left @ 28.25, ts @ 29.00, fh1 right @ 29.75 (half-length bars!)
        "P1":     {"fh2": 28.25, "ts": 29.00, "fh1": 29.75},
        # P2 & P3: a strictly west (85.6..90.7), iout strictly east (92.1..96.5)!
        "P2_M1":  {"s1": 32.70, "d1": 34.10},
        "P2_MO":  {"s2": 33.40, "d2": 32.70},
        "P2_M1C": {"d1": 34.10, "a":  33.40},
        "P2_MOC": {"d2": 32.70, "iout": 34.10},
        "P3_MO":  {"s2": 36.40, "d2": 37.80},
        "P3_M1":  {"s1": 37.10, "d1": 36.40},
        "P3_M1C": {"d1": 36.40, "a":  37.10},
        "P3_MOC": {"d2": 37.80, "iout": 36.40},
        "P4A":    {"sl1": 40.35, "sl2": 41.05},
        "P4B":    {"ts": 40.00, "ibias": 40.70, "nb": 41.40},
        "P4C":    {"vcasn": 40.70},
        "P5A":    {"sl1": 44.05, "dl": 44.75},
        "P5B":    {"sl2": 44.05, "vg": 45.45},
        "P5D":    {"vcasp": 44.05, "pcm": 44.75},
        "P5C":    {"pcm": 44.75},
        "P5E":    {},
        "SW":     {},
    }

    trk_xs = defaultdict(list)
    gate_xs = defaultdict(list)
    sd_single: list = []                  # one-contact S/D heads of the dog-bone devices (exceptions)
    sd_contacts = {}

    for rname, row in ROWS.items():
        sp = row_spec[rname]
        g = geo[rname]
        seq = row["seq"]
        L, W = row["L"], row["W"]
        cy0, cy1, yg, yr = sp["cy0"], sp["cy1"], sp["yg"], sp["yr"]
        ym = _snap((cy0 + cy1) / 2)
        rail = row["rail"]

        if row["dog"]:
            _rect(c, LAYER.comp, g["x0"], cy0, g["x1"], cy1)
            sd_contacts[rname] = 1
            seq_nets = [seq[2 * j] for j in range(len(g["dx"]))]
            for j, (x, net) in enumerate(zip(g["dx"], seq_nets)):
                _rect(c, LAYER.comp, x - DOG_HEAD / 2, ym - DOG_HEAD / 2,
                      x + DOG_HEAD / 2, ym + DOG_HEAD / 2)
                _rect(c, LAYER.contact, x - CON / 2, ym - CON / 2, x + CON / 2, ym + CON / 2)
                _rect(c, LAYER.metal1, x - COL / 2, ym - COL / 2, x + COL / 2, ym + COL / 2)
                if net == rail and rname == "P5E":
                    _rect(c, LAYER.metal1, x - 0.40 - COL / 2, ym - COL / 2, x + COL / 2, ym + COL / 2)
                    _rect(c, LAYER.metal1, x - 0.40 - COL / 2, ym - COL / 2, x - 0.40 + COL / 2, yr)
            seq_fings = [seq[2 * k + 1] for k in range(len(g["gx"]))]
            for k, (x, (dev, gnet)) in enumerate(zip(g["gx"], seq_fings)):
                xc = _snap(x + L / 2)
                if rname == "SW":
                    # heads 0.5 um further out than Rev 2: the 2-cut ct column and the wider
                    # 2-contact heads would otherwise add ct-phi coupling (see CT_DIR)
                    if dev == "XSA":
                        yg_f, pe = 63.70, cy1 + ENDCAP
                    else:
                        yg_f, pe = 66.30, cy0 - ENDCAP
                elif rname == "P5E":
                    if dev == "XSU1":
                        yg_f, pe = 45.15, cy0 - ENDCAP
                    else:
                        yg_f, pe = 43.65, cy1 + ENDCAP
                else:
                    yg_f, pe = yg, cy1 + ENDCAP
                _rect(c, LAYER.poly2, x, min(pe, yg_f), x + L, max(pe, yg_f))
                if dev == "XSG":
                    # head grown east only, away from ct: C(ct,phi2) stays at its Rev 2 value
                    cxs = gate_head(xc, yg_f, L, dog=True, x_span=(x, x + 1.07))
                    gate_xs[(rname, gnet)].append((_snap((cxs[0] + cxs[-1]) / 2), yg_f))
                else:
                    gate_head(xc, yg_f, L, 'c', dog=True)
                    gate_xs[(rname, gnet)].append((xc, yg_f))
            for j, (x, net) in enumerate(zip(g["dx"], seq_nets)):
                sd_single.append((x, ym, net, rname))
            continue

        _rect(c, LAYER.comp, g["x0"], cy0, g["x1"], cy1)
        cys = _sd_contact_ys(cy0, cy1)
        sd_contacts[rname] = len(cys)
        seq_nets = [seq[2 * j] for j in range(len(g["dx"]))]
        for j, (x, net) in enumerate(zip(g["dx"], seq_nets)):
            for yc in cys:
                _rect(c, LAYER.contact, x - CON / 2, yc - CON / 2, x + CON / 2, yc + CON / 2)
            y_lo, y_hi = cy0 - 0.06, cy1 + 0.06
            if net == rail:
                y_lo, y_hi = min(y_lo, yr), max(y_hi, yr)
            _rect(c, LAYER.metal1, x - COL / 2, y_lo, x + COL / 2, y_hi)
            if net in TRK_Y[rname]:
                yt = TRK_Y[rname][net]
                # the outermost column only ties a dummy: resolved alone (grows inward)
                end_dum = (j == 0 and seq[1][0] == DUM) or (j == len(g["dx"]) - 1 and seq[-2][0] == DUM)
                if end_dum:
                    # joined on Metal1 (across the dummy gate) to the next column of the same net,
                    # which carries the 2-cut bar; its own via is kept only if a bar fits
                    xn = g["dx"][1] if j == 0 else g["dx"][-2]
                    assert seq_nets[1 if j == 0 else -2] == net
                    _rect(c, LAYER.metal1, min(x, xn) - COL / 2, yt - PAD / 2,
                          max(x, xn) + COL / 2, yt + PAD / 2)
                via(1, x, yt, ORDER_SD, net=net, optional=end_dum,
                    group=None if end_dum else "sd:" + SD_GROUP.get(rname, rname)
                    + (":" + SD_SPLIT[rname][net] if rname in SD_SPLIT else ""))
                trk_xs[(rname, net)].append(x)

        sg = 1 if row["gates"] == "up" else -1
        heads = []
        seq_fings = [seq[2 * k + 1] for k in range(len(g["gx"]))]
        for k, (x, (dev, gnet)) in enumerate(zip(g["gx"], seq_fings)):
            xc = _snap(x + L / 2)
            if rname == "P0":
                if dev == "XIR":
                    yg_f, pe = 26.75, cy0 - ENDCAP
                else:
                    yg_f, pe = 23.65, cy1 + ENDCAP
            elif rname == "P1":
                if dev == "XIR":
                    yg_f, pe = 27.45, cy1 + ENDCAP
                else:
                    yg_f, pe = 30.55, cy0 - ENDCAP
            else:
                yg_f = yg
                pe = cy0 - ENDCAP if sg > 0 else cy1 + ENDCAP
            _rect(c, LAYER.poly2, x, min(pe, yg_f), x + L, max(pe, yg_f))
            heads.append((x, xc, yg_f, dev, gnet))
            if dev == DUM:
                side = "L" if k == 0 else "R"
                gate_xs[(rname, f"DUM_{side}")].append((xc, yg_f))
            else:
                gate_xs[(rname, gnet)].append((xc, yg_f))
        # contact heads: two contacts per head; L < 0.83 um: dummies grow outward, the fingers of
        # one device share a strap, a single finger gets a centred 0.83 um head
        k = 0
        while k < len(heads):
            x, xc, yg_f, dev, gnet = heads[k]
            if L >= HEAD2:
                gate_head(xc, yg_f, L)
            elif dev == DUM:
                gate_head(xc, yg_f, L, 'l' if k == 0 else 'r')
            else:
                j = k
                while j + 1 < len(heads) and heads[j + 1][3] == dev and heads[j + 1][4] == gnet                         and heads[j + 1][2] == yg_f:
                    j += 1
                if j > k:
                    gate_head(xc, yg_f, L, x_span=(x, heads[j][0] + L))
                else:
                    gate_head(xc, yg_f, L, 'c')
                k = j
            k += 1

    # -----------------------------------------------------------------
    # 4. Dummy Gate M1 Ties to Supply Rails (shared midpoints between islands)
    # -----------------------------------------------------------------
    def tie_dummy_gates(rname: str, x_l_drop: float, x_r_drop: float):
        yr = row_spec[rname]["yr"]
        for side, xd in (("L", x_l_drop), ("R", x_r_drop)):
            for xc, yg_f in gate_xs[(rname, f"DUM_{side}")]:
                _rect(c, LAYER.metal1, min(xc, xd) - PAD / 2, yg_f - PAD / 2,
                      max(xc, xd) + PAD / 2, yg_f + PAD / 2)
                _rect(c, LAYER.metal1, xd - COL / 2, min(yr, yg_f) - PAD / 2,
                      xd + COL / 2, max(yr, yg_f) + PAD / 2)

    def _mid(r_left: str, r_right: str) -> float:
        return _snap((geo[r_left]["x1"] + geo[r_right]["x0"]) / 2)

    for rn in ("N0", "N1", "N3", "N4", "P0", "P1"):
        tie_dummy_gates(rn, geo[rn]["x0"] - 0.55, geo[rn]["x1"] + 0.55)
    tie_dummy_gates("N2A", geo["N2A"]["x0"] - 0.55, _mid("N2A", "N2C"))
    tie_dummy_gates("N2C", _mid("N2A", "N2C"), _mid("N2C", "N2D"))
    tie_dummy_gates("N2D", _mid("N2C", "N2D"), _mid("N2D", "N2E"))
    tie_dummy_gates("N2E", _mid("N2D", "N2E"), _mid("N2E", "N2F"))
    tie_dummy_gates("N2F", _mid("N2E", "N2F"), geo["N2F"]["x1"] + 0.55)
    tie_dummy_gates("P2_M1",  geo["P2_M1"]["x0"] - 0.55, _mid("P2_M1", "P2_MO"))
    tie_dummy_gates("P2_MO",  _mid("P2_M1", "P2_MO"),    _mid("P2_MO", "P2_M1C"))
    tie_dummy_gates("P2_M1C", _mid("P2_MO", "P2_M1C"),   _mid("P2_M1C", "P2_MOC"))
    tie_dummy_gates("P2_MOC", _mid("P2_M1C", "P2_MOC"),  geo["P2_MOC"]["x1"] + 0.55)
    tie_dummy_gates("P3_MO",  geo["P3_MO"]["x0"] - 0.55, _mid("P3_MO", "P3_M1"))
    tie_dummy_gates("P3_M1",  _mid("P3_MO", "P3_M1"),    _mid("P3_M1", "P3_M1C"))
    tie_dummy_gates("P3_M1C", _mid("P3_M1", "P3_M1C"),   _mid("P3_M1C", "P3_MOC"))
    tie_dummy_gates("P3_MOC", _mid("P3_M1C", "P3_MOC"),  geo["P3_MOC"]["x1"] + 0.55)
    tie_dummy_gates("P4A", geo["P4A"]["x0"] - 0.55, _mid("P4A", "P4B"))
    tie_dummy_gates("P4B", _mid("P4A", "P4B"),      _mid("P4B", "P4C"))
    tie_dummy_gates("P4C", _mid("P4B", "P4C"),      geo["P4C"]["x1"] + 0.55)
    tie_dummy_gates("P5A", geo["P5A"]["x0"] - 0.55, _mid("P5A", "P5B"))
    tie_dummy_gates("P5B", _mid("P5A", "P5B"),      _mid("P5B", "P5D"))
    tie_dummy_gates("P5D", _mid("P5B", "P5D"),      _mid("P5D", "P5C"))
    tie_dummy_gates("P5C", _mid("P5D", "P5C"),      geo["P5C"]["x1"] + 0.55)

    # -----------------------------------------------------------------
    # 5. Row Gate Straps, M2 Over-Diffusion Bars, & Local Diode Ties
    # -----------------------------------------------------------------
    def connect_m2_bar(rname: str, net: str, target_x: float, do_via2: bool = True):
        yt = TRK_Y[rname][net]
        xs = trk_xs[(rname, net)] + [target_x]
        _rect(c, LAYER.metal2, min(xs) - PAD / 2, yt - TRK_W / 2,
              max(xs) + PAD / 2, yt + TRK_W / 2)
        if do_via2:
            via(2, target_x, yt)
        return yt

    def m1_gate_bus(rname: str, gnet: str, x_via: float | None = None, do_via2: bool = True):
        pts = gate_xs[(rname, gnet)]
        xs = [p[0] for p in pts]
        yg = pts[0][1]
        all_x = xs + ([x_via] if x_via is not None else [])
        _rect(c, LAYER.metal1, min(all_x) - PAD / 2, yg - PAD / 2,
              max(all_x) + PAD / 2, yg + PAD / 2)
        if x_via is not None:
            via(1, x_via, yg)
            if do_via2:
                via(2, x_via, yg)
        return yg

    # --- N0 & N1 (XNB:XNCS) ---
    for rn in ("N0", "N1"):
        m1_gate_bus(rn, "nb")
        connect_m2_bar(rn, "nb", xv["nb"])
        connect_m2_bar(rn, "vcasp", xv["vcasp"])
    y_n01_nb = _snap((row_spec["N0"]["yg"] + row_spec["N1"]["yg"]) / 2)  # 3.85
    _rect(c, LAYER.metal1, xv["nb"] - PAD / 2, row_spec["N0"]["yg"] - PAD / 2,
          xv["nb"] + PAD / 2, row_spec["N1"]["yg"] + PAD / 2)
    # two independent 2-cut stacks onto the nb trunk, one on each row's gate bus (Metal1 link between)
    for rn in ("N0", "N1"):
        via(1, xv["nb"], row_spec[rn]["yg"], ('h',), net="nb")
        via(2, xv["nb"], row_spec[rn]["yg"], ('h',), net="nb")

    # --- N2A (XNB14) + N2C (XNC1) + N2D (XNC2) + N2E (XND1) + N2F (XND2) ---
    m1_gate_bus("N2A", "nb", xv["nb"])
    connect_m2_bar("N2A", "nb", xv["nb"])

    y_n2d_fh2 = 11.50                                 # 0.70 um above N2A nb gate @ 10.80!
    y_n2d_vg = 12.25
    y_vcasn_m2 = 13.00
    vcasn_gxs = []
    for rn in ("N2C", "N2D", "N2E"):
        xc, yg = gate_xs[(rn, "vcasn")][0]
        _rect(c, LAYER.metal1, xc - PAD / 2, yg - PAD / 2, xc + PAD / 2, yg + PAD / 2)
        via(1, xc, yg)
        via(2, xc, yg)
        _rect(c, LAYER.metal3, xc - M3_W / 2, yg - PAD / 2, xc + M3_W / 2, y_vcasn_m2 + PAD / 2)
        via(2, xc, y_vcasn_m2)
        vcasn_gxs.append(xc)
    _rect(c, LAYER.metal2, min(vcasn_gxs + [xv["vcasn"]]) - PAD / 2, y_vcasn_m2 - TRK_W / 2,
          max(vcasn_gxs + [xv["vcasn"]]) + PAD / 2, y_vcasn_m2 + TRK_W / 2)
    via(2, xv["vcasn"], y_vcasn_m2)

    # N2C fh1 (y=8.45, ONLY 3.6 um west to xv["fh1"]=74.40!) & dl (y=9.15 to xv["dl"]=64.00)
    connect_m2_bar("N2C", "fh1", xv["fh1"])
    connect_m2_bar("N2C", "dl",  xv["dl"])
    # N2D fh2 -> rise to y=11.50 -> west ONLY 7.1 um to xv["fh2"]=75.50!
    x_n2d_fh2 = min(trk_xs[("N2D", "fh2")])
    _rect(c, LAYER.metal2, x_n2d_fh2 - PAD / 2, 8.45 - TRK_W / 2,
          max(trk_xs[("N2D", "fh2")]) + PAD / 2, 8.45 + TRK_W / 2)
    _rect(c, LAYER.metal2, x_n2d_fh2 - TRK_W / 2, 8.45 - PAD / 2, x_n2d_fh2 + TRK_W / 2, y_n2d_fh2 + TRK_W / 2)
    _rect(c, LAYER.metal2, xv["fh2"] - PAD / 2, y_n2d_fh2 - TRK_W / 2, x_n2d_fh2 + TRK_W / 2, y_n2d_fh2 + TRK_W / 2)
    via(2, xv["fh2"], y_n2d_fh2)
    # N2D vg -> rise to y=12.25 -> west to xv["vg"]=61.40
    x_n2d_vg = max(trk_xs[("N2D", "vg")])
    _rect(c, LAYER.metal2, min(trk_xs[("N2D", "vg")]) - PAD / 2, 9.15 - TRK_W / 2,
          x_n2d_vg + PAD / 2, 9.15 + TRK_W / 2)
    _rect(c, LAYER.metal2, x_n2d_vg - TRK_W / 2, 9.15 - PAD / 2, x_n2d_vg + TRK_W / 2, y_n2d_vg + TRK_W / 2)
    _rect(c, LAYER.metal2, xv["vg"] - PAD / 2, y_n2d_vg - TRK_W / 2, x_n2d_vg + TRK_W / 2, y_n2d_vg + TRK_W / 2)
    via(2, xv["vg"], y_n2d_vg)
    connect_m2_bar("N2E", "vcasn", xv["vcasn"])
    xs_ncm = trk_xs[("N2E", "ncm")] + trk_xs[("N2F", "ncm")]
    xc_n2f, yg_n2f = gate_xs[("N2F", "ncm")][0]
    _rect(c, LAYER.metal2, min(xs_ncm + [xc_n2f]) - PAD / 2, 8.45 - TRK_W / 2,
          max(xs_ncm + [xc_n2f]) + PAD / 2, 8.45 + TRK_W / 2)
    _rect(c, LAYER.metal1, xc_n2f - PAD / 2, yg_n2f - PAD / 2, xc_n2f + PAD / 2, yg_n2f + PAD / 2)
    via(1, xc_n2f, yg_n2f)
    via(2, xc_n2f, yg_n2f)
    _rect(c, LAYER.metal3, xc_n2f - M3_W / 2, 8.45 - PAD / 2, xc_n2f + M3_W / 2, yg_n2f + PAD / 2)
    via(2, xc_n2f, 8.45)

    # --- N3 & N4 (XN1:XN2 14-14 right beneath P0/P1!) ---
    for rn in ("N3", "N4"):
        m1_gate_bus(rn, "nb")
        connect_m2_bar(rn, "fh1", xv["fh1"])
        connect_m2_bar(rn, "fh2", xv["fh2"])
    y_n34_nb = _snap((row_spec["N3"]["yg"] + row_spec["N4"]["yg"]) / 2)  # 17.45
    _rect(c, LAYER.metal1, xv["nb"] - PAD / 2, row_spec["N3"]["yg"] - PAD / 2,
          xv["nb"] + PAD / 2, row_spec["N4"]["yg"] + PAD / 2)
    for rn in ("N3", "N4"):
        via(1, xv["nb"], row_spec[rn]["yg"], ('h',), net="nb")
        via(2, xv["nb"], row_spec[rn]["yg"], ('h',), net="nb")

    # --- P0 & P1 (XIA:XIR 14-14, Dual-Sided Isolated Gates!) ---
    y_vref_mid = 27.15
    for rn in ("P0", "P1"):
        m1_gate_bus(rn, "vref")
        connect_m2_bar(rn, "fh1", xv["fh1"])
        connect_m2_bar(rn, "ts",  xv["ts"])
        connect_m2_bar(rn, "fh2", xv["fh2"])
    # P0 XIR (vref) is RIGHT [76..96], P1 XIR (vref) is LEFT [53..74]: bridge at center x=74.8 on M2!
    # Wait: put Via1 at P0 leftmost XIR gate (76.5) and P1 rightmost XIR gate (73.5) -> M2 at 27.15 -> xv["vref"]!
    x_p0_vr = gate_xs[("P0", "vref")][0][0]           # ~76.5
    x_p1_vr = gate_xs[("P1", "vref")][-1][0]          # ~73.5
    # each XIR gate bus reaches the vref track through two fingers (two 2-cut Via1 bars), as XIA below
    x_p0_vr2 = gate_xs[("P0", "vref")][1][0]
    x_p1_vr2 = gate_xs[("P1", "vref")][-2][0]
    for xg_v in (x_p0_vr, x_p0_vr2):
        _rect(c, LAYER.metal1, xg_v - PAD / 2, 26.75 - PAD / 2, xg_v + PAD / 2, y_vref_mid + PAD / 2)
        via(1, xg_v, y_vref_mid, net="vref")
    for xg_v in (x_p1_vr, x_p1_vr2):
        _rect(c, LAYER.metal1, xg_v - PAD / 2, y_vref_mid - PAD / 2, xg_v + PAD / 2, 27.45 + PAD / 2)
        via(1, xg_v, y_vref_mid, net="vref")
    _rect(c, LAYER.metal2, xv["vref"] - PAD / 2, y_vref_mid - TRK_W / 2,
          x_p0_vr2 + PAD / 2, y_vref_mid + TRK_W / 2)
    via(2, xv["vref"], y_vref_mid, net="vref")

    # P0 XIA (a) is LEFT [53.7..73.5] @ 23.65 -> M2 east to xv["a"]=85.60 (low-C M2, not M1!)
    m1_gate_bus("P0", "a")
    x_p0_a_end = gate_xs[("P0", "a")][-1][0]
    x_p0_a_end2 = gate_xs[("P0", "a")][-2][0]
    via(1, x_p0_a_end, 23.65, net="a")
    via(1, x_p0_a_end2, 23.65, net="a")
    _rect(c, LAYER.metal2, x_p0_a_end2 - PAD / 2, 23.65 - TRK_W / 2,
          xv["a"] + PAD / 2, 23.65 + TRK_W / 2)
    via(2, xv["a"], 23.65, net="a")
    # P1 XIA (a) is RIGHT [76.5..96.3] @ 30.55 -> xv["a"]=85.60 lands directly on M1 bus!
    # two Via1 bars on the bus (one each side of the trunk), one Metal2 strip between them
    m1_gate_bus("P1", "a", xv["a"])
    x_p1_a2 = min((p[0] for p in gate_xs[("P1", "a")]), key=lambda v: abs(v - (xv["a"] - 1.52)))
    via(1, x_p1_a2, 30.55, net="a")
    _rect(c, LAYER.metal2, min(x_p1_a2, xv["a"]) - PAD / 2, 30.55 - TRK_W / 2,
          max(x_p1_a2, xv["a"]) + PAD / 2, 30.55 + TRK_W / 2)

    # --- P2 & P3 (XM1:XMO 2x2 Quad + Isolated XM1C left & XMOC right!) ---
    for y_g, rns in ((34.90, ("P2_M1", "P2_MO")), (35.60, ("P3_MO", "P3_M1"))):
        vx_list = [xv["vg"]]
        for rn in rns:
            pts = gate_xs[(rn, "vg")]
            xs = [p[0] for p in pts]
            _rect(c, LAYER.metal1, min(xs) - PAD / 2, y_g - PAD / 2,
                  max(xs) + PAD / 2, y_g + PAD / 2)
            # two taps per 8-finger gate bus (fingers 2 and 5, symmetric), identical on XM1 and XMO
            for x_tap in (xs[2], xs[5]):
                via(1, x_tap, y_g, net="vg")
                vx_list.append(x_tap)
        _rect(c, LAYER.metal2, min(vx_list) - PAD / 2, y_g - TRK_W / 2,
              max(vx_list) + PAD / 2, y_g + TRK_W / 2)
        via(2, xv["vg"], y_g)

    for y_g, rns in ((34.90, ("P2_M1C", "P2_MOC")), (35.60, ("P3_M1C", "P3_MOC"))):
        vx_list = [xv["vcasp"]]
        for rn in rns:
            pts = gate_xs[(rn, "vcasp")]
            xs = [p[0] for p in pts]
            _rect(c, LAYER.metal1, min(xs) - PAD / 2, y_g - PAD / 2,
                  max(xs) + PAD / 2, y_g + PAD / 2)
            x_tap = xs[0]
            via(1, x_tap, y_g)
            vx_list.append(x_tap)
        _rect(c, LAYER.metal2, min(vx_list) - PAD / 2, y_g - TRK_W / 2,
              max(vx_list) + PAD / 2, y_g + TRK_W / 2)
        via(2, xv["vcasp"], y_g)

    # Row P2 S/D tracks: 32.70 = s1 | d2, 33.40 = s2 | a (west!), 34.10 = d1 | iout (east!)
    connect_m2_bar("P2_M1", "s1", xv["s1"])
    xs_p2_d2 = trk_xs[("P2_MO", "d2")] + trk_xs[("P2_MOC", "d2")] + [xv["d2"]]
    _rect(c, LAYER.metal2, min(xs_p2_d2) - PAD / 2, 32.70 - TRK_W / 2,
          max(xs_p2_d2) + PAD / 2, 32.70 + TRK_W / 2)
    via(2, xv["d2"], 32.70)
    connect_m2_bar("P2_MO",  "s2", xv["s2"])
    connect_m2_bar("P2_M1C", "a",  xv["a"])
    xs_p2_d1 = trk_xs[("P2_M1", "d1")] + trk_xs[("P2_M1C", "d1")] + [xv["d1"]]
    _rect(c, LAYER.metal2, min(xs_p2_d1) - PAD / 2, 34.10 - TRK_W / 2,
          max(xs_p2_d1) + PAD / 2, 34.10 + TRK_W / 2)
    via(2, xv["d1"], 34.10)
    connect_m2_bar("P2_MOC", "iout", xv["iout"])

    # Row P3 S/D tracks: 36.40 = s2 | d1 | iout (east!), 37.10 = s1 | a (west!), 37.80 = d2
    connect_m2_bar("P3_MO", "s2", xv["s2"])
    xs_p3_d1 = trk_xs[("P3_M1", "d1")] + trk_xs[("P3_M1C", "d1")] + [xv["d1"]]
    _rect(c, LAYER.metal2, min(xs_p3_d1) - PAD / 2, 36.40 - TRK_W / 2,
          max(xs_p3_d1) + PAD / 2, 36.40 + TRK_W / 2)
    via(2, xv["d1"], 36.40)
    connect_m2_bar("P3_MOC", "iout", xv["iout"])
    connect_m2_bar("P3_M1",  "s1",   xv["s1"])
    connect_m2_bar("P3_M1C", "a",    xv["a"])
    xs_p3_d2 = trk_xs[("P3_MO", "d2")] + trk_xs[("P3_MOC", "d2")] + [xv["d2"]]
    _rect(c, LAYER.metal2, min(xs_p3_d2) - PAD / 2, 37.80 - TRK_W / 2,
          max(xs_p3_d2) + PAD / 2, 37.80 + TRK_W / 2)
    via(2, xv["d2"], 37.80)

    # --- P4 (P4A OTA load, P4B/P4C PMOS bias mirror) ---
    m1_gate_bus("P4A", "dl", xv["dl"])
    connect_m2_bar("P4A", "sl1", xv["sl1"])
    connect_m2_bar("P4A", "sl2", xv["sl2"])

    ib_vx = [xv["ibias"]]
    for rn in ("P4B", "P4C"):
        pts = gate_xs[(rn, "ibias")]
        xs = [p[0] for p in pts]
        _rect(c, LAYER.metal1, min(xs) - PAD / 2, 42.20 - PAD / 2,
              max(xs) + PAD / 2, 42.20 + PAD / 2)
        x_t = xv["ibias"] if rn == "P4B" else xs[0]
        via(1, x_t, 42.20)
        ib_vx.append(x_t)
    _rect(c, LAYER.metal2, min(ib_vx) - PAD / 2, 42.20 - TRK_W / 2,
          max(ib_vx) + PAD / 2, 42.20 + TRK_W / 2)
    via(2, xv["ibias"], 42.20)
    connect_m2_bar("P4B", "ts",    xv["ts"])
    connect_m2_bar("P4B", "ibias", xv["ibias"])
    connect_m2_bar("P4B", "nb",    xv["nb"])
    connect_m2_bar("P4C", "vcasn", xv["vcasn"])

    # --- P5 ---
    vc_gxs = []
    for rn in ("P5A", "P5B", "P5D"):
        xc, yg = gate_xs[(rn, "vcasp")][0]
        _rect(c, LAYER.metal1, xc - PAD / 2, yg - PAD / 2, xc + PAD / 2, yg + PAD / 2)
        via(1, xc, yg)
        vc_gxs.append(xc)
    _rect(c, LAYER.metal2, min(vc_gxs) - PAD / 2, 42.90 - TRK_W / 2,
          max(vc_gxs) + PAD / 2, 42.90 + TRK_W / 2)
    xc_p5d = gate_xs[("P5D", "vcasp")][0][0]
    _rect(c, LAYER.metal2, xc_p5d - TRK_W / 2, 42.90 - PAD / 2, xc_p5d + TRK_W / 2, 44.05 + TRK_W / 2)
    connect_m2_bar("P5D", "vcasp", xv["vcasp"])
    connect_m2_bar("P5A", "sl1", xv["sl1"])
    connect_m2_bar("P5A", "dl",  xv["dl"])
    connect_m2_bar("P5B", "sl2", xv["sl2"])
    m1_gate_bus("P5C", "pcm")
    xd_p5c_pcm = geo["P5C"]["dx"][2]
    _rect(c, LAYER.metal1, xd_p5c_pcm - COL / 2, 42.90 - PAD / 2, xd_p5c_pcm + COL / 2, row_spec["P5C"]["cy0"])
    xs_pcm = trk_xs[("P5D", "pcm")] + trk_xs[("P5C", "pcm")]
    _rect(c, LAYER.metal2, min(xs_pcm) - PAD / 2, 44.75 - TRK_W / 2,
          max(xs_pcm) + PAD / 2, 44.75 + TRK_W / 2)

    # P5E (XSU1 + XSU2 dog-bone)
    g_p5e = geo["P5E"]
    ym_p5e = _snap((row_spec["P5E"]["cy0"] + row_spec["P5E"]["cy1"]) / 2)
    xc_su, yg_su = gate_xs[("P5E", "su")][0]
    _rect(c, LAYER.metal1, min(xc_su, g_p5e["dx"][1]) - COL / 2, yg_su - COL / 2,
          max(xc_su, g_p5e["dx"][1]) + COL / 2, yg_su + COL / 2)
    _rect(c, LAYER.metal1, g_p5e["dx"][1] - COL / 2, ym_p5e - COL / 2,
          g_p5e["dx"][1] + COL / 2, yg_su + COL / 2)
    xc_vg2, yg_vg2 = gate_xs[("P5E", "vg")][0]
    _rect(c, LAYER.metal1, min(xc_vg2, g_p5e["dx"][2]) - COL / 2, yg_vg2 - COL / 2,
          max(xc_vg2, g_p5e["dx"][2]) + COL / 2, yg_vg2 + COL / 2)
    _rect(c, LAYER.metal1, g_p5e["dx"][2] - COL / 2, yg_vg2 - COL / 2,
          g_p5e["dx"][2] + COL / 2, 45.45 + PAD / 2)
    via(1, g_p5e["dx"][2], 45.45)
    x_xcg_drop, y_xcg_drop = 48.70, 45.45
    xs_vg_top = [x_xcg_drop, xv["vg"], g_p5e["dx"][2]] + trk_xs[("P5B", "vg")]
    _rect(c, LAYER.metal2, min(xs_vg_top) - PAD / 2, y_xcg_drop - TRK_W / 2,
          max(xs_vg_top) + PAD / 2, y_xcg_drop + TRK_W / 2)
    via(2, xv["vg"], y_xcg_drop)
    via(2, x_xcg_drop, y_xcg_drop)

    # -----------------------------------------------------------------
    # 6. Vertical M3 Routing Bus & Bottom Analog Signal Pins (ibias, iout)
    # -----------------------------------------------------------------
    y_bot_pin = -0.60

    def m3_trunk(net: str, y0: float, y1: float, w: float = M3_W):
        _rect(c, LAYER.metal3, xv[net] - w / 2, y0 - PAD / 2, xv[net] + w / 2, y1 + PAD / 2)

    m3_trunk("vref",   21.55, y_vref_mid)
    m3_trunk("s1",     32.70, 37.10)
    m3_trunk("s2",     y_s2_m2, 36.40)
    via(1, xv["avdd_r"], y_avdd_rails[0])
    via(2, xv["avdd_r"], y_avdd_rails[0])
    m3_trunk("avdd_r", y_avdd_rails[0], y_avdd_m2)

    m3_trunk("sl1",    40.35, 44.05, M3_NARROW)
    m3_trunk("sl2",    41.05, 44.05, M3_NARROW)
    m3_trunk("vg",     y_n2d_vg, y_xcg_drop)
    m3_trunk("dl",     9.15,  44.75, M3_NARROW)
    m3_trunk("nb",     1.65,  41.40)
    m3_trunk("ts",     25.95, 40.00)
    m3_trunk("fh1",    8.45,  29.75, M3_NARROW)
    m3_trunk("fh2",    y_n2d_fh2, 28.25, M3_NARROW)
    m3_trunk("d1",     34.10, 36.40)
    m3_trunk("d2",     32.70, 37.80)
    m3_trunk("vcasp",  2.35,  44.05)
    m3_trunk("vcasn",  9.15,  40.70)

    # Bottom pins: ibias & iout
    m3_trunk("ibias", y_bot_pin + PAD / 2, 42.20)
    _rect(c, LAYER.metal3_label, xv["ibias"] - M3_W / 2, y_bot_pin,
          xv["ibias"] + M3_W / 2, y_bot_pin + 0.60)
    c.add_label("ibias", position=(xv["ibias"], _snap(y_bot_pin + 0.30)), layer=LAYER.metal3_label)

    m3_trunk("iout", y_bot_pin + PAD / 2, 36.40)
    _rect(c, LAYER.metal3_label, xv["iout"] - M3_W / 2, y_bot_pin,
          xv["iout"] + M3_W / 2, y_bot_pin + 0.60)
    c.add_label("iout", position=(xv["iout"], _snap(y_bot_pin + 0.30)), layer=LAYER.metal3_label)

    # Node a vertical trunk: xv["a"]=85.60 (23.65..46.85) -> short 5.9 um M2 hop to x_a_sw=79.67 -> XCF & XSA!
    y_a_hop = 46.85
    x_a_sw = geo["SW"]["dx"][0]                       # 79.67 (zero parallel run with phi1 @ 83.20!)
    m3_trunk("a", 23.65, y_a_hop, M3_NARROW)
    via(2, xv["a"], y_a_hop)
    _rect(c, LAYER.metal2, x_a_sw - PAD / 2, y_a_hop - TRK_W / 2,
          xv["a"] + PAD / 2, y_a_hop + TRK_W / 2)
    via(2, x_a_sw, y_a_hop)
    _rect(c, LAYER.metal3, x_a_sw - M3_NARROW / 2, y_a_hop - PAD / 2,
          x_a_sw + M3_NARROW / 2, 65.00 + PAD / 2)
    via(1, x_a_sw, 65.00, ("n", "w", "s"), net="a")
    via(2, x_a_sw, 65.00, ("n", "w", "s"), net="a")

    # -----------------------------------------------------------------
    # 7. Analog Supply Tap Rails, Implants, N-well, & M4 Power Straps
    # -----------------------------------------------------------------
    x_n_tap0, x_n_tap1 = 51.60, 98.20
    for yr in y_avss_rails:
        _rect(c, LAYER.metal1, x_gr_r0, yr - RAIL / 2, x_n_tap1 + 0.40, yr + RAIL / 2)
        tap_cuts += _draw_tap(c, LAYER.pplus, x_n_tap0, yr - TAP_W / 2, x_n_tap1, yr + TAP_W / 2)

    x_avdd_m4 = 99.80
    x_p_tap0, x_p_tap1 = 51.60, 98.00
    for yr in y_avdd_rails:
        _rect(c, LAYER.metal1, x_p_tap0 - 0.50, yr - RAIL / 2, x_avdd_m4 + STRAP_W / 2, yr + RAIL / 2)
        tap_cuts += _draw_tap(c, LAYER.nplus, x_p_tap0, yr - TAP_W / 2, x_p_tap1, yr + TAP_W / 2)

    _rect(c, LAYER.nplus, geo["N0"]["x0"] - IMP_X, row_spec["N0"]["cy0"] - IMP_Y,
          geo["N0"]["x1"] + IMP_X, row_spec["N1"]["cy1"] + IMP_Y)
    _rect(c, LAYER.nplus, geo["N2A"]["x0"] - IMP_X, row_spec["N2A"]["cy0"] - IMP_Y,
          geo["N2F"]["x1"] + IMP_X, row_spec["N2F"]["cy1"] + IMP_Y)
    _rect(c, LAYER.nplus, geo["N3"]["x0"] - IMP_X, row_spec["N3"]["cy0"] - IMP_Y,
          geo["N3"]["x1"] + IMP_X, row_spec["N4"]["cy1"] + IMP_Y)
    _rect(c, LAYER.nplus, geo["SW"]["x0"] - IMP_X, 65.00 - DOG_HEAD / 2 - IMP_Y,
          geo["SW"]["x1"] + IMP_X, 65.00 + DOG_HEAD / 2 + IMP_Y)
    _rect(c, LAYER.pplus, geo["P0"]["x0"] - IMP_X, row_spec["P0"]["cy0"] - IMP_Y,
          geo["P0"]["x1"] + IMP_X, row_spec["P1"]["cy1"] + IMP_Y)
    _rect(c, LAYER.pplus, geo["P2_M1"]["x0"] - IMP_X, row_spec["P2_M1"]["cy0"] - IMP_Y,
          geo["P2_MOC"]["x1"] + IMP_X, row_spec["P3_MOC"]["cy1"] + IMP_Y)
    _rect(c, LAYER.pplus, geo["P4A"]["x0"] - IMP_X, row_spec["P4A"]["cy0"] - IMP_Y,
          geo["P4C"]["x1"] + IMP_X, row_spec["P5C"]["cy1"] + IMP_Y)

    nw_x0 = _snap(x_p_tap0 - NW_ENC)                  # 51.10
    nw_x1 = _snap(x_p_tap1 + NW_ENC)                  # 98.50 (0.54 >= 0.43 DF.4c_LV!)
    nw_y0 = _snap(y_avdd_rails[0] - TAP_W / 2 - NW_ENC)   # 22.10
    nw_y1 = _snap(y_avdd_rails[-1] + TAP_W / 2 + NW_ENC)  # 46.90
    _rect(c, LAYER.nwell, nw_x0, nw_y0, nw_x1, nw_y1)

    x_avss_m4 = 1.40
    _rect(c, LAYER.metal4, x_avss_m4 - STRAP_W / 2, -0.40, x_avss_m4 + STRAP_W / 2, 66.65)
    for y_tie in (0.20, 24.55, 48.90):
        via_stack_grid(x_avss_m4, y_tie, 1, 3, 2, 2)
        _rect(c, LAYER.metal1, x_avss_m4 - STRAP_W / 2, y_tie - 0.50, x_gr_l1, y_tie + 0.50)
    _rect(c, LAYER.metal4_label, x_avss_m4 - STRAP_W / 2, -0.40, x_avss_m4 + STRAP_W / 2, 66.65)
    c.add_label("avss", position=(x_avss_m4, 24.55), layer=LAYER.metal4_label)

    _rect(c, LAYER.metal4, x_avdd_m4 - STRAP_W / 2, -0.40, x_avdd_m4 + STRAP_W / 2, 46.80)
    for yr in y_avdd_rails:
        via_stack_grid(x_avdd_m4, yr, 1, 3, 2, 2)
    _rect(c, LAYER.metal4_label, x_avdd_m4 - STRAP_W / 2, -0.40, x_avdd_m4 + STRAP_W / 2, 46.80)
    c.add_label("avdd", position=(x_avdd_m4, 31.60), layer=LAYER.metal4_label)

    # -----------------------------------------------------------------
    # 8. 92 Unit 5.0 x 5.0 um MIM Capacitors
    #    Block 1: cols 0..6, rows 0..7 (56 units: 8 XCT + 48 XCG)
    #    Block 2: cols 0..11, rows 8..10 minus (11,10) (35 units: 31 XCG + 4 XCF)
    #    Isolated XCU (ct): x=[73.50..78.50], y=[62.50..67.50] (4.30 um east of XCF,
    #      2.85 um north of XCF, 9.95 um from XCG -> C(ct,vg) ~ 0, C(ct,a) ~ 0.05 fF!)
    # -----------------------------------------------------------------
    mim_ox, mim_oy = 4.90, 1.05
    mim_map: dict[tuple[int, int], str] = {}
    for col in range(7):
        for row in range(8):
            mim_map[(col, row)] = "vref" if (3 <= col <= 6 and 3 <= row <= 4) else "vg"
    for col in range(12):
        for row in range(8, 11):
            if col == 11 and row == 10:
                continue                              # empty -> XCU isolated cleanly!
            elif (col == 10 and row in (9, 10)) or (col == 11 and row in (8, 9)):
                mim_map[(col, row)] = "a"             # 4 x XCF
            else:
                mim_map[(col, row)] = "vg"            # 31 x XCG (cols 0..9 + (10,8))

    assert sum(1 for v in mim_map.values() if v == "vref") == 8
    assert sum(1 for v in mim_map.values() if v == "a") == 4
    assert sum(1 for v in mim_map.values() if v == "vg") == 79
    assert len(mim_map) == 91                         # + 1 isolated XCU = 92!

    # Shared avss M4 bottom plate covering Block 1, Block 2 (notched around XCU), + XCU tight pad
    ax1 = _snap(mim_ox - MIM_VENC)                    # 4.50
    ax0 = _snap(ax1 - VIA)                            # 4.24
    m4_x_left = _snap(ax0 - MIM_OV)                   # 3.64
    b1_x_right = _snap(mim_ox + 6 * MIM_PITCH + MIM_SIDE + MIM_OV)    # 46.50
    b2_x10_right = _snap(mim_ox + 10 * MIM_PITCH + MIM_SIDE + MIM_OV) # 70.50
    b2_x11_right = _snap(mim_ox + 11 * MIM_PITCH + MIM_SIDE + MIM_OV) # 76.50
    b1_y_bot = _snap(mim_oy - MIM_OV)                                 # 0.45
    b2_y_bot = _snap(mim_oy + 8 * MIM_PITCH - MIM_OV)                 # 48.45
    b2_y9_top = _snap(mim_oy + 9 * MIM_PITCH + MIM_SIDE + MIM_OV)     # 60.65
    b2_y10_top = _snap(mim_oy + 10 * MIM_PITCH + MIM_SIDE + MIM_OV)   # 66.65
    # Block 1 + Block 2 cols 0..10
    _rect(c, LAYER.metal4, m4_x_left, b1_y_bot, b1_x_right, b2_y10_top)
    _rect(c, LAYER.metal4, m4_x_left, b2_y_bot, b2_x10_right, b2_y10_top)
    # Block 2 col 11 rows 8..9 (XCF)
    _rect(c, LAYER.metal4, b2_x10_right - 1.0, b2_y_bot, b2_x11_right, b2_y9_top)
    # Isolated XCU tight 6.20 x 6.20 um avss M4 bottom plate + clean west tie bridge to Block 2 M4
    xcu_fx0, xcu_fy0 = 73.50, 62.50
    _rect(c, LAYER.metal4, xcu_fx0 - MIM_OV, xcu_fy0 - MIM_OV,
          xcu_fx0 + MIM_SIDE + MIM_OV, xcu_fy0 + MIM_SIDE + MIM_OV)
    _rect(c, LAYER.metal4, b2_x10_right - 0.50, xcu_fy0 - MIM_OV,
          xcu_fx0 - MIM_OV + 0.50, xcu_fy0 - MIM_OV + 1.20)

    # West avss Via4 ground arm -> M5 bridges to left avss strap
    ay0, ay1 = _snap(b1_y_bot + MIM_VENC), _snap(b2_y10_top - MIM_VENC)
    for vx, vy in _via_grid(ax0, ay0, ax1, ay1, 0.0, 0.0, MIM_V4SP):
        _rect(c, LAYER.via4, vx, vy, vx + VIA, vy + VIA)
        cuts[4] += 1
    arm_m5 = (_snap(ax0 - M5_ENC), _snap(ay0 - M5_ENC),
              _snap(ax1 + M5_ENC), _snap(ay1 + M5_ENC))
    _rect(c, LAYER.metal5, *arm_m5)
    for y_gnd in (8.00, 22.00, 36.00, 50.00, 62.00):
        _rect(c, LAYER.metal5, x_avss_m4 - STRAP_W / 2, y_gnd - 0.60,
              arm_m5[2], y_gnd + 0.60)
        via_stack_grid(x_avss_m4, y_gnd, 4, 4, 2, 2)

    def _draw_unit_mim(fx0: float, fy0: float) -> tuple[float, float, float, float]:
        _rect(c, LYR_FUSET,  fx0, fy0, fx0 + MIM_SIDE, fy0 + MIM_SIDE)
        _rect(c, LYR_CAPMK,  fx0 - 0.20, fy0 - 0.20, fx0 + MIM_SIDE + 0.20, fy0 + MIM_SIDE + 0.20)
        _rect(c, LYR_MIMLMK, fx0, fy0, fx0 + MIM_SIDE, fy0 + MIM_SIDE)
        for vx, vy in _via_grid(fx0 + MIM_VENC, fy0 + MIM_VENC,
                                fx0 + MIM_SIDE - MIM_VENC, fy0 + MIM_SIDE - MIM_VENC,
                                0.0, 0.0, MIM_V4SP):
            _rect(c, LAYER.via4, vx, vy, vx + VIA, vy + VIA)
            cuts[4] += 1
        tbox = (_snap(fx0 + MIM_TOPM5), _snap(fy0 + MIM_TOPM5),
                _snap(fx0 + MIM_SIDE - MIM_TOPM5), _snap(fy0 + MIM_SIDE - MIM_TOPM5))
        _rect(c, LAYER.metal5, *tbox)
        return tbox

    top_boxes = {}
    for (col, row), net in mim_map.items():
        fx0 = _snap(mim_ox + col * MIM_PITCH)
        fy0 = _snap(mim_oy + row * MIM_PITCH)
        top_boxes[(col, row)] = _draw_unit_mim(fx0, fy0)

    # Same-net M5 bridges
    for (col, row), net in mim_map.items():
        x0, y0, x1, y1 = top_boxes[(col, row)]
        ym = _snap((y0 + y1) / 2)
        xm = _snap((x0 + x1) / 2)
        if mim_map.get((col + 1, row)) == net:
            nx0, _, _, _ = top_boxes[(col + 1, row)]
            _rect(c, LAYER.metal5, x1 - 0.20, ym - 0.60, nx0 + 0.20, ym + 0.60)
        if mim_map.get((col, row + 1)) == net:
            _, ny0, _, _ = top_boxes[(col, row + 1)]
            _rect(c, LAYER.metal5, xm - 0.60, y1 - 0.20, xm + 0.60, ny0 + 0.20)

    # Isolated XCU (ct) unit MIM + minimal 1.95 um M5 stub directly onto SW ct contact (80.55, 65.00)!
    xcu_tbox = _draw_unit_mim(xcu_fx0, xcu_fy0)
    x_ct = geo["SW"]["dx"][1]                         # 80.55 (M4 pad left 80.36 -> 1.26 >= 1.20 MIMTM.1!)
    y_ct = 65.00
    _rect(c, LAYER.metal5, xcu_tbox[2] - 0.30, y_ct - 0.25, x_ct + 0.25, y_ct + 0.25)
    # ct exit: Via1..Via4 as one 1 x 2 column (cuts 0.26 apart) beside the single ct contact
    # (the 0.36 um dog-bone head takes one contact). Unit MIM geometry untouched. A 2 x 2 array on
    # Via3 / Via4 was built and extracted: +0.42 fF on ct (I + 0.8 %); this column adds less
    # (REPORT, cut redundancy), so the 2 x 2 was dropped for the slope (I = C V f).
    y_ct2 = _snap(y_ct + CT_DIR * CT_PITCH)
    yc_lo, yc_hi = min(y_ct, y_ct2), max(y_ct, y_ct2)
    _rect(c, LAYER.metal1, x_ct - COL / 2, yc_lo - COL / 2, x_ct + COL / 2, yc_hi + COL / 2)
    for m in (2, 3, 4):
        _rect(c, ML[m], x_ct - PAD / 2, yc_lo - PAD / 2, x_ct + PAD / 2, yc_hi + PAD / 2)
    _rect(c, LAYER.metal5, x_ct - 0.25, yc_lo - 0.25, x_ct + 0.25, yc_hi + 0.25)
    for vy in (y_ct, y_ct2):
        for k in (1, 2, 3, 4):
            _rect(c, VL[k], x_ct - VIA / 2, vy - VIA / 2, x_ct + VIA / 2, vy + VIA / 2)
            cuts[k] += 1

    # Top-plate M5 exits for XCT, XCG, XCF:
    tx0, ty0, tx1, ty1 = top_boxes[(6, 3)]
    y_xct_drop = _snap((ty0 + ty1) / 2)               # 21.55
    _rect(c, LAYER.metal5, tx1 - 0.30, y_xct_drop - 0.60, xv["vref"] + 0.56, y_xct_drop + 0.60)
    via_stack_grid(xv["vref"], y_xct_drop, 3, 4, 2, 2)

    tx0, ty0, tx1, ty1 = top_boxes[(6, 7)]
    _rect(c, LAYER.metal5, tx1 - 0.30, y_xcg_drop - 0.60, x_xcg_drop + 0.56, y_xcg_drop + 0.60)
    via_stack_grid(x_xcg_drop, y_xcg_drop, 3, 4, 2, 2)

    # XCF (a) drops straight onto x_a_sw = 79.67 at y = 51.55 (zero jog, 2.67 um clear of Block 2 M4!)
    tx0, ty0, tx1, ty1 = top_boxes[(11, 8)]
    y_xcf_drop = _snap((ty0 + ty1) / 2)               # 51.55
    _rect(c, LAYER.metal5, tx1 - 0.30, y_xcf_drop - 0.60, x_a_sw + 0.56, y_xcf_drop + 0.60)
    via_stack_grid(x_a_sw, y_xcf_drop, 3, 4, 2, 2)

    # -----------------------------------------------------------------
    # 9. Top-Right: Frozen Digital Clock Generator inside DNWELL + LVPWELL
    #    (shifted +2.60 um east to clear isolated XCU & SW cleanly!)
    # -----------------------------------------------------------------
    dig_dx = 2.60
    x_dig = _snap(86.25 + dig_dx)                     # 88.85
    y_dig_bot = 53.60
    y_dig_top = _snap(y_dig_bot + 2 * 3.92)           # 61.44

    std_lay = kdb.Layout()
    std_lay.read(_find_std_gds())

    bot_cells = [
        ("tap_b0", "gf180mcu_as_sc_mcu7t3v3__tap_2",  1.12),
        ("XI2",    "gf180mcu_as_sc_mcu7t3v3__inv_2",  2.24),
        ("XI1",    "gf180mcu_as_sc_mcu7t3v3__inv_2",  2.24),
        ("XNR1",   "gf180mcu_as_sc_mcu7t3v3__nor2_2", 3.92),
        ("XI0",    "gf180mcu_as_sc_mcu7t3v3__inv_2",  2.24),
        ("tap_b1", "gf180mcu_as_sc_mcu7t3v3__tap_2",  1.12),
    ]
    top_cells = [
        ("tap_t0", "gf180mcu_as_sc_mcu7t3v3__tap_2",  1.12),
        ("XI4",    "gf180mcu_as_sc_mcu7t3v3__inv_2",  2.24),
        ("XI3",    "gf180mcu_as_sc_mcu7t3v3__inv_2",  2.24),
        ("XNR2",   "gf180mcu_as_sc_mcu7t3v3__nor2_2", 3.92),
        ("tap_t1", "gf180mcu_as_sc_mcu7t3v3__tap_2",  1.12),
        ("tap_t2", "gf180mcu_as_sc_mcu7t3v3__tap_2",  1.12),
        ("tap_t3", "gf180mcu_as_sc_mcu7t3v3__tap_2",  1.12),
    ]

    dig_org = {}
    cx_cur = x_dig
    for inst, cname, w in bot_cells:
        _stamp_stdcell(c, std_lay, cname, cx_cur, y_dig_bot, flip_y=False)
        dig_org[inst] = (cx_cur, y_dig_bot, False)
        cx_cur = _snap(cx_cur + w)
    x_dig_end = cx_cur

    cx_cur = x_dig
    for inst, cname, w in top_cells:
        _stamp_stdcell(c, std_lay, cname, cx_cur, y_dig_top, flip_y=True)
        dig_org[inst] = (cx_cur, y_dig_top, True)
        cx_cur = _snap(cx_cur + w)
    assert abs(cx_cur - x_dig_end) < 1e-6

    x_dnw0, x_dnw1 = _snap(83.20 + dig_dx), _snap(102.18 + dig_dx)   # 85.80 .. 104.78
    y_dnw0, y_dnw1 = 50.55, 64.50
    _rect(c, LYR_DNWELL, x_dnw0, y_dnw0, x_dnw1, y_dnw1)

    x_dg_l0, x_dg_l1 = _snap(80.20 + dig_dx), _snap(80.60 + dig_dx)  # 82.80 .. 83.20
    x_dg_r0, x_dg_r1 = _snap(104.78 + dig_dx), _snap(105.18 + dig_dx)  # 107.38 .. 107.78
    y_dg_b0, y_dg_b1 = 47.55, 47.95
    y_dg_t0, y_dg_t1 = 67.10, 67.50
    tap_cuts += _draw_tap(c, LAYER.pplus, x_dg_l0, y_dg_b0, x_dg_r1, y_dg_b1)
    tap_cuts += _draw_tap(c, LAYER.pplus, x_dg_l0, y_dg_t0, x_dg_r1, y_dg_t1)
    for vx0, vx1 in ((x_dg_l0, x_dg_l1), (x_dg_r0, x_dg_r1)):
        _rect(c, LAYER.comp, vx0, y_dg_b0, vx1, y_dg_t1)
        _rect(c, LAYER.pplus, vx0 - 0.18, y_dg_b0 - 0.18, vx1 + 0.18, y_dg_t1 + 0.18)
        _rect(c, LAYER.metal1, vx0, y_dg_b0, vx1, y_dg_t1)
        xc_v = (vx0 + vx1) / 2
        nv = int((y_dg_t0 - y_dg_b1 - 0.60 - CON) // CON_PITCH) + 1
        yc0_v = (y_dg_b1 + y_dg_t0) / 2 - (nv - 1) * CON_PITCH / 2
        for kv in range(nv):
            yc_v = yc0_v + kv * CON_PITCH
            _rect(c, LAYER.contact, xc_v - CON / 2, yc_v - CON / 2,
                  xc_v + CON / 2, yc_v + CON / 2)
            tap_cuts += 1
    _rect(c, LAYER.metal1, x_dg_l0, y_dg_b0 - 0.10, x_dg_r1, y_dg_b1 + 0.10)
    _rect(c, LAYER.metal1, x_dg_l0, y_dg_t0 - 0.10, x_dg_r1, y_dg_t1 + 0.10)

    # Tie DNWELL outer avss guard ring to resistor GR moat + XSG avss source!
    _rect(c, LAYER.metal1, x_gr_r0, y_dg_b0 - 0.10, x_dg_l1, y_dg_b1 + 0.10)
    _rect(c, LAYER.metal1, geo["SW"]["dx"][2] - COL / 2, 65.00 - COL / 2,
          x_dg_l1, 65.00 + COL / 2)

    def dpin(inst: str, lx: float, ly: float) -> tuple[float, float]:
        ox, oy, fy = dig_org[inst]
        return (_snap(ox + lx), _snap(oy - ly if fy else oy + ly))

    def dvia1(pt: tuple[float, float], net: str = "", first: tuple = ()):
        rest = tuple(d for d in ('v', 'n', 's', 'h', 'e', 'w', 'H', 'V') if d not in first)
        via(1, pt[0], pt[1], tuple(first) + rest, net=net, lo_enc=0.04, margin=0.0)

    # landing points chosen so a 2-cut bar fits each library pin (see REPORT, cut redundancy)
    p_xi2_a = dpin("XI2",  0.49, 1.81)
    p_xi2_y = dpin("XI2",  1.12, 0.80)
    p_xi1_a = dpin("XI1",  0.49, 1.86)
    p_xi1_y = dpin("XI1",  1.12, 2.75)
    p_nr1_a = dpin("XNR1", 1.00, 1.82)
    p_nr1_b = dpin("XNR1", 2.40, 1.81)
    p_nr1_y = dpin("XNR1", 3.335, 1.81)
    p_xi0_a = dpin("XI0",  0.375, 1.86)
    p_xi0_y = dpin("XI0",  1.12, 2.75)

    p_xi4_a = dpin("XI4",  0.49, 1.81)
    p_xi4_y = dpin("XI4",  1.12, 0.80)
    p_xi3_a = dpin("XI3",  0.49, 1.86)
    p_xi3_y = dpin("XI3",  1.12, 2.75)
    p_nr2_a = dpin("XNR2", 1.00, 1.82)
    p_nr2_b = dpin("XNR2", 2.40, 1.81)
    p_nr2_y = dpin("XNR2", 3.335, 1.81)

    for pt, pnet in ((p_xi2_a, "p1b"), (p_xi2_y, "phi1"), (p_xi1_a, "p1"), (p_xi1_y, "p1b"),
                     (p_nr1_a, "clkb"), (p_nr1_b, "phi2"), (p_nr1_y, "p1"), (p_xi0_a, "clk"),
                     (p_xi0_y, "clkb"), (p_xi4_a, "p2b"), (p_xi4_y, "phi2"), (p_xi3_a, "p2"),
                     (p_xi3_y, "p2b"), (p_nr2_a, "clk"), (p_nr2_b, "phi1"), (p_nr2_y, "p2")):
        if pt in (p_xi2_y, p_xi1_y, p_xi0_y, p_xi4_y, p_xi3_y, p_nr1_b, p_nr2_b, p_xi0_a):
            first = ('H',)                            # inverter Y column, NOR B, XI0 A: tight bar
        elif pt in (p_xi2_a, p_xi1_a, p_xi4_a, p_xi3_a):
            first = ('w',)                            # inverter A: west, between the neighbour's fingers
        elif pt in (p_nr1_a, p_nr2_a):
            first = ('h',)
        else:
            first = ('v',)
        dvia1(pt, pnet, first)
    net_ctx[0] = "clkgen"

    # 1) p1b
    _rect(c, LAYER.metal2, p_xi2_a[0] - TRK_W / 2, p_xi2_a[1] - PAD / 2,
          p_xi2_a[0] + TRK_W / 2, p_xi1_y[1] + TRK_W / 2)
    _rect(c, LAYER.metal2, p_xi2_a[0] - TRK_W / 2, p_xi1_y[1] - TRK_W / 2,
          p_xi1_y[0] + PAD / 2, p_xi1_y[1] + TRK_W / 2)

    # 2) p1
    y_p1 = 57.15
    for pt in (p_xi1_a, p_nr1_y):
        via(2, pt[0], pt[1], ORDER_BUS + ('H', 'V'), net="p1", margin=0.0)
        _rect(c, LAYER.metal3, pt[0] - M3_W / 2, pt[1] - PAD / 2, pt[0] + M3_W / 2, y_p1 + PAD / 2)
        via(2, pt[0], y_p1, ORDER_BUS + ('H', 'V'), net="p1", margin=0.0)
    _rect(c, LAYER.metal2, p_xi1_a[0] - PAD / 2, y_p1 - TRK_W / 2, p_nr1_y[0] + PAD / 2, y_p1 + TRK_W / 2)

    # 3) clkb
    _rect(c, LAYER.metal2, p_nr1_a[0] - TRK_W / 2, p_nr1_a[1] - PAD / 2,
          p_nr1_a[0] + TRK_W / 2, p_xi0_y[1] + TRK_W / 2)
    _rect(c, LAYER.metal2, p_nr1_a[0] - TRK_W / 2, p_xi0_y[1] - TRK_W / 2,
          p_xi0_y[0] + PAD / 2, p_xi0_y[1] + TRK_W / 2)

    # 4) p2b
    _rect(c, LAYER.metal2, p_xi4_a[0] - TRK_W / 2, p_xi3_y[1] - TRK_W / 2,
          p_xi4_a[0] + TRK_W / 2, p_xi4_a[1] + PAD / 2)
    _rect(c, LAYER.metal2, p_xi4_a[0] - TRK_W / 2, p_xi3_y[1] - TRK_W / 2,
          p_xi3_y[0] + PAD / 2, p_xi3_y[1] + TRK_W / 2)

    # 5) p2
    y_p2 = 57.90
    for pt in (p_xi3_a, p_nr2_y):
        via(2, pt[0], pt[1], ORDER_BUS + ('H', 'V'), net="p2", margin=0.0)
        _rect(c, LAYER.metal3, pt[0] - M3_W / 2, y_p2 - PAD / 2, pt[0] + M3_W / 2, pt[1] + PAD / 2)
        via(2, pt[0], y_p2, ORDER_BUS + ('H', 'V'), net="p2", margin=0.0)
    _rect(c, LAYER.metal2, p_xi3_a[0] - PAD / 2, y_p2 - TRK_W / 2, p_nr2_y[0] + PAD / 2, y_p2 + TRK_W / 2)

    # 6) phi1: vertical M3 sits EAST of SW at x=83.80 (4.13 um east of a @ 79.67 -> ZERO a-phi1 parallel run!)
    x_phi1_v = 96.15       # between the clk Metal2 riser on XNR2.A (95.45) and the phi2 lane (96.85)
    x_phi1_sw = 83.80
    x_xsa_g, y_xsa_g = gate_xs[("SW", "phi1")][0]     # (80.11, 64.20)
    _rect(c, LAYER.metal2, x_phi1_sw - PAD / 2, p_xi2_y[1] - TRK_W / 2,
          x_phi1_v + PAD / 2, p_xi2_y[1] + TRK_W / 2)
    via(2, x_phi1_v, p_xi2_y[1])
    _rect(c, LAYER.metal3, x_phi1_v - M3_W / 2, p_xi2_y[1] - PAD / 2,
          x_phi1_v + M3_W / 2, p_nr2_b[1] + PAD / 2)
    via(2, x_phi1_v, p_nr2_b[1], ('V', 'N', 'S', 'v', 'n', 's', 'h', 'e', 'w'), net="phi1", margin=0.0)
    _rect(c, LAYER.metal2, x_phi1_v - PAD / 2, p_nr2_b[1] - TRK_W / 2,
          p_nr2_b[0] + PAD / 2, p_nr2_b[1] + TRK_W / 2)
    via(2, x_phi1_sw, p_xi2_y[1])
    _rect(c, LAYER.metal3, x_phi1_sw - M3_W / 2, p_xi2_y[1] - PAD / 2,
          x_phi1_sw + M3_W / 2, y_xsa_g + PAD / 2)
    via(2, x_phi1_sw, y_xsa_g)
    via(1, x_xsa_g, y_xsa_g)
    _rect(c, LAYER.metal2, x_xsa_g - PAD / 2, y_xsa_g - TRK_W / 2,
          x_phi1_sw + PAD / 2, y_xsa_g + TRK_W / 2)

    # 7) phi2: vertical M3 sits EAST of SW at x=82.40 (1.40 um west of phi1 M3, 2.73 um east of a!)
    x_phi2_sw = 82.40
    x_xsg_g, y_xsg_g = gate_xs[("SW", "phi2")][0]     # (80.99, 65.80)
    _rect(c, LAYER.metal2, x_phi2_sw - PAD / 2, p_xi4_y[1] - TRK_W / 2,
          p_nr1_b[0] + PAD / 2, p_xi4_y[1] + TRK_W / 2)
    via(2, p_nr1_b[0], p_xi4_y[1])
    via(2, p_nr1_b[0], p_nr1_b[1], ('s', 'S', 'V', 'N', 'n', 'v', 'h', 'e', 'w'), net="phi2", margin=0.0)
    _rect(c, LAYER.metal3, p_nr1_b[0] - M3_W / 2, p_nr1_b[1] - PAD / 2,
          p_nr1_b[0] + M3_W / 2, p_xi4_y[1] + PAD / 2)
    via(2, x_phi2_sw, p_xi4_y[1])
    _rect(c, LAYER.metal3, x_phi2_sw - M3_W / 2, p_xi4_y[1] - PAD / 2,
          x_phi2_sw + M3_W / 2, y_xsg_g + PAD / 2)
    via(2, x_phi2_sw, y_xsg_g)
    via(1, x_xsg_g, y_xsg_g)
    _rect(c, LAYER.metal2, x_xsg_g - PAD / 2, y_xsg_g - TRK_W / 2,
          x_phi2_sw + PAD / 2, y_xsg_g + TRK_W / 2)

    # 8) clk
    y_clk_m2 = p_xi3_y[1]
    via(2, p_xi0_a[0], p_xi0_a[1])
    _rect(c, LAYER.metal3, p_xi0_a[0] - M3_W / 2, p_xi0_a[1] - PAD / 2,
          p_xi0_a[0] + M3_W / 2, y_clk_m2 + PAD / 2)
    via(2, p_xi0_a[0], y_clk_m2)
    _rect(c, LAYER.metal2, p_nr2_a[0] - TRK_W / 2, y_clk_m2 - TRK_W / 2,
          p_xi0_a[0] + PAD / 2, y_clk_m2 + TRK_W / 2)
    _rect(c, LAYER.metal2, p_nr2_a[0] - TRK_W / 2, y_clk_m2 - TRK_W / 2,
          p_nr2_a[0] + TRK_W / 2, p_nr2_a[1] + PAD / 2)
    x_east_pin = _snap(106.50 + dig_dx)               # 109.10
    y_clk_pin = 60.10
    _rect(c, LAYER.metal3, p_xi0_a[0] - M3_W / 2, y_clk_m2 - PAD / 2,
          p_xi0_a[0] + M3_W / 2, y_clk_pin + PAD / 2)
    via_stack_grid(_snap(p_xi0_a[0] + VSTEP / 2), y_clk_pin, 3, 3, 2, 2)     # clk entry: 2 x 2 Via3
    _rect(c, LAYER.metal4, p_xi0_a[0] - PAD / 2, y_clk_pin - 0.30, x_east_pin, y_clk_pin + 0.30)
    _rect(c, LAYER.metal4_label, x_east_pin - 0.60, y_clk_pin - 0.30, x_east_pin, y_clk_pin + 0.30)
    c.add_label("clk", position=(_snap(x_east_pin - 0.30), y_clk_pin), layer=LAYER.metal4_label)

    # 9) dvdd
    y_dvdd = _snap(y_dig_bot + 3.92)
    x_dvdd_via = _snap(98.55 + dig_dx)
    # 3 x 1 on every layer, grown west along the rail (the dvss Metal3 strap is 0.40 um east)
    via_stack_grid(_snap(x_dvdd_via - VSTEP / 2), y_dvdd, 1, 3, 3, 1)
    _rect(c, LAYER.metal4, x_dvdd_via - VSTEP - 0.50, y_dvdd - 0.40, x_east_pin, y_dvdd + 0.40)
    _rect(c, LAYER.metal4_label, x_east_pin - 0.60, y_dvdd - 0.40, x_east_pin, y_dvdd + 0.40)
    c.add_label("dvdd", position=(_snap(x_east_pin - 0.30), y_dvdd), layer=LAYER.metal4_label)

    # 10) dvss
    x_dvss_via = _snap(99.95 + dig_dx)
    for y_ds in (y_dig_bot, y_dig_top):
        _rect(c, LAYER.metal1, x_dig_end - 0.20, y_ds - 0.30, x_dvss_via + VSTEP + 0.50, y_ds + 0.30)
        via_stack_grid(_snap(x_dvss_via + VSTEP / 2), y_ds, 1, 2, 3, 1)
    # 3 x 1 on every layer, grown east (free); the strap's west edge stays 0.40 um from dvdd
    _rect(c, LAYER.metal3, x_dvss_via - 0.50, y_dig_bot - 0.30,
          x_dvss_via + VSTEP + 0.50, y_dig_top + 0.30)
    via_stack_grid(_snap(x_dvss_via + VSTEP / 2), y_dig_bot, 3, 3, 3, 1)
    _rect(c, LAYER.metal4, x_dvss_via - 0.50, y_dig_bot - 0.40, x_east_pin, y_dig_bot + 0.40)
    _rect(c, LAYER.metal4_label, x_east_pin - 0.60, y_dig_bot - 0.40, x_east_pin, y_dig_bot + 0.40)
    c.add_label("dvss", position=(_snap(x_east_pin - 0.30), y_dig_bot), layer=LAYER.metal4_label)

    # -----------------------------------------------------------------
    # 10. Internal Net Labels
    # -----------------------------------------------------------------
    m3_labels = [
        ("vref",  xv["vref"],  23.45),
        ("s1",    xv["s1"],    35.00),
        ("s2",    xv["s2"],    30.00),
        ("sl1",   xv["sl1"],   42.00),
        ("fh1",   xv["fh1"],   16.00),
        ("fh2",   xv["fh2"],   16.00),
        ("sl2",   xv["sl2"],   42.00),
        ("dl",    xv["dl"],    28.00),
        ("vg",    xv["vg"],    30.00),
        ("ts",    xv["ts"],    32.00),
        ("nb",    xv["nb"],    22.00),
        ("d1",    xv["d1"],    35.25),
        ("d2",    xv["d2"],    35.25),
        ("vcasp", xv["vcasp"], 22.00),
        ("vcasn", xv["vcasn"], 22.00),
        ("a",     xv["a"],     30.00),
        ("phi1",  x_phi1_sw,   58.00),
        ("phi2",  x_phi2_sw,   63.00),
    ]
    for name, lx, ly in m3_labels:
        c.add_label(name, position=(lx, ly), layer=LAYER.metal3_label)
    c.add_label("ct",   position=(x_ct, y_ct), layer=LAYER.metal5_label)
    c.add_label("ncm",  position=(geo["N2F"]["dx"][1], 8.45), layer=LAYER.metal2_label)
    c.add_label("pcm",  position=(geo["P5C"]["dx"][2], 44.75), layer=LAYER.metal2_label)
    c.add_label("su",   position=(geo["P5E"]["dx"][1], ym_p5e), layer=LAYER.metal1_label)
    c.add_label("clkb", position=(p_xi0_y[0], p_xi0_y[1]), layer=LAYER.metal2_label)
    c.add_label("p1",   position=(p_nr1_y[0], y_p1), layer=LAYER.metal2_label)
    c.add_label("p1b",  position=(p_xi1_y[0], p_xi1_y[1]), layer=LAYER.metal2_label)
    c.add_label("p2",   position=(p_nr2_y[0], y_p2), layer=LAYER.metal2_label)
    c.add_label("p2b",  position=(p_xi3_y[0], p_xi3_y[1]), layer=LAYER.metal2_label)

    # -----------------------------------------------------------------
    # 11. PR Boundary & Shift Origin to (0, 0)
    # -----------------------------------------------------------------
    x_min, x_max = 0.00, x_east_pin                   # 109.10
    y_min, y_max = -0.60, 68.90
    _resolve_vias()
    CUT_TAGS.clear()
    CUT_TAGS.update(
        vias=[dict(k=r["k"], x=_snap(r["x"] - x_min), y=_snap(r["y"] - y_min),
                   dir=r["dir"], net=r["net"], order="".join(r["order"]),
                   group=r.get("group") or "", split=r.get("split", "")) for r in via_reqs],
        sd_single=[dict(x=_snap(x - x_min), y=_snap(y - y_min), net=n, row=rn)
                   for x, y, n, rn in sd_single],
        std_box=[_snap(x_dig - x_min), _snap(y_dig_bot - y_min),
                 _snap(x_dig_end - x_min), _snap(y_dig_top - y_min)],
        gate_heads=len(gate_cons), gate_head_contacts_min=min(gate_cons),
    )
    _rect(c, LYR_PR, x_min, y_min, x_max, y_max)
    c.kdb_cell.transform(kdb.DTrans(-x_min, -y_min))

    w_tot, h_tot = _snap(x_max - x_min), _snap(y_max - y_min)
    real_f = sum(1 for f in fingers() if f[1] != DUM)
    dum_f = sum(1 for f in fingers() if f[1] == DUM)
    c.info["size_um"] = [w_tot, h_tot]
    c.info["area_um2"] = round(w_tot * h_tot, 1)
    c.info["fingers_real"] = real_f
    c.info["fingers_dummy"] = dum_f
    c.info["fingers_total"] = real_f + dum_f
    c.info["stdcells"] = 7
    c.info["stdcell_mos"] = 36
    c.info["resistors_real"] = sum(1 for r in RESISTORS if not r[0].startswith("XRDUM"))
    c.info["resistors_dummy"] = sum(1 for r in RESISTORS if r[0].startswith("XRDUM"))
    c.info["mims_units"] = sum(m[5] for m in MIMS)
    c.info["cuts"] = [cuts[1], cuts[2], cuts[3], cuts[4]]
    c.info["sd_contacts"] = sd_contacts
    c.info["tap_contacts"] = tap_cuts
    c.info["centroid_err_um"] = centroid_err
    c.info["centroid_worst_um"] = max(max(abs(dx), abs(dy)) for dx, dy in centroid_err.values())
    return c


if __name__ == "__main__":
    import gf180mcu
    gf180mcu.PDK.activate()
    comp = ic_source()
    print(f"Built {comp.name} (Rev 2): {comp.info['size_um']} um ({comp.info['area_um2']} um^2), "
          f"centroid_worst={comp.info['centroid_worst_um']:.4f} um")
