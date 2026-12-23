"""midref -- compact 2D common-centroid gdsfactory layout for gf180mcuD.

Circuit: mixed_signal/midrail_ref/midref.spice (VDD/2 reference: divider + one
class-AB flipped-voltage follower buffer, 4 ports: out ib vdd vss).

Architecture (~50.8 x 23.4 um = 1,188.7 um^2, zero Via2/Via3 under FuseTop):
  - Left column (x = 2.6..20.3 um, y = 0.0..22.4 um):
      * 10-strip high-R poly divider (4 x XRT + 4 x XRB, ppolyf_u_3k,
        1.00 x 16.245 um each -> exact 64.980 um per branch on 5 nm grid) +
        2 end dummy strips (XRDUM_L, XRDUM_R tied to vss), arranged in an
        Order-2 Thue-Morse sequence (D | T B B T B T T B | D) inside a
        continuous avss/vss P-sub guard ring.
        Exact 0.0000 um centroid and exact zero linear AND quadratic gradient
        error; 100% symmetric M1/M2 interconnect (zero Via2/Via3 under MIMs).
      * XCD (11.70 x 11.70 um, out-vss, ~283.6 fF) and XCT (5.00 x 5.00 um,
        vin-vss, ~54.5 fF, the schematic value: the gf180mcuD MIMTM.8a
        minimum area of 25.00 um^2)
        stacked cleanly over the resistor array on a shared grounded vss M4
        bottom plate (total MIM area 161.9 um^2 << 10,000 um^2 MIMTM.11,
        2.50 um FuseTop separation, zero MIM over any MOSFET).
  - Middle routing spine (x = 20.6..22.8 um):
      * Wide 1.00 um M3 low-R out trunk connecting XCD (2x3 Via4/Via3),
        N0/N1 central out bus, P0/P1 central out bus, and bottom out pin.
      * Dedicated vin M3 vertical connecting divider tap, XCT (2x2 Via4/Via3),
        and outer XM1/XM4 vin gate buses with zero parallel run to out.
  - Right column (x = 23.6..48.1 um, y = 0.0..22.4 um, ALL 11 MOSFETs):
      * N0, N1 (L=0.34, W_f=0.50): XM4 (26f) : XM5 (26f) in an exact 2D
        common-centroid Euler-path quad (13+13 per row, 0.0000 um X & Y
        centroid error, zero diffusion breaks, 4 hard-off end dummies).
        XM5 out gates face each other in the shared N0/N1 center channel
        with direct M1 diode ties; XM4 vin gates sit on the outer edges.
      * N2 (L=0.34/0.36, W_f=0.50): XMIB (1f+2D), XMBN2:XMBN (2f+2D), and
        XM6 (1f+2D) aligned on one row above T_N1.
      * P0, P1 (L=0.34, W_f=2.00): XM1 (20f) : XM2 (20f) in an exact 2D
        common-centroid quad (10+10 per row, 0.0000 um X & Y centroid error,
        4 hard-off end dummies). XM2 out gates face each other in the shared
        P0/P1 center channel; XM1 vin gates sit on the outer edges.
      * P2B (XM3, L=0.36, W_f=2.00, 1f+2D) beside P0, and P2A (XMBP:XMIT,
        L=0.34, W_f=2.00, 2f+2D) beside P1 inside one unified analog N-well.

Cut redundancy (2026-12-16; the single-cut generator is data/prev_single_cut/):
  - No connection is made by one via: vgrid() draws >= 2 cuts on one landing.
  - Gates of one device group share a poly strap with a contact per gate; a
    lone gate (dummies, XMIB, XM6, XM3) has a 0.83 um head with 2 contacts.
  - N2 rows (XMIB, XMBN2, XMBN, XM6: single 0.50 um fingers): dog-bone S/D,
    a 0.36 x 0.83 um landing with 2 contacts 0.10 um beyond the gate poly;
    channel W and L unchanged, the same landing on every column of the rows.
  - N0 / N1 (0.50 um fingers, one S/D contact each, the allowed exception):
    the n and a columns end in Metal1 bars, so no S/D column depends on a via
    of its own; the bars go up through Via1 / Via2 pairs (n at two places).
  - P rows: 0.84 um M2 tracks, 2 Via1 per S/D column, 2x2 Via2 onto 0.90 um M3.
  - out: 10 + 8 Via1 pairs on the two central buses, 2x2 Via2 onto the trunk.
  cut_census.py counts the cuts per connection of the finished GDS.
"""

from __future__ import annotations

from collections import defaultdict

import gdsfactory as gf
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
G0 = 0.50               # standard gate contact center from COMP edge
VP = 0.52               # two-cut via pitch (V*.2a: 0.26 space)
SD_DOG = 0.56           # S/D between gates of a dog-bone row: PL.5b 0.10 + landing 0.36 + 0.10
SD_END_DOG = 0.46       # end S/D of a dog-bone row: PL.5b 0.10 + landing 0.36
DOG_GAP = 0.10          # PL.5b: field poly to the widened COMP landing
DOG_EXT = 0.165         # landing past the 0.50 um channel on each side: 0.83 um holds 2 contacts
TRK_H2 = 0.42           # half height of an M2 track that carries two stacked Via1 cuts per S/D column
TAP_W = 0.40            # substrate / well tap COMP height
RAIL = 0.60             # M1 supply rail width over tap
IMP_X = 0.18            # NP.5b / PP.5b >= 0.16
IMP_Y = 0.30            # NP.5a / PP.5a >= 0.23
NW_ENC = 0.50           # DF.4c >= 0.43
TRK_W = 0.38            # M2 signal track width (= PAD: zero notch M2.2a)
TRK_WIDE = 0.60         # wide M2 bus for low-R out
M3_W = 0.38             # M3 vertical width (ib, pb)
M3_W2 = 0.90            # M3 vertical that lands two Via2 side by side (a, b, n, p)
M3_OUT_W = 1.00         # wide M3 low-R trunk for out (holds 2x1 Via2 at +-0.31)
STRAP_W = 1.20          # M4 power strap width

# ---- ppolyf_u_3k high-R poly resistor constants (hres.rb & draw_ppolyf_u_high_Rs_res)
RES_W = 1.00            # r_width = 1.00 um (>= 1.0 HRES.2)
RES_L = 16.245          # 4 x 16.245 = 64.980 um exact on 5 nm grid!
RES_SP = 0.50           # strip-to-strip poly2 space (>= 0.40 HRES.3)
RES_PITCH = RES_W + RES_SP    # 1.50 um
RES_SAB_OV_W = 0.30     # SAB overlap of outer poly2 width (>= 0.28 HRES.9)
RES_SAB_OV_L = 0.10     # SAB overlap into pplus head (EXACT 0.10 HRES.10!)
RES_POLY_EXT = 0.64     # poly2 extension past res_mk (matches PDK pcell)
RES_CON_OFF = 0.45      # contact center from res_mk edge (0.45 - 0.11 - 0.10 = 0.24 >= 0.22 HRES.8)
RES_PP_EXT = 0.84       # pplus head outer extent past res_mk (0.84 - 0.56 = 0.28 >= 0.20 HRES.7)
RES_PP_OV_W = 0.30      # pplus lateral overlap past outer poly2
RES_RESIS_OV = 0.40     # resistor (62/0) overlap of poly2 on all 4 sides (>= 0.40 HRES.4)

# ---- MIM option B (5LM: Metal4 / FuseTop / Via4 / Metal5, mim_b.rb)
XCD_SIDE = 11.70        # XCD: 11.70 x 11.70 um (~283.6 fF), exact match to midref.spice
XCT_SIDE = 5.00         # XCT: 5.00 x 5.00 um (25.00 um^2, MIMTM.8a floor), exact match to midref.spice
MIM_OV = 0.60           # MIMTM.3 M4 bottom plate past FuseTop
MIM_VENC = 0.40         # MIMTM.4 FuseTop past Via4; MIMTM.2 M4 past Via4; MIMTM.5 arm spacing
MIM_V4SP = 0.50         # MIMTM.9 Via4 spacing on FuseTop
MIM_TOPM5 = 0.35        # top-plate M5 inset from FuseTop edge
M5_ENC = 0.12           # M5 enclosure of Via4 (0.26 + 2*0.12 = 0.50 >= 0.44 MT.1)

# Extra GDS layers
LYR_FUSET = (75, 0)     # FuseTop
LYR_CAPMK = (117, 5)    # CAP_MK
LYR_MIMLMK = (117, 10)  # MIM_L_MK
LYR_RESMK = (110, 5)    # RES_MK
LYR_RESIS = (62, 0)     # RESISTOR (high-R poly marker)
LYR_SAB = (49, 0)       # SAB
LYR_PR = (0, 0)         # PR_bndry

PORTS = ("out", "ib", "vdd", "vss")
INTERNAL_NETS = ("vin", "pb", "a", "b", "p", "n")
DUM = "DUMMY"

MIMS = [
    ("XCT", "vin", "vss", XCT_SIDE, XCT_SIDE),
    ("XCD", "out", "vss", XCD_SIDE, XCD_SIDE),
]


# =============================================================================
# MOS Row Definitions (exact match to mixed_signal/midrail_ref/midref.spice)
# =============================================================================

