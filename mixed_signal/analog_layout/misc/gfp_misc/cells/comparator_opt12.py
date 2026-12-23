"""comparator_opt12 -- the 12-device Analog_top comparator, comparator_opt's floorplan.

Circuit: the subcircuit `comparator_d` of Analog_top/analog_top.spice as it
stands since 2026-11-18: mixed_signal/comparator's cell (the sized core +
one more output inverter XBUF5 / XBUF6, 12 devices) plus the bias diode
XREFP, 13 transistors, ports inp inn ibias dout vdd vss. The floating plate
is on **inp** (VREF on inn); dout falls once at the decision.

What changes against comparator_opt.py (the 11-device cell, plate on inn):

- the N buffer row is [vss XBUF1 outb] [outc XBUF3 vss XBUF5 dout], directly
  under PB's [bst XBUF2 outb] [outc XBUF4 vdd XBUF6 dout]: every buffer
  drain column stands over / under the column of the same net;
- the plate rules follow the plate to inp: inn (VREF, quiet) is the strap
  next to the diffusion, inp two levels out with level 1 empty, and the inp
  vertical is the one on the side away from outa / outb / outc / dout;
- the M3 verticals read ... outa | vss | bst | outb | vss | outc | vdd | dout:
  a grounded wire between outb and outc (across XBUF3 / XBUF4), and the vdd
  vertical, which already stands between outc and dout, runs down the whole
  length of both (across XBUF5 / XBUF6);
- outc is a new internal net (labelled on the band).

Everything else is comparator_opt's, as it describes itself:

- the pair is TWO rows of 12 fingers, back to back (comparator_d: one row
  of 24). The rows read ABBAAB over BAABBA: tail columns face tail columns,
  every drain column faces a drain column of the other device; common
  centroid in x and y; two dummy fingers at each end of both rows;
- ONE band between the two rows carries three tracks: tail | outa | tail.
  Both rows' `outa` drains land on the one middle track, so `outa` has half
  the track length and only the tail beside it on M2;
- `left` (the mirror's gate node) does not use that band: each row's `left`
  drains are joined by an M2 track over the row's own diffusion, behind the
  tail track as seen from `outa`. Capacitance from outa to left is a Miller
  capacitance around XLOADM, so it is kept off every outa wire;
- the M3 verticals read left | vss | outa | bst: a grounded M3 wire runs
  the length of the outa vertical between it and the left vertical, and
  another between the outb and dout verticals;
- the band's and the over-diffusion tracks are minimum-width M2 (0.28 um)
  with landings only where a via sits;
- the pair's dummy gates are tied to the tail column next to them (gate =
  source = drain = tail), so the pair rows carry no supply strap: `inn` is
  the strap next to the diffusion, `inp` (the plate) two levels out with
  nothing beside it;
- `dout` leaves at the bottom edge, next to its buffer; inp, inn and ibias
  at the top edge;
- two via stacks from each rail to its Metal4 strap, and tap columns under
  both straps, so the taps close on three sides of the N and of the P
  devices.

Floorplan, bottom to top:

    vss rail (M1) over the substrate tap
    N   [vss D vss XLOADD left D vss XLOADM outa D vss]  [vss XBUF1 outb] [outc XBUF3 vss XBUF5 dout]
        gates up
        gates down
    PB  [tail D tail D tail  BAABBA  D tail D tail]  [bst XBUF2 outb] [outc XBUF4 vdd XBUF6 dout]
        tracks: tail | outa | tail      (shared by PB and PA)
    PA  [tail D tail D tail  ABBAAB  D tail D tail]
        gates up
        gates down
    P2  [ibias D ibias XREFP vdd  XTAIL/XBST .. XTAIL tail D tail] [bst D bst XBST vdd D vdd]
    vdd rail (M1) over the n-well tap
"""

from __future__ import annotations

import gdsfactory as gf
from gf180mcu import LAYER

