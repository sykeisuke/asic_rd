"""bias_gen_s -- compact 2D common-centroid gdsfactory layout for gf180mcuD.

Circuit: .subckt bias_gen_s of mixed_signal/Analog_top/analog_top.spice
(NMOS-defined constant-gm beta multiplier, 9 ports: vdd vss icmp0 icmp1 icmp2
icmp3 iramp ivref ivrlo). Derived from analog_layout/bias_gen: XOB / ivref2
is gone, XOL (6 fingers) / ivrlo is added; only the PMOS array is re-planned.

Architecture (4 NMOS rows + 4 PMOS rows, true 2D common-centroid):
  - Every MOS has L = 0.90 um, finger W = 4.00 um (8 contacts per S/D column).
  - NMOS array (N0..N3, bottom half, y = 0..23.4 um):
      3 aligned diffusion segments per row:
        [D + 10x XMN2 + D] | [D + (XMN1, XOC0..3, XOR) + D] | [D + 10x XMN2 + D]
      Every matched NMOS (XMN1, XMN2, XOC0..3, XOR) has 0.000 um centroid error
      in BOTH X and Y. Output verticals icmp0..3 and iramp run on M3 to the
      bottom edge, each flanked on both sides by grounded vss M3 shields.
  - PMOS array (P0..P3, top half, y = 26.2..49.6 um, one continuous N-well):
      1 continuous 22-finger diffusion per row (zero internal breaks):
        P0/P3: 1D + (3 MP1, 3 MP2, 12 OV, 2 OL) + 1D
        P1/P2: 1D + (4 MP1, 4 MP2, 10 OV, 1 OL) + 2D (P2 = P1 mirrored)
      P3 is P0 mirrored in X and P2 is P1 mirrored in X (point symmetry), so
      every matched PMOS (XMP1, XMP2, XOV, XOL) has 0.000 um centroid error
      in BOTH X and Y. Outputs ivref and ivrlo run on M3 to the top edge,
      each flanked on both sides by vdd M3 shields.
  - Resistors (XR1..XR5, 1.00 x 10.730 um ppolyf_u, right column bottom):
      7 identical vertical strips [D0, XR1..XR5, D1] in one matched row,
      serpentine M1 links, surrounded by a continuous vss p-sub guard ring.
  - Startup (right column, aligned with N3 and P0):
      XSU4 + XSU5 (4-finger NMOS diffusion with end dummies) and
      XSB1..XSB4 (6-finger PMOS diode chain with end dummies, inside the N-well).
  - Decoupling MIM capacitors (cap_mim_2f0_m4m5_noshield, 22.360 x 22.360 um):
      XCN (vss bottom M4 / nb top FuseTop+M5) centered over the NMOS array so
      its grounded M4 bottom plate shields nb from all M3 signals underneath.
      XCP (vdd bottom M4 / pb top FuseTop+M5) centered over the PMOS array so
      its vdd M4 bottom plate shields pb from all M3 signals underneath.
      Both connect out on M5 past the 1.2 um MIMTM.1 keepout before dropping
      Via4 -> M4 -> Via3 -> M3 (zero Via3 inside FuseTop, MIMTM.10 clean).
  - Power straps: wide M4 vss and vdd straps on the left edge tied with 2x2
    via stacks to all horizontal M1 supply rails (3 vss rails, 3 vdd rails).
"""

from __future__ import annotations

import math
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


L_MOS = 0.90            # every MOS channel length
W_MOS = 4.00            # every MOS finger width
CON = 0.22              # CO.1 contact size
CON_PITCH = 0.47        # CO.2a 0.25 space
ENC = 0.07              # CO.3 / CO.4 poly / COMP enclosure of contact
SD = 0.52               # S/D between gates: CO.7 0.15 + 0.22 + 0.15
SD_END = 0.44           # end S/D: CO.7 0.15 + 0.22 + CO.4 0.07
COL = 0.34              # M1 S/D column width (avoids CO.6a < 0.34 EoL)
VIA = 0.26              # V1.1..V4.1 via cut size
VSP = 0.36              # via array spacing (passes V*.2b 4x4 rule too)
PAD = 0.38              # via1..via3 landing square (0.06 enc)
PAD_ISO = 0.40          # isolated M2..M4 pad (0.16 um2 > 0.1444 M*.3)
PAIR_P = 0.52           # centre pitch of the two cuts of a via pair (0.26 + V*.2a 0.26)
PAIR_L = 0.90           # via-pair landing length: 0.52 + 0.26 + 2 * 0.06
GC_P = 0.47             # pitch of the two contacts on a gate poly head (= CON_PITCH)
GC_M1 = 0.405           # half length of the Metal1 over the two gate contacts (0.06 past the contacts)
GC_SHIFT = 0.12         # gate-contact pair moved away from a foreign Metal1 column 0.71 um off
DROP_OFF = 0.70         # dummy-gate tie drop, centre from the diffusion end
HEAD = 0.36             # poly contact head: 0.22 + 2*0.07
ENDCAP = 0.24           # PL.4 >= 0.22
G0 = 0.50               # gate contact center from COMP edge
GATE_CH = 1.70          # COMP-to-COMP between facing rows (2*0.50 + 0.70)
TAP_W = 0.40            # substrate / well tap COMP height
TAP_GAP = 0.60          # transistor COMP edge to tap COMP edge
RAIL = 0.80             # M1 supply rail width over tap
IMP_X = 0.18            # NP.5b / PP.5b >= 0.16
IMP_Y = 0.30            # NP.5a / PP.5a >= 0.23 (covers 0.24 poly endcap)
NW_ENC = 0.50           # DF.4c >= 0.43
SEG_GAP = 1.40          # COMP-to-COMP between NMOS segments (holds M1 tie)
TRK_W = 0.38            # M2 over-diffusion signal track width (= PAD: zero notch M2.2a)
TRK_WIDE = 0.44         # M2 bus width for higher-current / core nets
M3_W = 0.38             # M3 vertical width
SHIELD_W = 0.30         # grounded M3 shield width
STRAP_W = 1.20          # M4 left power strap width

# ---- ppolyf_u resistor constants (pres.rb & sab.rb)
RES_W = 1.00            # r_width = 1u
RES_L = 10.730          # r_length = 10.7324u snapped to 5 nm grid (-0.022 %)
RES_SAB_OV = 0.30       # PRES.6 >= 0.28, SB.9 >= 0.22
RES_SAB_SP = 0.46       # SB.2 >= 0.42
RES_PITCH = RES_W + 2 * RES_SAB_OV + RES_SAB_SP   # 2.06 um
RES_CON_OFF = 0.35      # contact center from SAB edge: 0.35 - 0.11 = 0.24 >= 0.22 PRES.7
RES_POLY_EXT = 0.56     # poly2 beyond SAB: 0.35 + 0.11 + 0.10 >= 0.22 SB.10
RES_PP_OV = 0.34        # PRES.5 >= 0.30 pplus overlap of pres_poly
RES_GR_GAP = 1.00       # outer pres_poly to guard-ring COMP (>= 0.60 PRES.3; pplus gap >= 0.48 PP.2)

# ---- MIM option B (5LM: Metal4 / FuseTop / Via4 / Metal5, mim_b.rb)
MIM_SIDE = 22.360       # 22.3607u snapped to 5 nm grid (499.97 um2, -0.006 %)
MIM_OV = 0.60           # MIMTM.3 M4 bottom plate past FuseTop
MIM_VENC = 0.40         # MIMTM.4 FuseTop past Via4; MIMTM.2 M4 past Via4; MIMTM.5 FuseTop to arm Via4
MIM_V4SP = 0.50         # MIMTM.9 Via4 spacing on FuseTop
MIM_TOPM5 = 0.35        # top-plate M5 inset from FuseTop edge
MIM_KEEP = 1.20         # MIMTM.1 M4 bottom plate spacing to other M4
M5_W = 0.50             # >= 0.44 MT.1 (11K top metal)
M5_ENC = 0.12           # M5 enclosure of Via4 (0.26 + 2*0.12 = 0.50)

# Extra GDS layers not always present as attributes on gf180mcu.LAYER
LYR_FUSET = (75, 0)     # FuseTop
LYR_CAPMK = (117, 5)    # CAP_MK
LYR_MIMLMK = (117, 10)  # MIM_L_MK
LYR_RESMK = (110, 5)    # RES_MK
LYR_SAB = (49, 0)       # SAB
LYR_PR = (0, 0)         # PR_bndry

PORTS = ("vdd", "vss", "icmp0", "icmp1", "icmp2", "icmp3", "iramp", "ivref", "ivrlo")
PMOS_MATCHED = ("XMP1", "XMP2", "XOV", "XOL")
INTERNAL_NETS = ("nb", "pb", "ns", "sb1", "sb2", "sb3", "su")
DUM = "DUMMY"
REPORT: dict = {}       # filled by bias_gen_s(): pin table, rails, centroid errors


# =============================================================================
# 2D Common-Centroid Row Definitions
# =============================================================================

def _pairs_seq(rail: str, pair_list: list[tuple[str, str, str]], d_left: int = 2, d_right: int = 2,
               odd_left: tuple[str, str, str] | None = None,
               odd_right: tuple[str, str, str] | None = None) -> list:
    """Build one continuous diffusion sequence [net, (dev, gate), net, ...].

    Each pair (dev, gate, drain) emits: (dev, gate), drain, (dev, gate), rail.
    If odd_left=(dev, gate, drain) is given, the left end is:
        [drain, (DUM, rail), drain, (dev, gate), rail, ...]
    with `d_left - 1` extra rail dummies if d_left > 1 (typically d_left = 1).
    Symmetrically for odd_right.
    """
    seq = []
    if odd_left is not None:
        dev, g, d = odd_left
        seq = [d, (DUM, rail), d, (dev, g), rail]
    else:
        seq = [rail]
        for _ in range(d_left):
            seq += [(DUM, rail), rail]

    for dev, g, d in pair_list:
        seq += [(dev, g), d, (dev, g), rail]

    if odd_right is not None:
        dev, g, d = odd_right
        seq += [(dev, g), d, (DUM, rail), d]
    else:
        for _ in range(d_right):
            seq += [(DUM, rail), rail]
    return seq


def _mn2_seg(n_pairs: int = 5) -> dict:
    """10-finger XMN2 diffusion (5 pairs), 1 dummy on ns at each end (gate vss)."""
    seq = ["ns", (DUM, "vss"), "ns"]
    for _ in range(n_pairs):
        seq += [("XMN2", "nb"), "pb", ("XMN2", "nb"), "ns"]
    seq += [(DUM, "vss"), "ns"]
    return dict(L=L_MOS, W=W_MOS, seq=seq, role="mn2")