def _euler_13_13(dev_l: str, g_l: str, d_l: str,
                 dev_r: str, g_r: str, d_r: str,
                 src: str, dum_g: str) -> list:
    """Continuous 28-finger Euler-path strip (13 dev_l + 13 dev_r + 2 end dummies)
    with zero diffusion breaks:
      d_l | D | d_l | (dev_l, src, dev_l, d_l)x6 | dev_l | src | (dev_r, d_r, dev_r, src)x6 | dev_r | d_r | D | d_r
    """
    seq = [d_l, (DUM, dum_g), d_l]
    for k in range(13):
        nxt = src if k % 2 == 0 else d_l
        seq += [(dev_l, g_l), nxt]
    # Ends on src -> seamlessly start dev_r from src!
    for k in range(13):
        nxt = d_r if k % 2 == 0 else src
        seq += [(dev_r, g_r), nxt]
    seq += [(DUM, dum_g), d_r]
    return seq


def _quad_10_10(dev_l: str, g_l: str, d_l: str,
                dev_r: str, g_r: str, d_r: str,
                src: str, dum_g: str) -> list:
    """Continuous 22-finger strip (10 dev_l + 10 dev_r + 2 end dummies) on shared source."""
    seq = [src, (DUM, dum_g), src]
    for dev, g, d in ((dev_l, g_l, d_l), (dev_r, g_r, d_r)):
        for k in range(10):
            nxt = d if k % 2 == 0 else src
            seq += [(dev, g), nxt]
    seq += [(DUM, dum_g), src]
    return seq


def _build_rows() -> dict:
    # N0 & N1: XM4 (26f: a, vin, n) & XM5 (26f: out, out, n), L=0.34, W_f=0.50
    #   N0: left XM4 x 13, right XM5 x 13
    #   N1: left XM5 x 13, right XM4 x 13  -> EXACT 0.0000 um X and Y centroid!
    n0_seq = _euler_13_13("XM4", "vin", "a", "XM5", "out", "out", "n", "vss")
    n1_seq = _euler_13_13("XM5", "out", "out", "XM4", "vin", "a", "n", "vss")

    # N2B: XMIB (1f: b, ib, vss), L=0.34, W_f=0.50
    n2b_seq = ["b", (DUM, "vss"), "b", ("XMIB", "ib"), "vss", (DUM, "vss"), "vss"]

    # N2A: XMBN2 (1f: pb, ib, vss) + XMBN (1f: ib, ib, vss), L=0.34, W_f=0.50
    n2a_seq = ["pb", (DUM, "vss"), "pb", ("XMBN2", "ib"), "vss", ("XMBN", "ib"), "ib", (DUM, "vss"), "ib"]

    # N2C: XM6 (1f: n, a, vss), L=0.36, W_f=0.50
    n2c_seq = ["n", (DUM, "vss"), "n", ("XM6", "a"), "vss", (DUM, "vss"), "vss"]

    # P0 & P1: XM1 (20f: b, vin, p) & XM2 (20f: out, out, p), L=0.34, W_f=2.00
    #   P0: left XM1 x 10, right XM2 x 10
    #   P1: left XM2 x 10, right XM1 x 10  -> EXACT 0.0000 um X and Y centroid!
    p0_seq = _quad_10_10("XM1", "vin", "b", "XM2", "out", "out", "p", "vdd")
    p1_seq = _quad_10_10("XM2", "out", "out", "XM1", "vin", "b", "p", "vdd")

    # P2B: XM3 (1f: p, b, vdd), L=0.36, W_f=2.00
    p2b_seq = ["p", (DUM, "vdd"), "p", ("XM3", "b"), "vdd", (DUM, "vdd"), "vdd"]

    # P2A: XMBP (1f: pb, pb, vdd) + XMIT (1f: a, pb, vdd), L=0.34, W_f=2.00
    p2a_seq = ["pb", (DUM, "vdd"), "pb", ("XMBP", "pb"), "vdd", ("XMIT", "pb"), "a", (DUM, "vdd"), "a"]

    return {
        "N0":  dict(kind="n", rail="vss", L=0.34, W=0.50, seq=n0_seq),
        "N1":  dict(kind="n", rail="vss", L=0.34, W=0.50, seq=n1_seq),
        "N2B": dict(kind="n", rail="vss", L=0.34, W=0.50, seq=n2b_seq, dog=True),
        "N2A": dict(kind="n", rail="vss", L=0.34, W=0.50, seq=n2a_seq, dog=True),
        "N2C": dict(kind="n", rail="vss", L=0.36, W=0.50, seq=n2c_seq, dog=True),
        "P0":  dict(kind="p", rail="vdd", L=0.34, W=2.00, seq=p0_seq),
        "P1":  dict(kind="p", rail="vdd", L=0.34, W=2.00, seq=p1_seq),
        "P2B": dict(kind="p", rail="vdd", L=0.36, W=2.00, seq=p2b_seq),
        "P2A": dict(kind="p", rail="vdd", L=0.34, W=2.00, seq=p2a_seq),
    }


ROWS = _build_rows()


def _build_resistors() -> list[tuple[str, int, str, str]]:
    """10-strip Order-2 Thue-Morse ppolyf_u_3k divider (D | T B B T B T T B | D).

    Returns list of (name, col_idx, bot_net, top_net):
      XRT series: vdd -> XRT0(1) -> rt1 -> XRT1(4) -> rt2 -> XRT2(6) -> rt3 -> XRT3(7) -> vin
      XRB series: vin -> XRB3(8) -> rb3 -> XRB2(5) -> rb2 -> XRB1(3) -> rb1 -> XRB0(2) -> vss
    Active columns:
      XRT at {1, 4, 6, 7}: mean = 4.5000, sum((k-4.5)^2) = 21.00
      XRB at {2, 3, 5, 8}: mean = 4.5000, sum((k-4.5)^2) = 21.00
    -> EXACT 0.0000 um centroid and exact zero linear + quadratic gradient error!
    """
    return [
        ("XRDUM_L", 0, "vss", "vss"),
        ("XRT0",    1, "vdd", "rt1"),
        ("XRB0",    2, "vss", "rb1"),
        ("XRB1",    3, "rb2", "rb1"),
        ("XRT1",    4, "rt2", "rt1"),
        ("XRB2",    5, "rb2", "rb3"),
        ("XRT2",    6, "rt2", "rt3"),
        ("XRT3",    7, "vin", "rt3"),
        ("XRB3",    8, "vin", "rb3"),
        ("XRDUM_R", 9, "vss", "vss"),
    ]


RESISTORS = _build_resistors()


def fingers():
    """Yield (row, dev, gate, left_net, right_net, L, W) for every MOS finger."""
    for rname, row in ROWS.items():
        seq = row["seq"]
        for k in range(1, len(seq), 2):
            dev, g = seq[k]
            yield rname, dev, g, seq[k - 1], seq[k + 1], row["L"], row["W"]


def dummies():
    """Return [(d, g, s, b, model, L, W), ...] for every MOS dummy finger."""
    out = []
    for rname, dev, g, nl, nr, L, W in fingers():
        if dev == DUM:
            m = "nfet_03v3" if ROWS[rname]["kind"] == "n" else "pfet_03v3"
            b = "vss" if ROWS[rname]["kind"] == "n" else "vdd"
            out.append((nl, g, nr, b, m, L, W))
    return out


# =============================================================================
# Geometry Helpers
# =============================================================================

def _seg_width(nf: int, L: float, sd: float = SD, sd_end: float = SD_END) -> float:
    return _snap(2 * sd_end + nf * L + (nf - 1) * sd)


def _seg_xs(x0: float, nf: int, L: float, sd: float = SD, sd_end: float = SD_END) -> dict:
    gx = [_snap(x0 + sd_end + k * (L + sd)) for k in range(nf)]
    dx = [_snap(x0 + ENC + CON / 2)]
    for k in range(nf - 1):
        dx.append(_snap(gx[k] + L + sd / 2))
    dx.append(_snap(gx[-1] + L + sd_end - ENC - CON / 2))
    return dict(x0=x0, x1=_snap(x0 + _seg_width(nf, L, sd, sd_end)), gx=gx, dx=dx)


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


# =============================================================================
# Main Layout Builder
# =============================================================================

