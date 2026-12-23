"""comparator_sk -- the skewed-inverter Analog_top comparator, comparator_opt12's floorplan.

Circuit: the subcircuit `comparator_d` of Analog_top/analog_top.spice as it
stands since 2026-11-29: mixed_signal/comparator's cell (the PMOS 5T OTA +
three plain skewed inverters INV1..INV3, 11 devices) plus the bias diode
XREFP, 12 transistors, ports inp inn ibias dout vdd vss. The floating plate
is on **inp** (VREF on inn); outa rises at the decision, INV1's strong NMOS
pulls outb down, INV2's strong PMOS pulls outc up, INV3's strong NMOS makes
dout fall once.

What changes against comparator_opt12.py (the 12-device cell with the
starved stage XBST / XBUF*):

- no XBST: the bias row is XREFP + XTAIL only (1 : 11 by finger count), one
  diffusion, a dummy at each end; no `bst` net;
- the buffer rows become three inverter groups, each a run of diffusions,
  the P run from the pair (0.6 um gap), the N run right-aligned to it,
  gaps 0.7 (INV1 | INV2) and 0.5 um (INV2 | INV3), a supply column on
  every group boundary:
      N   [vss INV1N outb INV1N vss INV1N outb] [vss INV2N outc] [vss INV3N dout INV3N vss INV3N dout]
      PB  [vdd INV1P outb] [vdd INV2P outc INV2P vdd] [vdd INV3P dout]
  The outb / outc / dout verticals stand on the N drain column nearest the
  P one; the tracks jog the rest (<= 0.9 um);
- the weak devices INV1P / INV2N / INV3P are single 0.22 um fingers. COMP
  under a contact must be 0.36 um wide (CO.4 0.07 enclosure), so those
  diffusions are drawn as a 0.22 um channel strip with a 0.36 um contact
  pad at each S/D, the pad 0.12 um clear of the gate (PL.5b 0.10, field
  poly to related COMP) and grown away from the gate straps, toward the
  tracks. The S/D end is 0.48 um instead of 0.44;
- inverter gate straps pinned: outb next to the diffusion, outc two levels
  out (N and PB);
- grounded M3 wires from the vss rail between the outa and outb verticals
  and between outb and outc (Miller across INV1 / INV2), besides
  comparator_opt12's vss wire beside outa;
- PB's gate straps: inp (the plate) next to the diffusion, inn on level 1,
  so INV1P's outa strap, which runs over the pair from the outa vertical,
  lands on level 2, two levels from the plate (PA keeps inn 0 / inp 2);
- the loads' `left` column one vertical pitch left of inn, so the plate /
  VREF verticals stay at the pair centre -+ 1.9 um.

Kept from comparator_opt12 (see its docstring and REPORT_OPT12.md): the pair
as two rows ABBAAB / BAABBA sharing one band with the single outa track,
two dummies per end tied to tail, left / tail over the diffusion, the plate
vertical on the side away from outa / outb / outc / dout, the inp and dout
pins on the bottom edge, minimum-width band tracks, two via stacks per
rail, tap columns under both Metal4 straps.

Floorplan, bottom to top:

    vss rail (M1) over the substrate tap
    N   [vss D vss XLOADD left D vss XLOADM outa D vss]  [INV1N] [INV2N] [INV3N]
        gates up
        gates down
    PB  [tail D tail D tail  BAABBA  D tail D tail]       [INV1P] [INV2P] [INV3P]
        tracks: outa (+ the PB inverters' outb / outc / dout / vdd)
    PA  [tail D tail D tail  ABBAAB  D tail D tail]
        gates up
        gates down
    P2  [ibias D ibias XREFP vdd  XTAIL x 11 ..  tail D tail]
    vdd rail (M1) over the n-well tap
"""

from __future__ import annotations

import gdsfactory as gf
from gf180mcu import LAYER

from . import comparator_d as base
from .comparator_d import (COL, CON, CON_PITCH, DUM, ENC, ENDCAP, G0, GAP, HEAD, IMP_X,
                           IMP_Y, LEVEL, NW_ENC, PAD, RAIL, SD, SD_END, SEG_GAP,
                           SIGNAL_PINS, STRAP, STRAP_W, T0, VIA, VPITCH, _color, _LB, _LN, _LP,
                           _tap, _vwire)
from .comparator_opt12 import _levels, _pair_seq
from .inverter import _rect, _snap