from . import comparator_d as base
from .comparator_d import (COL, CON, CON_PITCH, DUM, ENC, ENDCAP, G0, GAP, HEAD, IMP_X,
                           IMP_Y, LEVEL, NW_ENC, PAD, RAIL, SEG_GAP,
                           SIGNAL_PINS, STRAP, STRAP_W, T0, VIA, VPITCH, _color, _LBUF, _LP,
                           _seg_geom, _seg_width, _tap, _vwire)
from .inverter import _rect, _snap

TRK_W = 0.28            # band and over-diffusion tracks: M2.1 minimum width
LEVEL_S = 0.70          # band pitch: 0.38 landing + 0.32 to the next track
BUF_GAP = 1.00          # COMP to COMP, pair to XBUF2
CH_NP = 1.20            # N gate band to PB gate band (as comparator_d)
CH_PP = 0.80            # PA gate band (inn outermost) to P2 gate band
PIN_DX = 1.90           # inp / inn verticals: pair centre +- PIN_DX
T0B = 1.00              # band: diffusion edge to the outa track
SIDE_TAP = 0.40         # width of the tap column under a Metal4 strap
PAIR_DUM = 2            # dummy fingers at each end of a pair row
#- the pair nets collected over the diffusion: track centre from the band-side
#- edge of the diffusion. tail is the one next to the band, left behind it.
OVER = {"tail": 0.16, "left": 0.82}
#- the band between PB and PA, from PB upward: PB's tail columns end below
#- every PA column, PA's above every PB column
SHARED = ("outa",)
#- pair-row gate straps, from the diffusion outward; level 1 stays empty.
#- The plate is inp: it is the outer strap, with nothing beside it.
PAIR_STRAPS = {"tie_l": 0, "tie_r": 0, "inn": 0, "inp": 2}
PLATE, REF = "inp", "inn"
#- buffer gate straps in N and PB: outb (XBUF3 / XBUF4 gates) next to the
#- diffusion, outc (XBUF5 / XBUF6) two levels out. The outc strap overlaps the
#- outb strap in x (outc vertical left of XBUF3); on adjacent levels the two
#- ran 0.32 um apart, a Miller capacitance across XBUF3 / XBUF4.
BUF_STRAPS = {"outb": 0, "outc": 2}
#- bias row tracks: bst on the level next to the diffusion, so the XBST drain
#- columns, which run beside vdd columns, are the shortest. bst's capacitance
#- feeds XBUF2 while outb falls (the starved stage's slow edge here).
TRACKS_FORCED = {"P2": {"bst": 0}}
INTERNAL_NETS = ("left", "tail", "outa", "outb", "outc", "bst")
SHIELD_W = 0.28         # grounded M3 wire between two verticals
#- which grounded M3 shields are drawn (see the verticals section)
SHIELDS = ("outa_left", "outa_bst", "outb_outc", "outc_dout")
#- COMP to COMP between the two buffer diffusions of a row (XBUF1/2 | XBUF3..6):
#- the outb and outc verticals stand on their columns, the outb_outc shield
#- halfway; at SEG_GAP (1.0) the shield sat 0.35 um from each and added
#- ~1 fF to ground on outb
BUF_SEG_GAP = 2.00

PAIR_A, PAIR_B = "ABBAAB", "BAABBA"
PAIR_ROWS = ("PA", "PB")
#- pins on the bottom edge: the output, next to its buffer, and the plate. The
#- plate's vertical run to the top edge crossed the bias row's bst track; bst
#- swings while the starved stage switches, and 0.055 fF there cost 0.95 ns
#- (pex sensitivity, pair inp-bst). Below the pair at the plate's x there is
#- nothing but the vss rail. inn and ibias leave at the top.
BOTTOM_PINS = ("dout", "inp")