def midref() -> gf.Component:
    c = gf.Component("midref")

    cuts = {1: 0, 2: 0, 3: 0, 4: 0}
    ML = {1: LAYER.metal1, 2: LAYER.metal2, 3: LAYER.metal3, 4: LAYER.metal4, 5: LAYER.metal5}
    VL = {1: LAYER.via1, 2: LAYER.via2, 3: LAYER.via3, 4: LAYER.via4}

    def via(k: int, x: float, y: float):
        _rect(c, VL[k], x - VIA / 2, y - VIA / 2, x + VIA / 2, y + VIA / 2)
        _rect(c, ML[k], x - PAD / 2, y - PAD / 2, x + PAD / 2, y + PAD / 2)
        p_top = (VIA / 2 + M5_ENC) if k == 4 else PAD / 2
        _rect(c, ML[k + 1], x - p_top, y - p_top, x + p_top, y + p_top)
        cuts[k] += 1

    def vgrid(k: int, x: float, y: float, nx: int = 2, ny: int = 1,
              ex: float = 0.06, ey: float = 0.06):
        """nx x ny cuts of Via k centred at (x, y) on one common landing in both metals.
        Every connection is made with this (>= 2 cuts); via() is only used where two of
        them land on one common Metal1 plate and one common Metal2 bar."""
        assert k < 4 and nx * ny >= 2
        hx, hy = (nx - 1) * VP / 2, (ny - 1) * VP / 2
        for ix in range(nx):
            for iy in range(ny):
                vx, vy = _snap(x - hx + ix * VP), _snap(y - hy + iy * VP)
                _rect(c, VL[k], vx - VIA / 2, vy - VIA / 2, vx + VIA / 2, vy + VIA / 2)
                cuts[k] += 1
        bx, by = hx + VIA / 2 + ex, hy + VIA / 2 + ey
        _rect(c, ML[k], x - bx, y - by, x + bx, y + by)
        _rect(c, ML[k + 1], x - bx, y - by, x + bx, y + by)

    def via_stack_grid(x: float, y: float, k_lo: int, k_hi: int, nx: int = 2, ny: int = 2):
        step = VIA + VSP                               # 0.62 um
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
    # 1. Left Column: 10-Strip Order-2 Thue-Morse ppolyf_u_3k Divider + Guard Ring
    # -----------------------------------------------------------------
    x_gr_l0, x_gr_l1 = 2.60, 3.00                     # left guard ring COMP
    x_r0_c = 4.70                                     # strip k=0 center
    res_cx = [_snap(x_r0_c + k * RES_PITCH) for k in range(10)]
    x_res_min = _snap(res_cx[0] - RES_W / 2)          # 4.20 (1.20 um from left GR)
    x_res_max = _snap(res_cx[-1] + RES_W / 2)         # 18.70
    x_gr_r0, x_gr_r1 = 19.90, 20.30                   # right guard ring COMP (1.20 um from right strip)

    y_res0 = 3.30
    y_res1 = _snap(y_res0 + RES_L)                    # 19.545
    yc_bot = _snap(y_res0 - RES_CON_OFF)              # 2.850
    yc_top = _snap(y_res1 + RES_CON_OFF)              # 19.995
    y_poly0 = _snap(y_res0 - RES_POLY_EXT)            # 2.660
    y_poly1 = _snap(y_res1 + RES_POLY_EXT)            # 20.185

    y_gr_b0, y_gr_b1 = 0.00, 0.40                     # bottom guard ring COMP
    y_gr_t0, y_gr_t1 = 22.00, 22.40                   # top guard ring COMP

    # Continuous RESISTOR (62/0), SAB (49/0), and PPLUS head bands
    _rect(c, LYR_RESIS, x_res_min - RES_RESIS_OV, y_poly0 - RES_RESIS_OV,
          x_res_max + RES_RESIS_OV, y_poly1 + RES_RESIS_OV)
    _rect(c, LYR_SAB, x_res_min - RES_SAB_OV_W, y_res0 - RES_SAB_OV_L,
          x_res_max + RES_SAB_OV_W, y_res1 + RES_SAB_OV_L)
    _rect(c, LAYER.pplus, x_res_min - RES_PP_OV_W, y_res0 - RES_PP_EXT,
          x_res_max + RES_PP_OV_W, y_res0)
    _rect(c, LAYER.pplus, x_res_min - RES_PP_OV_W, y_res1,
          x_res_max + RES_PP_OV_W, y_res1 + RES_PP_EXT)

    # 10 individual poly2 strips, per-strip RES_MK, 2x contacts & M1 heads
    for k in range(10):
        xc = res_cx[k]
        _rect(c, LAYER.poly2, xc - RES_W / 2, y_poly0, xc + RES_W / 2, y_poly1)
        _rect(c, LYR_RESMK, xc - RES_W / 2, y_res0, xc + RES_W / 2, y_res1)
        for yc in (yc_bot, yc_top):
            for dx in (-0.24, 0.24):
                _rect(c, LAYER.contact, xc + dx - CON / 2, yc - CON / 2,
                      xc + dx + CON / 2, yc + CON / 2)
            _rect(c, LAYER.metal1, xc - 0.45, yc - 0.18, xc + 0.45, yc + 0.18)

    # Continuous vss P-sub guard ring around resistor array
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

    # Symmetric Order-2 Thue-Morse resistor routing (M1 + Via1/M2 only; ZERO Via2/Via3!)
    #   End dummies k=0, k=9 -> top & bottom guard ring on M1
    for k_dum in (0, 9):
        _rect(c, LAYER.metal1, res_cx[k_dum] - 0.20, y_gr_b0, res_cx[k_dum] + 0.20, yc_bot + 0.18)
        _rect(c, LAYER.metal1, res_cx[k_dum] - 0.20, yc_top - 0.18, res_cx[k_dum] + 0.20, y_gr_t1)

    #   XRB0 (k=2) bottom -> bottom vss guard ring on M1
    _rect(c, LAYER.metal1, res_cx[2] - 0.20, y_gr_b0, res_cx[2] + 0.20, yc_bot + 0.18)

    #   South adjacent M1 bridge: vin = XRT3(k=7).S <-> XRB3(k=8).S
    _rect(c, LAYER.metal1, res_cx[7] - 0.45, yc_bot - 0.18, res_cx[8] + 0.45, yc_bot + 0.18)

    #   South U-jumper on M1: rb2 = XRB1(k=3).S <-> XRB2(k=5).S at y = 2.00
    y_rb2 = 2.00
    for k_r in (3, 5):
        _rect(c, LAYER.metal1, res_cx[k_r] - 0.20, y_rb2 - 0.18, res_cx[k_r] + 0.20, yc_bot + 0.18)
    _rect(c, LAYER.metal1, res_cx[3] - 0.20, y_rb2 - 0.18, res_cx[5] + 0.20, y_rb2 + 0.18)

    #   South M2 bridge: rt2 = XRT1(k=4).S <-> XRT2(k=6).S at y = 2.85 (crosses over k=5 M1)
    vgrid(1, res_cx[4], yc_bot)
    vgrid(1, res_cx[6], yc_bot)
    _rect(c, LAYER.metal2, res_cx[4] - PAD / 2, yc_bot - TRK_W / 2,
          res_cx[6] + PAD / 2, yc_bot + TRK_W / 2)

    #   North adjacent M1 bridges: rb1 = XRB0(2).N <-> XRB1(3).N, rt3 = XRT2(6).N <-> XRT3(7).N
    _rect(c, LAYER.metal1, res_cx[2] - 0.45, yc_top - 0.18, res_cx[3] + 0.45, yc_top + 0.18)
    _rect(c, LAYER.metal1, res_cx[6] - 0.45, yc_top - 0.18, res_cx[7] + 0.45, yc_top + 0.18)

    #   North M2 bridges: rt1 = XRT0(1).N <-> XRT1(4).N, rb3 = XRB2(5).N <-> XRB3(8).N
    for ka, kb in ((1, 4), (5, 8)):
        vgrid(1, res_cx[ka], yc_top)
        vgrid(1, res_cx[kb], yc_top)
        _rect(c, LAYER.metal2, res_cx[ka] - PAD / 2, yc_top - TRK_W / 2,
              res_cx[kb] + PAD / 2, yc_top + TRK_W / 2)

    # -----------------------------------------------------------------
    # 2. Right Column: All 11 MOSFETs (N0, N1, N2A/B/C, P0, P1, P2A/B)
    # -----------------------------------------------------------------
    x_mos0 = 23.60

    y_vss_rails = [0.20, 7.35, 10.55]                 # T_N0, T_N1, T_N2
    y_vdd_rails = [12.25, 20.95]                      # T_P0, T_P1

    row_spec = {
        "N0":  dict(x0=x_mos0, cy0=2.25,  cy1=2.75,  yr=y_vss_rails[0]),
        "N1":  dict(x0=x_mos0, cy0=5.05,  cy1=5.55,  yr=y_vss_rails[1]),
        "N2B": dict(x0=34.80,  cy0=8.70,  cy1=9.20,  yr=y_vss_rails[1]),
        "N2A": dict(x0=39.20,  cy0=8.70,  cy1=9.20,  yr=y_vss_rails[1]),
        "N2C": dict(x0=44.60,  cy0=8.70,  cy1=9.20,  yr=y_vss_rails[1]),
        "P0":  dict(x0=x_mos0, cy0=13.75, cy1=15.75, yr=y_vdd_rails[0]),
        "P1":  dict(x0=x_mos0, cy0=17.45, cy1=19.45, yr=y_vdd_rails[1]),
        "P2B": dict(x0=44.60,  cy0=13.75, cy1=15.75, yr=y_vdd_rails[0]),
        "P2A": dict(x0=44.20,  cy0=17.45, cy1=19.45, yr=y_vdd_rails[1]),
    }

    # Compute exact X geometry & record device centroids
    geo = {}
    dev_pts = defaultdict(list)
    for rname, row in ROWS.items():
        sp = row_spec[rname]
        seq = row["seq"]
        nf = len(seq) // 2
        if row.get("dog"):
            g = _seg_xs(sp["x0"], nf, row["L"], SD_DOG, SD_END_DOG)
        else:
            g = _seg_xs(sp["x0"], nf, row["L"])
        geo[rname] = g
        y_mid = (sp["cy0"] + sp["cy1"]) / 2
        for k in range(nf):
            dev, _gn = seq[2 * k + 1]
            if dev != DUM:
                dev_pts[dev].append((g["gx"][k] + row["L"] / 2, y_mid))

    # Centroid report for all 3 matched pairs:
    #   XM1:XM2 (2D quad), XM4:XM5 (2D Euler quad), XRT:XRB (Order-2 Thue-Morse)
    centroid_err = {}
    for devs in (("XM1", "XM2"), ("XM4", "XM5")):
        all_pts = [p for d in devs for p in dev_pts[d]]
        gx0 = sum(p[0] for p in all_pts) / len(all_pts)
        gy0 = sum(p[1] for p in all_pts) / len(all_pts)
        for d in devs:
            cx = sum(p[0] for p in dev_pts[d]) / len(dev_pts[d])
            cy = sum(p[1] for p in dev_pts[d]) / len(dev_pts[d])
            centroid_err[d] = (round(cx - gx0, 4), round(cy - gy0, 4))
    # Divider XRT / XRB centroids
    r_y_mid = (y_res0 + y_res1) / 2
    r_pts = {"XRT": [], "XRB": []}
    for rname, col, _nb, _nt in RESISTORS:
        if rname.startswith("XRT"):
            r_pts["XRT"].append((res_cx[col], r_y_mid))
        elif rname.startswith("XRB"):
            r_pts["XRB"].append((res_cx[col], r_y_mid))
    all_rp = r_pts["XRT"] + r_pts["XRB"]
    rgx = sum(p[0] for p in all_rp) / len(all_rp)
    rgy = sum(p[1] for p in all_rp) / len(all_rp)
    for d in ("XRT", "XRB"):
        cx = sum(p[0] for p in r_pts[d]) / len(r_pts[d])
        cy = sum(p[1] for p in r_pts[d]) / len(r_pts[d])
        centroid_err[d] = (round(cx - rgx, 4), round(cy - rgy, 4))

    # Over-diffusion M2 track Y positions per row
    #   P rows (W_f = 2.00): 0.84 um tracks, two stacked Via1 cuts per S/D column.
    #   N2 rows (W_f = 0.50): the track net sits on both sides of the end dummy; the two
    #   columns are one Metal1 plate over the dummy, so its two Via1 are one connection.
    #   N0 / N1 (W_f = 0.50) have no track: the n and a columns end in Metal1 bars (below).
    TRK_Y = {
        "N0":  {},
        "N1":  {},
        "N2B": {"b": 8.95},
        "N2A": {"pb": 8.95},
        "N2C": {"n": 8.95},
        "P0":  {"b": 14.15, "p": 15.34},
        "P1":  {"p": 17.86, "b": 19.05},
        "P2B": {"p": 15.34},
        "P2A": {"a": 18.45},
    }
    # N0 / N1 Metal1 bars (y0, y1): n runs along the whole row on the outer side of the
    # COMP, a along the XM4 half on the inner side; mirror images about y = 3.90.
    BAR = {
        "N0": {"n": (1.59, 2.10), "a": (2.90, 3.48)},
        "N1": {"n": (5.70, 6.21), "a": (4.32, 4.90)},
    }
    YG_N0, YG_N1 = 1.17, 6.63       # outer (vin / dummy) gate strap of N0 / N1
    YG_N2D, YG_N2A = 8.12, 9.80     # N2 rows: dummy heads (south) / active heads (north);
    #                                 0.235 um of Metal1 space to the dog-bone S/D columns

    # Gate contact Y placement rule per row and device
    #   N0/N1: XM5 (out) faces INSIDE (N0 north=3.55, N1 south=4.25),
    #          XM4 (vin) & dummies face OUTSIDE (N0 south=1.17, N1 north=6.63)
    #   N2*:   active gates face NORTH (9.80), dummies face SOUTH (8.12 -> T_N1)
    #   P0/P1: XM2 (out) faces INSIDE (P0 north=16.25, P1 south=16.95),
    #          XM1 (vin) & dummies face OUTSIDE (P0 south=13.25, P1 north=19.95)
    #   P2B:   XM3 (b) faces NORTH (16.25), dummies face SOUTH (13.25 -> T_P0)
    #   P2A:   XMBP/XMIT (pb) face SOUTH (16.95), dummies face NORTH (19.95 -> T_P1)
    def _gate_y(rname: str, dev: str, cy0: float, cy1: float) -> tuple[float, float]:
        if rname == "N0":
            return (3.55, cy0 - ENDCAP) if dev == "XM5" else (YG_N0, cy1 + ENDCAP)
        if rname == "N1":
            return (4.25, cy1 + ENDCAP) if dev == "XM5" else (YG_N1, cy0 - ENDCAP)
        if rname in ("N2A", "N2B", "N2C"):
            return (YG_N2D, cy1 + ENDCAP) if dev == DUM else (YG_N2A, cy0 - ENDCAP)
        if rname == "P0":
            return (16.25, cy0 - ENDCAP) if dev == "XM2" else (13.25, cy1 + ENDCAP)
        if rname == "P1":
            return (16.95, cy1 + ENDCAP) if dev == "XM2" else (19.95, cy0 - ENDCAP)
        if rname == "P2B":
            return (13.25, cy1 + ENDCAP) if dev == DUM else (16.25, cy0 - ENDCAP)
        if rname == "P2A":
            return (19.95, cy0 - ENDCAP) if dev == DUM else (16.95, cy1 + ENDCAP)
        raise ValueError(rname)

    # Draw COMP, contacts, M1 S/D columns, poly gates, and Via1 into M2 tracks
    trk_xs = defaultdict(list)
    bar_xs = defaultdict(list)
    gate_xs = defaultdict(list)
    sd_contacts = {}
    gate_cons = defaultdict(list)

    for rname, row in ROWS.items():
        sp = row_spec[rname]
        g = geo[rname]
        seq = row["seq"]
        L = row["L"]
        cy0, cy1, yr = sp["cy0"], sp["cy1"], sp["yr"]
        rail = row["rail"]

        _rect(c, LAYER.comp, g["x0"], cy0, g["x1"], cy1)

        cys = _sd_contact_ys(cy0, cy1)
        dog = bool(row.get("dog"))
        if dog:
            # Dog-bone: the 0.50 um channel is unchanged (the landing starts PL.5b = 0.10 um
            # beyond the gate poly); every S/D widens to 0.36 x 0.83 um and holds 2 contacts.
            y_mid = (cy0 + cy1) / 2
            cys = [_snap(y_mid - CON_PITCH / 2), _snap(y_mid + CON_PITCH / 2)]
            n_col = len(g["dx"])
            for j in range(n_col):
                lx0 = g["x0"] if j == 0 else _snap(g["gx"][j - 1] + L + DOG_GAP)
                lx1 = g["x1"] if j == n_col - 1 else _snap(g["gx"][j] - DOG_GAP)
                _rect(c, LAYER.comp, lx0, cy0 - DOG_EXT, lx1, cy1 + DOG_EXT)
        sd_contacts[rname] = len(cys)
        seq_nets = [seq[2 * j] for j in range(len(g["dx"]))]
        for j, (x, net) in enumerate(zip(g["dx"], seq_nets)):
            for yc in cys:
                _rect(c, LAYER.contact, x - CON / 2, yc - CON / 2, x + CON / 2, yc + CON / 2)
            y_lo, y_hi = cy0 - 0.06, cy1 + 0.06
            if dog:
                y_lo, y_hi = cys[0] - CON / 2 - 0.06, cys[-1] + CON / 2 + 0.06
            if rname in BAR:
                # one contact per column: Metal1 only as long as the contact needs, so the
                # n and a bars fit between the COMP and the gate straps
                y_lo, y_hi = cys[0] - CON / 2 - 0.06, cys[-1] + CON / 2 + 0.06
                if net in BAR[rname]:
                    b0, b1 = BAR[rname][net]
                    y_lo, y_hi = min(y_lo, b0), max(y_hi, b1)
                    bar_xs[(rname, net)].append(x)
            if net == rail:
                y_lo, y_hi = min(y_lo, yr), max(y_hi, yr)
            if net in TRK_Y[rname]:
                yt = TRK_Y[rname][net]
                if row["kind"] == "p":
                    vgrid(1, x, yt, 1, 2, ey=TRK_H2 - VP / 2 - VIA / 2)
                else:
                    via(1, x, yt)
                trk_xs[(rname, net)].append(x)
            # Direct M1 diode ties for XM5/XM2 out drains into shared center out bus
            if rname == "N0" and net == "out":
                y_hi = max(y_hi, 3.55 + PAD / 2)
            elif rname == "N1" and net == "out":
                y_lo = min(y_lo, 4.25 - PAD / 2)
            elif rname == "P0" and net == "out":
                y_hi = max(y_hi, 16.25 + PAD / 2)
            elif rname == "P1" and net == "out":
                y_lo = min(y_lo, 16.95 - PAD / 2)
            _rect(c, LAYER.metal1, x - COL / 2, y_lo, x + COL / 2, y_hi)

        # Gates: neighbouring gates of one device group share one poly strap with a
        # contact over every gate (>= 2 contacts per strap); a gate that stands alone gets
        # a 0.83 um head with two contacts, drawn away from its neighbour.
        seq_fings = [seq[2 * k + 1] for k in range(len(g["gx"]))]
        nfg = len(seq_fings)
        hw = max(L, HEAD) / 2
        k = 0
        while k < nfg:
            dev, gnet = seq_fings[k]
            k1 = k
            while dev != DUM and k1 + 1 < nfg and seq_fings[k1 + 1] == (dev, gnet):
                k1 += 1
            # two fingers of different devices on one gate net (XMBN2 / XMBN, XMBP / XMIT)
            while (dev != DUM and k1 + 1 < nfg and seq_fings[k1 + 1][0] != DUM
                   and seq_fings[k1 + 1][1] == gnet
                   and _gate_y(rname, seq_fings[k1 + 1][0], cy0, cy1) == _gate_y(rname, dev, cy0, cy1)):
                k1 += 1
            yg_f, pe = _gate_y(rname, dev, cy0, cy1)
            xcs = [_snap(g["gx"][q] + L / 2) for q in range(k, k1 + 1)]
            for q in range(k, k1 + 1):
                x = g["gx"][q]
                _rect(c, LAYER.poly2, x, min(pe, yg_f), x + L, max(pe, yg_f))
            if len(xcs) >= 2:
                con_xs = xcs
            elif dev == DUM and k == 0:
                con_xs = [_snap(xcs[0] - CON_PITCH), xcs[0]]
            elif dev == DUM:
                con_xs = [xcs[0], _snap(xcs[0] + CON_PITCH)]
            else:
                # between two neighbours' end caps: centred, 0.275 um of poly space each side
                con_xs = [_snap(xcs[0] - CON_PITCH / 2), _snap(xcs[0] + CON_PITCH / 2)]
            _rect(c, LAYER.poly2, min(con_xs) - hw, yg_f - HEAD / 2,
                  max(con_xs) + hw, yg_f + HEAD / 2)
            for xk in con_xs:
                _rect(c, LAYER.contact, xk - CON / 2, yg_f - CON / 2, xk + CON / 2, yg_f + CON / 2)
            _rect(c, LAYER.metal1, min(con_xs) - PAD / 2, yg_f - PAD / 2,
                  max(con_xs) + PAD / 2, yg_f + PAD / 2)
            gate_cons[rname].append(len(con_xs))
            for q in range(k, k1 + 1):
                dq, gq = seq_fings[q]
                xq = _snap(g["gx"][q] + L / 2)
                if dq == DUM:
                    side = "L" if q == 0 else "R"
                    gate_xs[(rname, f"DUM_{side}")].append((xq, yg_f))
                else:
                    gate_xs[(rname, gq)].append((xq, yg_f))
            k = k1 + 1

        # N0 / N1: Metal1 bars joining the n columns (whole row) and the a columns (XM4 half)
        if rname in BAR:
            for net, (b0, b1) in BAR[rname].items():
                xs_b = bar_xs[(rname, net)]
                _rect(c, LAYER.metal1, min(xs_b) - COL / 2, b0, max(xs_b) + COL / 2, b1)
        # N2 rows: the track net's two columns (either side of the end dummy) as one plate
        elif row["kind"] == "n" and seq[0] == seq[2] and seq[0] in TRK_Y[rname]:
            _rect(c, LAYER.metal1, g["dx"][0] - COL / 2, cys[0] - CON / 2 - 0.06,
                  g["dx"][1] + COL / 2, cys[-1] + CON / 2 + 0.06)

    # -----------------------------------------------------------------
    # 3. Conflict-Free M3 Vertical Lanes (ZERO under XCD/XCT!)
    # -----------------------------------------------------------------
    xv = {
        "out":  21.10,   # wide 1.00 um M3 low-R trunk (bottom pin -> N0/N1 -> XCD -> P0/P1)
        "vin":  22.40,   # divider tap -> N0/N1/P0/P1 vin gates -> XCT
        "b":    36.20,   # N2B XMIB drain -> P0 b -> P1 b
        "ib":   41.20,   # bottom ib pin -> N2A/N2B ib gate bus (y <= 10.0)
        "pb":   42.40,   # N2A XMBN2 drain -> P2A XMBP/XMIT pb gate bus
        "p":    43.40,   # P0 p -> P1 p (y = 15.15..18.05)
        "n":    44.00,   # N0 n bar -> N1 n bar -> N2C XM6 drain n
        "n2":   30.00,   # second, independent N0 n bar <-> N1 n bar tie
        "b_m3": 45.80,   # P0 b (14.35) -> P2B XM3 gate b (16.25)
        "a":    47.40,   # N0 a -> N1 a -> N2C XM6 gate a -> P2A XMIT drain a
    }

    # -----------------------------------------------------------------
    # 4. Dummy Gate Ties, Active Gate Buses, Diode Ties, and M2 Bars
    # -----------------------------------------------------------------
    def tie_dummy_gates(rname: str, x_l_drop: float, x_r_drop: float):
        yr = row_spec[rname]["yr"]
        for side, xd in (("L", x_l_drop), ("R", x_r_drop)):
            for xc, yg_f in gate_xs[(rname, f"DUM_{side}")]:
                _rect(c, LAYER.metal1, min(xc, xd) - PAD / 2, yg_f - PAD / 2,
                      max(xc, xd) + PAD / 2, yg_f + PAD / 2)
                _rect(c, LAYER.metal1, xd - COL / 2, min(yr, yg_f) - PAD / 2,
                      xd + COL / 2, max(yr, yg_f) + PAD / 2)

    # Outer dummy M1 drops to supply tap rails
    tie_dummy_gates("N0", 23.00, 48.60)               # -> T_N0 (0.20)
    tie_dummy_gates("N1", 23.00, 48.60)               # -> T_N1 (7.35)
    tie_dummy_gates("P0", 23.00, 43.45)               # -> T_P0 (12.25)
    tie_dummy_gates("P1", 23.00, 43.45)               # -> T_P1 (20.95)
    # Single-segment rows: dummies drop straight down/up to their adjacent tap rail
    for rname in ("N2B", "N2A", "N2C", "P2B", "P2A"):
        yr = row_spec[rname]["yr"]
        g_r = geo[rname]
        seq_r = ROWS[rname]["seq"]
        rail_r = ROWS[rname]["rail"]
        for side in ("L", "R"):
            for xc, yg_f in gate_xs[(rname, f"DUM_{side}")]:
                _rect(c, LAYER.metal1, xc - COL / 2, min(yr, yg_f) - PAD / 2,
                      xc + COL / 2, max(yr, yg_f) + PAD / 2)
                if ROWS[rname].get("dog"):
                    # the 2-contact head pad sits 0.16 um above the rail: fill down to it
                    px0 = xc - CON_PITCH - PAD / 2 if side == "L" else xc - PAD / 2
                    px1 = xc + PAD / 2 if side == "L" else xc + CON_PITCH + PAD / 2
                    _rect(c, LAYER.metal1, px0, yr, px1, yg_f + PAD / 2)
                # When both adjacent S/D columns are already the same supply rail, merge
                # the dummy gate drop with them cleanly so no sub-0.23 um M1 slot forms.
                if side == "R" and seq_r[-1] == rail_r and seq_r[-3] == rail_r:
                    _rect(c, LAYER.metal1, g_r["dx"][-2] - COL / 2, min(yr, yg_f) - PAD / 2,
                          g_r["dx"][-1] + COL / 2, max(yr, yg_f) + PAD / 2)

    # --- N0 & N1 shared central out bus (M1 + wide 0.60 um M2 -> xv["out"]) ---
    y_n_out = 3.90
    for rname, yg_o in (("N0", 3.55), ("N1", 4.25)):
        gxs = [p[0] for p in gate_xs[(rname, "out")]]
        _rect(c, LAYER.metal1, min(gxs) - PAD / 2, yg_o - PAD / 2,
              max(gxs) + PAD / 2, yg_o + PAD / 2)
    # Merge the N0 (right half) and N1 (left half) out M1 straps along the whole row. Each
    # half keeps clear of the a bar that faces it (N0 a bar on the left, N1 a bar on the right).
    x_n_mid = geo["N0"]["dx"][14]
    _rect(c, LAYER.metal1, geo["N1"]["x0"], y_n_out - PAD / 2, x_n_mid + 0.12, 4.25 + PAD / 2)
    _rect(c, LAYER.metal1, x_n_mid - 0.12, 3.55 - PAD / 2, geo["N0"]["x1"], y_n_out + PAD / 2)
    # Ten Via1 pairs along the central N0/N1 out bus into wide M2 -> 2x2 Via2 on xv["out"]
    x_n_out_vias = [_snap(24.80 + k * 2.40) for k in range(10)]
    for vx in x_n_out_vias:
        vgrid(1, vx, y_n_out)
    _rect(c, LAYER.metal2, xv["out"] - M3_OUT_W / 2, y_n_out - TRK_WIDE / 2,
          max(x_n_out_vias) + 0.45, y_n_out + TRK_WIDE / 2)
    via_stack_grid(xv["out"], y_n_out, 2, 2, 2, 2)

    # --- N0 & N1 outer vin gate straps -> xv["vin"] ---
    def vin_strap(rname: str, yg_v: float):
        """M1 strap over one row's vin gates, two Via1 pairs into M2, one Via2 pair onto
        the vin M3 lane (the lane is widened to the east only, away from out)."""
        gxs = [p[0] for p in gate_xs[(rname, "vin")]]
        _rect(c, LAYER.metal1, min(gxs) - PAD / 2, yg_v - PAD / 2,
              max(gxs) + PAD / 2, yg_v + PAD / 2)
        xa = _snap(min(gxs) + VP / 2)
        xb = _snap(xa + 1.72)
        vgrid(1, xa, yg_v)
        vgrid(1, xb, yg_v)
        _rect(c, LAYER.metal2, xv["vin"] - PAD / 2, yg_v - TRK_W / 2,
              xb + 0.45, yg_v + TRK_W / 2)
        vgrid(2, xv["vin"] + VP / 2, yg_v)

    for rname, yg_v in (("N0", YG_N0), ("N1", YG_N1)):
        vin_strap(rname, yg_v)

    # --- N0 & N1: a bar -> three Via1 pairs -> M2 -> Via2 pair on xv["a"];
    #     n bar -> Via1 + Via2 pairs straight up to M3 at xv["n"] and at xv["n2"] ---
    y_bar = {}
    for rname in ("N0", "N1"):
        ya = _snap(BAR[rname]["a"][0] + 0.23) if rname == "N0" else _snap(BAR[rname]["a"][1] - 0.23)
        xs_a = bar_xs[(rname, "a")]
        x_a_vias = [_snap(min(xs_a) + 0.90), _snap((min(xs_a) + max(xs_a)) / 2), _snap(max(xs_a) - 0.90)]
        for vx in x_a_vias:
            vgrid(1, vx, ya)
        _rect(c, LAYER.metal2, min(x_a_vias) - 0.45, ya - TRK_W / 2,
              max(max(x_a_vias), xv["a"]) + 0.45, ya + TRK_W / 2)
        vgrid(2, xv["a"], ya)
        yn = _snap((BAR[rname]["n"][0] + BAR[rname]["n"][1]) / 2)
        for xn in (xv["n2"], xv["n"]):
            vgrid(1, xn, yn)
            vgrid(2, xn, yn)
        y_bar[rname] = dict(a=ya, n=yn)

    # --- N2B (XMIB), N2A (XMBN2:XMBN), N2C (XM6) ---
    yg_n2 = YG_N2A
    # Shared ib M1 gate bus across N2B (XMIB) and N2A (XMBN2, XMBN) + direct M1 diode tie to XMBN drain!
    ib_gxs = [p[0] for p in gate_xs[("N2B", "ib")] + gate_xs[("N2A", "ib")]]
    g_n2a = geo["N2A"]
    # XMBN drain is dx[3] (inner) and dx[4] (outer dummy): tie dx[3] directly up on M1 to ib gate bus,
    # and bridge dx[3] <-> dx[4] on M1 at y = 9.70!
    _rect(c, LAYER.metal1, min(ib_gxs) - PAD / 2, yg_n2 - PAD / 2,
          g_n2a["dx"][4] + COL / 2, yg_n2 + PAD / 2)
    for j_ib in (3, 4):
        _rect(c, LAYER.metal1, g_n2a["dx"][j_ib] - COL / 2, row_spec["N2A"]["cy0"],
              g_n2a["dx"][j_ib] + COL / 2, yg_n2 + PAD / 2)
    vgrid(1, xv["ib"], yg_n2, 3, 1)
    vgrid(2, xv["ib"], yg_n2, 3, 1)

    # N2B b M2 bar (dx[0], dx[1] -> xv["b"])
    yt_n2b = TRK_Y["N2B"]["b"]
    xs_n2b = trk_xs[("N2B", "b")] + [xv["b"]]
    _rect(c, LAYER.metal2, min(xs_n2b) - PAD / 2, yt_n2b - TRK_W / 2,
          max(xs_n2b) + 0.45, yt_n2b + TRK_W / 2)
    vgrid(2, xv["b"], yt_n2b)

    # N2A pb M2 bar (dx[0], dx[1] -> xv["pb"])
    yt_n2a = TRK_Y["N2A"]["pb"]
    xs_n2a = trk_xs[("N2A", "pb")] + [xv["pb"]]
    _rect(c, LAYER.metal2, min(xs_n2a) - PAD / 2, yt_n2a - TRK_W / 2,
          max(xs_n2a) + PAD / 2, yt_n2a + TRK_W / 2)
    vgrid(2, xv["pb"], yt_n2a, 1, 2)

    # N2C XM6: drain n M2 bar (dx[0], dx[1] -> xv["n"]), gate a -> xv["a"]
    yt_n2c = TRK_Y["N2C"]["n"]
    xs_n2c = trk_xs[("N2C", "n")] + [xv["n"]]
    _rect(c, LAYER.metal2, min(xs_n2c) - 0.45, yt_n2c - TRK_W / 2,
          max(xs_n2c) + PAD / 2, yt_n2c + TRK_W / 2)
    vgrid(2, xv["n"], yt_n2c)
    a_g_x = gate_xs[("N2C", "a")][0][0]
    _rect(c, LAYER.metal1, a_g_x - PAD / 2, yg_n2 - PAD / 2,
          xv["a"] + 0.45, yg_n2 + PAD / 2)
    vgrid(1, xv["a"], yg_n2)
    vgrid(2, xv["a"], yg_n2)

    # --- P0 & P1 shared central out bus (M1 + wide 0.60 um M2 -> xv["out"]) ---
    y_p_out = 16.60
    for rname, yg_o in (("P0", 16.25), ("P1", 16.95)):
        gxs = [p[0] for p in gate_xs[(rname, "out")]]
        _rect(c, LAYER.metal1, min(gxs) - PAD / 2, yg_o - PAD / 2,
              max(gxs) + PAD / 2, yg_o + PAD / 2)
    _rect(c, LAYER.metal1, geo["P1"]["x0"], 16.25 - PAD / 2, geo["P0"]["x1"], 16.95 + PAD / 2)
    x_p_out_vias = [_snap(24.80 + k * 2.20) for k in range(8)]
    for vx in x_p_out_vias:
        vgrid(1, vx, y_p_out)
    _rect(c, LAYER.metal2, xv["out"] - M3_OUT_W / 2, y_p_out - TRK_WIDE / 2,
          max(x_p_out_vias) + 0.45, y_p_out + TRK_WIDE / 2)
    via_stack_grid(xv["out"], y_p_out, 2, 2, 2, 2)

    # --- P0 & P1 outer vin gate straps -> xv["vin"] ---
    for rname, yg_v in (("P0", 13.25), ("P1", 19.95)):
        vin_strap(rname, yg_v)

    # --- P0, P1, P2B, P2A M2 tracks ---
    # P0 p M2 bar connects all P0 p sources directly into P2B XM3 drain p on one continuous M2 bar!
    yt_p0_p = TRK_Y["P0"]["p"]
    xs_p0_p = trk_xs[("P0", "p")] + trk_xs[("P2B", "p")] + [xv["p"]]
    _rect(c, LAYER.metal2, min(xs_p0_p) - PAD / 2, yt_p0_p - TRK_H2,
          max(max(xs_p0_p) + PAD / 2, xv["p"] + 0.45), yt_p0_p + TRK_H2)
    vgrid(2, xv["p"], yt_p0_p, 2, 2, ey=TRK_H2 - VP / 2 - VIA / 2)

    # P1 p M2 bar -> xv["p"]
    yt_p1_p = TRK_Y["P1"]["p"]
    xs_p1_p = trk_xs[("P1", "p")] + [xv["p"]]
    _rect(c, LAYER.metal2, min(xs_p1_p) - PAD / 2, yt_p1_p - TRK_H2,
          xv["p"] + 0.45, yt_p1_p + TRK_H2)
    vgrid(2, xv["p"], yt_p1_p, 2, 2, ey=TRK_H2 - VP / 2 - VIA / 2)

    # P0 b M2 bar -> xv["b"] AND xv["b_m3"] (to feed P2B XM3 gate b!)
    yt_p0_b = TRK_Y["P0"]["b"]
    xs_p0_b = trk_xs[("P0", "b")] + [xv["b"], xv["b_m3"]]
    _rect(c, LAYER.metal2, min(xs_p0_b) - PAD / 2, yt_p0_b - TRK_H2,
          xv["b_m3"] + 0.45, yt_p0_b + TRK_H2)
    vgrid(2, xv["b"], yt_p0_b, 2, 2, ey=TRK_H2 - VP / 2 - VIA / 2)
    vgrid(2, xv["b_m3"], yt_p0_b, 2, 2, ey=TRK_H2 - VP / 2 - VIA / 2)

    # P1 b M2 bar -> xv["b"]
    yt_p1_b = TRK_Y["P1"]["b"]
    xs_p1_b = trk_xs[("P1", "b")] + [xv["b"]]
    _rect(c, LAYER.metal2, min(xs_p1_b) - PAD / 2, yt_p1_b - TRK_H2,
          max(xs_p1_b) + PAD / 2, yt_p1_b + TRK_H2)
    vgrid(2, xv["b"], yt_p1_b, 2, 2, ey=TRK_H2 - VP / 2 - VIA / 2)

    # P2B XM3 gate b (yg=16.25) -> Via1+Via2 at xv["b_m3"]
    b_m3_gx = gate_xs[("P2B", "b")][0][0]
    _rect(c, LAYER.metal1, min(b_m3_gx, xv["b_m3"]) - 0.45, 16.25 - PAD / 2,
          max(b_m3_gx, xv["b_m3"]) + PAD / 2, 16.25 + PAD / 2)
    vgrid(1, xv["b_m3"], 16.25)
    vgrid(2, xv["b_m3"], 16.25)

    # P2A XMBP/XMIT pb gate bus (yg=16.95) + direct M1 diode tie to XMBP drains dx[0], dx[1] -> xv["pb"]
    g_p2a = geo["P2A"]
    pb_gxs = [p[0] for p in gate_xs[("P2A", "pb")]]
    _rect(c, LAYER.metal1, g_p2a["dx"][0] - COL / 2, 16.95 - PAD / 2,
          max(pb_gxs) + PAD / 2, 16.95 + PAD / 2)
    for j_pb in (0, 1):
        _rect(c, LAYER.metal1, g_p2a["dx"][j_pb] - COL / 2, 16.95 - PAD / 2,
              g_p2a["dx"][j_pb] + COL / 2, row_spec["P2A"]["cy1"])
    vgrid(1, g_p2a["dx"][0] + VP / 2, 16.95)
    _rect(c, LAYER.metal2, xv["pb"] - PAD / 2, 16.95 - TRK_W / 2,
          g_p2a["dx"][0] + VP / 2 + 0.45, 16.95 + TRK_W / 2)
    vgrid(2, xv["pb"], 16.95 - VP / 2, 1, 2)

    # P2A XMIT drain a M2 bar (dx[3], dx[4] -> xv["a"])
    yt_p2a_a = TRK_Y["P2A"]["a"]
    xs_p2a_a = trk_xs[("P2A", "a")] + [xv["a"]]
    _rect(c, LAYER.metal2, min(xs_p2a_a) - PAD / 2, yt_p2a_a - TRK_H2,
          max(xs_p2a_a) + PAD / 2, yt_p2a_a + TRK_H2)
    vgrid(2, xv["a"], yt_p2a_a, 2, 2, ey=TRK_H2 - VP / 2 - VIA / 2)

    # -----------------------------------------------------------------
    # 5. Divider Escapes: vin (M2 -> xv["vin"]) and vdd (M2 -> right vdd M4 strap)
    # -----------------------------------------------------------------
    # 5a. vin from XRB3(k=8) south head (yc_bot = 2.85) east on M2 to xv["vin"] = 22.40
    vgrid(1, res_cx[8], yc_bot)
    _rect(c, LAYER.metal2, res_cx[8] - PAD / 2, yc_bot - TRK_W / 2,
          xv["vin"] + PAD / 2, yc_bot + TRK_W / 2)
    vgrid(2, xv["vin"] + VP / 2, yc_bot)

    # 5b. vdd from XRT0(k=1) south head (yc_bot = 2.85) -> south to y=0.65 -> east on M2 to x_vdd_m4=49.60!
    #   (passes cleanly on M2 over vss guard ring M1 & T_N0 M1; 0.42 um clear of N0 vin M2 at y=1.45!)
    x_vdd_m4 = 49.60
    y_vdd_res = 0.45                                  # 0.34 um below the N0 vin M2 strap
    vgrid(1, res_cx[1], yc_bot)
    _rect(c, LAYER.metal2, res_cx[1] - TRK_W / 2, y_vdd_res - TRK_W / 2,
          res_cx[1] + TRK_W / 2, yc_bot + PAD / 2)
    _rect(c, LAYER.metal2, res_cx[1] - TRK_W / 2, y_vdd_res - TRK_W / 2,
          x_vdd_m4 + PAD / 2, y_vdd_res + TRK_W / 2)
    via_stack_grid(x_vdd_m4, y_vdd_res, 2, 3, 2, 1)

    # -----------------------------------------------------------------
    # 6. Vertical M3 Routing Bus & Bottom Signal Pins (out, ib)
    # -----------------------------------------------------------------
    y_bot_pin = -0.60

    # out wide low-R M3 trunk: bottom pin -> N0/N1 -> XCD drop (8.25) -> P0/P1 (16.60)
    _rect(c, LAYER.metal3, xv["out"] - M3_OUT_W / 2, y_bot_pin,
          xv["out"] + M3_OUT_W / 2, y_p_out + TRK_WIDE / 2)
    _rect(c, LAYER.metal3_label, xv["out"] - M3_OUT_W / 2, y_bot_pin,
          xv["out"] + M3_OUT_W / 2, y_bot_pin + 0.60)
    c.add_label("out", position=(xv["out"], _snap(y_bot_pin + 0.30)), layer=LAYER.metal3_label)

    # vin M3 vertical: N0 (1.45) -> divider (2.85) -> N1 (6.35) -> P0 (13.25) -> XCT (19.10) -> P1 (19.95)
    #   0.90 um wide, widened to the east only: the gap to the out trunk stays 0.61 um
    _rect(c, LAYER.metal3, xv["vin"] - M3_W / 2, YG_N0 - PAD / 2,
          xv["vin"] + VP + M3_W / 2, 19.95 + PAD / 2)

    # b M3 vertical: N2B (8.95) -> P0 (14.35) -> P1 (18.85)
    _rect(c, LAYER.metal3, xv["b"] - M3_W2 / 2, yt_n2b - PAD / 2,
          xv["b"] + M3_W2 / 2, yt_p1_b + TRK_H2)

    # b_m3 M3 vertical: P0 b (14.35) -> P2B XM3 gate b (16.25)
    _rect(c, LAYER.metal3, xv["b_m3"] - M3_W2 / 2, yt_p0_b - TRK_H2,
          xv["b_m3"] + M3_W2 / 2, 16.25 + PAD / 2)

    # ib M3 vertical: bottom pin (-0.60) -> N2A/N2B ib gate bus (9.70)
    _rect(c, LAYER.metal3, xv["ib"] - M3_W / 2, y_bot_pin,
          xv["ib"] + M3_W / 2, yg_n2 + PAD / 2)
    _rect(c, LAYER.metal3_label, xv["ib"] - M3_W / 2, y_bot_pin,
          xv["ib"] + M3_W / 2, y_bot_pin + 0.60)
    c.add_label("ib", position=(xv["ib"], _snap(y_bot_pin + 0.30)), layer=LAYER.metal3_label)

    # pb M3 vertical: N2A (8.95) -> P2A (16.95)
    _rect(c, LAYER.metal3, xv["pb"] - M3_W / 2, yt_n2a - 0.45,
          xv["pb"] + M3_W / 2, 16.95 + PAD / 2)

    # p M3 vertical: P0 (15.15) -> P1 (18.05)
    _rect(c, LAYER.metal3, xv["p"] - M3_W2 / 2, yt_p0_p - TRK_H2,
          xv["p"] + M3_W2 / 2, yt_p1_p + TRK_H2)

    # n M3 vertical: N0 (2.85) -> N1 (4.95) -> N2C (8.95)
    _rect(c, LAYER.metal3, xv["n"] - M3_W2 / 2, y_bar["N0"]["n"] - PAD / 2,
          xv["n"] + M3_W2 / 2, yt_n2c + PAD / 2)
    # n2 M3 vertical: N0 n bar -> N1 n bar (second, independent tie of the two rows' tails)
    _rect(c, LAYER.metal3, xv["n2"] - M3_W2 / 2, y_bar["N0"]["n"] - PAD / 2,
          xv["n2"] + M3_W2 / 2, y_bar["N1"]["n"] + PAD / 2)

    # a M3 vertical: N0 (2.15) -> N1 (5.65) -> N2C gate (9.70) -> P2A drain (18.45)
    _rect(c, LAYER.metal3, xv["a"] - M3_W2 / 2, y_bar["N0"]["a"] - PAD / 2,
          xv["a"] + M3_W2 / 2, yt_p2a_a + TRK_H2)

    # -----------------------------------------------------------------
    # 7. Supply Tap Rails, Implants, N-well, and M4 Power Straps (vss, vdd)
    # -----------------------------------------------------------------
    x_n_tap0, x_n_tap1 = 23.20, 48.20
    for yr in y_vss_rails:
        _rect(c, LAYER.metal1, x_gr_r0, yr - RAIL / 2, x_n_tap1 + 0.60, yr + RAIL / 2)
        tap_cuts += _draw_tap(c, LAYER.pplus, x_n_tap0, yr - TAP_W / 2, x_n_tap1, yr + TAP_W / 2)

    x_p_tap0, x_p_tap1 = 23.20, 48.20
    for yr in y_vdd_rails:
        _rect(c, LAYER.metal1, x_p_tap0 - 0.50, yr - RAIL / 2, x_vdd_m4 + STRAP_W / 2, yr + RAIL / 2)
        tap_cuts += _draw_tap(c, LAYER.nplus, x_p_tap0, yr - TAP_W / 2, x_p_tap1, yr + TAP_W / 2)

    # Transistor implants (merged boxes; keep clear of opposite-type tap rails!)
    _rect(c, LAYER.nplus, geo["N0"]["x0"] - IMP_X, row_spec["N0"]["cy0"] - IMP_Y,
          geo["N0"]["x1"] + IMP_X, row_spec["N1"]["cy1"] + IMP_Y)
    _rect(c, LAYER.nplus, geo["N2B"]["x0"] - IMP_X, row_spec["N2B"]["cy0"] - DOG_EXT - IMP_Y,
          geo["N2C"]["x1"] + IMP_X, row_spec["N2C"]["cy1"] + DOG_EXT + IMP_Y)
    _rect(c, LAYER.pplus, geo["P0"]["x0"] - IMP_X, row_spec["P0"]["cy0"] - IMP_Y,
          max(geo["P2A"]["x1"], geo["P2B"]["x1"]) + IMP_X, row_spec["P1"]["cy1"] + IMP_Y)

    # Single unified analog N-well covering P0, P1, P2A, P2B, T_P0, T_P1
    nw_x0 = _snap(x_p_tap0 - NW_ENC)                  # 22.70 (2.40 um clear of resistor right GR!)
    nw_x1 = _snap(x_p_tap1 + NW_ENC)                  # 48.70
    nw_y0 = _snap(y_vdd_rails[0] - TAP_W / 2 - NW_ENC)  # 11.55 (0.80 um clear of T_N2!)
    nw_y1 = _snap(y_vdd_rails[1] + TAP_W / 2 + NW_ENC)  # 21.65
    _rect(c, LAYER.nwell, nw_x0, nw_y0, nw_x1, nw_y1)

    # Left vertical M4 vss strap (x=[0.60..1.80], y=[-0.40..22.40], 2.34 um clear of MIM M4!)
    x_vss_m4 = 1.20
    _rect(c, LAYER.metal4, x_vss_m4 - STRAP_W / 2, -0.40, x_vss_m4 + STRAP_W / 2, 22.40)
    for y_tie in (0.20, 11.20, 22.20):
        via_stack_grid(x_vss_m4, y_tie, 1, 3, 2, 2)
        _rect(c, LAYER.metal1, x_vss_m4 - STRAP_W / 2, y_tie - 0.50, x_gr_l1, y_tie + 0.50)
    _rect(c, LAYER.metal4_label, x_vss_m4 - STRAP_W / 2, -0.40, x_vss_m4 + STRAP_W / 2, 22.40)
    c.add_label("vss", position=(x_vss_m4, 11.20), layer=LAYER.metal4_label)

    # Right vertical M4 vdd strap (x=[49.00..50.20], y=[-0.40..22.40])
    _rect(c, LAYER.metal4, x_vdd_m4 - STRAP_W / 2, -0.40, x_vdd_m4 + STRAP_W / 2, 22.40)
    for yr in y_vdd_rails:
        via_stack_grid(x_vdd_m4, yr, 1, 3, 2, 2)
    _rect(c, LAYER.metal4_label, x_vdd_m4 - STRAP_W / 2, -0.40, x_vdd_m4 + STRAP_W / 2, 22.40)
    c.add_label("vdd", position=(x_vdd_m4, 16.50), layer=LAYER.metal4_label)

    # -----------------------------------------------------------------
    # 8. Two 5LM MIM Capacitors (XCD 11.7x11.7 um, XCT 5.0x5.0 um) on Shared vss M4 Plate
    # -----------------------------------------------------------------
    #   XCD FuseTop: x=[5.40, 17.10], y=[2.40, 14.10]  (136.89 um^2)
    #   XCT FuseTop: x=[12.10, 17.10], y=[16.60, 21.60] (25.00 um^2, MIMTM.8a exact!)
    #   FuseTop gap: 16.60 - 14.10 = 2.50 um >> 0.60 um (MIMTM.6)
    #   Shared M4 bottom plate: x=[4.14, 17.70], y=[1.80, 22.20] (vss)
    #   West Via4 bottom-plate arm: x=[4.74, 5.00] (0.40 um clear of XCD FuseTop, 0.60 um M4 enc)
    #   Gap to left vss M4 strap (1.80): 4.14 - 1.80 = 2.34 um >> 1.20 um (MIMTM.1)
    #   Gap to east out M4 drop (20.60): 20.60 - 17.70 = 2.90 um >> 1.20 um (MIMTM.1)
    mim_boxes = [
        ("XCD", 5.40,  2.40, XCD_SIDE),
        ("XCT", 12.10, 16.60, XCT_SIDE),
    ]
    top_m5 = {}
    for mname, fx0, fy0, s in mim_boxes:
        _rect(c, LYR_FUSET, fx0, fy0, fx0 + s, fy0 + s)
        _rect(c, LYR_CAPMK, fx0 - 0.20, fy0 - 0.20, fx0 + s + 0.20, fy0 + s + 0.20)
        _rect(c, LYR_MIMLMK, fx0, fy0, fx0 + s, fy0 + s)
        for vx, vy in _via_grid(fx0 + MIM_VENC, fy0 + MIM_VENC,
                                fx0 + s - MIM_VENC, fy0 + s - MIM_VENC,
                                0.0, 0.0, MIM_V4SP):
            _rect(c, LAYER.via4, vx, vy, vx + VIA, vy + VIA)
            cuts[4] += 1
        tm5 = (fx0 + MIM_TOPM5, fy0 + MIM_TOPM5, fx0 + s - MIM_TOPM5, fy0 + s - MIM_TOPM5)
        _rect(c, LAYER.metal5, *tm5)
        top_m5[mname] = tm5

    # Shared vss M4 bottom plate & west Via4 contact rail
    ax1 = _snap(5.40 - MIM_VENC)                      # 5.00
    ax0 = _snap(ax1 - VIA)                            # 4.74
    plate_m4 = (_snap(ax0 - MIM_OV), _snap(2.40 - MIM_OV),
                _snap(17.10 + MIM_OV), _snap(21.60 + MIM_OV))
    _rect(c, LAYER.metal4, *plate_m4)
    ay0 = _snap(plate_m4[1] + MIM_VENC)               # 2.20
    ay1 = _snap(plate_m4[3] - MIM_VENC)               # 21.80
    for vx, vy in _via_grid(ax0, ay0, ax1, ay1, 0.0, 0.0, MIM_V4SP):
        _rect(c, LAYER.via4, vx, vy, vx + VIA, vy + VIA)
        cuts[4] += 1
    arm_m5 = (_snap(ax0 - M5_ENC), _snap(ay0 - M5_ENC),
              _snap(ax1 + M5_ENC), _snap(ay1 + M5_ENC))
    _rect(c, LAYER.metal5, *arm_m5)

    # Two wide M5 bridges from west vss arm to left vss M4 strap
    for y_gnd in (8.25, 19.10):
        _rect(c, LAYER.metal5, x_vss_m4 - STRAP_W / 2, y_gnd - 0.60,
              arm_m5[2], y_gnd + 0.60)
        via_stack_grid(x_vss_m4, y_gnd, 4, 4, 2, 2)

    # XCD top plate (out) -> east wide M5 bridge at y=8.25 -> 2x3 Via4->M4->Via3 onto xv["out"]
    y_xcd_out = 8.25
    _rect(c, LAYER.metal5, top_m5["XCD"][2] - 0.50, y_xcd_out - 0.90,
          xv["out"] + 0.60, y_xcd_out + 0.90)
    via_stack_grid(xv["out"], y_xcd_out, 3, 4, 2, 3)

    # XCT top plate (vin) -> east M5 bridge at y=19.10 -> 2x2 Via4->M4->Via3 onto xv["vin"]
    y_xct_vin = 19.10
    _rect(c, LAYER.metal5, top_m5["XCT"][2] - 0.50, y_xct_vin - 0.60,
          xv["vin"] + 0.60, y_xct_vin + 0.60)
    via_stack_grid(xv["vin"], y_xct_vin, 3, 4, 2, 2)

    # -----------------------------------------------------------------
    # 9. Internal Net Labels (rt1..3, rb1..3 intentionally unlabelled for LVS --combine!)
    # -----------------------------------------------------------------
    c.add_label("vin", position=(xv["vin"], 11.20), layer=LAYER.metal3_label)
    c.add_label("pb",  position=(xv["pb"],  12.00), layer=LAYER.metal3_label)
    c.add_label("a",   position=(xv["a"],   12.00), layer=LAYER.metal3_label)
    c.add_label("b",   position=(xv["b"],   12.00), layer=LAYER.metal3_label)
    c.add_label("p",   position=(xv["p"],   16.60), layer=LAYER.metal3_label)
    c.add_label("n",   position=(xv["n"],   7.00),  layer=LAYER.metal3_label)

    # -----------------------------------------------------------------
    # 10. PR Boundary & Shift Origin to (0, 0)
    # -----------------------------------------------------------------
    x_min, x_max = 0.00, 50.80
    y_min, y_max = -0.60, 22.80
    _rect(c, LYR_PR, x_min, y_min, x_max, y_max)
    import klayout.db as kdb
    c.kdb_cell.transform(kdb.DTrans(-x_min, -y_min))

    w_tot, h_tot = _snap(x_max - x_min), _snap(y_max - y_min)
    real_f = sum(1 for f in fingers() if f[1] != DUM)
    dum_f = sum(1 for f in fingers() if f[1] == DUM)
    c.info["size_um"] = [w_tot, h_tot]
    c.info["area_um2"] = round(w_tot * h_tot, 1)
    c.info["fingers_real"] = real_f
    c.info["fingers_dummy"] = dum_f
    c.info["fingers_total"] = real_f + dum_f
    c.info["resistors_real"] = sum(1 for r in RESISTORS if not r[0].startswith("XRDUM"))
    c.info["resistors_dummy"] = sum(1 for r in RESISTORS if r[0].startswith("XRDUM"))
    c.info["mims"] = len(MIMS)
    c.info["cuts"] = [cuts[1], cuts[2], cuts[3], cuts[4]]
    c.info["sd_contacts"] = sd_contacts
    c.info["gate_contacts"] = {r: [min(v), sum(v)] for r, v in gate_cons.items()}
    c.info["tap_contacts"] = tap_cuts
    c.info["centroid_err_um"] = centroid_err
    c.info["centroid_worst_um"] = max(max(abs(dx), abs(dy)) for dx, dy in centroid_err.values())
    return c


if __name__ == "__main__":
    import gf180mcu
    gf180mcu.PDK.activate()
    comp = midref()
    print(f"Built {comp.name}: {comp.info['size_um']} um ({comp.info['area_um2']} um^2), "
          f"fingers {comp.info['fingers_real']}+{comp.info['fingers_dummy']}D, "
          f"resistors {comp.info['resistors_real']}+{comp.info['resistors_dummy']}D, "
          f"centroid_err={comp.info['centroid_err_um']}")