TRK_W = 0.28            # band and over-diffusion tracks: M2.1 minimum width
LEVEL_S = 0.70          # band pitch: 0.38 landing + 0.32 to the next track
BUF_GAP = 0.60          # COMP to COMP, pair to INV1P
CH_NP = 1.20            # N gate band to PB gate band (as comparator_d)
CH_PP = 0.80            # PA gate band (inn outermost) to P2 gate band
PIN_DX = 1.90           # inp / inn verticals: pair centre +- PIN_DX
T0B = 1.00              # band: diffusion edge to the outa track
SIDE_TAP = 0.40         # width of the tap column under a Metal4 strap
PAIR_DUM = 2            # dummy fingers at each end of a pair row
OVER = {"tail": 0.16, "left": 0.82}
SHARED = ("outa",)
#- pair-row gate straps, from the diffusion outward. PA (only the pair):
#- inn next to the diffusion, inp two levels out, level 1 empty. PB also
#- carries INV1P's outa strap, which runs over the pair from the outa
#- vertical and takes the lowest free level: with inp on level 2 it sat on
#- level 1 beside the plate (inp-outa 0.36 fF, plate kick 2.2 mV). In PB the
#- plate is next to the diffusion and inn on level 1, so outa is on level 2,
#- two levels from the plate.
PAIR_STRAPS = {"tie_l": 0, "tie_r": 0, "inn": 0, "inp": 2}
PAIR_STRAPS_ROW = {"PB": {"tie_l": 0, "tie_r": 0, "inp": 0, "inn": 1}}
PLATE, REF = "inp", "inn"
#- inverter gate straps in N and PB: outb (INV2's gates) next to the
#- diffusion, outc (INV3's) two levels out. The outc strap starts where the
#- outb strap ends (over INV2); on adjacent levels they ran side by side, a
#- Miller capacitance across INV2.
INV_STRAPS = {"outb": 0, "outc": 2}
INTERNAL_NETS = ("left", "tail", "outa", "outb", "outc")
SHIELD_W = 0.28         # grounded M3 wire between two verticals
#- which grounded M3 shields are drawn (see the verticals section)
SHIELDS = ("outa_left", "outa_outb", "outb_outc")
#- COMP to COMP between INV1 | INV2 and INV2 | INV3 (N and P rows alike);
#- every group boundary has a supply column on at least one side. INV1 | INV2
#- holds the outb_outc shield's slot (0.5 leaves no room for it)
INV_GAPS = (0.70, 0.50)
BOTTOM_PINS = ("dout", "inp")

#- the narrow (weak, 0.22 um) devices: channel strip + contact pads
NARROW_W = 2 * ENC + CON        # 0.36: below it a contact does not fit the strip
PAD_GAP = 0.12                  # gate edge to the contact pad (PL.5b 0.10)
SD_END_N = PAD_GAP + ENC + CON + ENC     # 0.48
_LINV = 0.36                    # every inverter L (comparator/CLAUDE.md)


def _narrow(seg):
    return seg["W"] < NARROW_W - 1e-9


def _sd_end(seg):
    return SD_END_N if _narrow(seg) else SD_END


def _seg_width(seg):
    n = len(seg["seq"]) // 2
    if _narrow(seg) and n > 1:
        raise SystemExit("comparator_sk: a narrow segment holds one finger")
    return round(2 * _sd_end(seg) + n * seg["L"] + (n - 1) * SD, 4)


def _seg_geom(seg, xs):
    """Gate left edges and S/D contact-column centres of a segment at xs."""
    L, seq = seg["L"], seg["seq"]
    n = len(seq) // 2
    e = _sd_end(seg)
    gx = [xs + e + i * (L + SD) for i in range(n)]
    xe = xs + _seg_width(seg)
    dx = [xs + ENC + CON / 2] + [g + L + SD / 2 for g in gx[:-1]] + [xe - ENC - CON / 2]
    return [_snap(v) for v in gx], [_snap(v) for v in dx], _snap(xe)


def _bias_seq():
    """XREFP + 11 XTAIL fingers, one diffusion, a dummy at each end."""
    seq = ["ibias", (DUM, "vdd"), "ibias", ("XREFP", "ibias"), "vdd"]
    for _ in range(5):
        seq += [("XTAIL", "ibias"), "tail", ("XTAIL", "ibias"), "vdd"]
    seq += [("XTAIL", "ibias"), "tail", (DUM, "vdd"), "tail"]
    return seq