def _pair_seq(pattern):
    seq = ["tail"]
    for _ in range(PAIR_DUM):
        seq += [(DUM, "tail"), "tail"]
    for u in pattern:
        dev, g, d = ("XINP", "inp", "left") if u == "A" else ("XINN", "inn", "outa")
        seq += [(dev, g), d, (dev, g), "tail"]
    for _ in range(PAIR_DUM):
        seq += [(DUM, "tail"), "tail"]
    return seq


ROWS = {
    "N": dict(kind="n", gates="up", rail="vss", segs=[
        base.ROWS["N"]["segs"][0],      # the loads, between dummies (unchanged)
        dict(L=_LBUF, W=0.5, seq=["vss", ("XBUF1", "outa"), "outb"]),
        dict(L=_LBUF, W=0.5, seq=["outc", ("XBUF3", "outb"), "vss", ("XBUF5", "outc"), "dout"]),
    ]),
    "PB": dict(kind="p", gates="down", rail=None, segs=[
        dict(L=_LP, W=1.0, seq=_pair_seq(PAIR_B)),
        dict(L=_LBUF, W=1.0, seq=["bst", ("XBUF2", "outa"), "outb"]),
        dict(L=_LBUF, W=1.0, seq=["outc", ("XBUF4", "outb"), "vdd", ("XBUF6", "outc"), "dout"]),
    ]),
    "PA": dict(kind="p", gates="up", rail=None, segs=[
        dict(L=_LP, W=1.0, seq=_pair_seq(PAIR_A)),
    ]),
    "P2": base.ROWS["P2"],
}


def fingers():
    return base.fingers(ROWS)


def dummies():
    return base.dummies(ROWS)


def _levels(items, forced=None):
    """Levels for (net, x0, x1) items: `forced` first, the rest on the lowest
    level they fit on, else a new one. -> ({net: level}, count)."""
    ext = {n_: (a, b) for n_, a, b in items}
    lv, occ = {}, {}
    for n_, k in (forced or {}).items():
        if n_ in ext:
            lv[n_] = k
            occ.setdefault(k, []).append(ext[n_])
    for n_, a, b in sorted(items, key=lambda t: t[1]):
        if n_ in lv:
            continue
        nmax = max(occ) + 1 if occ else 0
        for k in range(nmax):
            if all(a >= e1 + GAP or b <= e0 - GAP for e0, e1 in occ.get(k, [])):
                break
        else:
            k = nmax
        lv[n_] = k
        occ.setdefault(k, []).append((a, b))
    for k, iv in occ.items():
        iv = sorted(iv)
        for (_a0, a1), (b0, _b1) in zip(iv, iv[1:]):
            if b0 < a1 + GAP - 1e-6:
                raise SystemExit(f"comparator_opt12: two wires overlap on level {k}")
    return lv, (max(occ) + 1 if occ else 0)


