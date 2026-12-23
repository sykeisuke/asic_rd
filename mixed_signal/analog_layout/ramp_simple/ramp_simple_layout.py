"""ramp_simple -- compact 73-unit MIM array + guarded reset switch layout for gf180mcuD.

Circuit: mixed_signal/ramp_simple/ramp_simple.spice (shared ADC ramp: 73 x 5.00x5.00 um
unit MIM capacitors + 0.50/0.28 um NMOS reset switch XRST, 4 ports: vramp rst vrlo vss).

Architecture (99.800 x 38.400 um = 3,832.3 um^2, 2.60:1, fits comfortably inside
Analog_top's 146.0 x 51.2 um slot with 49% spare area; zero Via2/Via3 under FuseTop):
  - Top region (y = 6.80..37.00 um):
      * 73 identical 5.000 x 5.000 um unit MIM capacitors (cap_mim_2f0_m4m5_noshield,
        1,825 um^2 total << 10,000 um^2 MIMTM.11) arranged in a 15-column x 5-row
        symmetric array (rows 0..3 full 15 cols = 60 units; row 4 centered cols 1..13
        = 13 units; exact 0.0000 um X centroid symmetry).
      * Pitch = 6.00 um (1.00 um FuseTop gap >> 0.60 um MIMTM.6); each unit has an
        identical 4.30 x 4.30 um M5 top plate matching ic_source's XCU unit MIM, tied
        into a redundant 2D M5 mesh with minimal 0.50 um bridges (minimizing extra
        non-MIM M5-M4 overlap while keeping array sheet resistance < 0.05 ohm/sq).
      * Single shared grounded vss M4 bottom plate flanked by dual west & east Via4
        ground rails bridged on M5 to symmetric 1.20 um west/east M4 vss power straps
        (2.14 um clear of MIM M4 >> 1.20 um MIMTM.1).
  - Bottom center (y = 0.00..5.60 um, completely outside MIM M4):
      * Reset switch XRST (nfet_03v3, L=0.28, W=0.50, nf=1) flanked by 2 hard-off
        end dummies (D | XRST | D) inside a continuous vss P-sub guard ring tied to
        both west and east vss M4 straps.
      * Orthogonal low-coupling pin escape on M3 at the bottom edge:
        vramp (x=44.80, straight north M5 tap into array col 6), rst (x=49.90, south
        gate exit -> zero parallel vramp-rst run), vrlo (x=55.00, east source exit).
      * Two symmetric grounded N+ antenna tie-down diffusions on the vss M1 bus
        (3.84 um^2 n_diode total) protecting the two hard-off vss-tied dummy gates
        across M1..M5 (ANT.16 margin > 6x; zero bias, zero leakage, zero signal C).
"""

from __future__ import annotations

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
COL = 0.34              # M1 S/D column width
VIA = 0.26              # V1.1..V4.1 via cut size
VSP = 0.36              # via array spacing
PAD = 0.38              # via1..via3 landing square
HEAD = 0.36             # poly contact head: 0.22 + 2*0.07
ENDCAP = 0.24           # PL.4 >= 0.22
G0 = 0.50               # gate contact center from COMP edge
VP2 = 0.26              # half pitch of a 2-cut via pair (0.52 pitch, 0.26 space = V1.2a..V3.2a)
TAP_W = 0.40            # substrate tap COMP width
IMP_X = 0.18            # NP.5b / PP.5b >= 0.16
IMP_Y = 0.30            # NP.5a / PP.5a >= 0.23
TRK_W = 0.38            # M2 signal track width
M3_W = 0.44             # M3 signal pin/trunk width
M3_VRAMP_W = 0.80       # wide low-R M3 vramp trunk
STRAP_W = 1.20          # M4 vss strap width