#- the three inverter groups: (N segment, P segment, drain net). Strong
#- devices 0.5 um (N) / 1 um (P) fingers, weak devices one 0.22 um finger.
GROUPS = (
    (dict(L=_LINV, W=0.5, seq=["vss", ("XINV1N", "outa"), "outb", ("XINV1N", "outa"), "vss",
                               ("XINV1N", "outa"), "outb"]),
     dict(L=_LINV, W=0.22, seq=["vdd", ("XINV1P", "outa"), "outb"]), "outb"),
    (dict(L=_LINV, W=0.22, seq=["vss", ("XINV2N", "outb"), "outc"]),
     dict(L=_LINV, W=1.0, seq=["vdd", ("XINV2P", "outb"), "outc", ("XINV2P", "outb"), "vdd"]),
     "outc"),
    (dict(L=_LINV, W=0.5, seq=["vss", ("XINV3N", "outc"), "dout", ("XINV3N", "outc"), "vss",
                               ("XINV3N", "outc"), "dout"]),
     dict(L=_LINV, W=0.22, seq=["vdd", ("XINV3P", "outc"), "dout"]), "dout"),
)

ROWS = {
    "N": dict(kind="n", gates="up", rail="vss", segs=[
        base.ROWS["N"]["segs"][0],      # the loads, between dummies (unchanged)
        *[g[0] for g in GROUPS],
    ]),
    "PB": dict(kind="p", gates="down", rail=None, segs=[
        dict(L=_LP, W=1.0, seq=_pair_seq("BAABBA")),
        *[g[1] for g in GROUPS],
    ]),
    "PA": dict(kind="p", gates="up", rail=None, segs=[
        dict(L=_LP, W=1.0, seq=_pair_seq("ABBAAB")),
    ]),
    "P2": dict(kind="p", gates="down", rail="vdd", segs=[
        dict(L=_LB, W=1.0, seq=_bias_seq()),
    ]),
}
PAIR_ROWS = ("PA", "PB")
assert _LN == _LINV


def fingers():
    return base.fingers(ROWS)


def dummies():
    return base.dummies(ROWS)


def _col_offset(seg, net):
    """x of the LAST S/D column of `net` in a segment placed at 0."""
    _, dx, _ = _seg_geom(seg, 0.0)
    return [x for x, n in zip(dx, seg["seq"][0::2]) if n == net][-1]


