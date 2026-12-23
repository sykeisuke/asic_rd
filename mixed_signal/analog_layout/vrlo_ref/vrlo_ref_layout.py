"""vrlo_ref -- compact matched gdsfactory layout for gf180mcuD.

Circuit: mixed_signal/vrlo_ref/vrlo_ref.spice (7/55 AVDD low-side ramp reference,
4 ports: vrlo ib avdd avss).

Architecture (~79 x 49 um, 1.13x raw device area, zero Via2/Via3 under FuseTop):
  - Left column (x = 3..51 um, y = 0..47.6 um):
      * 55-unit high-R poly divider (XR1..XR55, ppolyf_u_3k, 1.00 x 20.00 um,
        exact 5 nm grid) + 5 identical end dummy strips (XRDUM_T0/T1, XRDUM_B0..B2),
        arranged as 2 matched 30-strip rows inside a continuous avss P-sub guard ring.
        Pure M1 boustrophedon serpentine; exact 48:7 tap boundary emerges cleanly on M2
        through the inter-row channel (zero Via2/Via3 under XCD).
      * XCD decoupling MIM cap (cap_mim_2f0_m4m5_noshield, 41.50 x 41.50 um, ~3.44 pF)
        stacked directly over the M1-only resistor array: grounded avss M4 bottom plate
        shields both the resistor divider and M5 vrlo top plate; west bottom-plate arm
        ties to the left avss M4 power strap via 3 x (2x2) Via4 stacks; east M5 trunk
        drops via a 2x3 Via4->M4->Via3 stack directly onto XMS drains and the vrlo pin.
  - Right column bottom (x = 53.6..76 um, y = 0..21.8 um, ALL 11 MOSFETs):
      * N0, N1 (L=1.0, W=1.0): XMS shunt (18 fingers = 2 x 9 active + 2D each), low-R
        parallel M2/M3 vrlo straps right beside XCD and the vrlo pin.
      * N2 (L=1.0, W=1.0): XM3(6) : XM4(4) : XM5(2) in ONE 14-finger mirror-symmetric
        palindrome (0.0000 um X and Y centroid error, zero diffusion breaks).
      * N3 (L=1.0, W=1.0): XMBN(1) : XMBN2(1) 1:1 NMOS bias mirror with end dummies.
      * P0 (L=0.5, W=2.0): XM1(7) : XM2(7) OTA input pair in ONE 16-finger continuous
        interdigitated diffusion (mathematically optimal 0.146 um X centroid diff for
        odd nf=7, 0.000 um Y diff, exact 5:5 d1:g drain column symmetry) with staggered
        pure-M1 gate buses (vrlo / tap).
      * P1 (L=1.0, W=2.0): XMBP(1) : XMT(2) : XMK(3) PMOS bias mirror in ONE 8-finger
        continuous diffusion sharing the same N-well as P0.
  - Right column top (x = 54.3..78.4 um, y = 24.2..47.8 um):
      * XCT tap filter MIM cap (cap_mim_2f0_m4m5_noshield, 22.40 x 22.40 um, ~1.00 pF)
        sits completely ABOVE the active MOS and OTA routing (zero MIM coupling onto
        d1, g, ts, pb, ib, and zero Via2/Via3 under FuseTop). Grounded avss M4 bottom
        plate ties west straight to the resistor guard ring; M5 tap top plate drops
        south straight onto the resistor tap M2 escape and XM2 gate vertical.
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
G0 = 0.50               # gate contact center from COMP edge
VP2 = 0.26              # half pitch of a 2-cut via pair (0.52 pitch, 0.26 space = V1.2a..V3.2a)
VEND = 0.20             # inward shift of the Via1 pair on an end S/D column (clear of the dummy tie)
GC_HALF = 0.235         # two gate contacts at +-0.235 on a 1.0 um head (CO.2a 0.25 space)
GC_SHIFT = 0.085        # dummy heads: pair shifted outward (clear of the neighbouring gate strap)
GC_M1 = 0.18            # M1 past a gate contact centre (0.07 enclosure)
P0_GC = (-0.07, 0.40)   # P0 (L = 0.5): contacts at -0.07 / +0.40 along the head direction
P0_HEAD = (-0.25, 0.58) # P0 poly head extent along the head direction (0.83 um)
P0_YG_S, P0_YG_N = 13.55, 16.95   # P0 gate heads, 0.15 further from COMP than Rev 2 (PL.2 to the other device's end caps)
TAP_W = 0.40            # substrate / well tap COMP height
TAP_GAP = 0.60          # transistor COMP edge to tap COMP edge
RAIL = 0.60             # M1 supply rail width over tap
IMP_X = 0.18            # NP.5b / PP.5b >= 0.16
IMP_Y = 0.30            # NP.5a / PP.5a >= 0.23
NW_ENC = 0.50           # DF.4c >= 0.43
TRK_W = 0.38            # M2 signal track width (= PAD: zero notch M2.2a)
TRK_WIDE = 0.48         # wider M2 bus for low-R vrlo
M3_W = 0.38             # M3 vertical width
M3_VRLO_W = 1.00        # wide M3 low-R trunk for vrlo dump current (holds 2x1 Via2 at +-0.31)
STRAP_W = 1.20          # M4 power strap width

# ---- ppolyf_u_3k high-R poly resistor constants (hres.rb & draw_ppolyf_u_high_Rs_res)
RES_W = 1.00            # r_width = 1.00 um (>= 1.0 HRES.2)
RES_L = 20.00           # r_length = 20.00 um (exact 5 nm grid)
RES_SP = 0.50           # strip-to-strip poly2 space (>= 0.40 HRES.3)
RES_PITCH = RES_W + RES_SP    # 1.50 um
RES_SAB_OV_W = 0.30     # SAB overlap of outer poly2 width (>= 0.28 HRES.9)
RES_SAB_OV_L = 0.10     # SAB overlap into pplus head (EXACT 0.10 HRES.10!)
RES_POLY_EXT = 0.64     # poly2 extension past res_mk (matches PDK pcell)
RES_CON_OFF = 0.45      # contact center from res_mk edge (0.45 - 0.11 - 0.10 = 0.24 >= 0.22 HRES.8)
RES_PP_EXT = 0.84       # pplus head outer extent past res_mk (0.84 - 0.56 = 0.28 >= 0.20 HRES.7)
RES_PP_OV_W = 0.30      # pplus lateral overlap past outer poly2
RES_RESIS_OV = 0.40     # resistor (62/0) overlap of poly2 on all 4 sides (>= 0.40 HRES.4)
RES_GR_GAP = 1.20       # outer poly2 to guard-ring COMP (resistor-to-COMP = 0.80 >= 0.30 HRES.6)

# ---- MIM option B (5LM: Metal4 / FuseTop / Via4 / Metal5, mim_b.rb)
XCD_SIDE = 41.50        # XCD: 41.5 x 41.5 um (~3.44 pF), exact 5 nm grid
XCT_SIDE = 22.40        # XCT: 22.4 x 22.4 um (~1.00 pF), exact 5 nm grid
MIM_OV = 0.60           # MIMTM.3 M4 bottom plate past FuseTop
MIM_VENC = 0.40         # MIMTM.4 FuseTop past Via4; MIMTM.2 M4 past Via4; MIMTM.5 arm spacing
MIM_V4SP = 0.50         # MIMTM.9 Via4 spacing on FuseTop
MIM_TOPM5 = 0.35        # top-plate M5 inset from FuseTop edge
MIM_KEEP = 1.20         # MIMTM.1 M4 bottom plate spacing to unrelated M4
M5_ENC = 0.12           # M5 enclosure of Via4 (0.26 + 2*0.12 = 0.50 >= 0.44 MT.1)

# Extra GDS layers
LYR_FUSET = (75, 0)     # FuseTop
LYR_CAPMK = (117, 5)    # CAP_MK
LYR_MIMLMK = (117, 10)  # MIM_L_MK
LYR_RESMK = (110, 5)    # RES_MK
LYR_RESIS = (62, 0)     # RESISTOR (high-R poly marker)
LYR_SAB = (49, 0)       # SAB
LYR_PR = (0, 0)         # PR_bndry

PORTS = ("vrlo", "ib", "avdd", "avss")
INTERNAL_NETS = ("tap", "pb", "ts", "d1", "g")
DUM = "DUMMY"

MIMS = [
    ("XCT", "tap",  "avss", XCT_SIDE, XCT_SIDE),
    ("XCD", "vrlo", "avss", XCD_SIDE, XCD_SIDE),
]


# =============================================================================
# MOS Row Definitions (exact match to mixed_signal/vrlo_ref/vrlo_ref.spice)
# =============================================================================

def _build_rows() -> dict:
    # N0, N1: XMS shunt (nf=18 = 9 + 9, L=1.0, W_f=1.0), 1 dummy per end
    def xms_seq():
        seq = ["vrlo", (DUM, "avss"), "vrlo"]
        for k in range(9):
            nxt = "avss" if k % 2 == 0 else "vrlo"
            seq += [("XMS", "g"), nxt]
        # ends on avss -> add right dummy on avss
        seq += [(DUM, "avss"), "avss"]
        return seq

    # N2: XM3(6) : XM4(4) : XM5(2) exact mirror-symmetric palindrome (0.0000 um centroid!)
    #   f0=D, f1..3=M3, f4..5=M4, f6..7=M5, f8..9=M4, f10..12=M3, f13=D
    n2_seq = [
        "d1", (DUM, "avss"), "d1",
        ("XM3", "d1"), "avss", ("XM3", "d1"), "d1", ("XM3", "d1"), "avss",
        ("XM4", "d1"), "g",    ("XM4", "d1"), "avss",
        ("XM5", "g"),  "g",    ("XM5", "g"),  "avss",
        ("XM4", "d1"), "g",    ("XM4", "d1"), "avss",
        ("XM3", "d1"), "d1",   ("XM3", "d1"), "avss", ("XM3", "d1"), "d1",
        (DUM, "avss"), "d1",
    ]

    # N3: XMBN(1) : XMBN2(1) 1:1 NMOS bias mirror with end dummies
    n3_seq = [
        "ib", (DUM, "avss"), "ib",
        ("XMBN", "ib"), "avss", ("XMBN2", "ib"), "pb",
        (DUM, "avss"), "pb",
    ]

    # P0: XM1(7) : XM2(7) OTA input pair (L=0.5, W_f=2.0), continuous interdigitated
    #   XM1 at {1, 4, 5, 8, 9, 12, 13} -> mean 7.429; XM2 at {2, 3, 6, 7, 10, 11, 14} -> mean 7.571
    #   Exact 5:5 d1:g drain column symmetry, mathematically optimal 0.146 um X centroid diff for odd nf=7.
    p0_seq = [
        "d1", (DUM, "avdd"), "d1",
        ("XM1", "vrlo"), "ts",
        ("XM2", "tap"),  "g",  ("XM2", "tap"),  "ts",
        ("XM1", "vrlo"), "d1", ("XM1", "vrlo"), "ts",
        ("XM2", "tap"),  "g",  ("XM2", "tap"),  "ts",
        ("XM1", "vrlo"), "d1", ("XM1", "vrlo"), "ts",
        ("XM2", "tap"),  "g",  ("XM2", "tap"),  "ts",
        ("XM1", "vrlo"), "d1", ("XM1", "vrlo"), "ts",
        ("XM2", "tap"),  "g",
        (DUM, "avdd"), "g",
    ]

    # P1: XMBP(1) : XMT(2) : XMK(3) PMOS bias mirror (L=1.0, W_f=2.0), one continuous diffusion
    p1_seq = [
        "vrlo", (DUM, "avdd"), "vrlo",
        ("XMK", "pb"), "avdd",
        ("XMT", "pb"), "ts",   ("XMT", "pb"), "avdd",
        ("XMK", "pb"), "vrlo", ("XMK", "pb"), "avdd",
        ("XMBP", "pb"), "pb",
        (DUM, "avdd"), "pb",
    ]

    return {
        "N0": dict(kind="n", gates="up",   rail="avss", L=1.00, W=1.00, seq=xms_seq()),
        "N1": dict(kind="n", gates="down", rail="avss", L=1.00, W=1.00, seq=xms_seq()),
        "N2": dict(kind="n", gates="up",   rail="avss", L=1.00, W=1.00, seq=n2_seq),
        "N3": dict(kind="n", gates="down", rail="avss", L=1.00, W=1.00, seq=n3_seq),
        "P0": dict(kind="p", gates="up",   rail="avdd", L=0.50, W=2.00, seq=p0_seq),
        "P1": dict(kind="p", gates="down", rail="avdd", L=1.00, W=2.00, seq=p1_seq),
    }


ROWS = _build_rows()


def _build_resistors() -> list[tuple[str, int, int, str, str]]:
    """55 active ppolyf_u_3k strips + 5 identical end dummies across 2 x 30-strip rows.

    Returns list of (name, row_idx, col_idx, bot_net, top_net):
      row_idx = 1 (top row):    k=0 DUM, k=28..1 = XR1..XR28 (right->left snake), k=29 DUM
      row_idx = 0 (bottom row): k=0 DUM, k=1..27 = XR29..XR55 (left->right snake), k=28..29 DUM
    Exact 48:7 boundary: XR48 (row 0, k=20) top == XR49 (row 0, k=21) top == 'tap'.
    """
    out = []
    # Top row (row 1): dummies at k=0 and k=29
    out.append(("XRDUM_T0", 1, 0,  "avss", "avss"))
    out.append(("XRDUM_T1", 1, 29, "avss", "avss"))
    # Active XR1..XR28: k = 28 down to 1
    for i in range(1, 29):
        k = 29 - i                                     # i=1 -> k=28, i=28 -> k=1
        na = "avdd" if i == 1 else f"r{i - 1}"
        nb = f"r{i}"
        if i % 2 == 1:                                 # odd i: bot=na, top=nb
            out.append((f"XR{i}", 1, k, na, nb))
        else:                                          # even i: top=na, bot=nb
            out.append((f"XR{i}", 1, k, nb, na))
    # Bottom row (row 0): dummy at k=0 and k=28, 29
    out.append(("XRDUM_B0", 0, 0,  "avss", "avss"))
    out.append(("XRDUM_B1", 0, 28, "avss", "avss"))
    out.append(("XRDUM_B2", 0, 29, "avss", "avss"))
    # Active XR29..XR55: k = 1 up to 27
    # XR28 ended at row 1 k=1 bottom = r28 -> drops straight into row 0 k=1 top = r28!
    for i in range(29, 56):
        k = i - 28                                     # i=29 -> k=1, i=48 -> k=20, i=49 -> k=21, i=55 -> k=27
        na = "tap" if i == 49 else f"r{i - 1}"
        nb = "tap" if i == 48 else ("avss" if i == 55 else f"r{i}")
        if (i - 29) % 2 == 0:                          # i=29,31,...,55: top=na, bot=nb
            out.append((f"XR{i}", 0, k, nb, na))
        else:                                          # i=30,32,...,54: bot=na, top=nb
            out.append((f"XR{i}", 0, k, na, nb))
    return out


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
    dx = [_snap(x0 + ENC + CON / 2)]                   # CO.4 0.07 outer, CO.7 0.15 to gate
    for k in range(nf - 1):
        dx.append(_snap(gx[k] + L + SD / 2))
    dx.append(_snap(gx[-1] + L + SD_END - ENC - CON / 2))
    return dict(x0=x0, x1=_snap(x0 + _seg_width(nf, L)), gx=gx, dx=dx)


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

def vrlo_ref() -> gf.Component:
    c = gf.Component("vrlo_ref")

    cuts = {1: 0, 2: 0, 3: 0, 4: 0}
    ML = {1: LAYER.metal1, 2: LAYER.metal2, 3: LAYER.metal3, 4: LAYER.metal4, 5: LAYER.metal5}
    VL = {1: LAYER.via1, 2: LAYER.via2, 3: LAYER.via3, 4: LAYER.via4}

    def via1cut(k: int, x: float, y: float):
        """One cut + pads; only for cuts that sit side by side in one overlap region."""
        _rect(c, VL[k], x - VIA / 2, y - VIA / 2, x + VIA / 2, y + VIA / 2)
        _rect(c, ML[k], x - PAD / 2, y - PAD / 2, x + PAD / 2, y + PAD / 2)
        p_top = (VIA / 2 + M5_ENC) if k == 4 else PAD / 2
        _rect(c, ML[k + 1], x - p_top, y - p_top, x + p_top, y + p_top)
        cuts[k] += 1

    def via(k: int, x: float, y: float, o: str = "h"):
        """Via1..Via3 connection: TWO cuts 0.52 apart along o ('h' / 'v'), one 0.38 x 0.90 pad
        on both metals (0.06 enclosure all round)."""
        ax, ay = (VP2, 0.0) if o == "h" else (0.0, VP2)
        for sgn in (-1, 1):
            vx, vy = x + sgn * ax, y + sgn * ay
            _rect(c, VL[k], vx - VIA / 2, vy - VIA / 2, vx + VIA / 2, vy + VIA / 2)
            cuts[k] += 1
        for m in (ML[k], ML[k + 1]):
            _rect(c, m, x - ax - PAD / 2, y - ay - PAD / 2, x + ax + PAD / 2, y + ay + PAD / 2)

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
    # 1. Left Column: 2 x 30-strip ppolyf_u_3k Resistor Divider + Guard Ring
    # -----------------------------------------------------------------
    x_gr_l0, x_gr_l1 = 3.00, 3.40                     # left guard ring COMP
    x_r0_c = 5.10                                     # strip k=0 center
    res_cx = [_snap(x_r0_c + k * RES_PITCH) for k in range(30)]
    x_res_min = _snap(res_cx[0] - RES_W / 2)          # 4.60
    x_res_max = _snap(res_cx[-1] + RES_W / 2)         # 49.10
    x_gr_r0, x_gr_r1 = 50.30, 50.70                   # right guard ring COMP

    # Row 0 (bottom) and Row 1 (top) body Y coordinates
    res_row_y0 = {0: 2.20, 1: 25.40}
    res_yc_bot = {r: _snap(y0 - RES_CON_OFF) for r, y0 in res_row_y0.items()}
    res_yc_top = {r: _snap(y0 + RES_L + RES_CON_OFF) for r, y0 in res_row_y0.items()}

    y_gr_b0, y_gr_b1 = 0.00, 0.40                     # bottom guard ring COMP
    y_gr_t0, y_gr_t1 = 47.20, 47.60                   # top guard ring COMP

    for r_idx, y0 in res_row_y0.items():
        y1 = _snap(y0 + RES_L)
        y_poly0 = _snap(y0 - RES_POLY_EXT)
        y_poly1 = _snap(y1 + RES_POLY_EXT)
        # Continuous RESISTOR (62/0) over the 30-strip row (HRES.4 >= 0.40)
        _rect(c, LYR_RESIS, x_res_min - RES_RESIS_OV, y_poly0 - RES_RESIS_OV,
              x_res_max + RES_RESIS_OV, y_poly1 + RES_RESIS_OV)
        # Continuous SAB (49/0) across the row, overlapping pplus heads by EXACT 0.10 um (HRES.10)
        _rect(c, LYR_SAB, x_res_min - RES_SAB_OV_W, y0 - RES_SAB_OV_L,
              x_res_max + RES_SAB_OV_W, y1 + RES_SAB_OV_L)
        # Two continuous PPLUS (31/0) head bands (inner edges EXACTLY at y0 and y1!)
        _rect(c, LAYER.pplus, x_res_min - RES_PP_OV_W, y0 - RES_PP_EXT,
              x_res_max + RES_PP_OV_W, y0)
        _rect(c, LAYER.pplus, x_res_min - RES_PP_OV_W, y1,
              x_res_max + RES_PP_OV_W, y1 + RES_PP_EXT)
        # 30 individual poly2 strips, per-strip res_mk (HRES.12a exact), and 2x contacts + M1 heads
        yc_b, yc_t = res_yc_bot[r_idx], res_yc_top[r_idx]
        for k in range(30):
            xc = res_cx[k]
            _rect(c, LAYER.poly2, xc - RES_W / 2, y_poly0, xc + RES_W / 2, y_poly1)
            _rect(c, LYR_RESMK, xc - RES_W / 2, y0, xc + RES_W / 2, y1)
            for yc in (yc_b, yc_t):
                for dx in (-0.24, 0.24):
                    _rect(c, LAYER.contact, xc + dx - CON / 2, yc - CON / 2,
                          xc + dx + CON / 2, yc + CON / 2)
                _rect(c, LAYER.metal1, xc - 0.45, yc - 0.18, xc + 0.45, yc + 0.18)

    # Guard ring around resistor array (continuous avss P-sub tap on all 4 sides)
    tap_cuts = 0
    tap_cuts += _draw_tap(c, LAYER.pplus, x_gr_l0, y_gr_b0, x_gr_r1, y_gr_b1)
    tap_cuts += _draw_tap(c, LAYER.pplus, x_gr_l0, y_gr_t0, x_gr_r1, y_gr_t1)
    for vx0, vx1 in ((x_gr_l0, x_gr_l1), (x_gr_r0, x_gr_r1)):
        _rect(c, LAYER.comp, vx0, y_gr_b0, vx1, y_gr_t1)
        _rect(c, LAYER.pplus, vx0 - 0.18, y_gr_b0 - 0.18, vx1 + 0.18, y_gr_t1 + 0.18)
        _rect(c, LAYER.metal1, vx0, y_gr_b0, vx1, y_gr_t1)
        xc_v = (vx0 + vx1) / 2
        nv = int((y_gr_t0 - y_gr_b1 - 2 * ENC - CON) // CON_PITCH) + 1
        yc0_v = (y_gr_b1 + y_gr_t0) / 2 - (nv - 1) * CON_PITCH / 2
        for kv in range(nv):
            yc_v = yc0_v + kv * CON_PITCH
            _rect(c, LAYER.contact, xc_v - CON / 2, yc_v - CON / 2,
                  xc_v + CON / 2, yc_v + CON / 2)
            tap_cuts += 1
    _rect(c, LAYER.metal1, x_gr_l0, y_gr_b0 - 0.10, x_gr_r1, y_gr_b1 + 0.10)
    _rect(c, LAYER.metal1, x_gr_l0, y_gr_t0 - 0.10, x_gr_r1, y_gr_t1 + 0.10)

    # Serpentine M1 links for all 55 active + 5 dummy strips
    # Dummy ties to avss guard ring:
    #   Top row k=0 (XRDUM_T0): top -> top GR, bot -> left GR
    _rect(c, LAYER.metal1, res_cx[0] - 0.20, res_yc_top[1] - 0.18, res_cx[0] + 0.20, y_gr_t1)
    _rect(c, LAYER.metal1, x_gr_l0, res_yc_bot[1] - 0.18, res_cx[0] + 0.45, res_yc_bot[1] + 0.18)
    #   Top row k=29 (XRDUM_T1): top -> top GR, bot -> right GR
    _rect(c, LAYER.metal1, res_cx[29] - 0.20, res_yc_top[1] - 0.18, res_cx[29] + 0.20, y_gr_t1)
    _rect(c, LAYER.metal1, res_cx[29] - 0.45, res_yc_bot[1] - 0.18, x_gr_r1, res_yc_bot[1] + 0.18)
    #   Bottom row k=0 (XRDUM_B0): bot -> bot GR, top -> left GR
    _rect(c, LAYER.metal1, res_cx[0] - 0.20, y_gr_b0, res_cx[0] + 0.20, res_yc_bot[0] + 0.18)
    _rect(c, LAYER.metal1, x_gr_l0, res_yc_top[0] - 0.18, res_cx[0] + 0.45, res_yc_top[0] + 0.18)
    #   Bottom row k=28, 29 (XRDUM_B1, XRDUM_B2): bots -> bot GR, tops bridged -> right GR
    for k in (28, 29):
        _rect(c, LAYER.metal1, res_cx[k] - 0.20, y_gr_b0, res_cx[k] + 0.20, res_yc_bot[0] + 0.18)
    _rect(c, LAYER.metal1, res_cx[28] - 0.45, res_yc_top[0] - 0.18, x_gr_r1, res_yc_top[0] + 0.18)

    #   Active Row 1 (XR1..XR28 at k=28..1):
    #     r1 (k=28..27 top), r2 (k=27..26 bot), ..., r27 (k=2..1 top)
    for step in range(27):
        k_hi = 28 - step
        k_lo = k_hi - 1
        yc = res_yc_top[1] if step % 2 == 0 else res_yc_bot[1]
        _rect(c, LAYER.metal1, res_cx[k_lo] - 0.45, yc - 0.18, res_cx[k_hi] + 0.45, yc + 0.18)
    #   Row 1 -> Row 0 inter-row link r28 at k=1 (pure M1!)
    _rect(c, LAYER.metal1, res_cx[1] - 0.20, res_yc_top[0] - 0.18, res_cx[1] + 0.20, res_yc_bot[1] + 0.18)
    #   Active Row 0 (XR29..XR55 at k=1..27):
    #     r29 (k=1..2 bot), r30 (k=2..3 top), ..., tap (k=20..21 top), ..., r54 (k=26..27 top)
    for step in range(26):
        k_lo = 1 + step
        k_hi = k_lo + 1
        yc = res_yc_bot[0] if step % 2 == 0 else res_yc_top[0]
        _rect(c, LAYER.metal1, res_cx[k_lo] - 0.45, yc - 0.18, res_cx[k_hi] + 0.45, yc + 0.18)
    #   XR55 (Row 0, k=27) bottom -> avss bottom guard ring!
    _rect(c, LAYER.metal1, res_cx[27] - 0.20, y_gr_b0, res_cx[27] + 0.20, res_yc_bot[0] + 0.18)

    # -----------------------------------------------------------------
    # 2. Right Column Bottom: 6 MOS Rows (ALL 11 MOSFETs, y = 0..21.8 um)
    # -----------------------------------------------------------------
    x_mos0 = 53.60

    # Supply tap rail Y centers
    y_avss_rails = [0.20, 5.50, 11.00]                # T_N0, T_N1, T_N2
    y_avdd_rails = [12.70, 21.05]                     # T_P0, T_P1

    # Row Y coordinates and X placements
    # Rev 2: P0 places XM1 (vrlo) gates on the SOUTH edge (y=13.70) and XM2 (tap)
    # gates on the NORTH edge (y=16.80), separated by 3.10 um across P0 COMP so
    # zero parallel M1 or poly-M1 crossover couples the +0.82 V vrlo dump onto tap!
    row_spec = {
        "N0": dict(x0=x_mos0, cy0=1.00,  cy1=2.00,  yg=2.50,  yr=y_avss_rails[0]),
        "N1": dict(x0=x_mos0, cy0=3.70,  cy1=4.70,  yg=3.20,  yr=y_avss_rails[1]),
        "N2": dict(x0=x_mos0, cy0=6.30,  cy1=7.30,  yg=7.80,  yr=y_avss_rails[1]),
        "N3": dict(x0=68.80,  cy0=9.20,  cy1=10.20, yg=8.70,  yr=y_avss_rails[2]),
        "P0": dict(x0=x_mos0, cy0=14.25, cy1=16.25, yg=13.70, yr=y_avdd_rails[0]),
        "P1": dict(x0=58.00,  cy0=18.25, cy1=20.25, yg=17.75, yr=y_avdd_rails[1]),
    }

    # Compute exact X geometry & record device centroids
    geo = {}
    dev_pts = defaultdict(list)
    for rname, row in ROWS.items():
        sp = row_spec[rname]
        seq = row["seq"]
        nf = len(seq) // 2
        g = _seg_xs(sp["x0"], nf, row["L"])
        geo[rname] = g
        y_mid = (sp["cy0"] + sp["cy1"]) / 2
        for k in range(nf):
            dev, _gn = seq[2 * k + 1]
            if dev != DUM:
                dev_pts[dev].append((g["gx"][k] + row["L"] / 2, y_mid))

    # Centroid matching report for matched groups:
    #   Group 1: XM3, XM4, XM5 (N2) -> exact 0.0000 um
    #   Group 2: XM1, XM2 (P0)      -> mathematically optimal 0.146 um (odd nf=7)
    centroid_err = {}
    for grp_name, devs in (("NMOS_OTA_mirror", ("XM3", "XM4", "XM5")),
                           ("PMOS_OTA_pair", ("XM1", "XM2"))):
        all_pts = [p for d in devs for p in dev_pts[d]]
        gx0 = sum(p[0] for p in all_pts) / len(all_pts)
        gy0 = sum(p[1] for p in all_pts) / len(all_pts)
        for d in devs:
            cx = sum(p[0] for p in dev_pts[d]) / len(dev_pts[d])
            cy = sum(p[1] for p in dev_pts[d]) / len(dev_pts[d])
            centroid_err[d] = (round(cx - gx0, 4), round(cy - gy0, 4))

    # Over-diffusion M2 track Y positions per row
    TRK_Y = {
        "N0": {"vrlo": 1.50},
        "N1": {"vrlo": 4.20},
        "N2": {"d1": 6.45, "g": 7.15},
        "N3": {"pb": 9.70},
        "P0": {"d1": 14.55, "ts": 15.25, "g": 15.95},
        "P1": {"vrlo": 18.55, "ts": 19.25, "pb": 19.95},
    }

    # Draw COMP, contacts, M1 S/D columns, poly gates, and Via1 into M2 tracks
    trk_xs = defaultdict(list)
    gate_xs = defaultdict(list)
    gate_heads = 0
    sd_contacts = {}

    def sd_shift(j: int, n: int) -> float:
        """Via1 pair of an end column sits VEND inward: its M1 pad clears the dummy gate tie."""
        return VEND if j == 0 else (-VEND if j == n - 1 else 0.0)

    for rname, row in ROWS.items():
        sp = row_spec[rname]
        g = geo[rname]
        seq = row["seq"]
        L, W = row["L"], row["W"]
        cy0, cy1, yg, yr = sp["cy0"], sp["cy1"], sp["yg"], sp["yr"]
        sg = 1 if row["gates"] == "up" else -1
        rail = row["rail"]

        # Continuous COMP strip
        _rect(c, LAYER.comp, g["x0"], cy0, g["x1"], cy1)

        # S/D columns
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
                n_col = len(g["dx"])
                if rname == "P0" and j in (0, n_col - 1):
                    # P0 end column (outer S/D of the dummy, same net as the next column,
                    # 1.02 um away): no room for an own pair (V1.2a to the neighbour's);
                    # it joins the neighbour's 2-cut pad on M1 across the dummy gate.
                    xn = g["dx"][1] if j == 0 else g["dx"][n_col - 2]
                    assert seq_nets[1 if j == 0 else n_col - 2] == net
                    _rect(c, LAYER.metal1, min(x, xn) - COL / 2, yt - PAD / 2,
                          max(x, xn) + COL / 2, yt + PAD / 2)
                    continue
                via(1, x + sd_shift(j, n_col), yt, "h")
                trk_xs[(rname, net)].append(x)

        # Poly2 gates + gate contacts
        seq_fings = [seq[2 * k + 1] for k in range(len(g["gx"]))]
        for k, (x, (dev, gnet)) in enumerate(zip(g["gx"], seq_fings)):
            xc = _snap(x + L / 2)
            # P0 dual-sided gates: XM1 (vrlo) & dummies exit SOUTH (y=13.70), XM2 (tap) exits NORTH (y=16.80)
            if rname == "P0":
                if dev == "XM2":
                    yg_f, pe = P0_YG_N, cy0 - ENDCAP
                else:
                    yg_f, pe = P0_YG_S, cy1 + ENDCAP
            else:
                yg_f = yg
                pe = cy0 - ENDCAP if sg > 0 else cy1 + ENDCAP
            _rect(c, LAYER.poly2, x, min(pe, yg_f), x + L, max(pe, yg_f))
            # TWO contacts on every gate head.
            #   L = 1.0 rows: both inside the existing 1.0 um head at +-0.235; dummy heads
            #     carry the pair 0.085 outward so their M1 clears the neighbouring strap.
            #   P0 (L = 0.5): the head is widened to 0.83 um, away from the same-side
            #     neighbour: even fingers to the left, odd fingers to the right (mirror
            #     symmetric about the row centre, identical for XM1 and XM2).
            if rname == "P0":
                sdir = -1 if k % 2 == 0 else 1
                hx = sorted((xc + sdir * P0_HEAD[0], xc + sdir * P0_HEAD[1]))
                cxs = sorted((xc + sdir * P0_GC[0], xc + sdir * P0_GC[1]))
            else:
                hw = max(L, HEAD) / 2
                hx = [xc - hw, xc + hw]
                sh = 0.0
                if dev == DUM:
                    sh = -GC_SHIFT if k == 0 else GC_SHIFT
                cxs = [xc - GC_HALF + sh, xc + GC_HALF + sh]
            _rect(c, LAYER.poly2, hx[0], yg_f - HEAD / 2, hx[1], yg_f + HEAD / 2)
            for gcx in cxs:
                _rect(c, LAYER.contact, gcx - CON / 2, yg_f - CON / 2, gcx + CON / 2, yg_f + CON / 2)
            # M1 over both contacts (the row straps / ties join these)
            _rect(c, LAYER.metal1, cxs[0] - GC_M1, yg_f - PAD / 2, cxs[1] + GC_M1, yg_f + PAD / 2)
            gate_heads += 1
            if dev == DUM:
                side = "L" if k == 0 else "R"
                gate_xs[(rname, f"DUM_{side}")].append((xc, yg_f))
            else:
                gate_xs[(rname, gnet)].append((xc, yg_f))

    # -----------------------------------------------------------------
    # 3. Dedicated Conflict-Free M3 Vertical Lanes (ZERO under XCD/XCT!)
    # -----------------------------------------------------------------
    xv = {
        "vrlo":     51.80,    # wide 0.80 um M3 low-R trunk (XCD -> XMS -> XM1 -> XMK -> pin)
        "avdd_res": 53.00,    # T_P1 avdd -> XR1 bottom M2 at y=24.95
        "d1":       55.20,    # N2 d1 -> P0 d1
        "tap":      56.80,    # P0 XM2 gate -> XCT top plate (y=22.25) -> resistor tap M2 (y=23.60)
        "ts":       62.60,    # P0 ts -> P1 ts
        "g":        64.42,    # N0/N1 XMS gate -> N2 XM4/XM5 g -> P0 XM2 drain g
        "ib":       71.20,    # bottom ib pin -> N3 XMBN gate/drain
        "pb":       74.00,    # N3 XMBN2 drain -> P1 pb gate & XMBP drain
    }

    # -----------------------------------------------------------------
    # 4. Row Gate Straps, Diode Ties, Dummy Ties, and M2 Over-Diffusion Bars
    # -----------------------------------------------------------------

    # --- Dummy gate M1 ties to each row's supply rail ---
    def tie_dummy_gates(rname: str, x_l_drop: float, x_r_drop: float):
        yr = row_spec[rname]["yr"]
        for side, xd in (("L", x_l_drop), ("R", x_r_drop)):
            for xc, yg_f in gate_xs[(rname, f"DUM_{side}")]:
                _rect(c, LAYER.metal1, min(xc, xd) - PAD / 2, yg_f - PAD / 2,
                      max(xc, xd) + PAD / 2, yg_f + PAD / 2)
                _rect(c, LAYER.metal1, xd - COL / 2, min(yr, yg_f) - PAD / 2,
                      xd + COL / 2, max(yr, yg_f) + PAD / 2)

    # N0/N1 dummies: left at x=53.00 (M1 clear of M3), right at x=71.30 (M1 clear of N0/N1)
    # Wait: keep N0/N1 left M1 tie at x=52.95 and right at x=71.35 (both strictly M1 -> avss rails!)
    tie_dummy_gates("N0", 52.95, 71.35)
    tie_dummy_gates("N1", 52.95, 71.35)
    # N2 dummies: left at x=52.95, right at x=75.90 (both -> T_N1 y=5.50!)
    tie_dummy_gates("N2", 52.95, 75.90)
    # N3 dummies (x=[68.80..75.24]): left at x=68.10, right at x=75.90 (both -> T_N2 y=11.00!)
    tie_dummy_gates("N3", 68.10, 75.90)
    # P0 dummies (x=[53.60..70.28]): left at x=52.95, right at x=70.95 (both -> T_P0 y=12.70!)
    tie_dummy_gates("P0", 52.95, 70.95)
    # P1 dummies (x=[58.00..70.52]): left at x=57.30, right at x=71.20 (both -> T_P1 y=21.05!)
    tie_dummy_gates("P1", 57.30, 71.20)

    # --- N0 & N1 (XMS) active gate strap (g) + low-R M2 vrlo bars ---
    for rname in ("N0", "N1"):
        gxs = [p[0] for p in gate_xs[(rname, "g")]]
        yg = row_spec[rname]["yg"]
        _rect(c, LAYER.metal1, min(gxs) - PAD / 2, yg - PAD / 2, max(gxs) + PAD / 2, yg + PAD / 2)
        # Wide M2 vrlo bar connecting all 6 vrlo columns -> xv["vrlo"] = 51.80
        yt = TRK_Y[rname]["vrlo"]
        xs = trk_xs[(rname, "vrlo")] + [xv["vrlo"]]
        _rect(c, LAYER.metal2, min(xs) - PAD / 2, yt - TRK_WIDE / 2,
              max(xs) + PAD / 2, yt + TRK_WIDE / 2)
        # 2x1 Via2 on xv["vrlo"] for ultra-low resistance (0.62 pitch -> 0.36 space >= 0.26 V2.2a)
        via1cut(2, xv["vrlo"] - 0.31, yt)
        via1cut(2, xv["vrlo"] + 0.31, yt)
    # Bridge N0 & N1 g gate straps vertically on M1 at x = xv["g"] and bring to M3 via Via1+Via2!
    y_xms_g = _snap((row_spec["N0"]["yg"] + row_spec["N1"]["yg"]) / 2)   # 2.85
    _rect(c, LAYER.metal1, xv["g"] - PAD / 2, row_spec["N0"]["yg"] - PAD / 2,
          xv["g"] + PAD / 2, row_spec["N1"]["yg"] + PAD / 2)
    via(1, xv["g"], y_xms_g, "v")
    via(2, xv["g"], y_xms_g, "v")

    # --- N2 (XM3:XM4:XM5) gate straps, direct M1 diode ties, and M2 d1 / g tracks ---
    g_n2 = geo["N2"]
    yg_n2 = row_spec["N2"]["yg"]
    # Left d1 gates (f1..f5) and right d1 gates (f8..f12)
    d1_gxs = [p[0] for p in gate_xs[("N2", "d1")]]
    g_gxs = [p[0] for p in gate_xs[("N2", "g")]]
    left_d1 = [x for x in d1_gxs if x < min(g_gxs)]
    right_d1 = [x for x in d1_gxs if x > max(g_gxs)]
    # Left d1 gate M1 strap + direct M1 diode tie to d1 drain column dx[1]
    _rect(c, LAYER.metal1, min(left_d1 + [g_n2["dx"][1]]) - PAD / 2, yg_n2 - PAD / 2,
          max(left_d1) + PAD / 2, yg_n2 + PAD / 2)
    _rect(c, LAYER.metal1, g_n2["dx"][1] - COL / 2, row_spec["N2"]["cy1"],
          g_n2["dx"][1] + COL / 2, yg_n2 + PAD / 2)
    # Right d1 gate M1 strap + direct M1 diode tie to d1 drain column dx[13]
    _rect(c, LAYER.metal1, min(right_d1) - PAD / 2, yg_n2 - PAD / 2,
          max(right_d1 + [g_n2["dx"][13]]) + PAD / 2, yg_n2 + PAD / 2)
    _rect(c, LAYER.metal1, g_n2["dx"][13] - COL / 2, row_spec["N2"]["cy1"],
          g_n2["dx"][13] + COL / 2, yg_n2 + PAD / 2)
    # Center XM5 g gate M1 strap + direct M1 diode tie to g drain column dx[7]
    _rect(c, LAYER.metal1, min(g_gxs) - PAD / 2, yg_n2 - PAD / 2,
          max(g_gxs) + PAD / 2, yg_n2 + PAD / 2)
    _rect(c, LAYER.metal1, g_n2["dx"][7] - COL / 2, row_spec["N2"]["cy1"],
          g_n2["dx"][7] + COL / 2, yg_n2 + PAD / 2)
    # N2 M2 tracks: d1 (y=6.45) and g (y=7.15)
    for net in ("d1", "g"):
        yt = TRK_Y["N2"][net]
        xs = trk_xs[("N2", net)] + [xv[net]]
        _rect(c, LAYER.metal2, min(xs) - PAD / 2, yt - TRK_W / 2,
              max(xs) + PAD / 2, yt + TRK_W / 2)
        via(2, xv[net], yt)

    # --- N3 (XMBN:XMBN2) gate strap (ib), direct M1 diode tie, and M2 pb bridge ---
    g_n3 = geo["N3"]
    yg_n3 = row_spec["N3"]["yg"]
    ib_gxs = [p[0] for p in gate_xs[("N3", "ib")]]
    # Tie ib gates (f1, f2) + inner ib drain dx[1] on M1 at yg_n3 = 8.70 (clear of f0 dummy gate!),
    # and bridge outer dummy drain dx[0] -> dx[1] on M2 at y = 9.70!
    _rect(c, LAYER.metal1, min(ib_gxs + [g_n3["dx"][1]]) - PAD / 2, yg_n3 - PAD / 2,
          max(ib_gxs + [g_n3["dx"][1]]) + PAD / 2, yg_n3 + PAD / 2)
    _rect(c, LAYER.metal1, g_n3["dx"][1] - COL / 2, yg_n3 - PAD / 2,
          g_n3["dx"][1] + COL / 2, row_spec["N3"]["cy0"])
    yt_n3_ib = 9.70
    via(1, g_n3["dx"][0] + VEND, yt_n3_ib, "h")
    via(1, g_n3["dx"][1], yt_n3_ib, "h")
    _rect(c, LAYER.metal2, g_n3["dx"][0] - PAD / 2, yt_n3_ib - TRK_W / 2,
          g_n3["dx"][1] + PAD / 2, yt_n3_ib + TRK_W / 2)
    # Via1 + Via2 on ib at (xv["ib"], yg_n3) for ib vertical M3 down to bottom pin
    via(1, xv["ib"], yg_n3)
    via(2, xv["ib"], yg_n3)
    # N3 pb M2 bar (dx[3], dx[4] -> xv["pb"])
    yt_n3_pb = TRK_Y["N3"]["pb"]
    xs_n3_pb = trk_xs[("N3", "pb")] + [xv["pb"]]
    _rect(c, LAYER.metal2, min(xs_n3_pb) - PAD / 2, yt_n3_pb - TRK_W / 2,
          max(xs_n3_pb) + PAD / 2, yt_n3_pb + TRK_W / 2)
    via(2, xv["pb"], yt_n3_pb)

    # --- P0 (XM1:XM2) dual-sided isolated pure-M1 gate buses + 3 M2 tracks (d1, ts, g) ---
    m1_gxs = [p[0] for p in gate_xs[("P0", "vrlo")]]
    m2_gxs = [p[0] for p in gate_xs[("P0", "tap")]]
    yg_m1, yg_m2 = P0_YG_S, P0_YG_N
    # XM1 (vrlo) M1 gate bus -> Via1 at m1_gxs[0] -> M2 left to xv["vrlo"] = 51.80
    _rect(c, LAYER.metal1, min(m1_gxs) - PAD / 2, yg_m1 - PAD / 2,
          max(m1_gxs) + PAD / 2, yg_m1 + PAD / 2)
    via(1, m1_gxs[0] + VP2, yg_m1, "h")
    _rect(c, LAYER.metal2, xv["vrlo"] - PAD / 2, yg_m1 - TRK_W / 2,
          m1_gxs[0] + PAD / 2, yg_m1 + TRK_W / 2)
    via(2, xv["vrlo"], yg_m1)
    # XM2 (tap) M1 gate bus -> Via1+Via2 at xv["tap"] = 56.80 -> tap M3 vertical!
    _rect(c, LAYER.metal1, min(m2_gxs) - PAD / 2, yg_m2 - PAD / 2,
          max(m2_gxs) + PAD / 2, yg_m2 + PAD / 2)
    via(1, xv["tap"], yg_m2)
    via(2, xv["tap"], yg_m2)
    # P0 M2 tracks: d1 (13.80), ts (14.50), g (15.20)
    for net in ("d1", "ts", "g"):
        yt = TRK_Y["P0"][net]
        xs = trk_xs[("P0", net)] + [xv[net]]
        _rect(c, LAYER.metal2, min(xs) - PAD / 2, yt - TRK_W / 2,
              max(xs) + PAD / 2, yt + TRK_W / 2)
        via(2, xv[net], yt)

    # --- P1 (XMBP:XMT:XMK) gate strap (pb) + direct M1 diode tie + M2 tracks ---
    g_p1 = geo["P1"]
    yg_p1 = row_spec["P1"]["yg"]
    pb_gxs = [p[0] for p in gate_xs[("P1", "pb")]]
    # pb M1 gate strap + direct M1 diode tie to XMBP drain dx[7]
    _rect(c, LAYER.metal1, min(pb_gxs) - PAD / 2, yg_p1 - PAD / 2,
          max(pb_gxs + [g_p1["dx"][7]]) + PAD / 2, yg_p1 + PAD / 2)
    _rect(c, LAYER.metal1, g_p1["dx"][7] - COL / 2, yg_p1 - PAD / 2,
          g_p1["dx"][7] + COL / 2, row_spec["P1"]["cy0"])
    # P1 M2 tracks: vrlo (18.55), ts (19.25), pb (19.95)
    for net in ("vrlo", "ts", "pb"):
        yt = TRK_Y["P1"][net]
        xs = trk_xs[("P1", net)] + [xv[net]]
        _rect(c, LAYER.metal2, min(xs) - PAD / 2, yt - TRK_W / 2,
              max(xs) + PAD / 2, yt + TRK_W / 2)
        via(2, xv[net], yt)

    # -----------------------------------------------------------------
    # 5. Resistor Escapes (tap & avdd on M2, ZERO Via2 under XCD/XCT!)
    # -----------------------------------------------------------------
    # 5a. tap escape from XR48/XR49 top head (row 0, k=20..21, yc=22.65)
    y_tap_m2 = 23.60                                  # clean inter-row M2 lane (outside XCT FuseTop 24.80!)
    for k_tap in (20, 21):
        via(1, res_cx[k_tap], res_yc_top[0])
        _rect(c, LAYER.metal2, res_cx[k_tap] - TRK_W / 2, res_yc_top[0] - PAD / 2,
              res_cx[k_tap] + TRK_W / 2, y_tap_m2 + TRK_W / 2)
    _rect(c, LAYER.metal2, res_cx[20] - TRK_W / 2, y_tap_m2 - TRK_W / 2,
          xv["tap"] + PAD / 2, y_tap_m2 + TRK_W / 2)
    via(2, xv["tap"], y_tap_m2)
    # Grounded avss M3 Faraday shield directly above tap M2 under XCD (x=[34.20..50.70],
    # tied to the right avss guard ring at (50.50, 22.85) — 0.37 um clear of tap M2 at y=23.60
    # and strictly outside XCD FuseTop -> zero Via2 under XCD!).
    # Blocks any residual M5/MIM-plate coupling from the +0.82 V vrlo dump onto high-Z tap!
    y_sh_tie = _snap(y_tap_m2 - 0.75)                 # 22.85 (clear of tap M2 [23.41..23.79]!)
    _rect(c, LAYER.metal3, res_cx[20] - 0.90, y_tap_m2 - 0.70, x_gr_r1, y_tap_m2 + 0.70)
    _rect(c, LAYER.metal3, 50.50 - PAD / 2, y_sh_tie - PAD / 2, 50.50 + PAD / 2, y_tap_m2)
    via(1, 50.50, y_sh_tie - VP2, "v")
    via(2, 50.50, y_sh_tie - VP2, "v")

    # 5b. avdd feed into XR1 bottom head (row 1, k=28, yc=24.95)
    y_avdd_m2 = res_yc_bot[1]                         # 24.95 (1.35 um above y_tap_m2=23.60!)
    via(1, res_cx[28], y_avdd_m2)
    _rect(c, LAYER.metal2, res_cx[28] - PAD / 2, y_avdd_m2 - TRK_W / 2,
          xv["avdd_res"] + PAD / 2, y_avdd_m2 + TRK_W / 2)
    via(2, xv["avdd_res"], y_avdd_m2)

    # -----------------------------------------------------------------
    # 6. Vertical M3 Routing Bus & Bottom Signal Pins (vrlo, ib)
    # -----------------------------------------------------------------
    y_bot_pin = -0.60

    # vrlo wide low-R M3 trunk: bottom pin -> XCD drop (3.00) -> N0/N1 -> P0 -> P1
    _rect(c, LAYER.metal3, xv["vrlo"] - M3_VRLO_W / 2, y_bot_pin,
          xv["vrlo"] + M3_VRLO_W / 2, TRK_Y["P1"]["vrlo"] + PAD / 2)
    _rect(c, LAYER.metal3_label, xv["vrlo"] - M3_VRLO_W / 2, y_bot_pin,
          xv["vrlo"] + M3_VRLO_W / 2, y_bot_pin + 0.60)
    c.add_label("vrlo", position=(xv["vrlo"], _snap(y_bot_pin + 0.30)), layer=LAYER.metal3_label)

    # avdd_res M3 vertical: T_P1 (21.05) -> XR1 M2 (24.95)
    via(1, xv["avdd_res"], y_avdd_rails[1])
    via(2, xv["avdd_res"], y_avdd_rails[1])
    _rect(c, LAYER.metal3, xv["avdd_res"] - M3_W / 2, y_avdd_rails[1] - PAD / 2,
          xv["avdd_res"] + M3_W / 2, y_avdd_m2 + PAD / 2)

    # d1 M3 vertical: N2 (6.45) -> P0 (13.80)
    _rect(c, LAYER.metal3, xv["d1"] - M3_W / 2, TRK_Y["N2"]["d1"] - PAD / 2,
          xv["d1"] + M3_W / 2, TRK_Y["P0"]["d1"] + PAD / 2)

    # tap M3 vertical: P0 XM2 gate (16.75) -> XCT drop (22.25) -> resistor tap M2 (23.60)
    _rect(c, LAYER.metal3, xv["tap"] - M3_W / 2, yg_m2 - PAD / 2,
          xv["tap"] + M3_W / 2, y_tap_m2 + PAD / 2)

    # ts M3 vertical: P0 (14.50) -> P1 (19.25)
    _rect(c, LAYER.metal3, xv["ts"] - M3_W / 2, TRK_Y["P0"]["ts"] - PAD / 2,
          xv["ts"] + M3_W / 2, TRK_Y["P1"]["ts"] + PAD / 2)

    # g M3 vertical: N0/N1 XMS gate (2.85) -> N2 (7.15) -> P0 (15.20)
    _rect(c, LAYER.metal3, xv["g"] - M3_W / 2, y_xms_g - PAD / 2,
          xv["g"] + M3_W / 2, TRK_Y["P0"]["g"] + PAD / 2)

    # ib M3 vertical: bottom pin (-0.60) -> N3 XMBN gate (8.70)
    _rect(c, LAYER.metal3, xv["ib"] - M3_W / 2, y_bot_pin,
          xv["ib"] + M3_W / 2, yg_n3 + PAD / 2)
    _rect(c, LAYER.metal3_label, xv["ib"] - M3_W / 2, y_bot_pin,
          xv["ib"] + M3_W / 2, y_bot_pin + 0.60)
    c.add_label("ib", position=(xv["ib"], _snap(y_bot_pin + 0.30)), layer=LAYER.metal3_label)

    # pb M3 vertical: N3 (9.70) -> P1 (19.95)
    _rect(c, LAYER.metal3, xv["pb"] - M3_W / 2, yt_n3_pb - PAD / 2,
          xv["pb"] + M3_W / 2, TRK_Y["P1"]["pb"] + PAD / 2)

    # -----------------------------------------------------------------
    # 7. Supply Tap Rails, Implants, N-well, and M4 Power Straps (avss, avdd)
    # -----------------------------------------------------------------
    # NMOS avss tap rails (joined continuously on M1 to resistor right guard ring at x=50.50!)
    x_n_tap0, x_n_tap1 = 53.20, 75.80
    for yr in y_avss_rails:
        _rect(c, LAYER.metal1, x_gr_r0, yr - RAIL / 2, x_n_tap1 + 0.40, yr + RAIL / 2)
        tap_cuts += _draw_tap(c, LAYER.pplus, x_n_tap0, yr - TAP_W / 2, x_n_tap1, yr + TAP_W / 2)

    # PMOS avdd tap rails (extend to right M4 avdd strap at x=77.60!)
    x_avdd_m4 = 77.60
    x_p_tap0, x_p_tap1 = 53.20, 75.80
    for yr in y_avdd_rails:
        _rect(c, LAYER.metal1, x_p_tap0 - 0.50, yr - RAIL / 2, x_avdd_m4 + STRAP_W / 2, yr + RAIL / 2)
        tap_cuts += _draw_tap(c, LAYER.nplus, x_p_tap0, yr - TAP_W / 2, x_p_tap1, yr + TAP_W / 2)

    # Transistor implants (one merged box per facing pair)
    _rect(c, LAYER.nplus, geo["N0"]["x0"] - IMP_X, row_spec["N0"]["cy0"] - IMP_Y,
          geo["N0"]["x1"] + IMP_X, row_spec["N1"]["cy1"] + IMP_Y)
    _rect(c, LAYER.nplus, geo["N2"]["x0"] - IMP_X, row_spec["N2"]["cy0"] - IMP_Y,
          geo["N2"]["x1"] + IMP_X, row_spec["N3"]["cy1"] + IMP_Y)
    _rect(c, LAYER.pplus, geo["P0"]["x0"] - IMP_X, row_spec["P0"]["cy0"] - IMP_Y,
          max(geo["P0"]["x1"], geo["P1"]["x1"]) + IMP_X, row_spec["P1"]["cy1"] + IMP_Y)

    # Single continuous N-well covering P0, P1, T_P0, T_P1
    nw_x0 = _snap(x_p_tap0 - NW_ENC)                  # 52.70 (2.00 um clear of resistor right GR!)
    nw_x1 = _snap(x_p_tap1 + NW_ENC)                  # 76.30
    nw_y0 = _snap(y_avdd_rails[0] - TAP_W / 2 - NW_ENC)   # 12.00 (0.80 um clear of T_N2!)
    nw_y1 = _snap(y_avdd_rails[1] + TAP_W / 2 + NW_ENC)   # 21.75
    _rect(c, LAYER.nwell, nw_x0, nw_y0, nw_x1, nw_y1)

    # Left vertical M4 avss strap (x=[0.90..2.10], y=[-0.40..47.60], > 3.0 um clear of XCD M4!)
    x_avss_m4 = 1.50
    _rect(c, LAYER.metal4, x_avss_m4 - STRAP_W / 2, -0.40, x_avss_m4 + STRAP_W / 2, 47.60)
    # Tie left M4 avss strap down to resistor left guard ring (x=3.20) at bottom, middle, top!
    for y_tie in (0.20, 23.80, 47.40):
        via_stack_grid(x_avss_m4, y_tie, 1, 3, 2, 2)
        _rect(c, LAYER.metal1, x_avss_m4 - STRAP_W / 2, y_tie - 0.50, x_gr_l1, y_tie + 0.50)
    _rect(c, LAYER.metal4_label, x_avss_m4 - STRAP_W / 2, -0.40, x_avss_m4 + STRAP_W / 2, 47.60)
    c.add_label("avss", position=(x_avss_m4, 23.80), layer=LAYER.metal4_label)

    # Right vertical M4 avdd strap (x=[77.00..78.20], y=[-0.40..21.65], > 2.5 um below XCT M4!)
    _rect(c, LAYER.metal4, x_avdd_m4 - STRAP_W / 2, -0.40, x_avdd_m4 + STRAP_W / 2, 21.65)
    for yr in y_avdd_rails:
        via_stack_grid(x_avdd_m4, yr, 1, 3, 2, 2)
    _rect(c, LAYER.metal4_label, x_avdd_m4 - STRAP_W / 2, -0.40, x_avdd_m4 + STRAP_W / 2, 21.65)
    c.add_label("avdd", position=(x_avdd_m4, 16.50), layer=LAYER.metal4_label)

    # -----------------------------------------------------------------
    # 8. Two 5LM MIM Capacitors (XCD 41.5x41.5 um, XCT 22.4x22.4 um)
    # -----------------------------------------------------------------
    def draw_mim(fx0: float, fy0: float, s: float, arm_side: str = "west"):
        _rect(c, LYR_FUSET, fx0, fy0, fx0 + s, fy0 + s)
        _rect(c, LYR_CAPMK, fx0 - 0.20, fy0 - 0.20, fx0 + s + 0.20, fy0 + s + 0.20)
        _rect(c, LYR_MIMLMK, fx0, fy0, fx0 + s, fy0 + s)

        for vx, vy in _via_grid(fx0 + MIM_VENC, fy0 + MIM_VENC,
                                fx0 + s - MIM_VENC, fy0 + s - MIM_VENC,
                                0.0, 0.0, MIM_V4SP):
            _rect(c, LAYER.via4, vx, vy, vx + VIA, vy + VIA)
            cuts[4] += 1

        top_m5 = (fx0 + MIM_TOPM5, fy0 + MIM_TOPM5, fx0 + s - MIM_TOPM5, fy0 + s - MIM_TOPM5)
        _rect(c, LAYER.metal5, *top_m5)

        if arm_side == "east":
            ax0 = _snap(fx0 + s + MIM_VENC)
            ax1 = _snap(ax0 + VIA)
            plate_m4 = (fx0 - MIM_OV, fy0 - MIM_OV, ax1 + MIM_VENC, fy0 + s + MIM_OV)
        else:
            ax1 = _snap(fx0 - MIM_VENC)
            ax0 = _snap(ax1 - VIA)
            plate_m4 = (ax0 - MIM_OV, fy0 - MIM_OV, fx0 + s + MIM_OV, fy0 + s + MIM_OV)
            # Note: MIMTM.2 requires >= 0.40 M4 past Via4; using MIM_OV=0.60 gives 0.60 >= 0.40!

        _rect(c, LAYER.metal4, *plate_m4)
        ay0 = _snap(fy0 - MIM_OV + MIM_VENC)
        ay1 = _snap(fy0 + s + MIM_OV - MIM_VENC)
        for vx, vy in _via_grid(ax0, ay0, ax1, ay1, 0.0, 0.0, MIM_V4SP):
            _rect(c, LAYER.via4, vx, vy, vx + VIA, vy + VIA)
            cuts[4] += 1

        arm_m5 = (_snap(ax0 - M5_ENC), _snap(ay0 - M5_ENC),
                  _snap(ax1 + M5_ENC), _snap(ay1 + M5_ENC))
        _rect(c, LAYER.metal5, *arm_m5)
        return dict(top_m5=top_m5, arm_m5=arm_m5, plate_m4=plate_m4)

    # 8a. XCD (41.5 x 41.5 um, centered over 2-row resistor array, ZERO Via2/Via3 underneath!)
    #   FuseTop:  x=[6.20, 47.70], y=[3.05, 44.55]
    #   plate_m4: x=[4.94, 48.30], y=[2.45, 45.15] (avss)
    #   West arm (avss) -> M5 bridges to left avss M4 strap (x=1.50, gap 4.94-2.10 = 2.84 >> 1.20!)
    #   East top (vrlo) -> wide M5 trunk at y=4.20 to xv["vrlo"]=51.80 (gap 51.80-0.50-48.30 = 3.00 >> 1.20!)
    g_xcd = draw_mim(6.20, 3.05, XCD_SIDE, arm_side="west")
    for y_gnd in (10.00, 23.80, 37.60):
        _rect(c, LAYER.metal5, x_avss_m4 - STRAP_W / 2, y_gnd - 0.60,
              g_xcd["arm_m5"][2], y_gnd + 0.60)
        via_stack_grid(x_avss_m4, y_gnd, 4, 4, 2, 2)
    # XCD top plate (vrlo) -> east wide M5 bridge at y=4.20 -> 2x3 Via4->M4->Via3 stack onto vrlo M3!
    y_xcd_vrlo = 4.20
    _rect(c, LAYER.metal5, g_xcd["top_m5"][2] - 0.50, y_xcd_vrlo - 0.90,
          xv["vrlo"] + 0.60, y_xcd_vrlo + 0.90)
    via_stack_grid(xv["vrlo"], y_xcd_vrlo, 3, 4, 2, 3)

    # 8b. XCT (22.4 x 22.4 um, top-right ABOVE all active MOS, ZERO Via2/Via3 underneath!)
    #   FuseTop:  x=[55.40, 77.80], y=[24.80, 47.20]
    #   plate_m4: x=[54.14, 78.40], y=[24.20, 47.80] (avss)
    #   West arm (avss) -> M5 bridge at y=36.00 to right resistor guard ring (x=50.50,
    #     clear of XCD M4 by 50.50-0.50-48.30 = 1.70 >= 1.20 AND XCT M4 by 54.14-51.00 = 3.14 >= 1.20!)
    #   South top (tap) -> M5 bridge at x=56.80 down to y=22.25 (clear of XCT M4 by 24.20-22.75 = 1.45 >= 1.20!)
    g_xct = draw_mim(55.40, 24.80, XCT_SIDE, arm_side="west")
    x_xct_gnd, y_xct_gnd = 50.50, 36.00
    _rect(c, LAYER.metal5, x_xct_gnd - 0.60, y_xct_gnd - 0.60,
          g_xct["arm_m5"][2], y_xct_gnd + 0.60)
    via_stack_grid(x_xct_gnd, y_xct_gnd, 1, 4, 2, 2)
    y_xct_tap = 22.25
    _rect(c, LAYER.metal5, xv["tap"] - 0.60, y_xct_tap - 0.60,
          xv["tap"] + 0.60, g_xct["top_m5"][1] + 0.50)
    via_stack_grid(xv["tap"], y_xct_tap, 3, 4, 2, 2)

    # -----------------------------------------------------------------
    # 9. Internal Net Labels (r1..r47, r49..r54 intentionally unlabelled so
    #    KLayout LVS --combine merges 48 upper and 7 lower strips identically!)
    # -----------------------------------------------------------------
    c.add_label("tap", position=(xv["tap"], y_xct_tap), layer=LAYER.metal3_label)
    c.add_label("pb",  position=(xv["pb"],  15.00),     layer=LAYER.metal3_label)
    c.add_label("ts",  position=(xv["ts"],  17.00),     layer=LAYER.metal3_label)
    c.add_label("d1",  position=(xv["d1"],  10.00),     layer=LAYER.metal3_label)
    c.add_label("g",   position=(xv["g"],   11.00),     layer=LAYER.metal3_label)

    # -----------------------------------------------------------------
    # 10. PR Boundary & Shift Origin to (0, 0)
    # -----------------------------------------------------------------
    x_min, x_max = 0.00, 79.00
    y_min, y_max = -0.60, 48.20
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
    c.info["gate_heads"] = gate_heads
    c.info["gate_contacts"] = 2 * gate_heads
    c.info["sd_contacts"] = sd_contacts
    c.info["tap_contacts"] = tap_cuts
    c.info["centroid_err_um"] = centroid_err
    c.info["centroid_worst_um"] = max(max(abs(dx), abs(dy)) for dx, dy in centroid_err.values())
    return c


if __name__ == "__main__":
    import gf180mcu
    gf180mcu.PDK.activate()
    comp = vrlo_ref()
    print(f"Built {comp.name}: {comp.info['size_um']} um ({comp.info['area_um2']} um^2), "
          f"fingers {comp.info['fingers_real']}+{comp.info['fingers_dummy']}D, "
          f"resistors {comp.info['resistors_real']}+{comp.info['resistors_dummy']}D, "
          f"centroid_err={comp.info['centroid_err_um']}")