def _build_rows() -> dict:
    """Construct the 4 NMOS + 4 PMOS matched rows and the 2 startup segments."""
    # --- NMOS center vss-source pairs (6 pairs per row -> 12 fingers; N1/N2 add 1 odd XMN1 -> 13)
    N_DEV = {
        "MN1": ("XMN1", "nb", "nb"),
        "OC0": ("XOC0", "nb", "icmp0"),
        "OC1": ("XOC1", "nb", "icmp1"),
        "OC2": ("XOC2", "nb", "icmp2"),
        "OC3": ("XOC3", "nb", "icmp3"),
        "OR":  ("XOR",  "nb", "iramp"),
    }
    # Balanced across inner & outer positions AND exact 180-deg 2D common-centroid:
    #   N0 <-> N3 (exact X-flip), N1 <-> N2 (exact X-flip)
    n0_pairs = [N_DEV[k] for k in ("OC0", "OC2", "MN1", "OR", "OC3", "OC1")]
    n3_pairs = list(reversed(n0_pairs))
    n1_pairs = [N_DEV[k] for k in ("OC3", "OC1", "MN1", "OR", "OC0", "OC2")]
    n2_pairs = list(reversed(n1_pairs))

    n0_ctr = dict(L=L_MOS, W=W_MOS, role="ncore",
                  seq=_pairs_seq("vss", n0_pairs, d_left=2, d_right=2))
    n3_ctr = dict(L=L_MOS, W=W_MOS, role="ncore",
                  seq=_pairs_seq("vss", n3_pairs, d_left=2, d_right=2))
    # N1: 1 left dummy on nb + 1 odd XMN1 + 6 pairs + 2 right dummies on vss = 16 fingers
    n1_ctr = dict(L=L_MOS, W=W_MOS, role="ncore",
                  seq=_pairs_seq("vss", n1_pairs, d_left=1, d_right=2, odd_left=N_DEV["MN1"]))
    # N2: exact X-flip of N1: 2 left dummies on vss + 6 pairs + 1 odd XMN1 + 1 right dummy on nb = 16 fingers
    n2_ctr = dict(L=L_MOS, W=W_MOS, role="ncore",
                  seq=_pairs_seq("vss", n2_pairs, d_left=2, d_right=1, odd_right=N_DEV["MN1"]))

    # --- PMOS matched rows (22 fingers per row, ONE continuous diffusion, zero internal breaks)
    # Totals: XMP1 14, XMP2 14, XOV 44, XOL 6 = 78 real fingers + 10 dummies = 4 x 22.
    P_DEV = {
        "MP1": ("XMP1", "pb", "nb"),
        "MP2": ("XMP2", "pb", "pb"),
        "OV":  ("XOV",  "pb", "ivref"),
        "OL":  ("XOL",  "pb", "ivrlo"),
    }
    # P0: [nb D nb MP1 vdd] + 9 pairs (1 MP1, 1 MP2, 6 OV, 1 OL) + [vdd MP2 pb D pb] = 22 fingers
    #     (3 MP1, 3 MP2, 12 OV, 2 OL; XOL pair in the middle of the row)
    p0_pairs = [P_DEV[k] for k in (
        "OV", "MP2", "OV", "OV", "OL", "OV", "OV", "MP1", "OV",
    )]
    p3_pairs = list(reversed(p0_pairs))
    # P1: [ivrlo D ivrlo OL vdd] + 9 pairs (2 MP1, 2 MP2, 5 OV) + 2D = 22 fingers
    #     (4 MP1, 4 MP2, 10 OV, 1 OL)
    p1_pairs = [P_DEV[k] for k in (
        "OV", "MP1", "OV", "MP2", "OV", "MP1", "OV", "MP2", "OV",
    )]
    p2_pairs = list(reversed(p1_pairs))

    # P3 = P0 mirrored in X, P2 = P1 mirrored in X: point symmetry about the array centre.
    p0_seg = dict(L=L_MOS, W=W_MOS, role="pcore",
                  seq=_pairs_seq("vdd", p0_pairs, d_left=1, d_right=1,
                                 odd_left=P_DEV["MP1"], odd_right=P_DEV["MP2"]))
    p3_seg = dict(L=L_MOS, W=W_MOS, role="pcore",
                  seq=_pairs_seq("vdd", p3_pairs, d_left=1, d_right=1,
                                 odd_left=P_DEV["MP2"], odd_right=P_DEV["MP1"]))
    p1_seg = dict(L=L_MOS, W=W_MOS, role="pcore",
                  seq=_pairs_seq("vdd", p1_pairs, d_left=1, d_right=2,
                                 odd_left=P_DEV["OL"]))
    p2_seg = dict(L=L_MOS, W=W_MOS, role="pcore",
                  seq=_pairs_seq("vdd", p2_pairs, d_left=2, d_right=1,
                                 odd_right=P_DEV["OL"]))

    # --- Startup segments (outside matched core, with end dummies)
    su_n_seg = dict(L=L_MOS, W=W_MOS, role="su_n",
                    seq=["su", (DUM, "vss"), "su", ("XSU4", "nb"), "vss",
                         ("XSU5", "su"), "pb", (DUM, "vss"), "pb"])
    su_p_seg = dict(L=L_MOS, W=W_MOS, role="su_p",
                    seq=["vdd", (DUM, "vdd"), "vdd", ("XSB1", "sb1"), "sb1",
                         ("XSB2", "sb2"), "sb2", ("XSB3", "sb3"), "sb3",
                         ("XSB4", "su"), "su", (DUM, "vdd"), "su"])

    return {
        "N0": dict(kind="n", gates="up",   rail="vss", segs=[_mn2_seg(), n0_ctr, _mn2_seg()]),
        "N1": dict(kind="n", gates="down", rail="vss", segs=[_mn2_seg(), n1_ctr, _mn2_seg()]),
        "N2": dict(kind="n", gates="up",   rail="vss", segs=[_mn2_seg(), n2_ctr, _mn2_seg()]),
        "N3": dict(kind="n", gates="down", rail="vss", segs=[_mn2_seg(), n3_ctr, _mn2_seg(), su_n_seg]),
        "P0": dict(kind="p", gates="up",   rail="vdd", segs=[p0_seg, su_p_seg]),
        "P1": dict(kind="p", gates="down", rail="vdd", segs=[p1_seg]),
        "P2": dict(kind="p", gates="up",   rail="vdd", segs=[p2_seg]),
        "P3": dict(kind="p", gates="down", rail="vdd", segs=[p3_seg]),
    }


ROWS = _build_rows()

RESISTORS = [
    ("XRDUM0", "vss", "vss", "vss"),
    ("XR1",    "ns",  "r1",  "vss"),
    ("XR2",    "r1",  "r2",  "vss"),
    ("XR3",    "r2",  "r3",  "vss"),
    ("XR4",    "r3",  "r4",  "vss"),
    ("XR5",    "r4",  "vss", "vss"),
    ("XRDUM1", "vss", "vss", "vss"),
]

# Bottom plate (Metal4) = first net; Top plate (FuseTop/Metal5) = second net
# XCN puts vss on M4 bottom plate to shield nb (M5) from M3 signals beneath.
# XCP puts vdd on M4 bottom plate to shield pb (M5) from M3 signals beneath.
MIMS = [
    ("XCN", "vss", "nb", MIM_SIDE),
    ("XCP", "vdd", "pb", MIM_SIDE),
]


def _seg_width(seg: dict) -> float:
    n = len(seg["seq"]) // 2
    return round(2 * SD_END + n * seg["L"] + (n - 1) * SD, 4)


def _seg_geom(seg: dict, xs: float):
    L, seq = seg["L"], seg["seq"]
    n = len(seq) // 2
    gx = [xs + SD_END + i * (L + SD) for i in range(n)]
    xe = xs + _seg_width(seg)
    dx = [xs + ENC + CON / 2] + [g + L + SD / 2 for g in gx[:-1]] + [xe - ENC - CON / 2]
    return [_snap(v) for v in gx], [_snap(v) for v in dx], _snap(xe)


def fingers(rows=None):
    """Every drawn MOS finger: (row, device, gate, net_left, net_right, L, W)."""
    out = []
    for rname, row in (rows or ROWS).items():
        for seg in row["segs"]:
            seq = seg["seq"]
            for i in range(1, len(seq), 2):
                dev, g = seq[i]
                out.append((rname, dev, g, seq[i - 1], seq[i + 1], seg["L"], seg["W"]))
    return out


def dummies(rows=None):
    """Dummy MOS fingers: (d, g, s, b, model, L, W)."""
    rows = rows or ROWS
    out = []
    for rname, dev, g, nl, nr, L, W in fingers(rows):
        if dev == DUM:
            kind = rows[rname]["kind"]
            out.append((nl, g, nr, "vdd" if kind == "p" else "vss",
                        "pfet_03v3" if kind == "p" else "nfet_03v3", L, W))
    return out


# =============================================================================
# Primitive Drawing Helpers
# =============================================================================