@gf.cell
def comparator_sk() -> gf.Component:
    """Analog_top's skewed-inverter comparator_d (+ XREFP): pins inp, dout (M3,
    bottom edge), inn, ibias (M3, top edge), vdd, vss (M1 rails, Metal4 straps)."""
    c = gf.Component()
    c.name = "comparator_sk"
    cuts = {1: 0, 2: 0, 3: 0}

    def via(lower, x, yy):
        lo, hi, cut = {1: (LAYER.metal1, LAYER.metal2, LAYER.via1),
                       2: (LAYER.metal2, LAYER.metal3, LAYER.via2),
                       3: (LAYER.metal3, LAYER.metal4, LAYER.via3)}[lower]
        h, p = VIA / 2, PAD / 2
        _rect(c, cut, x - h, yy - h, x + h, yy + h)
        _rect(c, lo, x - p, yy - p, x + p, yy + p)
        _rect(c, hi, x - p, yy - p, x + p, yy + p)
        cuts[lower] += 1

    # ---------------- x placement of the segments
    xs = {}
    pb = ROWS["PB"]["segs"]
    pair_w = _seg_width(pb[0])
    xs[("PB", 0)] = 0.0
    xs[("PA", 0)] = 0.0
    xs[("P2", 0)] = 0.0
    pc = pair_w / 2
    #- the P inverters in a row from the pair, INV_GAPS apart; the N inverters
    #- in a row with the same gaps, ending where the P row ends (the N row is
    #- the longer one: two 3-finger NMOS). The drain verticals stand on the N
    #- column nearest the P drain column; the tracks jog the rest.
    gaps = list(INV_GAPS) + [0.0]
    x = pair_w + BUF_GAP
    for k, (_sn, sp, _net) in enumerate(GROUPS):
        xs[("PB", k + 1)] = _snap(x)
        x += _seg_width(sp) + gaps[k]
    p_end = x
    x = p_end - sum(_seg_width(g[0]) for g in GROUPS) - sum(INV_GAPS)
    for k, (sn, _sp, _net) in enumerate(GROUPS):
        xs[("N", k + 1)] = _snap(x)
        x += _seg_width(sn) + gaps[k]
    n = ROWS["N"]["segs"]
    #- the loads left of INV1N, and their `left` column at least one vertical
    #- pitch left of the inn vertical: the left vertical must not push inn
    #- off pc + PIN_DX (the plate / VREF verticals stay symmetric)
    xs[("N", 0)] = _snap(min(xs[("N", 1)] - SEG_GAP - _seg_width(n[0]),
                             pc + PIN_DX - VPITCH - _col_offset(n[0], "left")))

    geo = {}
    for rname, row in ROWS.items():
        for i, seg in enumerate(row["segs"]):
            gx, dx, xe = _seg_geom(seg, xs[(rname, i)])
            geo[(rname, i)] = dict(seg=seg, x0=xs[(rname, i)], x1=xe, gx=gx, dx=dx)

    def diff_x(rname, net):
        return [x for (r, i), g in geo.items() if r == rname
                for x, nn in zip(g["dx"], g["seg"]["seq"][0::2]) if nn == net]

    def is_pair(rname, i):
        return rname in PAIR_ROWS and i == 0

    # ---------------- vertical (M3) positions, one per net that spans rows
    x_left, x_outa = diff_x("N", "left")[0], diff_x("N", "outa")[0]
    pref = {
        "left": x_left,
        "tail": pc,
        PLATE: pc - PIN_DX,
        REF: pc + PIN_DX,
        "ibias": diff_x("P2", "ibias")[1],
        "vss": [x for x in diff_x("N", "vss") if x_left < x < x_outa][0],
        "vdd": diff_x("PB", "vdd")[0],
        "outa": x_outa,
    }
    for k, (sn, sp, net) in enumerate(GROUPS):
        #- the N drain column of the group nearest its P drain column
        xp = xs[("PB", k + 1)] + _col_offset(sp, net)
        _, dxn, _ = _seg_geom(sn, xs[("N", k + 1)])
        pref[net] = min((x for x, n_ in zip(dxn, sn["seq"][0::2]) if n_ == net),
                        key=lambda x: abs(x - xp))
    xv = {}
    last = None
    for net, x in sorted(pref.items(), key=lambda t: t[1]):
        x = x if last is None else max(x, last + VPITCH)
        xv[net] = _snap(x)
        last = xv[net]

    # ---------------- straps per row; tracks of N and P2 (own band)
    plan = {}
    for rname, row in ROWS.items():
        straps, tracks = {}, {}
        for (r, i), g in geo.items():
            if r != rname:
                continue
            L = g["seg"]["L"]
            for k, (x, f) in enumerate(zip(g["gx"], g["seg"]["seq"][1::2])):
                if is_pair(r, i) and f[0] == DUM:
                    left = k < PAIR_DUM
                    straps.setdefault("tie_l" if left else "tie_r", []).extend(
                        [x + L / 2, g["dx"][0] if left else g["dx"][-1]])
                else:
                    straps.setdefault(f[1], []).append(x + L / 2)
            if rname in ("N", "P2"):
                for x, nn in zip(g["dx"], g["seg"]["seq"][0::2]):
                    if nn != row["rail"]:
                        tracks.setdefault(nn, []).append(x)
        for d in (straps, tracks):
            for net, xl in d.items():
                if net in xv:
                    xl.append(xv[net])
        s_items = [(n_, min(v) - PAD / 2, max(v) + PAD / 2) for n_, v in straps.items()]
        t_items = [(n_, min(v) - PAD / 2, max(v) + PAD / 2) for n_, v in tracks.items()]
        if rname in PAIR_ROWS:
            s_lvl, ns = _levels(s_items, {**PAIR_STRAPS_ROW.get(rname, PAIR_STRAPS), **INV_STRAPS})
        elif rname == "N":
            s_lvl, ns = _levels(s_items, INV_STRAPS)
        else:
            s_lvl, ns = _color(s_items)
        t_lvl, nt = _color(t_items)
        plan[rname] = dict(straps={n_: (a, b_) for n_, a, b_ in s_items}, s_lvl=s_lvl, ns=ns,
                           tracks={n_: (a, b_) for n_, a, b_ in t_items}, t_lvl=t_lvl, nt=nt)

    # ---------------- the band PB and PA share (outa; PB's inverters)
    def skey(rname, net):
        return ("tail_b" if rname == "PB" else "tail_t") if net == "tail" else net

    def snet(key):
        return "tail" if key.startswith("tail_") else key

    sh = {}
    for (r, i), g in geo.items():
        if r in PAIR_ROWS:
            for x, nn in zip(g["dx"], g["seg"]["seq"][0::2]):
                if not (is_pair(r, i) and nn in OVER):
                    sh.setdefault(skey(r, nn), []).append(x)
    for key, xl in sh.items():
        if snet(key) in xv:
            xl.append(xv[snet(key)])
    sh_items = [(k, min(v) - PAD / 2, max(v) + PAD / 2) for k, v in sh.items()]
    sh_lvl, nsh = _levels(sh_items, {k: i for i, k in enumerate(SHARED)})
    sh_ext = {k: (a, b_) for k, a, b_ in sh_items}

    # ---------------- y stacking
    def band(n_):
        return LEVEL * max(n_ - 1, 0)

    wmax = {r: max(s["W"] for s in ROWS[r]["segs"]) for r in ROWS}
    y = {"vss": (0.0, RAIL)}
    pn = plan["N"]
    et = RAIL + 0.23 + PAD / 2 + band(pn["nt"]) + T0
    y["N"] = dict(eg=_snap(et + wmax["N"]), sg=+1)
    gtop_n = y["N"]["eg"] + G0 + band(pn["ns"]) + HEAD / 2
    eg = gtop_n + CH_NP + G0 + band(plan["PB"]["ns"]) + HEAD / 2
    y["PB"] = dict(eg=_snap(eg), sg=-1)
    ysh0 = _snap(y["PB"]["eg"] + wmax["PB"] + T0B)
    eg = ysh0 + LEVEL_S * (nsh - 1) + T0B + wmax["PA"]
    y["PA"] = dict(eg=_snap(eg), sg=+1)
    gtop_pa = y["PA"]["eg"] + G0 + band(plan["PA"]["ns"]) + HEAD / 2
    eg = gtop_pa + CH_PP + G0 + band(plan["P2"]["ns"]) + HEAD / 2
    y["P2"] = dict(eg=_snap(eg), sg=-1)
    ttop_p2 = y["P2"]["eg"] + wmax["P2"] + T0 + band(plan["P2"]["nt"]) + PAD / 2
    yb = _snap(ttop_p2 + 0.23)
    y["vdd"] = (yb, yb + RAIL)
    yover = {r: {k: _snap(y[r]["eg"] - y[r]["sg"] * (wmax[r] - d)) for k, d in OVER.items()}
             for r in PAIR_ROWS}

    def strap_y(r, key):
        return _snap(y[r]["eg"] + y[r]["sg"] * (G0 + LEVEL * plan[r]["s_lvl"][key]))

    def band_y(key):
        return _snap(ysh0 + LEVEL_S * sh_lvl[key])

    def track_y(r, net):
        if r in PAIR_ROWS:
            return band_y(skey(r, net))
        et_ = y[r]["eg"] - y[r]["sg"] * wmax[r]
        return _snap(et_ - y[r]["sg"] * (T0 + LEVEL * plan[r]["t_lvl"][net]))

    # ---------------- draw the rows
    ncon_min = {}
    over_x = {r: {k: [] for k in OVER} for r in PAIR_ROWS}
    narrow_devices = 0
    for (rname, i), g in geo.items():
        seg, row = g["seg"], ROWS[rname]
        L, W = seg["L"], seg["W"]
        eg, sg = y[rname]["eg"], y[rname]["sg"]
        cy0, cy1 = (eg - W, eg) if sg > 0 else (eg, eg + W)
        _rect(c, LAYER.comp, g["x0"], cy0, g["x1"], cy1)
        if _narrow(seg):
            #- contact pads, NARROW_W deep from the gate-side edge toward the
            #- tracks, PAD_GAP clear of every gate
            narrow_devices += 1
            py0, py1 = (eg - NARROW_W, eg) if sg > 0 else (eg, eg + NARROW_W)
            edges = [g["x0"]] + [x for gx_ in g["gx"] for x in (gx_ - PAD_GAP, gx_ + L + PAD_GAP)] \
                + [g["x1"]]
            for a, b_ in zip(edges[0::2], edges[1::2]):
                _rect(c, LAYER.comp, a, py0, b_, py1)
            ncon = 1
            yc0 = (py0 + py1) / 2
        else:
            ncon = int((W - 2 * ENC - CON) // CON_PITCH) + 1
            yc0 = (cy0 + cy1) / 2 - (ncon - 1) * CON_PITCH / 2
        ncon_min[row["kind"]] = min(ncon, ncon_min.get(row["kind"], ncon))
        rail_lo, rail_hi = y["vss"] if row["rail"] == "vss" else (y["vdd"] if row["rail"] else (0, 0))
        nd = len(g["dx"])
        for j, (x, net) in enumerate(zip(g["dx"], seg["seq"][0::2])):
            for k in range(ncon):
                yc = yc0 + k * CON_PITCH
                _rect(c, LAYER.contact, x - CON / 2, yc - CON / 2, x + CON / 2, yc + CON / 2)
            c_lo = yc0 - CON / 2 - 0.06
            c_hi = yc0 + (ncon - 1) * CON_PITCH + CON / 2 + 0.06
            if is_pair(rname, i) and net in OVER:
                via(1, x, yover[rname][net])
                over_x[rname][net].append(x)
                lo, hi = c_lo, c_hi
                if j in (0, nd - 1):
                    yt_ = strap_y(rname, "tie_l" if j == 0 else "tie_r")
                    lo, hi = min(lo, yt_), max(hi, yt_)
                _rect(c, LAYER.metal1, x - COL / 2, lo, x + COL / 2, hi)
                continue
            if net == row["rail"]:
                end = rail_hi if sg > 0 else rail_lo
            else:
                end = track_y(rname, net)
                via(1, x, end)
            lo, hi = (min(c_lo, end), c_hi) if sg > 0 else (c_lo, max(c_hi, end))
            if is_pair(rname, i) and j in (0, nd - 1):
                yt_ = strap_y(rname, "tie_l" if j == 0 else "tie_r")
                lo, hi = min(lo, yt_), max(hi, yt_)
            _rect(c, LAYER.metal1, x - COL / 2, lo, x + COL / 2, hi)
        for k, (x, f) in enumerate(zip(g["gx"], seg["seq"][1::2])):
            key = f[1]
            if is_pair(rname, i) and f[0] == DUM:
                key = "tie_l" if k < PAIR_DUM else "tie_r"
            ys = strap_y(rname, key)
            pe = cy0 - ENDCAP if sg > 0 else cy1 + ENDCAP
            _rect(c, LAYER.poly2, x, min(pe, ys), x + L, max(pe, ys))
            xc = x + L / 2
            hw = max(L, HEAD) / 2
            _rect(c, LAYER.poly2, xc - hw, ys - HEAD / 2, xc + hw, ys + HEAD / 2)
            _rect(c, LAYER.contact, xc - CON / 2, ys - CON / 2, xc + CON / 2, ys + CON / 2)

    # straps (M1), tracks (M2)
    for r in ROWS:
        for key, (a, b_) in plan[r]["straps"].items():
            ys = strap_y(r, key)
            _rect(c, LAYER.metal1, a, ys - PAD / 2, b_, ys + PAD / 2)
        for net, (a, b_) in plan[r]["tracks"].items():
            yt = track_y(r, net)
            _rect(c, LAYER.metal2, a, yt - PAD / 2, b_, yt + PAD / 2)

    def narrow(xl, yt):
        """A minimum-width M2 track through the landings at xl."""
        a, b_ = min(xl), max(xl)
        if b_ - a > 1e-6:
            _rect(c, LAYER.metal2, a, yt - TRK_W / 2, b_, yt + TRK_W / 2)
        lx = sorted(set(xl))
        for xa, xb in zip(lx, lx[1:]):
            if 1e-6 < xb - xa < PAD + 0.30:
                _rect(c, LAYER.metal2, xa, yt - PAD / 2, xb, yt + PAD / 2)

    for key in sh_ext:
        narrow(sh[key], band_y(key))
    for r in PAIR_ROWS:
        for k in OVER:
            narrow(over_x[r][k] + [xv[k]], yover[r][k])

    # ---------------- extents, rails, taps, implants, well
    comps = [(g["x0"], g["x1"]) for g in geo.values()]
    xmin = min(min(a for a, _ in comps), min(xv.values()) - PAD / 2) - 1.0 - STRAP
    xmax = max(max(b_ for _, b_ in comps), max(xv.values()) + PAD / 2) + 1.0 + STRAP
    xmin, xmax = _snap(xmin), _snap(xmax)
    for r_ in ("vss", "vdd"):
        lo, hi = y[r_]
        _rect(c, LAYER.metal1, xmin, lo, xmax, hi)
        _tap(c, LAYER.pplus if r_ == "vss" else LAYER.nplus,
             xmin + 0.4, lo + 0.2, xmax - 0.4, hi - 0.2)

    def row_box(r):
        gs = [g for (rr, _), g in geo.items() if rr == r]
        eg, sg = y[r]["eg"], y[r]["sg"]
        gfar = eg + sg * (G0 + band(plan[r]["ns"]) + HEAD / 2)
        cfar = eg - sg * wmax[r]
        return (min(g["x0"] for g in gs), min(gfar, cfar), max(g["x1"] for g in gs), max(gfar, cfar))

    bn, bb, ba, b2 = (row_box(r) for r in ("N", "PB", "PA", "P2"))
    _rect(c, LAYER.nplus, bn[0] - IMP_X, bn[1] - IMP_Y, bn[2] + IMP_X, bn[3] + 0.1)
    p_lo = bb[1] - 0.1
    _rect(c, LAYER.pplus, min(bb[0], ba[0], b2[0]) - IMP_X, p_lo,
          max(bb[2], ba[2], b2[2]) + IMP_X, b2[3] + IMP_Y)
    nw_lo = _snap(min(p_lo, y["PB"]["eg"] - NW_ENC))
    nw_hi = _snap(y["vdd"][1] - 0.2 + NW_ENC)
    _rect(c, LAYER.nwell, xmin, nw_lo, xmax, nw_hi)

    side_cuts = 0
    for x0 in (xmin + 0.4, xmax - 0.4 - SIDE_TAP):
        x1 = x0 + SIDE_TAP
        for implant, ya, yb_, m0, m1 in (
                (LAYER.pplus, y["vss"][1] - 0.3, nw_lo - 0.6, y["vss"][0], nw_lo - 0.6),
                (LAYER.nplus, nw_lo + 0.6, y["vdd"][0] + 0.3, nw_lo + 0.6, y["vdd"][1])):
            _rect(c, LAYER.comp, x0, ya, x1, yb_)
            _rect(c, implant, x0 - 0.16, ya - 0.16, x1 + 0.16, yb_ + 0.16)
            _rect(c, LAYER.metal1, x0, m0, x1, m1)
            ca = ya + 0.6 if implant == LAYER.pplus else ya + ENC + CON / 2
            cb = yb_ - ENC - CON / 2 if implant == LAYER.pplus else yb_ - 0.6
            for j in range(int((cb - ca) // 0.5) + 1):
                yc = ca + j * 0.5
                xc = (x0 + x1) / 2
                _rect(c, LAYER.contact, xc - CON / 2, yc - CON / 2, xc + CON / 2, yc + CON / 2)
                side_cuts += 1

    # ---------------- verticals (M3) and their landings
    ytop = nw_hi
    ybot = _snap(min(-0.2, bn[1] - IMP_Y - 0.2))

    def pin_y(net):
        return (ybot, ybot + 0.6) if net in BOTTOM_PINS else (ytop - 0.6, ytop)

    span = {}
    for net, x in xv.items():
        ys_ = []
        for r in ("N", "P2"):
            if net in plan[r]["tracks"]:
                yt = track_y(r, net)
                via(2, x, yt)
                ys_.append(yt)
        for key in sh_ext:
            if snet(key) == net:
                via(2, x, band_y(key))
                ys_.append(band_y(key))
        if net in OVER:
            for r in PAIR_ROWS:
                via(2, x, yover[r][net])
                ys_.append(yover[r][net])
        for r in ROWS:
            if net in plan[r]["straps"]:
                yg = strap_y(r, net)
                via(1, x, yg)
                via(2, x, yg)
                ys_.append(yg)
        if net in ("vss", "vdd"):
            yr = _snap(sum(y[net]) / 2)
            via(1, x, yr)
            via(2, x, yr)
            ys_.append(yr)
        if net in SIGNAL_PINS:
            ys_.append(ybot + PAD / 2 if net in BOTTOM_PINS else ytop - PAD / 2)
        _vwire(c, LAYER.metal3, x, min(ys_), max(ys_))
        span[net] = (min(ys_), max(ys_))
        if net in SIGNAL_PINS:
            _rect(c, LAYER.metal3_label, x - PAD / 2, pin_y(net)[0], x + PAD / 2, pin_y(net)[1])
            c.add_label(net, position=(x, _snap(sum(pin_y(net)) / 2)), layer=LAYER.metal3_label)

    #- grounded M3 shields between verticals, the ones named in SHIELDS:
    #-   outa_left  the vss vertical run on to the outa vertical's upper end
    #-   outa_outb  a vss wire from the vss rail up between the outa and outb
    #-              verticals (across INV1), in the widest free slot
    #-   outb_outc  the same between outb and outc (across INV2)
    #-   vdd_down   the vdd vertical run down to the lowest end of its
    #-              neighbours' verticals
    yr = _snap(sum(y["vss"]) / 2)
    if "outa_left" in SHIELDS:
        _vwire(c, LAYER.metal3, xv["vss"], span["vss"][0], span["outa"][1], w=SHIELD_W)
    shield_x = {}
    for a, b_ in (("outa", "outb"), ("outb", "outc")):
        if f"{a}_{b_}" not in SHIELDS:
            continue
        lo_x, hi_x = sorted((xv[a], xv[b_]))
        cut = sorted([lo_x, hi_x] + [x for x in xv.values() if lo_x < x < hi_x])
        ga, gb = max(zip(cut, cut[1:]), key=lambda t: t[1] - t[0])
        if gb - ga < 2 * (PAD / 2 + 0.28 + SHIELD_W / 2):
            raise SystemExit(f"comparator_sk: no room for the {a}_{b_} shield")
        xsh = _snap((ga + gb) / 2)
        via(1, xsh, yr)
        via(2, xsh, yr)
        _vwire(c, LAYER.metal3, xsh, yr, max(span[a][1], span[b_][1]), w=SHIELD_W)
        shield_x[f"{a}_{b_}"] = xsh
    if "vdd_down" in SHIELDS:
        lo_ = min(span[n_][0] for n_ in ("outa", "outb"))
        _vwire(c, LAYER.metal3, xv["vdd"], lo_, span["vdd"][1])
        span["vdd"] = (lo_, span["vdd"][1])

    pins = []
    for r_ in ("vss", "vdd"):
        lo, hi = y[r_]
        _rect(c, LAYER.metal1_label, xmin, lo, xmax, hi)
        c.add_label(r_, position=(_snap((xmin + xmax) / 2), _snap((lo + hi) / 2)),
                    layer=LAYER.metal1_label)
        pins.append((r_, "Metal1", xmin, lo, xmax, hi))
        sx0 = xmin + 0.5 if r_ == "vdd" else xmax - 0.5 - STRAP_W
        sx1 = sx0 + STRAP_W
        sy0, sy1 = ybot + 0.3, ytop - 0.3
        _rect(c, LAYER.metal4, sx0, sy0, sx1, sy1)
        _rect(c, LAYER.metal4_label, sx0, sy0, sx1, sy1)
        xs_ = _snap((sx0 + sx1) / 2)
        ys_ = _snap((lo + hi) / 2)
        for dxs in (-VIA, VIA):
            for k in (1, 2, 3):
                via(k, _snap(xs_ + dxs), ys_)
        for layer in (LAYER.metal2, LAYER.metal3):
            _rect(c, layer, xs_ - VIA, ys_ - PAD / 2, xs_ + VIA, ys_ + PAD / 2)
        c.add_label(r_, position=(xs_, _snap(ys_ + 3.0 if r_ == "vss" else ys_ - 3.0)),
                    layer=LAYER.metal4_label)
        pins.append((r_, "Metal4", sx0, sy0, sx1, sy1))
    for net in SIGNAL_PINS:
        pins.append((net, "Metal3", xv[net] - PAD / 2, pin_y(net)[0], xv[net] + PAD / 2, pin_y(net)[1]))
    for net in INTERNAL_NETS:
        keys = [k for k in sh_ext if snet(k) == net]
        if net in plan["P2"]["tracks"]:
            pos = (xv[net], track_y("P2", net))
        elif keys:
            pos = (xv[net], band_y(keys[0]))
        else:
            pos = (xv[net], track_y("N", net))
        c.add_label(net, position=pos, layer=LAYER.metal2_label)

    c.add_polygon([(xmin, ybot), (xmax, ybot), (xmax, ytop), (xmin, ytop)], layer=(0, 0))

    import klayout.db as kdb
    c.kdb_cell.transform(kdb.DTrans(-xmin, -ybot))
    w, h = _snap(xmax - xmin), _snap(ytop - ybot)

    c.info["devices_real"] = sum(1 for f in fingers() if f[1] != DUM)
    c.info["dummies"] = len(dummies())
    c.info["levels"] = {r: (plan[r]["ns"], plan[r]["nt"]) for r in ROWS}
    c.info["shared_levels"] = nsh
    c.info["size_um"] = [w, h]
    c.info["cuts"] = [cuts[1], cuts[2], cuts[3]]
    c.info["side_tap_contacts"] = side_cuts
    c.info["sd_contacts_min"] = [ncon_min["n"], ncon_min["p"]]
    c.info["narrow_devices"] = narrow_devices
    c.info["track_um"] = {k: round(b_ - a, 3) for k, (a, b_) in sh_ext.items() if k in SHARED}
    c.info["vertical_um"] = {k: round(span[k][1] - span[k][0], 3)
                             for k in ("inp", "inn", "outa", "outb", "outc", "left", "tail",
                                       "dout")}
    c.info["pin_dx"] = [round(xv[PLATE] - pc, 3), round(xv[REF] - pc, 3)]
    c.info["pin_shapes"] = [[p[0], p[1], _snap(p[2] - xmin), _snap(p[3] - ybot),
                             _snap(p[4] - xmin), _snap(p[5] - ybot)] for p in pins]
    return c


if __name__ == "__main__":
    import gf180mcu

    gf180mcu.PDK.activate()
    comparator_sk().show()