@gf.cell
def comparator_opt12() -> gf.Component:
    """Analog_top's 12-device comparator_d (+ XREFP): pins inp, inn, ibias
    (M3, top edge), dout (M3, bottom edge), vdd, vss (M1 rails, Metal4 straps)."""
    c = gf.Component()
    c.name = "comparator_opt12"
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
    xs[("PB", 1)] = _snap(pair_w + BUF_GAP)
    xs[("PB", 2)] = _snap(xs[("PB", 1)] + _seg_width(pb[1]) + BUF_SEG_GAP)
    xs[("PA", 0)] = 0.0
    pc = pair_w / 2
    b = ROWS["P2"]["segs"]
    xs[("P2", 0)] = 0.0
    xs[("P2", 1)] = _snap(_seg_width(b[0]) + SEG_GAP)
    #- the N buffers exactly under the P buffers (same widths, same column
    #- nets: outb under outb, outc under outc, dout under dout); the loads
    #- left of them
    n = ROWS["N"]["segs"]
    for i in (1, 2):
        if abs(_seg_width(n[i]) - _seg_width(pb[i])) > 1e-9:
            raise SystemExit("comparator_opt12: N and P buffer diffusions differ in width")
        xs[("N", i)] = xs[("PB", i)]
    xs[("N", 0)] = _snap(xs[("N", 1)] - SEG_GAP - _seg_width(n[0]))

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
        #- the plate's vertical on the side away from outa / outb / outc / dout
        PLATE: pc - PIN_DX,
        REF: pc + PIN_DX,
        "ibias": diff_x("P2", "ibias")[1],
        #- the vss column between the two loads: between the left and outa verticals
        "vss": [x for x in diff_x("N", "vss") if x_left < x < x_outa][0],
        "vdd": diff_x("PB", "vdd")[0],
        "outa": x_outa,
        "bst": diff_x("PB", "bst")[0],
        "outb": diff_x("PB", "outb")[0],
        "outc": diff_x("PB", "outc")[0],
        "dout": diff_x("PB", "dout")[0],
    }
    xv = {}
    last = None
    for net, x in sorted(pref.items(), key=lambda t: t[1]):
        x = x if last is None else max(x, last + VPITCH)
        xv[net] = _snap(x)
        last = xv[net]
    if not xv["outc"] < xv["vdd"] < xv["dout"]:
        raise SystemExit("comparator_opt12: the vdd vertical is not between outc and dout")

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
                    #- a pair dummy: tied to the end tail column on its side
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
            s_lvl, ns = _levels(s_items, {**PAIR_STRAPS, **BUF_STRAPS})
        elif rname == "N":
            s_lvl, ns = _levels(s_items, BUF_STRAPS)
        else:
            s_lvl, ns = _color(s_items)
        if rname in TRACKS_FORCED:
            t_lvl, nt = _levels(t_items, TRACKS_FORCED[rname])
        else:
            t_lvl, nt = _color(t_items)
        plan[rname] = dict(straps={n_: (a, b_) for n_, a, b_ in s_items}, s_lvl=s_lvl, ns=ns,
                           tracks={n_: (a, b_) for n_, a, b_ in t_items}, t_lvl=t_lvl, nt=nt)

    # ---------------- the band PB and PA share (tail, outa; PB's buffers)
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
    #- the OVER tracks of a pair row, over its own diffusion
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
    for (rname, i), g in geo.items():
        seg, row = g["seg"], ROWS[rname]
        L, W = seg["L"], seg["W"]
        eg, sg = y[rname]["eg"], y[rname]["sg"]
        cy0, cy1 = (eg - W, eg) if sg > 0 else (eg, eg + W)
        _rect(c, LAYER.comp, g["x0"], cy0, g["x1"], cy1)
        ncon = int((W - 2 * ENC - CON) // CON_PITCH) + 1
        ncon_min[row["kind"]] = min(ncon, ncon_min.get(row["kind"], ncon))
        yc0 = (cy0 + cy1) / 2 - (ncon - 1) * CON_PITCH / 2
        rail_lo, rail_hi = y["vss"] if row["rail"] == "vss" else (y["vdd"] if row["rail"] else (0, 0))
        nd = len(g["dx"])
        for j, (x, net) in enumerate(zip(g["dx"], seg["seq"][0::2])):
            for k in range(ncon):
                yc = yc0 + k * CON_PITCH
                _rect(c, LAYER.contact, x - CON / 2, yc - CON / 2, x + CON / 2, yc + CON / 2)
            c_lo = yc0 - CON / 2 - 0.06
            c_hi = yc0 + (ncon - 1) * CON_PITCH + CON / 2 + 0.06
            if is_pair(rname, i) and net in OVER:
                #- onto the row's track over the diffusion; the column stays inside
                via(1, x, yover[rname][net])
                over_x[rname][net].append(x)
                lo, hi = c_lo, c_hi
                if j in (0, nd - 1):
                    #- the end tail columns also reach the dummy-gate tie in the gate band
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
                #- the end tail columns also reach the dummy-gate tie in the gate band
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
        #- two landings closer than the M2 spacing: one landing-high piece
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

    #- tap columns under the Metal4 straps: p-tap from the vss rail up to the
    #- well, n-tap from the well's lower edge up to the vdd rail, both sides
    side_cuts = 0
    for x0 in (xmin + 0.4, xmax - 0.4 - SIDE_TAP):
        x1 = x0 + SIDE_TAP
        for implant, ya, yb_, m0, m1 in (
                (LAYER.pplus, y["vss"][1] - 0.3, nw_lo - 0.6, y["vss"][0], nw_lo - 0.6),
                (LAYER.nplus, nw_lo + 0.6, y["vdd"][0] + 0.3, nw_lo + 0.6, y["vdd"][1])):
            _rect(c, LAYER.comp, x0, ya, x1, yb_)
            _rect(c, implant, x0 - 0.16, ya - 0.16, x1 + 0.16, yb_ + 0.16)
            _rect(c, LAYER.metal1, x0, m0, x1, m1)
            #- contacts clear of the rail tap's own row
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
    #-   outb_outc  a vss wire between the outb and outc verticals (XBUF3 / XBUF4)
    #-   outa_bst   a vss wire in the slot left of the bst vertical (outa / outb)
    #-   outc_dout  the vdd vertical, between outc and dout, run down their
    #-              whole length (XBUF5 / XBUF6)
    yr = _snap(sum(y["vss"]) / 2)
    if "outa_left" in SHIELDS:
        _vwire(c, LAYER.metal3, xv["vss"], span["vss"][0], span["outa"][1], w=SHIELD_W)
    if "outb_outc" in SHIELDS:
        xsh = _snap((xv["outb"] + xv["outc"]) / 2)
        via(1, xsh, yr)
        via(2, xsh, yr)
        _vwire(c, LAYER.metal3, xsh, yr, min(span["outb"][1], span["outc"][1]), w=SHIELD_W)
    if "outc_dout" in SHIELDS:
        _vwire(c, LAYER.metal3, xv["vdd"], min(span["outc"][0], span["vdd"][0]), span["vdd"][1])
        span["vdd"] = (min(span["outc"][0], span["vdd"][0]), span["vdd"][1])
    if "outa_bst" in SHIELDS:
        xsh = _snap((xv["outa"] + xv["bst"]) / 2)
        via(1, xsh, yr)
        via(2, xsh, yr)
        _vwire(c, LAYER.metal3, xsh, yr, max(span["outa"][1], span["outb"][1]), w=SHIELD_W)

    pins = []
    for r_ in ("vss", "vdd"):
        lo, hi = y[r_]
        _rect(c, LAYER.metal1_label, xmin, lo, xmax, hi)
        c.add_label(r_, position=(_snap((xmin + xmax) / 2), _snap((lo + hi) / 2)),
                    layer=LAYER.metal1_label)
        pins.append((r_, "Metal1", xmin, lo, xmax, hi))
        #- Metal4 power strap over the whole height, two via stacks onto its rail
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
    #- internal nets by name, on a track that carries them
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
    c.info["track_um"] = {k: round(b_ - a, 3) for k, (a, b_) in sh_ext.items() if k in SHARED}
    c.info["vertical_um"] = {k: round(span[k][1] - span[k][0], 3)
                             for k in ("inp", "inn", "outa", "outb", "outc", "left", "tail",
                                       "dout")}
    #- [plate (inp), VREF (inn)] from the pair centre
    c.info["pin_dx"] = [round(xv[PLATE] - pc, 3), round(xv[REF] - pc, 3)]
    c.info["pin_shapes"] = [[p[0], p[1], _snap(p[2] - xmin), _snap(p[3] - ybot),
                             _snap(p[4] - xmin), _snap(p[5] - ybot)] for p in pins]
    return c


if __name__ == "__main__":
    import gf180mcu

    gf180mcu.PDK.activate()
    comparator_opt12().show()