def _draw_tap(c: gf.Component, implant, x0: float, y0: float, x1: float, y1: float) -> int:
    """Horizontal tap strip (COMP + implant + single row of contacts + M1)."""
    _rect(c, LAYER.comp, x0, y0, x1, y1)
    _rect(c, implant, x0 - 0.18, y0 - 0.18, x1 + 0.18, y1 + 0.18)
    yc = (y0 + y1) / 2
    n = int((x1 - x0 - 2 * ENC - CON) // CON_PITCH) + 1
    xc0 = (x0 + x1) / 2 - (n - 1) * CON_PITCH / 2
    for k in range(n):
        xc = xc0 + k * CON_PITCH
        _rect(c, LAYER.contact, xc - CON / 2, yc - CON / 2, xc + CON / 2, yc + CON / 2)
    return n


def _draw_vtap(c: gf.Component, implant, x0: float, y0: float, x1: float, y1: float) -> int:
    """Vertical tap strip (COMP + implant + single col of contacts + M1)."""
    _rect(c, LAYER.comp, x0, y0, x1, y1)
    _rect(c, implant, x0 - 0.18, y0 - 0.18, x1 + 0.18, y1 + 0.18)
    _rect(c, LAYER.metal1, x0, y0, x1, y1)
    xc = (x0 + x1) / 2
    n = int((y1 - y0 - 2 * ENC - CON) // CON_PITCH) + 1
    yc0 = (y0 + y1) / 2 - (n - 1) * CON_PITCH / 2
    for k in range(n):
        yc = yc0 + k * CON_PITCH
        _rect(c, LAYER.contact, xc - CON / 2, yc - CON / 2, xc + CON / 2, yc + CON / 2)
    return n


def _via_grid(x0: float, y0: float, x1: float, y1: float, encx: float, ency: float, space: float):
    w, h = x1 - x0 - 2 * encx, y1 - y0 - 2 * ency
    if w < VIA - 1e-9 or h < VIA - 1e-9:
        raise ValueError(f"no via fits in {(x0, y0, x1, y1)}")
    nx = int((w - VIA) / (VIA + space) + 1e-9) + 1
    ny = int((h - VIA) / (VIA + space) + 1e-9) + 1
    ox = x0 + (x1 - x0 - (nx * VIA + (nx - 1) * space)) / 2
    oy = y0 + (y1 - y0 - (ny * VIA + (ny - 1) * space)) / 2
    return [(_snap(ox + i * (VIA + space)), _snap(oy + j * (VIA + space)))
            for i in range(nx) for j in range(ny)]


# =============================================================================
# Main Cell Generator
# =============================================================================

@gf.cell
def bias_gen_s() -> gf.Component:
    """Compact 2D common-centroid layout of bias_gen_s (gf180mcuD, 5LM MIM-B)."""
    c = gf.Component()
    c.name = "bias_gen_s"
    pins = {}
    cuts = {1: 0, 2: 0, 3: 0, 4: 0}

    def via(lower: int, x: float, yy: float, o: str = "h", n2: int = 1):
        """Via1..Via3 connection, never one cut: two cuts PAIR_P apart along
        `o` ('h' = along x, 'v' = along y) centred at (x, yy), on a
        0.90 x 0.38 um landing in both metals (0.06 um enclosure). n2 = 2
        draws a second row (2 x 2 cuts, 0.90 x 0.90 um landing) towards +y."""
        lo, hi, cut = {
            1: (LAYER.metal1, LAYER.metal2, LAYER.via1),
            2: (LAYER.metal2, LAYER.metal3, LAYER.via2),
            3: (LAYER.metal3, LAYER.metal4, LAYER.via3),
        }[lower]
        h, d = VIA / 2, PAIR_P / 2
        for r in range(n2):
            for sgn in (-1, 1):
                cx, cy = (x + sgn * d, yy) if o == "h" else (x, yy + sgn * d)
                if n2 == 2:
                    cy = yy + r * PAIR_P
                _rect(c, cut, cx - h, cy - h, cx + h, cy + h)
                cuts[lower] += 1
        a, b = PAIR_L / 2, PAD / 2
        if o == "h":
            box = (x - a, yy - b, x + a, yy + b + (n2 - 1) * PAIR_P)
        else:
            box = (x - b, yy - a, x + b, yy + a)
        _rect(c, lo, *box)
        _rect(c, hi, *box)

    def via_stack_2x2(x: float, y: float, lo_lvl: int = 1, hi_lvl: int = 3):
        """2x2 via array from metal `lo_lvl` up to metal `hi_lvl+1` centered at (x, y)."""
        pitch = VIA + VSP  # 0.62 um
        half = pitch / 2 + VIA / 2 + 0.10  # 0.54 um -> 1.08 x 1.08 um metal pad
        for lvl in range(lo_lvl, hi_lvl + 1):
            lo, hi, cut = {
                1: (LAYER.metal1, LAYER.metal2, LAYER.via1),
                2: (LAYER.metal2, LAYER.metal3, LAYER.via2),
                3: (LAYER.metal3, LAYER.metal4, LAYER.via3),
                4: (LAYER.metal4, LAYER.metal5, LAYER.via4),
            }[lvl]
            _rect(c, lo, x - half, y - half, x + half, y + half)
            _rect(c, hi, x - half, y - half, x + half, y + half)
            for dx in (-pitch / 2, pitch / 2):
                for dy in (-pitch / 2, pitch / 2):
                    _rect(c, cut, x + dx - VIA / 2, y + dy - VIA / 2,
                          x + dx + VIA / 2, y + dy + VIA / 2)
                    cuts[lvl] += 1

    def via_pair_h(x: float, y: float, lo_lvl: int = 1, hi_lvl: int = 2):
        """2x1 horizontal via pair centered at (x, y); fits cleanly inside a 0.80 um M1 rail."""
        dx = (VIA + VSP) / 2   # 0.31 um
        hx = dx + VIA / 2 + 0.08
        hy = PAD / 2
        for lvl in range(lo_lvl, hi_lvl + 1):
            lo, hi, cut = {
                1: (LAYER.metal1, LAYER.metal2, LAYER.via1),
                2: (LAYER.metal2, LAYER.metal3, LAYER.via2),
                3: (LAYER.metal3, LAYER.metal4, LAYER.via3),
                4: (LAYER.metal4, LAYER.metal5, LAYER.via4),
            }[lvl]
            _rect(c, lo, x - hx, y - hy, x + hx, y + hy)
            _rect(c, hi, x - hx, y - hy, x + hx, y + hy)
            for sgn in (-1, 1):
                _rect(c, cut, x + sgn * dx - VIA / 2, y - VIA / 2,
                      x + sgn * dx + VIA / 2, y + VIA / 2)
                cuts[lvl] += 1

    # -----------------------------------------------------------------
    # 1. X coordinates of all transistor segments, resistors, and MIMs
    # -----------------------------------------------------------------
    x_arr = 5.20
    w_mn2 = _seg_width(ROWS["N0"]["segs"][0])       # 17.40 um
    w_nctr = _seg_width(ROWS["N0"]["segs"][1])      # 23.08 um
    w_pcore = _seg_width(ROWS["P0"]["segs"][0])     # 45.80 um

    x_mn2_l = x_arr                                 # 5.20
    x_nctr  = _snap(x_mn2_l + w_mn2 + SEG_GAP)      # 24.00
    x_mn2_r = _snap(x_nctr + w_nctr + SEG_GAP)      # 48.48
    x_narr_end = _snap(x_mn2_r + w_mn2)             # 65.88
    x_center = _snap((x_arr + x_narr_end) / 2)      # 35.54

    # Center PMOS array strictly on x_center (exact X alignment with NMOS)
    x_pcore = _snap(x_center - w_pcore / 2)         # 12.64
    x_pcore_end = _snap(x_pcore + w_pcore)          # 58.44

    # Right column: resistors + startup (clear of NMOS array + ns_R/pb_R + XCN east drop)
    x_col_r = _snap(x_narr_end + 4.40)              # 70.28
    # Startup NMOS & PMOS inside right column
    x_su_n = _snap(x_col_r + 1.80)                  # 72.08
    x_su_p = _snap(x_col_r + 1.80)                  # 72.08

    xs = {}
    for rn in ("N0", "N1", "N2", "N3"):
        xs[(rn, 0)] = x_mn2_l
        xs[(rn, 1)] = x_nctr
        xs[(rn, 2)] = x_mn2_r
    xs[("N3", 3)] = x_su_n
    for rn in ("P0", "P1", "P2", "P3"):
        xs[(rn, 0)] = x_pcore
    xs[("P0", 1)] = x_su_p

    geo = {}
    for rname, row in ROWS.items():
        for i, seg in enumerate(row["segs"]):
            gx, dx, xe = _seg_geom(seg, xs[(rname, i)])
            geo[(rname, i)] = dict(seg=seg, x0=xs[(rname, i)], x1=xe, gx=gx, dx=dx)

    # -----------------------------------------------------------------
    # 2. Y stack (NMOS array bottom, N-to-P channel, PMOS array top)
    # -----------------------------------------------------------------
    # Rail centers and COMP [cy0, cy1]
    y_vss = [0.40, 11.70, 23.00]
    y_vdd = [26.60, 37.90, 49.20]

    # Row geometry: (cy0, cy1, y_gate, y_rail, sg) where sg=+1 means gates UP
    row_y = {
        "N0": dict(cy0=1.20,  cy1=5.20,  yg=5.70,  yr=y_vss[0], sg=+1),
        "N1": dict(cy0=6.90,  cy1=10.90, yg=6.40,  yr=y_vss[1], sg=-1),
        "N2": dict(cy0=12.50, cy1=16.50, yg=17.00, yr=y_vss[1], sg=+1),
        "N3": dict(cy0=18.20, cy1=22.20, yg=17.70, yr=y_vss[2], sg=-1),
        "P0": dict(cy0=27.40, cy1=31.40, yg=31.90, yr=y_vdd[0], sg=+1),
        "P1": dict(cy0=33.10, cy1=37.10, yg=32.60, yr=y_vdd[1], sg=-1),
        "P2": dict(cy0=38.70, cy1=42.70, yg=43.20, yr=y_vdd[1], sg=+1),
        "P3": dict(cy0=44.40, cy1=48.40, yg=43.90, yr=y_vdd[2], sg=-1),
    }

    # Verify exact 2D common-centroid for EVERY matched MOS device!
    pos_x, pos_y = defaultdict(list), defaultdict(list)
    for (rname, i), g in geo.items():
        seg = g["seg"]
        if seg["role"] in ("su_n", "su_p"):
            continue
        yc = (row_y[rname]["cy0"] + row_y[rname]["cy1"]) / 2
        for x, (dev, _gn) in zip(g["gx"], seg["seq"][1::2]):
            if dev != DUM:
                pos_x[dev].append(x + seg["L"] / 2)
                pos_y[dev].append(yc)

    n_yc_ref = (row_y["N0"]["cy0"] + row_y["N3"]["cy1"]) / 2   # 11.70
    p_yc_ref = (row_y["P0"]["cy0"] + row_y["P3"]["cy1"]) / 2   # 37.90
    centroid_err = {}
    for dev in sorted(pos_x):
        xc_d = sum(pos_x[dev]) / len(pos_x[dev])
        yc_d = sum(pos_y[dev]) / len(pos_y[dev])
        yref = p_yc_ref if dev in PMOS_MATCHED else n_yc_ref
        centroid_err[dev] = (round(xc_d - x_center, 4), round(yc_d - yref, 4))
        assert abs(xc_d - x_center) < 1e-3, f"{dev} X centroid error {xc_d - x_center}"
        assert abs(yc_d - yref) < 1e-3, f"{dev} Y centroid error {yc_d - yref}"

    # -----------------------------------------------------------------
    # 3. Over-diffusion M2 track Y offsets (5 slots inside W = 4.00 um)
    # -----------------------------------------------------------------
    # Slots at cy0 + [0.55, 1.25, 1.95, 2.65, 3.35] (pitch 0.70, clear >= 0.32 M2.2a)
    SLOTS = [0.55, 1.25, 1.95, 2.65, 3.35]
    # Center NMOS segment (XOC0..3, XOR; nb drains go straight on M1 to nb gate strap)
    NCORE_TRK = {"icmp0": SLOTS[0], "icmp1": SLOTS[1], "icmp2": SLOTS[2],
                 "icmp3": SLOTS[3], "iramp": SLOTS[4]}
    # XMN2 segments (Left & Right): only ns and pb -> wide separation (2.10 um!)
    MN2_TRK = {"ns": SLOTS[1], "pb": SLOTS[3]}
    # PMOS rows: only nb, ivref, ivrlo (pb drains go straight on M1 to pb gate strap)
    # Generous 1.40 um pitch for ultra-low inter-wire capacitance!
    PCORE_TRK = {"ivref": SLOTS[0], "nb": SLOTS[2], "ivrlo": SLOTS[4]}

    # -----------------------------------------------------------------
    # 4. Draw transistor diffusions, contacts, M1 S/D cols, poly gates
    # -----------------------------------------------------------------
    ncon = int((W_MOS - 2 * ENC - CON) // CON_PITCH) + 1  # 8 contacts/col
    # Record over-diffusion M2 contact X positions per (row, seg_idx, net)
    trk_xs = defaultdict(list)
    gate_xs = defaultdict(list)       # (rname, seg_idx, gate_net) -> [xc]
    tie_l_xs = defaultdict(list)      # (rname, seg_idx) -> [xc of left dummies]
    tie_r_xs = defaultdict(list)      # (rname, seg_idx) -> [xc of right dummies]
    gate_cons = [0]

    for (rname, i), g in geo.items():
        seg, row = g["seg"], ROWS[rname]
        role = seg["role"]
        L, W = seg["L"], seg["W"]
        ry = row_y[rname]
        cy0, cy1, yg, yr, sg = ry["cy0"], ry["cy1"], ry["yg"], ry["yr"], ry["sg"]
        rail = row["rail"]

        # Diffusion (COMP)
        _rect(c, LAYER.comp, g["x0"], cy0, g["x1"], cy1)

        # Contacts & M1 S/D columns
        yc0 = (cy0 + cy1) / 2 - (ncon - 1) * CON_PITCH / 2
        c_lo = yc0 - CON / 2 - 0.06
        c_hi = yc0 + (ncon - 1) * CON_PITCH + CON / 2 + 0.06
        nd = len(g["dx"])
        seq_nets = seg["seq"][0::2]
        seq_fings = seg["seq"][1::2]

        # Identify whether outer left/right columns are odd-end dummy drains
        odd_left_dummy = (role in ("ncore", "pcore") and seq_nets[0] != rail)
        odd_right_dummy = (role in ("ncore", "pcore") and seq_nets[-1] != rail)
        to_gate = {}                  # S/D columns whose Metal1 runs to the gate strap: j -> net

        for j, (x, net) in enumerate(zip(g["dx"], seq_nets)):
            for k in range(ncon):
                yc = yc0 + k * CON_PITCH
                _rect(c, LAYER.contact, x - CON / 2, yc - CON / 2, x + CON / 2, yc + CON / 2)

            lo, hi = c_lo, c_hi
            if net == rail:
                # Connect straight into the row's M1 supply rail
                if sg > 0:
                    lo = min(lo, yr)
                else:
                    hi = max(hi, yr)
            elif role == "ncore" and net == "nb":
                # XMN1 drain = nb: connect straight on M1 to nb gate strap (except j=0/nd-1 behind dummy gate!)
                if not ((j == 0 and odd_left_dummy) or (j == nd - 1 and odd_right_dummy)):
                    to_gate[j] = net
                    if sg > 0:
                        hi = max(hi, yg + PAD / 2)
                    else:
                        lo = min(lo, yg - PAD / 2)
            elif role == "pcore" and net == "pb":
                # XMP2 drain = pb: connect straight on M1 to pb gate strap (except j=0/nd-1 behind dummy gate!)
                if not ((j == 0 and odd_left_dummy) or (j == nd - 1 and odd_right_dummy)):
                    to_gate[j] = net
                    if sg > 0:
                        hi = max(hi, yg + PAD / 2)
                    else:
                        lo = min(lo, yg - PAD / 2)
            elif role == "ncore" and net in NCORE_TRK:
                yt = _snap(cy0 + NCORE_TRK[net])
                via(1, x, yt)
                trk_xs[(rname, i, net)].append(x)
            elif role == "mn2" and net in MN2_TRK:
                yt = _snap(cy0 + MN2_TRK[net])
                via(1, x, yt)
                trk_xs[(rname, i, net)].append(x)
            elif role == "pcore" and net in PCORE_TRK:
                yt = _snap(cy0 + PCORE_TRK[net])
                via(1, x, yt)
                trk_xs[(rname, i, net)].append(x)
            elif role == "su_p":
                # XSB1..XSB4 diode chain: sb1, sb2, sb3, su tie to their own gate at yg
                # (except j == nd-1 behind right dummy, bridged on M2)
                if j != nd - 1 and net in ("sb1", "sb2", "sb3", "su"):
                    to_gate[j] = net
                    hi = max(hi, yg + PAD / 2)
            elif role == "su_n":
                # XSU4 (D=su), XSU5 (D=pb): handled below via M2 bridges/taps
                pass

            _rect(c, LAYER.metal1, x - COL / 2, lo, x + COL / 2, hi)

        # Tiny local M2 bridges for outer dummy S/D columns that match j=1 or j=nd-2
        if odd_left_dummy and seq_nets[0] == seq_nets[1]:
            # Bridge j=0 to j=1 on M2 at a clear Y slot
            net = seq_nets[0]
            if role == "ncore":
                yt = _snap(cy0 + SLOTS[2])     # slot 2: the icmp2 track starts at x 31.55, clear of j=0..1
                via(1, g["dx"][0], yt)
                via(1, g["dx"][1], yt)
                _rect(c, LAYER.metal2, g["dx"][0] - PAD / 2, yt - TRK_W / 2,
                      g["dx"][1] + PAD / 2, yt + TRK_W / 2)
            elif role == "pcore" and net == "pb":
                yt = _snap(cy0 + SLOTS[1])     # clear of ivref(0), nb(2), ivrlo(4)
                via(1, g["dx"][0], yt)
                via(1, g["dx"][1], yt)
                _rect(c, LAYER.metal2, g["dx"][0] - PAD / 2, yt - TRK_W / 2,
                      g["dx"][1] + PAD / 2, yt + TRK_W / 2)
        if odd_right_dummy and seq_nets[-1] == seq_nets[-2]:
            net = seq_nets[-1]
            if role == "ncore":
                yt = _snap(cy0 + SLOTS[2])
                via(1, g["dx"][-2], yt)
                via(1, g["dx"][-1], yt)
                _rect(c, LAYER.metal2, g["dx"][-2] - PAD / 2, yt - TRK_W / 2,
                      g["dx"][-1] + PAD / 2, yt + TRK_W / 2)
            elif role == "pcore" and net == "pb":
                yt = _snap(cy0 + SLOTS[1])
                via(1, g["dx"][-2], yt)
                via(1, g["dx"][-1], yt)
                _rect(c, LAYER.metal2, g["dx"][-2] - PAD / 2, yt - TRK_W / 2,
                      g["dx"][-1] + PAD / 2, yt + TRK_W / 2)

        # Poly2 gates + gate contacts at yg
        nf = len(seq_fings)
        for k, (x, (dev, gnet)) in enumerate(zip(g["gx"], seq_fings)):
            xc = _snap(x + L / 2)
            pe = cy0 - ENDCAP if sg > 0 else cy1 + ENDCAP
            _rect(c, LAYER.poly2, x, min(pe, yg), x + L, max(pe, yg))
            hw = max(L, HEAD) / 2
            # Two contacts on every gate head. They sit centred on the gate, except
            # where a neighbouring S/D column of another net runs on Metal1 to its
            # own gate strap (0.71 um off): there the pair moves GC_SHIFT away.
            # Only dummy and start-up gates are in that case, no matched finger.
            gm1 = rail if dev == DUM else gnet
            sh = 0.0
            if k in to_gate and to_gate[k] != gm1:
                sh = GC_SHIFT
            elif (k + 1) in to_gate and to_gate[k + 1] != gm1:
                sh = -GC_SHIFT
            assert sh == 0.0 or dev == DUM or role in ("su_n", "su_p"), (rname, dev)
            xg = _snap(xc + sh)
            he = GC_P / 2 + CON / 2 + ENC                 # poly past the outer contact edge
            _rect(c, LAYER.poly2, min(xc - hw, xg - he), yg - HEAD / 2,
                  max(xc + hw, xg + he), yg + HEAD / 2)
            for sgn in (-1, 1):
                xq = xg + sgn * GC_P / 2
                _rect(c, LAYER.contact, xq - CON / 2, yg - CON / 2, xq + CON / 2, yg + CON / 2)
            _rect(c, LAYER.metal1, xg - GC_M1, yg - PAD / 2, xg + GC_M1, yg + PAD / 2)
            gate_cons[0] += 2
            if dev == DUM:
                if k < nf / 2:
                    tie_l_xs[(rname, i)].append(xc)
                else:
                    tie_r_xs[(rname, i)].append(xc)
            else:
                gate_xs[(rname, i, gnet)].append(xc)

        # Active gate M1 straps (for matched rows; startup handled cleanly below)
        if role in ("mn2", "ncore", "pcore"):
            gnet = "nb" if row["kind"] == "n" else "pb"
            gxs = gate_xs[(rname, i, gnet)]
            # Also cover any XMN1 (nb) or XMP2 (pb) direct-connected M1 drain cols
            dxs_direct = [
                x for j, (x, net) in enumerate(zip(g["dx"], seq_nets))
                if net == gnet and not ((j == 0 and odd_left_dummy) or (j == nd - 1 and odd_right_dummy))
            ]
            all_x = gxs + dxs_direct
            _rect(c, LAYER.metal1, min(all_x) - PAD / 2, yg - PAD / 2,
                  max(all_x) + PAD / 2, yg + PAD / 2)

        # Dummy gate M1 ties (tie_l / tie_r -> vertical M1 drop in segment gap to row supply rail)
        if role in ("mn2", "ncore", "pcore", "su_n", "su_p"):
            if tie_l_xs[(rname, i)]:
                # Tie left dummies to a vertical M1 drop at x_drop_l
                if role == "ncore":
                    x_drop = _snap((x_mn2_l + w_mn2 + x_nctr) / 2)
                elif role == "mn2" and i == 2:
                    x_drop = _snap((x_nctr + w_nctr + x_mn2_r) / 2)
                else:
                    x_drop = _snap(g["x0"] - DROP_OFF)
                _rect(c, LAYER.metal1, x_drop - COL / 2, yg - PAD / 2,
                      max(tie_l_xs[(rname, i)]) + PAD / 2, yg + PAD / 2)
                _rect(c, LAYER.metal1, x_drop - COL / 2, min(yr, yg),
                      x_drop + COL / 2, max(yr, yg))
            if tie_r_xs[(rname, i)]:
                if role == "mn2" and i == 0:
                    x_drop = _snap((x_mn2_l + w_mn2 + x_nctr) / 2)
                elif role == "ncore":
                    x_drop = _snap((x_nctr + w_nctr + x_mn2_r) / 2)
                else:
                    x_drop = _snap(g["x1"] + DROP_OFF)
                _rect(c, LAYER.metal1, min(tie_r_xs[(rname, i)]) - PAD / 2, yg - PAD / 2,
                      x_drop + COL / 2, yg + PAD / 2)
                _rect(c, LAYER.metal1, x_drop - COL / 2, min(yr, yg),
                      x_drop + COL / 2, max(yr, yg))

    # -----------------------------------------------------------------
    # 5. Startup local connections (XSU4/XSU5 on N3, XSB1..XSB4 on P0)
    # -----------------------------------------------------------------
    # Startup PMOS (P0, seg 1):
    #   seq = [vdd, D, vdd, XSB1(sb1), sb1, XSB2(sb2), sb2, XSB3(sb3), sb3, XSB4(su), su, D, su]
    #   dx indices: 0=vdd, 1=vdd, 2=sb1, 3=sb2, 4=sb3, 5=su, 6=su
    #   gx indices: 0=D, 1=XSB1(sb1), 2=XSB2(sb2), 3=XSB3(sb3), 4=XSB4(su), 5=D
    g_sup = geo[("P0", 1)]
    yg_sup = row_y["P0"]["yg"]
    cy0_sup = row_y["P0"]["cy0"]
    for idx_f, idx_d in ((1, 2), (2, 3), (3, 4), (4, 5)):
        xg_f = _snap(g_sup["gx"][idx_f] + L_MOS / 2)
        xd_f = g_sup["dx"][idx_d]
        _rect(c, LAYER.metal1, min(xg_f, xd_f) - PAD / 2, yg_sup - PAD / 2,
              max(xg_f, xd_f) + PAD / 2, yg_sup + PAD / 2)
    # Bridge right dummy drain (dx[6] = su) to dx[5] = su on M2
    yt_sup_su = _snap(cy0_sup + SLOTS[1])
    via(1, g_sup["dx"][5], yt_sup_su)
    via(1, g_sup["dx"][6], yt_sup_su)
    _rect(c, LAYER.metal2, g_sup["dx"][5] - PAD / 2, yt_sup_su - TRK_W / 2,
          g_sup["dx"][6] + PAD / 2, yt_sup_su + TRK_W / 2)

    # Startup NMOS (N3, seg 3):
    #   seq = [su, D, su, XSU4(nb), vss, XSU5(su), pb, D, pb]
    #   dx indices: 0=su, 1=su, 2=vss, 3=pb, 4=pb
    #   gx indices: 0=D, 1=XSU4(nb), 2=XSU5(su), 3=D
    g_sun = geo[("N3", 3)]
    yg_sun = row_y["N3"]["yg"]
    cy0_sun = row_y["N3"]["cy0"]
    xg_su4 = _snap(g_sun["gx"][1] + L_MOS / 2)   # nb gate
    xg_su5 = _snap(g_sun["gx"][2] + L_MOS / 2)   # su gate
    # M1 pad on XSU4 gate (nb) and XSU5 gate (su)
    _rect(c, LAYER.metal1, xg_su4 - PAD / 2, yg_sun - PAD / 2, xg_su4 + PAD / 2, yg_sun + PAD / 2)
    _rect(c, LAYER.metal1, xg_su5 - PAD / 2, yg_sun - PAD / 2, xg_su5 + PAD / 2, yg_sun + PAD / 2)
    # Bridge su: dx[0] and dx[1] on M2 at SLOTS[1], and run su up to XSB4 (P0) on M3 at x_su_bus
    yt_sun_su = _snap(cy0_sun + SLOTS[1])
    via(1, g_sun["dx"][0], yt_sun_su)
    via(1, g_sun["dx"][1], yt_sun_su)
    # Connect XSU5 gate (su) at (xg_su5, yg_sun) -> M2 -> vertical M3 to yt_sun_su
    via(1, xg_su5, yg_sun)
    x_su_m3 = _snap(g_sun["dx"][1] + 0.70)        # between dx[1] and dx[2], clear of nb/pb
    # Make sure x_su_m3 aligns cleanly to xg_su5 or jogs on M2
    _rect(c, LAYER.metal2, min(g_sun["dx"][0], xg_su5) - PAD / 2, yt_sun_su - TRK_W / 2,
          max(g_sun["dx"][1], xg_su5) + PAD / 2, yt_sun_su + TRK_W / 2)
    # M3 vertical for `su` from XSU5 gate (yg_sun) through yt_sun_su up to XSB4 drain (yt_sup_su)
    via(2, xg_su5, yg_sun)
    via(2, xg_su5, yt_sun_su)
    # Extend XSB4's M2 su bridge left to xg_su5 so M3 lands cleanly on M2!
    _rect(c, LAYER.metal2, min(xg_su5, g_sup["dx"][5]) - PAD / 2, yt_sup_su - TRK_W / 2,
          max(xg_su5, g_sup["dx"][6]) + PAD / 2, yt_sup_su + TRK_W / 2)
    via(2, xg_su5, yt_sup_su)
    _rect(c, LAYER.metal3, xg_su5 - M3_W / 2, yg_sun - PAD / 2,
          xg_su5 + M3_W / 2, yt_sup_su + PAD / 2)

    # Bridge pb on Startup NMOS: dx[3] and dx[4] on M2 at SLOTS[3]
    yt_sun_pb = _snap(cy0_sun + SLOTS[3])
    via(1, g_sun["dx"][3], yt_sun_pb)
    via(1, g_sun["dx"][4], yt_sun_pb)
    _rect(c, LAYER.metal2, g_sun["dx"][3] - PAD / 2, yt_sun_pb - TRK_W / 2,
          g_sun["dx"][4] + PAD / 2, yt_sun_pb + TRK_W / 2)

    # -----------------------------------------------------------------
    # 6. Matched 7-strip ppolyf_u Resistor Array (D0, XR1..XR5, D1)
    # -----------------------------------------------------------------
    # Placed in right column bottom, y_body = [2.20, 12.930]
    y_res0 = 2.20
    y_res1 = _snap(y_res0 + RES_L)                 # 12.930
    x_res_c0 = _snap(x_col_r + 1.90)               # center of strip 0 (D0)
    res_cx = [_snap(x_res_c0 + k * RES_PITCH) for k in range(len(RESISTORS))]
    x_res_min = res_cx[0] - RES_W / 2
    x_res_max = res_cx[-1] + RES_W / 2
    y_poly0 = _snap(y_res0 - RES_POLY_EXT)
    y_poly1 = _snap(y_res1 + RES_POLY_EXT)

    # Guard ring around resistor array (continuous vss substrate tap)
    gr_in_x0 = _snap(x_res_min - RES_GR_GAP)       # >= 0.60 PRES.3, >= 0.48 PP.2
    gr_in_x1 = _snap(x_res_max + RES_GR_GAP)
    gr_in_y0 = _snap(y_poly0 - RES_GR_GAP)
    gr_in_y1 = _snap(y_poly1 + RES_GR_GAP)
    # Guard ring COMP outer edges (width TAP_W = 0.40)
    gr_x0, gr_x1 = _snap(gr_in_x0 - TAP_W), _snap(gr_in_x1 + TAP_W)
    gr_y0, gr_y1 = _snap(gr_in_y0 - TAP_W), _snap(gr_in_y1 + TAP_W)

    # Single merged pplus over all 7 resistor strips
    _rect(c, LAYER.pplus, x_res_min - RES_PP_OV, y_poly0 - RES_PP_OV,
          x_res_max + RES_PP_OV, y_poly1 + RES_PP_OV)

    yc_bot = _snap(y_res0 - RES_CON_OFF)
    yc_top = _snap(y_res1 + RES_CON_OFF)

    for k, (rname, na, nb_, _blk) in enumerate(RESISTORS):
        xc = res_cx[k]
        # Poly2 strip
        _rect(c, LAYER.poly2, xc - RES_W / 2, y_poly0, xc + RES_W / 2, y_poly1)
        # SAB strip (exact length RES_L, width RES_W + 2*RES_SAB_OV)
        _rect(c, LYR_SAB, xc - RES_W / 2 - RES_SAB_OV, y_res0,
              xc + RES_W / 2 + RES_SAB_OV, y_res1)
        # RES_MK (exact coincide with poly2 x SAB)
        _rect(c, LYR_RESMK, xc - RES_W / 2, y_res0, xc + RES_W / 2, y_res1)
        # 2 contacts at top and bottom poly heads + M1 head pad
        for yc in (yc_bot, yc_top):
            for dx in (-CON_PITCH / 2, CON_PITCH / 2):
                _rect(c, LAYER.contact, xc + dx - CON / 2, yc - CON / 2,
                      xc + dx + CON / 2, yc + CON / 2)
            _rect(c, LAYER.metal1, xc - 0.44, yc - 0.18, xc + 0.44, yc + 0.18)

    # Resistor guard ring (4 COMP bars + pplus + M1 + contacts -> vss)
    # Keep vertical bar contacts strictly inside [gr_in_y0, gr_in_y1] so corner
    # contacts never overlap the horizontal bars' contacts (CO.1).
    _draw_tap(c, LAYER.pplus, gr_x0, gr_y0, gr_x1, gr_in_y0)          # bottom bar
    _draw_tap(c, LAYER.pplus, gr_x0, gr_in_y1, gr_x1, gr_y1)          # top bar
    for vx0, vx1 in ((gr_x0, gr_in_x0), (gr_in_x1, gr_x1)):
        _rect(c, LAYER.comp, vx0, gr_y0, vx1, gr_y1)
        _rect(c, LAYER.pplus, vx0 - 0.18, gr_y0 - 0.18, vx1 + 0.18, gr_y1 + 0.18)
        _rect(c, LAYER.metal1, vx0, gr_y0, vx1, gr_y1)
        xc_v = (vx0 + vx1) / 2
        nv = int((gr_in_y1 - gr_in_y0 - 2 * ENC - CON) // CON_PITCH) + 1
        yc0_v = (gr_in_y0 + gr_in_y1) / 2 - (nv - 1) * CON_PITCH / 2
        for kv in range(nv):
            yc_v = yc0_v + kv * CON_PITCH
            _rect(c, LAYER.contact, xc_v - CON / 2, yc_v - CON / 2,
                  xc_v + CON / 2, yc_v + CON / 2)
    _rect(c, LAYER.metal1, gr_x0, gr_y0, gr_x1, gr_in_y0)
    _rect(c, LAYER.metal1, gr_x0, gr_in_y1, gr_x1, gr_y1)

    # Serpentine M1 links for resistors:
    #   D0 (k=0): bot & top -> vss guard ring
    #   XR1 (k=1): top = ns, bot = r1
    #   XR2 (k=2): bot = r1, top = r2
    #   XR3 (k=3): top = r2, bot = r3
    #   XR4 (k=4): bot = r3, top = r4
    #   XR5 (k=5): top = r4, bot = vss guard ring
    #   D1 (k=6): bot & top -> vss guard ring
    # Dummy ties to guard ring
    for k in (0, 6):
        _rect(c, LAYER.metal1, res_cx[k] - 0.20, gr_y0, res_cx[k] + 0.20, yc_bot + 0.18)
        _rect(c, LAYER.metal1, res_cx[k] - 0.20, yc_top - 0.18, res_cx[k] + 0.20, gr_y1)
    # XR5 bottom -> vss guard ring
    _rect(c, LAYER.metal1, res_cx[5] - 0.20, gr_y0, res_cx[5] + 0.20, yc_bot + 0.18)
    # Serpentine r1 (k=1..2 bot), r2 (k=2..3 top), r3 (k=3..4 bot), r4 (k=4..5 top)
    _rect(c, LAYER.metal1, res_cx[1] - 0.44, yc_bot - 0.18, res_cx[2] + 0.44, yc_bot + 0.18)
    _rect(c, LAYER.metal1, res_cx[2] - 0.44, yc_top - 0.18, res_cx[3] + 0.44, yc_top + 0.18)
    _rect(c, LAYER.metal1, res_cx[3] - 0.44, yc_bot - 0.18, res_cx[4] + 0.44, yc_bot + 0.18)
    _rect(c, LAYER.metal1, res_cx[4] - 0.44, yc_top - 0.18, res_cx[5] + 0.44, yc_top + 0.18)

    # -----------------------------------------------------------------
    # 7. Vertical M3 Routing Bus Positions & Over-diffusion M2 Tracks
    # -----------------------------------------------------------------
    # gf180mcuD KLayout LVS defines `via2_n_cap = via2.not(fusetop)` even in
    # Option B (5LM), so NO Via2 or Via3 may sit under either FuseTop:
    #   XCN FuseTop (NMOS y=[0.52..22.88]):  x = [41.20, 63.56]
    #   XCP FuseTop (PMOS y=[26.72..49.08]): x = [24.36, 46.72]
    # Every Via2/Via3 below is strictly outside its half's FuseTop!
    xv = {
        # Left XMN2 verticals (< 41.20)
        "ns_L":   6.60,
        "pb_L":   8.20,
        # Second, independent verticals of the mirror lines (cut redundancy):
        # every ns / pb track of the left XMN2 segment reaches Metal3 twice
        "pb_L2":  19.60,
        "ns_L2":  20.80,
        "nb2":    22.00,       # second nb vertical, full height like "nb"
        "pb_P2":  48.00,       # second pb vertical of the PMOS gate bars (> 46.72 + pair)
        "pb_R2":  67.20,       # right XMN2 segment, east of pb_R / ns_R
        "ns_R2":  68.40,
        # PMOS left-side verticals (< 24.36)
        "ivref":  14.20,
        "nb":     18.20,
        # Center NMOS output verticals (x=[25.00..39.00] < 41.20, 1.40 um pitch + vss shields!)
        "icmp0":  26.40,
        "icmp1":  29.20,
        "icmp2":  32.00,
        "icmp3":  34.80,
        "iramp":  37.60,
        # PMOS right-side verticals (> 46.72)
        "pb_P":   50.40,       # ties P0..P3 pb gate straps + XCP top plate -> y_bridge_pb
        "ivrlo":  56.20,
        # NMOS Right XMN2 verticals (> 63.56, clear of XCN FuseTop [41.20..63.56]!)
        "pb_R":   64.80,       # ties Right XMN2 pb -> y_bridge_pb
        "ns_R":   66.00,       # ties Right XMN2 ns -> y_bridge_ns + XR1 top!
    }
    SHIELD_X = [25.00, 27.80, 30.60, 33.40, 36.20, 39.00]

    # N-to-P horizontal M2 bridge channel (between y_vss[2]=23.00 and y_vdd[0]=26.60):
    # rails occupy [22.60..23.40] and [26.20..27.00], leaving [23.40..26.20] = 2.80 um free!
    y_bridge_ns = 24.10
    y_bridge_pb = 25.30

    # --- Draw over-diffusion M2 horizontal tracks and connect to M3 verticals ---
    # 7a. NMOS Left & Right XMN2 tracks (ns, pb)
    for rn in ("N0", "N1", "N2", "N3"):
        cy0 = row_y[rn]["cy0"]
        for seg_i, suf in ((0, "_L"), (2, "_R")):
            for net in ("ns", "pb"):
                yt = _snap(cy0 + MN2_TRK[net])
                vxs = [xv[net + suf], xv[net + suf + "2"]]
                xs_all = trk_xs[(rn, seg_i, net)] + vxs
                _rect(c, LAYER.metal2, min(xs_all) - PAD / 2, yt - TRK_WIDE / 2,
                      max(xs_all) + PAD / 2, yt + TRK_WIDE / 2)
                for vx in vxs:
                    via(2, vx, yt)

    # 7b. NMOS Center outputs (icmp0..3, iramp)
    for rn in ("N0", "N1", "N2", "N3"):
        cy0 = row_y[rn]["cy0"]
        for net in ("icmp0", "icmp1", "icmp2", "icmp3", "iramp"):
            yt = _snap(cy0 + NCORE_TRK[net])
            vx = xv[net]
            xs_all = trk_xs[(rn, 1, net)] + [vx]
            _rect(c, LAYER.metal2, min(xs_all) - PAD / 2, yt - TRK_W / 2,
                  max(xs_all) + PAD / 2, yt + TRK_W / 2)
            via(2, vx, yt)

    # 7c. NMOS nb gate M2 bars (across all 3 segments + into XSU4 on N3!)
    for rn in ("N0", "N1", "N2", "N3"):
        yg = row_y[rn]["yg"]
        v1_xs = []
        for seg_i in (0, 1, 2):
            gxs = gate_xs[(rn, seg_i, "nb")]
            # Drop 2 Via1 cuts per segment (left & right ends) for low gate resistance
            for xk in (gxs[0], gxs[-1]):
                via(1, xk, yg)
                v1_xs.append(xk)
        if rn == "N3":
            # Also tie XSU4 gate on N3!
            via(1, xg_su4, yg)
            v1_xs.append(xg_su4)
        v1_xs += [xv["nb"], xv["nb2"]]
        _rect(c, LAYER.metal2, min(v1_xs) - PAD / 2, yg - TRK_W / 2,
              max(v1_xs) + PAD / 2, yg + TRK_W / 2)
        via(2, xv["nb"], yg)
        via(2, xv["nb2"], yg)

    # 7d. PMOS over-diffusion M2 tracks (nb, ivref, ivrlo)
    for rn in ("P0", "P1", "P2", "P3"):
        cy0 = row_y[rn]["cy0"]
        for net in ("nb", "ivref", "ivrlo"):
            yt = _snap(cy0 + PCORE_TRK[net])
            vxs = [xv[net]] + ([xv["nb2"]] if net == "nb" else [])
            xs_all = trk_xs[(rn, 0, net)] + vxs
            _rect(c, LAYER.metal2, min(xs_all) - PAD / 2, yt - TRK_W / 2,
                  max(xs_all) + PAD / 2, yt + TRK_W / 2)
            for vx in vxs:
                via(2, vx, yt)

    # 7e. PMOS pb gate M2 bars (across P0..P3 -> M3 vertical pb_P)
    for rn in ("P0", "P1", "P2", "P3"):
        yg = row_y[rn]["yg"]
        gxs = gate_xs[(rn, 0, "pb")]
        # Drop 4 Via1 cuts along the 30-finger pb gate strap for low gate R
        picks = [gxs[0], gxs[len(gxs) // 3], gxs[2 * len(gxs) // 3], gxs[-1]]
        for xk in picks:
            via(1, xk, yg)
        xs_all = picks + [xv["pb_P"], xv["pb_P2"]]
        _rect(c, LAYER.metal2, min(xs_all) - PAD / 2, yg - TRK_W / 2,
              max(xs_all) + PAD / 2, yg + TRK_W / 2)
        via(2, xv["pb_P"], yg)
        via(2, xv["pb_P2"], yg)

    # -----------------------------------------------------------------
    # 8. Vertical M3 Wires, N-to-P Bridges, Shields, and Startup/Res Links
    # -----------------------------------------------------------------
    y_bot_pin = -0.60
    y_top_pin = 50.60

    # ns_L vertical (N0..N3 -> y_bridge_ns)
    y_ns0 = _snap(row_y["N0"]["cy0"] + MN2_TRK["ns"])
    # ns verticals, two per XMN2 segment (N0..N3 -> y_bridge_ns); the right
    # ones also feed XR1 top (res_cx[1], yc_top) through the N2 track
    for key in ("ns_L", "ns_L2", "ns_R", "ns_R2"):
        _rect(c, LAYER.metal3, xv[key] - M3_W / 2, y_ns0 - PAD / 2,
              xv[key] + M3_W / 2, y_bridge_ns + PAD / 2)
        via(2, xv[key], y_bridge_ns)
    # Horizontal M2 bridge joining the four ns verticals
    _rect(c, LAYER.metal2, xv["ns_L"] - PAIR_L / 2, y_bridge_ns - TRK_WIDE / 2,
          xv["ns_R2"] + PAIR_L / 2, y_bridge_ns + TRK_WIDE / 2)
    # Connect ns_R to XR1 top contact (res_cx[1], yc_top = 13.28) on M2!
    y_ns_tap = _snap(row_y["N2"]["cy0"] + MN2_TRK["ns"])     # 13.75
    _rect(c, LAYER.metal2, xv["ns_R"] - PAD / 2, y_ns_tap - TRK_WIDE / 2,
          res_cx[1] + PAD / 2, y_ns_tap + TRK_WIDE / 2)
    _rect(c, LAYER.metal2, res_cx[1] - TRK_WIDE / 2, yc_top - PAD / 2,
          res_cx[1] + TRK_WIDE / 2, y_ns_tap + TRK_WIDE / 2)
    # 2 x 2 Via1 on the XR1 head (the only way from ns to the resistor)
    via(1, res_cx[1], yc_top, n2=2)

    # pb verticals, two per XMN2 segment (N0..N3 -> y_bridge_pb; the right
    # ones outside XCN FuseTop)
    y_pb0 = _snap(row_y["N0"]["cy0"] + MN2_TRK["pb"])
    for key in ("pb_L", "pb_L2", "pb_R", "pb_R2"):
        _rect(c, LAYER.metal3, xv[key] - M3_W / 2, y_pb0 - PAD / 2,
              xv[key] + M3_W / 2, y_bridge_pb + PAD / 2)
        via(2, xv[key], y_bridge_pb)

    # pb_P, pb_P2 verticals (y_bridge_pb -> P0..P3 pb gates, outside XCP FuseTop!)
    for key in ("pb_P", "pb_P2"):
        _rect(c, LAYER.metal3, xv[key] - M3_W / 2, y_bridge_pb - PAD / 2,
              xv[key] + M3_W / 2, row_y["P3"]["yg"] + PAD / 2)
        via(2, xv[key], y_bridge_pb)

    # Connect Startup NMOS XSU5 drain (pb) up to y_bridge_pb via M3!
    # (vertical pairs: the su Metal3 runs 0.71 um west of this one)
    x_sun_pb = g_sun["dx"][3]
    via(2, x_sun_pb, yt_sun_pb, o="v")
    _rect(c, LAYER.metal3, x_sun_pb - M3_W / 2, yt_sun_pb - PAD / 2,
          x_sun_pb + M3_W / 2, y_bridge_pb + PAD / 2)
    via(2, x_sun_pb, y_bridge_pb, o="v")
    # Horizontal M2 bridge joining pb_L <-> pb_P <-> pb_R <-> XSU5 drain!
    _rect(c, LAYER.metal2, xv["pb_L"] - PAD / 2, y_bridge_pb - TRK_WIDE / 2,
          x_sun_pb + PAD / 2, y_bridge_pb + TRK_WIDE / 2)

    # nb vertical (N0..N3 nb gates -> P0..P3 nb tracks!)
    y_nb_top = _snap(row_y["P3"]["cy0"] + PCORE_TRK["nb"])
    for key in ("nb", "nb2"):
        _rect(c, LAYER.metal3, xv[key] - M3_W / 2, row_y["N0"]["yg"] - PAD / 2,
              xv[key] + M3_W / 2, y_nb_top + PAD / 2)

    # Output pins: icmp0..3, iramp on M3 -> BOTTOM edge (y_bot_pin)
    for net in ("icmp0", "icmp1", "icmp2", "icmp3", "iramp"):
        vx = xv[net]
        y_hi = _snap(row_y["N3"]["cy0"] + NCORE_TRK[net])
        _rect(c, LAYER.metal3, vx - M3_W / 2, y_bot_pin, vx + M3_W / 2, y_hi + PAD / 2)
        _rect(c, LAYER.metal3_label, vx - M3_W / 2, y_bot_pin, vx + M3_W / 2, y_bot_pin + 0.60)
        c.add_label(net, position=(vx, _snap(y_bot_pin + 0.30)), layer=LAYER.metal3_label)
        pins[net] = ("Metal3", vx, _snap(y_bot_pin + 0.30), "bottom")

    # Grounded vss M3 shields flanking EVERY sink output (icmp0..3, iramp)!
    for xsh in SHIELD_X:
        _rect(c, LAYER.metal3, xsh - SHIELD_W / 2, y_vss[0] - PAD / 2,
              xsh + SHIELD_W / 2, y_vss[2] + PAD / 2)
        for yr in y_vss:
            via(1, xsh, yr)
            via(2, xsh, yr)

    # Output pins: ivref, ivrlo on M3 -> TOP edge (y_top_pin)
    for net in ("ivref", "ivrlo"):
        vx = xv[net]
        y_lo = _snap(row_y["P0"]["cy0"] + PCORE_TRK[net])
        _rect(c, LAYER.metal3, vx - M3_W / 2, y_lo - PAD / 2, vx + M3_W / 2, y_top_pin)
        _rect(c, LAYER.metal3_label, vx - M3_W / 2, y_top_pin - 0.60, vx + M3_W / 2, y_top_pin)
        c.add_label(net, position=(vx, _snap(y_top_pin - 0.30)), layer=LAYER.metal3_label)
        pins[net] = ("Metal3", vx, _snap(y_top_pin - 0.30), "top")
        # vdd M3 shields on both sides of the source output, tied to the three vdd rails
        for xsh in (_snap(vx - 1.40), _snap(vx + 1.40)):
            _rect(c, LAYER.metal3, xsh - SHIELD_W / 2, y_vdd[0] - PAD / 2,
                  xsh + SHIELD_W / 2, y_vdd[2] + PAD / 2)
            for yr in y_vdd:
                via(1, xsh, yr)
                via(2, xsh, yr)
    x_vdd_rail_end = _snap(xv["ivrlo"] + 1.40 + 0.80)   # vdd rails 1, 2 reach the ivrlo shields

    # -----------------------------------------------------------------
    # 9. Global Extents, Supply Rails, Taps, Implants, and N-well
    # -----------------------------------------------------------------
    x_min = 0.00
    x_max = _snap(max(gr_x1, geo[("P0", 1)]["x1"] + 1.20) + 0.80)
    y_min = y_bot_pin
    y_max = y_top_pin

    # Horizontal M1 supply rails & substrate/well taps
    tap_cuts = 0
    # vss rails: bottom rail covers NMOS array + connects to resistor guard ring!
    for idx_r, yr in enumerate(y_vss):
        x_end_r = gr_x0 + TAP_W if idx_r == 0 else (
            geo[("N3", 3)]["x1"] + 0.90 if idx_r == 2 else x_narr_end + 0.90
        )   # 0.90: covers the dummy-gate tie drop at DROP_OFF + COL / 2
        _rect(c, LAYER.metal1, x_min + 0.40, yr - RAIL / 2, x_end_r, yr + RAIL / 2)
        tap_x0 = x_arr - 0.40
        tap_x1 = gr_x0 - 0.30 if idx_r == 0 else (
            geo[("N3", 3)]["x1"] + 0.40 if idx_r == 2 else x_narr_end + 0.40
        )
        tap_cuts += _draw_tap(c, LAYER.pplus, tap_x0, yr - TAP_W / 2, tap_x1, yr + TAP_W / 2)
    # Connect resistor guard ring bottom/left directly to vss rail 0 and rail 1
    _rect(c, LAYER.metal1, gr_x0 - 0.40, y_vss[0] - RAIL / 2, gr_x0 + TAP_W, y_vss[0] + RAIL / 2)
    _rect(c, LAYER.metal1, x_narr_end + 0.40, y_vss[1] - RAIL / 2, gr_x0 + TAP_W, y_vss[1] + RAIL / 2)

    # vdd rails: P0 rail covers PMOS + Startup PMOS; P1/P2/P3 cover PMOS array
    for idx_r, yr in enumerate(y_vdd):
        x_end_r = geo[("P0", 1)]["x1"] + 0.90 if idx_r == 0 else max(x_pcore_end + 0.90, x_vdd_rail_end)
        _rect(c, LAYER.metal1, x_min + 0.40, yr - RAIL / 2, x_end_r, yr + RAIL / 2)
        tap_x0 = x_pcore - 0.40
        tap_x1 = geo[("P0", 1)]["x1"] + 0.40 if idx_r == 0 else x_pcore_end + 0.40
        tap_cuts += _draw_tap(c, LAYER.nplus, tap_x0, yr - TAP_W / 2, tap_x1, yr + TAP_W / 2)

    # Transistor implants (one merged Nplus per facing NMOS pair, one merged Pplus per facing PMOS pair)
    # Pair N0+N1: COMP [1.20..10.90], poly endcaps [0.96..11.14] -> nplus [0.90..11.20]
    _rect(c, LAYER.nplus, x_mn2_l - IMP_X, row_y["N0"]["cy0"] - IMP_Y,
          x_narr_end + IMP_X, row_y["N1"]["cy1"] + IMP_Y)
    # Pair N2+N3 (main array)
    _rect(c, LAYER.nplus, x_mn2_l - IMP_X, row_y["N2"]["cy0"] - IMP_Y,
          x_narr_end + IMP_X, row_y["N3"]["cy1"] + IMP_Y)
    # Startup NMOS (N3, seg 3): separate nplus box (gap from resistor pplus >= 1.5 um!)
    _rect(c, LAYER.nplus, g_sun["x0"] - IMP_X, row_y["N3"]["cy0"] - IMP_Y - 0.50,
          g_sun["x1"] + IMP_X, row_y["N3"]["cy1"] + IMP_Y)

    # Pair P0+P1 (main array)
    _rect(c, LAYER.pplus, x_pcore - IMP_X, row_y["P0"]["cy0"] - IMP_Y,
          x_pcore_end + IMP_X, row_y["P1"]["cy1"] + IMP_Y)
    # Startup PMOS (P0, seg 1): own pplus box
    _rect(c, LAYER.pplus, g_sup["x0"] - IMP_X, row_y["P0"]["cy0"] - IMP_Y,
          g_sup["x1"] + IMP_X, row_y["P0"]["cy1"] + IMP_Y + 0.50)
    # Pair P2+P3 (main array)
    _rect(c, LAYER.pplus, x_pcore - IMP_X, row_y["P2"]["cy0"] - IMP_Y,
          x_pcore_end + IMP_X, row_y["P3"]["cy1"] + IMP_Y)

    # Single continuous N-well covering ALL PMOS rows + Startup PMOS + all vdd n-taps!
    nw_x0 = _snap(x_pcore - 1.00)
    nw_x1 = _snap(max(x_pcore_end, g_sup["x1"]) + 1.00)
    nw_y0 = _snap(y_vdd[0] - TAP_W / 2 - NW_ENC)       # 25.90 (clear of y_vss[2] tap 23.20 by 2.70 um!)
    nw_y1 = _snap(y_vdd[2] + TAP_W / 2 + NW_ENC)       # 49.90
    _rect(c, LAYER.nwell, nw_x0, nw_y0, nw_x1, nw_y1)

    # Left vertical Metal4 power straps (vss at x=[0.6, 1.8], vdd at x=[2.4, 3.6])
    # Well clear (> 20 um!) of MIM M4 bottom plates at x=[23.76..48.18]!
    x_vss_m4 = 1.20
    x_vdd_m4 = 3.00
    _rect(c, LAYER.metal4, x_vss_m4 - STRAP_W / 2, y_min + 0.40, x_vss_m4 + STRAP_W / 2, y_max - 0.40)
    _rect(c, LAYER.metal4, x_vdd_m4 - STRAP_W / 2, y_min + 0.40, x_vdd_m4 + STRAP_W / 2, y_max - 0.40)
    for yr in y_vss:
        via_stack_2x2(x_vss_m4, yr, 1, 3)
    for yr in y_vdd:
        via_stack_2x2(x_vdd_m4, yr, 1, 3)

    # Supply pin shapes & labels (Metal4 straps + Metal1 bottom/top rails)
    _rect(c, LAYER.metal4_label, x_vss_m4 - STRAP_W / 2, y_min + 0.40,
          x_vss_m4 + STRAP_W / 2, y_max - 0.40)
    c.add_label("vss", position=(x_vss_m4, _snap(y_vss[1])), layer=LAYER.metal4_label)
    _rect(c, LAYER.metal4_label, x_vdd_m4 - STRAP_W / 2, y_min + 0.40,
          x_vdd_m4 + STRAP_W / 2, y_max - 0.40)
    c.add_label("vdd", position=(x_vdd_m4, _snap(y_vdd[1])), layer=LAYER.metal4_label)
    pins["vss"] = ("Metal4", x_vss_m4, _snap(y_vss[1]), "west strap")
    pins["vdd"] = ("Metal4", x_vdd_m4, _snap(y_vdd[1]), "west strap")

    # -----------------------------------------------------------------
    # 10. Two 1 pF MIM Capacitors (XCN over NMOS, XCP over PMOS)
    # -----------------------------------------------------------------
    def draw_mim(fx0: float, fy0: float, s: float, arm_side: str = "east"):
        """Draw cap_mim_2f0_m4m5_noshield (Option B, 5LM) with FuseTop [fx0, fx0+s] x [fy0, fy0+s].

        arm_side='east' puts the bottom-plate Via4 arm on the east (+x) side;
        arm_side='west' puts it on the west (-x) side.
        Returns dict of bounding boxes for top_m5, arm_m5, plate_m4.
        """
        _rect(c, LYR_FUSET, fx0, fy0, fx0 + s, fy0 + s)
        _rect(c, LYR_CAPMK, fx0 - 0.20, fy0 - 0.20, fx0 + s + 0.20, fy0 + s + 0.20)
        _rect(c, LYR_MIMLMK, fx0, fy0, fx0 + s, fy0 + s)

        # Sea of Via4 inside FuseTop (MIMTM.4 >= 0.40, MIMTM.9 >= 0.50)
        for vx, vy in _via_grid(fx0 + MIM_VENC, fy0 + MIM_VENC,
                                fx0 + s - MIM_VENC, fy0 + s - MIM_VENC,
                                0.0, 0.0, MIM_V4SP):
            _rect(c, LAYER.via4, vx, vy, vx + VIA, vy + VIA)
            cuts[4] += 1

        top_m5 = (fx0 + MIM_TOPM5, fy0 + MIM_TOPM5, fx0 + s - MIM_TOPM5, fy0 + s - MIM_TOPM5)
        _rect(c, LAYER.metal5, *top_m5)

        if arm_side == "east":
            ax0 = _snap(fx0 + s + MIM_VENC)                    # MIMTM.5 >= 0.40 from FuseTop
            ax1 = _snap(ax0 + VIA)
            plate_m4 = (fx0 - MIM_OV, fy0 - MIM_OV, ax1 + MIM_VENC, fy0 + s + MIM_OV)
        else:
            ax1 = _snap(fx0 - MIM_VENC)
            ax0 = _snap(ax1 - VIA)
            plate_m4 = (ax0 - MIM_VENC, fy0 - MIM_OV, fx0 + s + MIM_OV, fy0 + s + MIM_OV)

        _rect(c, LAYER.metal4, *plate_m4)
        # Column of Via4 on the bottom-plate arm (MIMTM.2 >= 0.40, MIMTM.5 >= 0.40)
        ay0 = _snap(fy0 - MIM_OV + MIM_VENC)
        ay1 = _snap(fy0 + s + MIM_OV - MIM_VENC)
        for vx, vy in _via_grid(ax0, ay0, ax1, ay1, 0.0, 0.0, MIM_V4SP):
            _rect(c, LAYER.via4, vx, vy, vx + VIA, vy + VIA)
            cuts[4] += 1

        # Metal5 bar over arm Via4 column (width >= 0.44 MT.1; gap to top_m5 >= 0.65 > 0.60 MT.2b!)
        arm_m5 = (_snap(ax0 - M5_ENC), _snap(ay0 - M5_ENC),
                  _snap(ax1 + M5_ENC), _snap(ay1 + M5_ENC))
        _rect(c, LAYER.metal5, *arm_m5)
        return dict(top_m5=top_m5, arm_m5=arm_m5, plate_m4=plate_m4)

    def mim_drop(m5_x0: float, m5_x1: float, y_drop: float, x_land: float,
                 m3_x: float, m3_y: float):
        """Run Metal5 horizontally from [m5_x0..m5_x1] to x_land (outside 1.2 um MIMTM.1 keepout),
        drop 2x1 Via4 -> Metal4 pad -> Via3 -> Metal3, and join to (m3_x, m3_y)."""
        xa, xb = min(m5_x0, m5_x1, x_land - 0.45), max(m5_x0, m5_x1, x_land + 0.45)
        _rect(c, LAYER.metal5, xa, y_drop - 0.50, xb, y_drop + 0.50)
        # 2x2 Via4 -> M4 -> Via3 stack at (x_land, y_drop) (well clear of MIM M4 plate by >= 1.5 um!)
        via_stack_2x2(x_land, y_drop, 3, 4)
        # Connect M3 from (x_land, y_drop) to (m3_x, m3_y)
        _rect(c, LAYER.metal3, min(x_land, m3_x) - M3_W / 2, y_drop - M3_W / 2,
              max(x_land, m3_x) + M3_W / 2, y_drop + M3_W / 2)
        if abs(y_drop - m3_y) > 1e-6:
            _rect(c, LAYER.metal3, m3_x - M3_W / 2, min(y_drop, m3_y) - PAD / 2,
                  m3_x + M3_W / 2, max(y_drop, m3_y) + PAD / 2)

    # XCN (over NMOS array right half, y=[0.52..22.88]):
    #   FuseTop x = [41.20, 63.56] -> ZERO Via2 underneath!
    #     Center outputs + shields sit at x=[25.00..39.00] (< 41.20);
    #     Right XMN2 verticals pb_R (64.80) and ns_R (66.00) sit > 63.56!
    #   bottom plate (M4) = vss -> EAST arm (M4 ends at 64.62), exits EAST on M5 to
    #     x_land = 67.60 (67.60 - 0.54 - 64.62 = 2.44 um >> 1.20 MIMTM.1!) -> drops onto vss rail 1!
    #   top plate (M5) = nb -> exits WEST on M5 straight to x_land = 18.20 (xv["nb"]!)
    #     (40.60 - (18.20+0.54) = 21.86 um >> 1.20 MIMTM.1!) -> drops onto nb vertical at y=17.00!
    fx0_xcn = 41.20
    g_xcn = draw_mim(fx0_xcn, 0.52, MIM_SIDE, arm_side="east")
    # XCN top plate (nb) -> WEST on M5 to xv["nb"] = 18.20 at y = 17.00
    mim_drop(g_xcn["top_m5"][0], g_xcn["top_m5"][0] + 0.50, y_drop=17.00,
             x_land=xv["nb"], m3_x=xv["nb"], m3_y=17.00)
    # XCN bottom plate (vss) -> EAST arm -> x_land = 67.60, y = y_vss[1] = 11.70 (middle vss rail!)
    x_xcn_vss = 69.60      # was 67.60: east of the second pb / ns verticals (67.20, 68.40)
    mim_drop(g_xcn["arm_m5"][2] - 0.50, g_xcn["arm_m5"][2], y_drop=y_vss[1],
             x_land=x_xcn_vss, m3_x=x_xcn_vss, m3_y=y_vss[1])
    via_pair_h(x_xcn_vss, y_vss[1], 1, 2)

    # XCP (centered over PMOS array, y=[26.72..49.08]):
    #   FuseTop x = [24.36, 46.72] -> ZERO Via2 underneath!
    #   bottom plate (M4) = vdd -> WEST arm (M4 starts at 23.30), exits WEST on M5 to
    #     x_land = 20.60 (23.30 - (20.60+0.54) = 2.16 um >> 1.20 MIMTM.1!) -> 2x1 horizontal via onto vdd rail 1!
    #   top plate (M5) = pb -> exits EAST on M5 to x_land = xv["pb_P"] = 50.40 at y = 37.90!
    fx0_xcp = _snap(x_center - MIM_SIDE / 2)          # 24.360 -> [24.360, 46.720]
    g_xcp = draw_mim(fx0_xcp, 26.72, MIM_SIDE, arm_side="west")
    # XCP bottom plate (vdd) -> WEST arm -> x_land = 20.60, y = y_vdd[1] = 37.90 (middle vdd rail!)
    mim_drop(g_xcp["arm_m5"][0], g_xcp["arm_m5"][0] + 0.50, y_drop=y_vdd[1],
             x_land=20.60, m3_x=20.60, m3_y=y_vdd[1])
    via_pair_h(20.60, y_vdd[1], 1, 2)
    # XCP top plate (pb) -> EAST -> x_land = xv["pb_P"] = 50.40, y = 37.90
    mim_drop(g_xcp["top_m5"][2] - 0.50, g_xcp["top_m5"][2], y_drop=37.90,
             x_land=xv["pb_P"], m3_x=xv["pb_P"], m3_y=37.90)

    # -----------------------------------------------------------------
    # 11. Internal Net Labels (for kpex extraction & readability; r1..r4
    #     intentionally unlabelled so KLayout LVS --combine merges XR1..XR5
    #     in series on both layout and schematic identically)
    # -----------------------------------------------------------------
    c.add_label("nb",  position=(xv["nb"], _snap(row_y["N2"]["yg"])), layer=LAYER.metal3_label)
    c.add_label("pb",  position=(xv["pb_P"], _snap(row_y["P0"]["yg"])), layer=LAYER.metal3_label)
    c.add_label("ns",  position=(xv["ns_R"], _snap(y_ns_tap)), layer=LAYER.metal3_label)
    c.add_label("sb1", position=(g_sup["dx"][2], yg_sup), layer=LAYER.metal1_label)
    c.add_label("sb2", position=(g_sup["dx"][3], yg_sup), layer=LAYER.metal1_label)
    c.add_label("sb3", position=(g_sup["dx"][4], yg_sup), layer=LAYER.metal1_label)
    c.add_label("su",  position=(xg_su5, _snap((yt_sun_su + yt_sup_su) / 2)), layer=LAYER.metal3_label)

    # PR boundary & shift origin to (0, 0)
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
    c.info["resistors_real"] = 5
    c.info["resistors_dummy"] = 2
    c.info["mims"] = len(MIMS)
    c.info["cuts"] = [cuts[1], cuts[2], cuts[3], cuts[4]]
    c.info["sd_contacts_per_col"] = ncon
    c.info["gate_contacts"] = gate_cons[0]
    c.info["tap_contacts"] = tap_cuts
    c.info["centroid_err_um"] = centroid_err
    # Pin table in cell coordinates (origin = lower-left of the PR boundary), read by build.py
    REPORT.clear()
    REPORT["pins"] = {n: (lay, _snap(x - x_min), _snap(y - y_min), edge)
                      for n, (lay, x, y, edge) in pins.items()}
    REPORT["vss_strap_x"] = (_snap(x_vss_m4 - STRAP_W / 2 - x_min), _snap(x_vss_m4 + STRAP_W / 2 - x_min))
    REPORT["vdd_strap_x"] = (_snap(x_vdd_m4 - STRAP_W / 2 - x_min), _snap(x_vdd_m4 + STRAP_W / 2 - x_min))
    REPORT["strap_y"] = (_snap(0.40), _snap(y_max - 0.40 - y_min))
    REPORT["vss_rail_y"] = tuple(_snap(y - y_min) for y in y_vss)
    REPORT["vdd_rail_y"] = tuple(_snap(y - y_min) for y in y_vdd)
    REPORT["pmos_x"] = (_snap(x_pcore - x_min), _snap(x_pcore_end - x_min))
    REPORT["centroid_err"] = dict(centroid_err)
    c.info["centroid_worst_um"] = max(max(abs(dx), abs(dy)) for dx, dy in centroid_err.values())
    return c


if __name__ == "__main__":
    import gf180mcu
    gf180mcu.PDK.activate()
    comp = bias_gen_s()
    print(f"Built {comp.name}: {comp.info['size_um']} um ({comp.info['area_um2']} um^2), "
          f"fingers {comp.info['fingers_real']}+{comp.info['fingers_dummy']}D, "
          f"worst 2D centroid error {comp.info['centroid_worst_um']:.4f} um")