# ---- MIM option B (5LM: Metal4 / FuseTop / Via4 / Metal5, mim_b.rb)
MIM_SIDE = 5.00         # 5.000 x 5.000 um unit MIM (exact match to ic_source XCU & cells)
MIM_PITCH = 6.00        # 1.00 um FuseTop gap >> 0.60 um MIMTM.6
MIM_OV = 0.60           # MIMTM.3 M4 bottom plate past FuseTop
MIM_VENC = 0.40         # MIMTM.4 FuseTop past Via4; MIMTM.2 M4 past Via4; MIMTM.5 arm spacing
MIM_V4SP = 0.50         # MIMTM.9 Via4 spacing on FuseTop
MIM_TOPM5 = 0.35        # top-plate M5 inset from FuseTop edge (4.30 x 4.30 um)
MIM_BRIDGE_W = 0.50     # minimal M5 inter-unit bridge (>= 0.44 um MT.1)
M5_ENC = 0.12           # M5 enclosure of Via4 (0.26 + 2*0.12 = 0.50 >= 0.44 MT.1)
N_MIM_UNITS = 73

# Extra GDS layers
LYR_FUSET = (75, 0)     # FuseTop
LYR_CAPMK = (117, 5)    # CAP_MK
LYR_MIMLMK = (117, 10)  # MIM_L_MK
LYR_PR = (0, 0)         # PR_bndry

PORTS = ("vramp", "rst", "vrlo", "vss")
INTERNAL_NETS = ()
DUM = "DUMMY"

# Single-cut connections that stay (cut census, final GDS um): (class, x0, y0, x1, y1, reason)
CUT_EXCEPTIONS = [
    ("SDContact", 48.40, 2.60, 51.40, 3.30,
     "XRST / dummy S/D, W = 0.50 um: one contact (two need 0.83 um of COMP); "
     "device size frozen, junction on vramp not enlarged (ramp INL budget)"),
]

MIMS = [
    ("XCR", "vramp", "vss", MIM_SIDE, MIM_SIDE, N_MIM_UNITS),
]

# Reset switch row: D(vss) | XRST(rst) | D(vss), L=0.28, W=0.50
ROWS = {
    "RST": dict(
        kind="n", rail="vss", L=0.28, W=0.50,
        seq=["vramp", (DUM, "vss"), "vramp", ("XRST", "rst"), "vrlo", (DUM, "vss"), "vrlo"],
    ),
}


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
            out.append((nl, g, nr, "vss", "nfet_03v3", L, W))
    return out


def _seg_width(nf: int, L: float) -> float:
    return _snap(2 * SD_END + nf * L + (nf - 1) * SD)


def _seg_xs(x0: float, nf: int, L: float) -> dict:
    gx = [_snap(x0 + SD_END + k * (L + SD)) for k in range(nf)]
    dx = [_snap(x0 + ENC + CON / 2)]
    for k in range(nf - 1):
        dx.append(_snap(gx[k] + L + SD / 2))
    dx.append(_snap(gx[-1] + L + SD_END - ENC - CON / 2))
    return dict(x0=x0, x1=_snap(x0 + _seg_width(nf, L)), gx=gx, dx=dx)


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


def ramp_simple() -> gf.Component:
    c = gf.Component("ramp_simple")

    cuts = {1: 0, 2: 0, 3: 0, 4: 0}
    ML = {1: LAYER.metal1, 2: LAYER.metal2, 3: LAYER.metal3, 4: LAYER.metal4, 5: LAYER.metal5}
    VL = {1: LAYER.via1, 2: LAYER.via2, 3: LAYER.via3, 4: LAYER.via4}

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
    # 1. 73-Unit 5.00x5.00 um MIM Array (15 cols x 5 rows, top corners open)
    # -----------------------------------------------------------------
    mim_ox = 5.40
    mim_oy = 7.40
    mim_coords = []
    for row in range(5):
        cols = range(15) if row < 4 else range(1, 14)   # 4x15 + 13 = 73 exact!
        for col in cols:
            mim_coords.append((col, row))
    assert len(mim_coords) == N_MIM_UNITS
    mim_set = set(mim_coords)

    # Shared grounded vss M4 bottom plate with dual west & east Via4 ground rails
    ax_l1 = _snap(mim_ox - MIM_VENC)                    # 5.00
    ax_l0 = _snap(ax_l1 - VIA)                          # 4.74
    m4_x0 = _snap(ax_l0 - MIM_OV)                       # 4.14
    fx_max = _snap(mim_ox + 14 * MIM_PITCH + MIM_SIDE)  # 94.40
    ax_r0 = _snap(fx_max + MIM_VENC)                    # 94.80
    ax_r1 = _snap(ax_r0 + VIA)                          # 95.06
    m4_x1 = _snap(ax_r1 + MIM_OV)                       # 95.66
    m4_y0 = _snap(mim_oy - MIM_OV)                      # 6.80
    m4_y1 = _snap(mim_oy + 4 * MIM_PITCH + MIM_SIDE + MIM_OV)  # 37.00
    _rect(c, LAYER.metal4, m4_x0, m4_y0, m4_x1, m4_y1)

    # Dual west & east Via4 rails on the shared vss M4 bottom plate
    ay0 = _snap(m4_y0 + MIM_VENC)                       # 7.20
    ay1 = _snap(m4_y1 - MIM_VENC)                       # 36.60
    arms_m5 = {}
    for side, ax0, ax1 in (("W", ax_l0, ax_l1), ("E", ax_r0, ax_r1)):
        for vx, vy in _via_grid(ax0, ay0, ax1, ay1, 0.0, 0.0, MIM_V4SP):
            _rect(c, LAYER.via4, vx, vy, vx + VIA, vy + VIA)
            cuts[4] += 1
        am5 = (_snap(ax0 - M5_ENC), _snap(ay0 - M5_ENC),
               _snap(ax1 + M5_ENC), _snap(ay1 + M5_ENC))
        _rect(c, LAYER.metal5, *am5)
        arms_m5[side] = am5

    # Draw all 73 identical unit MIMs + minimal 0.50 um 2D M5 mesh bridges
    top_boxes = {}
    for col, row in mim_coords:
        fx0 = _snap(mim_ox + col * MIM_PITCH)
        fy0 = _snap(mim_oy + row * MIM_PITCH)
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
        top_boxes[(col, row)] = tbox

    hb = MIM_BRIDGE_W / 2
    for col, row in mim_coords:
        x0, y0, x1, y1 = top_boxes[(col, row)]
        xm = _snap((x0 + x1) / 2)
        ym = _snap((y0 + y1) / 2)
        if (col + 1, row) in mim_set:
            nx0, _, _, _ = top_boxes[(col + 1, row)]
            _rect(c, LAYER.metal5, x1 - 0.15, ym - hb, nx0 + 0.15, ym + hb)
        if (col, row + 1) in mim_set:
            _, ny0, _, _ = top_boxes[(col, row + 1)]
            _rect(c, LAYER.metal5, xm - hb, y1 - 0.15, xm + hb, ny0 + 0.15)

    # -----------------------------------------------------------------
    # 2. Symmetric West & East M4 vss Power Straps + Bottom Ground Bus
    # -----------------------------------------------------------------
    x_vss_w = 1.40                                      # [0.80..2.00], 2.14 um clear of MIM M4
    x_vss_e = 98.40                                     # [97.80..99.00], 2.14 um clear of MIM M4
    for x_s, side in ((x_vss_w, "W"), (x_vss_e, "E")):
        _rect(c, LAYER.metal4, x_s - STRAP_W / 2, -0.40, x_s + STRAP_W / 2, 37.20)
        for y_g in (11.00, 21.90, 32.80):
            x_a = min(x_s - STRAP_W / 2, arms_m5[side][0])
            x_b = max(x_s + STRAP_W / 2, arms_m5[side][2])
            _rect(c, LAYER.metal5, x_a, y_g - 0.60, x_b, y_g + 0.60)
            via_stack_grid(x_s, y_g, 4, 4, 2, 2)
        via_stack_grid(x_s, 0.40, 1, 3, 2, 2)
        _rect(c, LAYER.metal4_label, x_s - STRAP_W / 2, -0.40, x_s + STRAP_W / 2, 37.20)
    c.add_label("vss", position=(x_vss_w, 21.90), layer=LAYER.metal4_label)
    c.add_label("vss", position=(x_vss_e, 21.90), layer=LAYER.metal4_label)

    # Continuous M1 ground bus along y=0.40 linking west strap -> XRST guard ring -> east strap
    _rect(c, LAYER.metal1, x_vss_w - STRAP_W / 2, 0.10, x_vss_e + STRAP_W / 2, 0.70)

    # Symmetric grounded N+ antenna tie-down diffusions on vss M1 bus (3.84 um^2 n_diode
    # total -> clears ANT.16 across M1..M5 with >6x margin; 0 V bias, zero signal loading)
    ant_cuts = 0
    for ax0, ax1 in ((39.00, 41.40), (58.40, 60.80)):
        _rect(c, LAYER.comp, ax0, 0.00, ax1, 0.80)
        _rect(c, LAYER.nplus, ax0 - 0.24, -0.24, ax1 + 0.24, 1.04)
        _rect(c, LAYER.metal1, ax0, 0.00, ax1, 0.80)
        n_c = int((ax1 - ax0 - 2 * ENC - CON) // CON_PITCH) + 1
        xc0 = (ax0 + ax1) / 2 - (n_c - 1) * CON_PITCH / 2
        for k in range(n_c):
            xc = xc0 + k * CON_PITCH
            _rect(c, LAYER.contact, xc - CON / 2, 0.40 - CON / 2, xc + CON / 2, 0.40 + CON / 2)
            ant_cuts += 1

    # -----------------------------------------------------------------
    # 3. Reset Switch XRST (L=0.28, W=0.50, nf=1) + 2 Hard-Off End Dummies + Guard Ring
    # -----------------------------------------------------------------
    x_center = _snap(mim_ox + 7 * MIM_PITCH + MIM_SIDE / 2)   # 49.90 (exact array center!)
    row = ROWS["RST"]
    seq = row["seq"]
    nf = len(seq) // 2                                        # 3 fingers
    w_seg = _seg_width(nf, row["L"])                          # 2.76 um
    x_rst0 = _snap(x_center - w_seg / 2)                      # 48.52
    g = _seg_xs(x_rst0, nf, row["L"])
    cy0, cy1 = 2.10, 2.60
    y_mid = _snap((cy0 + cy1) / 2)                            # 2.35

    # COMP & N+ implant
    _rect(c, LAYER.comp, g["x0"], cy0, g["x1"], cy1)
    _rect(c, LAYER.nplus, g["x0"] - IMP_X, cy0 - IMP_Y, g["x1"] + IMP_X, cy1 + IMP_Y)

    # Guard ring around XRST (continuous vss P-sub tap: x=[46.20..53.60], y=[0.20..4.20])
    gr_x0, gr_x1 = 46.20, 53.60
    gr_yb0, gr_yb1 = 0.20, 0.60
    gr_yt0, gr_yt1 = 3.80, 4.20
    tap_cuts = 0
    tap_cuts += _draw_tap(c, LAYER.pplus, gr_x0, gr_yb0, gr_x1, gr_yb1)
    tap_cuts += _draw_tap(c, LAYER.pplus, gr_x0, gr_yt0, gr_x1, gr_yt1)
    for vx0, vx1 in ((gr_x0, gr_x0 + TAP_W), (gr_x1 - TAP_W, gr_x1)):
        _rect(c, LAYER.comp, vx0, gr_yb0, vx1, gr_yt1)
        _rect(c, LAYER.pplus, vx0 - 0.18, gr_yb0 - 0.18, vx1 + 0.18, gr_yt1 + 0.18)
        _rect(c, LAYER.metal1, vx0, gr_yb0, vx1, gr_yt1)
        xc_v = (vx0 + vx1) / 2
        nv = int((gr_yt0 - gr_yb1 - 0.60 - CON) // CON_PITCH) + 1
        yc0_v = (gr_yb1 + gr_yt0) / 2 - (nv - 1) * CON_PITCH / 2
        for kv in range(nv):
            yc_v = yc0_v + kv * CON_PITCH
            _rect(c, LAYER.contact, xc_v - CON / 2, yc_v - CON / 2,
                  xc_v + CON / 2, yc_v + CON / 2)
            tap_cuts += 1
    _rect(c, LAYER.metal1, gr_x0, gr_yb0 - 0.06, gr_x1, gr_yb1 + 0.06)
    _rect(c, LAYER.metal1, gr_x0, gr_yt0 - 0.06, gr_x1, gr_yt1 + 0.06)

    # S/D contacts & M1 columns + Via1 into M2
    seq_nets = [seq[2 * j] for j in range(len(g["dx"]))]
    for x, net in zip(g["dx"], seq_nets):
        # W = 0.50 um: ONE S/D contact per column (two need 0.83 um of COMP; the size is
        # frozen and the vramp junction is in the ramp's INL budget) -- the listed exception.
        _rect(c, LAYER.contact, x - CON / 2, y_mid - CON / 2, x + CON / 2, y_mid + CON / 2)
        _rect(c, LAYER.metal1, x - COL / 2, cy0 - 0.06, x + COL / 2, cy1 + 0.06)
    # Each side's two columns (XRST terminal + the dummy's outer S/D, same net, 0.80 um apart)
    # share ONE M1 pad across the dummy gate carrying a 2-cut Via1 pair into the M2 bar
    # (a vertical pair on each column would sit 0.11 um from the gate heads' M1).
    assert seq_nets[0] == seq_nets[1] and seq_nets[2] == seq_nets[3]
    for xa, xb in ((g["dx"][0], g["dx"][1]), (g["dx"][2], g["dx"][3])):
        _rect(c, LAYER.metal1, xa - COL / 2, y_mid - PAD / 2, xb + COL / 2, y_mid + PAD / 2)
        via(1, _snap((xa + xb) / 2), y_mid, "h")

    # Poly2 gates: active XRST (rst) exits SOUTH (y=1.60), dummies exit NORTH (y=3.10 -> top GR y=4.00)
    seq_fings = [seq[2 * k + 1] for k in range(len(g["gx"]))]
    x_rst_gate = None
    for x, (dev, _gn) in zip(g["gx"], seq_fings):
        xc = _snap(x + row["L"] / 2)
        if dev == DUM:
            yg_f, pe = 3.10, cy0 - ENDCAP
            _rect(c, LAYER.poly2, x, min(pe, yg_f), x + row["L"], max(pe, yg_f))
            hw = max(row["L"], HEAD) / 2
            # TWO contacts: the head is widened by 0.47 um away from XRST (mirror symmetric)
            so = -1 if xc < x_center else 1
            xo = _snap(xc + so * CON_PITCH)
            _rect(c, LAYER.poly2, min(xc, xo) - hw, yg_f - HEAD / 2, max(xc, xo) + hw, yg_f + HEAD / 2)
            for gcx in (xc, xo):
                _rect(c, LAYER.contact, gcx - CON / 2, yg_f - CON / 2, gcx + CON / 2, yg_f + CON / 2)
            _rect(c, LAYER.metal1, min(xc, xo) - PAD / 2, yg_f - PAD / 2,
                  max(xc, xo) + PAD / 2, yg_f + PAD / 2)
            # Tie dummy gate straight UP on M1 to top guard ring (y=4.00), full width of the head M1
            _rect(c, LAYER.metal1, min(xc, xo) - PAD / 2, yg_f - PAD / 2, max(xc, xo) + PAD / 2, gr_yt1)
        else:
            x_rst_gate = xc
            yg_f, pe = 1.60, cy1 + ENDCAP
            _rect(c, LAYER.poly2, x, min(pe, yg_f), x + row["L"], max(pe, yg_f))
            hw = max(row["L"], HEAD) / 2
            # TWO contacts: the head is lengthened 0.47 um SOUTH along the rst M3 drop
            # (no extra poly towards the vramp / vrlo columns); 2-cut Via1 and Via2 on it.
            yg_lo = _snap(yg_f - CON_PITCH)                           # 1.13
            _rect(c, LAYER.poly2, xc - hw, yg_lo - HEAD / 2, xc + hw, yg_f + HEAD / 2)
            for gcy in (yg_lo, yg_f):
                _rect(c, LAYER.contact, xc - CON / 2, gcy - CON / 2, xc + CON / 2, gcy + CON / 2)
            # M1 pad 0.93..1.80: 0.23 above the vss M1 bus (top 0.70), 0.24 below the S/D
            # columns (2.04); the cuts sit at 1.105 / 1.625 with 0.045 M1 past them at both
            # ends and 0.06 at the sides (V1.3: no end-of-line rule at 0.38 um width).
            y_gv = 1.365
            _rect(c, LAYER.metal1, xc - PAD / 2, 0.93, xc + PAD / 2, 1.80)
            for k_v in (1, 2):
                for sgn in (-1, 1):
                    vy = y_gv + sgn * VP2
                    _rect(c, VL[k_v], xc - VIA / 2, vy - VIA / 2, xc + VIA / 2, vy + VIA / 2)
                    cuts[k_v] += 1
            for m_v in (LAYER.metal2, LAYER.metal3):
                _rect(c, m_v, xc - PAD / 2, y_gv - VP2 - PAD / 2, xc + PAD / 2, y_gv + VP2 + PAD / 2)

    # -----------------------------------------------------------------
    # 4. Low-Coupling Signal Routing & Bottom M3 Pins (vramp, rst, vrlo)
    # -----------------------------------------------------------------
    y_bot_pin = -0.60
    x_vramp = 44.80                                     # 5.10 um west of rst, aligned under col 6!
    x_rst = x_rst_gate                                  # 49.90 exact!
    x_vrlo = 55.00                                      # 5.10 um east of rst (exact symmetric!)

    # vramp: XRST drain M2 bar (dx[0], dx[1] -> x_vramp) -> M3 pin (-0.60) & straight north M5 tap into col 6 row 0!
    _rect(c, LAYER.metal2, x_vramp - PAD / 2, y_mid - TRK_W / 2,
          g["dx"][1] + PAD / 2, y_mid + TRK_W / 2)
    via_stack_grid(x_vramp, y_mid, 2, 2, 2, 2)        # 2 x 2 Via2 (was one cut)
    y_mim_tap = 5.00                                    # M4 top 5.50 -> gap to MIM M4 (6.80) = 1.30 >= 1.20 MIMTM.1!
    _rect(c, LAYER.metal3, x_vramp - M3_VRAMP_W / 2, y_bot_pin,
          x_vramp + M3_VRAMP_W / 2, y_mim_tap + 0.50)
    via_stack_grid(x_vramp, y_mim_tap, 3, 4, 2, 2)
    # Straight north M5 bridge from (x_vramp, y_mim_tap) into col 6 row 0 top plate (no jog, >=2.35 um from col 7!)
    c6_box = top_boxes[(6, 0)]
    _rect(c, LAYER.metal5, x_vramp - 0.60, y_mim_tap - 0.60, x_vramp + 0.60, c6_box[1] + 0.60)
    _rect(c, LAYER.metal3_label, x_vramp - M3_VRAMP_W / 2, y_bot_pin,
          x_vramp + M3_VRAMP_W / 2, y_bot_pin + 0.60)
    c.add_label("vramp", position=(x_vramp, _snap(y_bot_pin + 0.30)), layer=LAYER.metal3_label)

    # rst: pure south M3 drop from XRST gate (1.60) -> bottom pin (-0.60)
    _rect(c, LAYER.metal3, x_rst - M3_W / 2, y_bot_pin, x_rst + M3_W / 2, 1.60 + PAD / 2)
    _rect(c, LAYER.metal3_label, x_rst - M3_W / 2, y_bot_pin, x_rst + M3_W / 2, y_bot_pin + 0.60)
    c.add_label("rst", position=(x_rst, _snap(y_bot_pin + 0.30)), layer=LAYER.metal3_label)

    # vrlo: XRST source M2 bar (dx[2], dx[3] -> x_vrlo) -> south M3 pin (-0.60)
    _rect(c, LAYER.metal2, g["dx"][2] - PAD / 2, y_mid - TRK_W / 2,
          x_vrlo + PAD / 2, y_mid + TRK_W / 2)
    via_stack_grid(x_vrlo, y_mid, 2, 2, 2, 2)         # 2 x 2 Via2 (was one cut)
    _rect(c, LAYER.metal3, x_vrlo - M3_W / 2, y_bot_pin, x_vrlo + M3_W / 2, y_mid + PAD / 2)
    _rect(c, LAYER.metal3_label, x_vrlo - M3_W / 2, y_bot_pin, x_vrlo + M3_W / 2, y_bot_pin + 0.60)
    c.add_label("vrlo", position=(x_vrlo, _snap(y_bot_pin + 0.30)), layer=LAYER.metal3_label)

    # -----------------------------------------------------------------
    # 5. PR Boundary & Shift Origin to (0, 0)
    # -----------------------------------------------------------------
    x_min, x_max = 0.00, 99.80
    y_min, y_max = -0.60, 37.80
    _rect(c, LYR_PR, x_min, y_min, x_max, y_max)
    import klayout.db as kdb
    c.kdb_cell.transform(kdb.DTrans(-x_min, -y_min))

    w_tot, h_tot = _snap(x_max - x_min), _snap(y_max - y_min)
    # Array X centroid symmetry check (active 73 MIMs vs array center)
    mim_xs = [mim_ox + col * MIM_PITCH + MIM_SIDE / 2 for col, _row in mim_coords]
    cx_err = round(sum(mim_xs) / len(mim_xs) - x_center, 4)

    c.info["size_um"] = [w_tot, h_tot]
    c.info["area_um2"] = round(w_tot * h_tot, 1)
    c.info["fingers_real"] = sum(1 for f in fingers() if f[1] != DUM)
    c.info["fingers_dummy"] = sum(1 for f in fingers() if f[1] == DUM)
    c.info["fingers_total"] = c.info["fingers_real"] + c.info["fingers_dummy"]
    c.info["mim_units"] = N_MIM_UNITS
    c.info["cuts"] = [cuts[1], cuts[2], cuts[3], cuts[4]]
    c.info["gate_heads"] = nf
    c.info["gate_contacts"] = 2 * nf
    c.info["tap_contacts"] = tap_cuts
    c.info["ant_diode_contacts"] = ant_cuts
    c.info["mim_x_centroid_err_um"] = cx_err
    return c


if __name__ == "__main__":
    import gf180mcu
    gf180mcu.PDK.activate()
    comp = ramp_simple()
    print(f"Built {comp.name}: {comp.info['size_um']} um ({comp.info['area_um2']} um^2), "
          f"MIMs={comp.info['mim_units']}, fingers={comp.info['fingers_real']}+{comp.info['fingers_dummy']}D, "
          f"x_centroid_err={comp.info['mim_x_centroid_err_um']} um")
