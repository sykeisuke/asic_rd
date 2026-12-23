"""comparator_d -- the Analog_top comparator as a gdsfactory layout.

Circuit: the subcircuit `comparator_d` of
../../../../Analog_top/analog_top.spice (PMOS 5T OTA + starved inverter +
output inverter + the bias diode XREFP, 11 transistors; ports
inp inn ibias dout vdd vss). The LVS reference is generated from that file
by ../../build.py; this file only declares what it draws in addition
(the dummy fingers, `dummies()`).

Unlike CMP_LP / INV_GF this cell does not use the plugin's transistors: the
matching rules of mixed_signal/comparator/CLAUDE.md need fingers of
different devices in one diffusion (interdigitated, common centroid,
dummies at both ends), which a one-device plugin cell cannot draw. Every
finger row is drawn here from the PDK layers (COMP, Poly2, Nplus/Pplus,
Nwell, contact, Metal1..3) with gf180mcu.drc's 3.3 V (LV) numbers.

A row is a list of segments; a segment is one COMP strip,
`[net, (device, gate net), net, (device, gate net), net, ...]`: diffusion
nets and fingers alternating, neighbouring fingers sharing the diffusion
between them. Each row has a gate side and a track side:

- gate side: every finger's poly runs out to the M1 strap of its gate net
  and is contacted there (one strap per gate net, at its own level; a poly
  finger passes under the straps of lower levels without a contact);
- track side: every S/D column runs out on M1 to the M2 track of its net
  (via1 at the track), or straight into the supply rail when the row's
  track side faces the rail of that net.

Strap and track levels are assigned by interval colouring, so two nets
share a level only where their extents do not overlap. Nets that span
rows are joined by one vertical M3 wire per net (via2 onto a track, a
via1 + via2 stack onto a strap or rail); the four signal pins run up to
the top edge on M3.

Floorplan, bottom to top:

    vss rail (M1) over the substrate tap
    N   [vss D vss XLOADD left D vss XLOADM outa D vss]  [outb XBUF1 vss XBUF3 dout]
        gates up
        gates down
    P1  [tail D tail  XINP/XINN ABBA ABBA ABBA  D tail]  [bst XBUF2 outb] [dout XBUF4 vdd]
    P2  [ibias D ibias XREFP vdd  XTAIL/XBST pairs .. XTAIL tail D tail] [bst D bst XBST vdd D vdd]
        gates down
    vdd rail (M1) over the n-well tap

Matching (comparator/CLAUDE.md, "Layout intent"): XINP / XINN are 24
fingers in units of two, ABBA ABBA ABBA, common centroid on one tail
diffusion, a dummy at each end; XLOADD / XLOADM are single fingers in the
same orientation (source left, drain right), each between two dummies;
XTAIL / XBST / XREFP are 1 um fingers of one L in one row, ratio by finger
count (11 : 5 : 1), dummies at both ends of each diffusion. Three
single-finger devices with odd counts cannot all end on a shared drain,
so the bias row is two diffusions (XBST's fifth finger in the second).
"""

from __future__ import annotations

import gdsfactory as gf
from gf180mcu import LAYER

from .inverter import _rect, _snap

# ---- gf180mcu.drc numbers (um), 3.3 V devices
CON = 0.22              # CO.1
CON_PITCH = 0.47        # CO.2a 0.25 space
ENC = 0.07              # CO.3 / CO.4 poly / COMP enclosure of contact
SD = 0.52               # S/D between two gates: CO.7 0.15 + CO 0.22 + 0.15
SD_END = 0.44           # end S/D: CO.7 0.15 + CO 0.22 + CO.4 0.07 (DF.6 0.24)
COL = 0.34              # M1 S/D column: CO.6a end-of-line rule is for < 0.34
VIA = 0.26              # V1.1 / V2.1
PAD = 0.38              # via landing, 0.06 enclosure (V*.3c / V*.4b)
HEAD = 0.36             # poly head under a gate contact: CO 0.22 + 2 x CO.3
ENDCAP = 0.24           # PL.4 0.22
G0 = 0.45               # first gate strap centre from COMP: CO.8 0.17, M1.2a 0.23
T0 = 0.50               # first track centre from COMP
LEVEL = 0.70            # strap / track pitch: 0.38 wire + M2.2a 0.28
GAP = 0.45              # same-level spacing between two wires' ends
IMP_X = 0.18            # NP.5b / PP.5b 0.16
IMP_Y = 0.30            # NP.5a / PP.5a 0.23 over the gate end cap
NW_ENC = 0.43           # DF.4c
RAIL = 0.80
VPITCH = 0.80           # M3 verticals: 0.38 wire + 0.28 + margin
SEG_GAP = 1.00          # COMP to COMP between segments (DF.3a 0.28)
STRAP_W = 1.20          # Metal4 power strap: LibreLane's PDN lands Metal5 on it
STRAP = 2.20            # width of the side zone that holds one strap

PORTS = ("inp", "inn", "ibias", "dout", "vdd", "vss")
SIGNAL_PINS = ("inp", "inn", "ibias", "dout")
INTERNAL_NETS = ("left", "tail", "outa", "outb", "bst")

DUM = "DUMMY"

# ---- the rows. (device, gate) fingers between diffusion nets.
_LP, _LB, _LN, _LBUF = 0.32, 0.28, 0.36, 0.36


def _pair_seq():
    seq = ["tail", (DUM, "vdd"), "tail"]
    for u in "ABBAABBAABBA":
        dev, g, d = ("XINP", "inp", "left") if u == "A" else ("XINN", "inn", "outa")
        seq += [(dev, g), d, (dev, g), "tail"]
    seq += [(DUM, "vdd"), "tail"]
    return seq


def _bias_seq():
    seq = ["ibias", (DUM, "vdd"), "ibias", ("XREFP", "ibias"), "vdd"]
    for u in "TBTTBTT":
        dev, d = ("XTAIL", "tail") if u == "T" else ("XBST", "bst")
        seq += [(dev, "ibias"), d, (dev, "ibias"), "vdd"]
    seq += [("XTAIL", "ibias"), "tail", (DUM, "vdd"), "tail"]
    return seq


ROWS = {
    "N": dict(kind="n", gates="up", rail="vss", segs=[
        dict(L=_LN, W=0.5, seq=["vss", (DUM, "vss"), "vss", ("XLOADD", "left"), "left",
                                (DUM, "vss"), "vss", ("XLOADM", "left"), "outa",
                                (DUM, "vss"), "vss"]),
        dict(L=_LBUF, W=0.5, seq=["outb", ("XBUF1", "outa"), "vss", ("XBUF3", "outb"), "dout"]),
    ]),
    "P1": dict(kind="p", gates="down", rail=None, segs=[
        dict(L=_LP, W=1.0, seq=_pair_seq()),
        dict(L=_LBUF, W=1.0, seq=["bst", ("XBUF2", "outa"), "outb"]),
        dict(L=_LBUF, W=1.0, seq=["dout", ("XBUF4", "outb"), "vdd"]),
    ]),
    "P2": dict(kind="p", gates="down", rail="vdd", segs=[
        dict(L=_LB, W=1.0, seq=_bias_seq()),
        dict(L=_LB, W=1.0, seq=["bst", (DUM, "vdd"), "bst", ("XBST", "ibias"), "vdd",
                                (DUM, "vdd"), "vdd"]),
    ]),
}


def _seg_width(seg):
    n = len(seg["seq"]) // 2
    return round(2 * SD_END + n * seg["L"] + (n - 1) * SD, 4)


def _seg_geom(seg, xs):
    """Gate left edges and S/D contact-column centres of a segment at xs."""
    L, seq = seg["L"], seg["seq"]
    n = len(seq) // 2
    gx = [xs + SD_END + i * (L + SD) for i in range(n)]
    xe = xs + _seg_width(seg)
    dx = [xs + ENC + CON / 2] + [g + L + SD / 2 for g in gx[:-1]] + [xe - ENC - CON / 2]
    return [_snap(v) for v in gx], [_snap(v) for v in dx], _snap(xe)


def _dummy_seg(rail, n, L, W):
    """A diffusion of n dummy fingers, gates and S/D on the row's supply."""
    seq = [rail]
    for _ in range(n):
        seq += [(DUM, rail), rail]
    return dict(L=L, W=W, seq=seq)


def _span(segs):
    return sum(_seg_width(s) for s in segs) + SEG_GAP * (len(segs) - 1)


def _fit(width, L):
    """Most dummy fingers of length L whose diffusion fits in width."""
    return max(int((width - 2 * SD_END + SD) // (L + SD)), 0)


def _rows1():
    """The same devices in TWO rows, one PMOS and one NMOS (comparator_pnr1).

    P: the bias diffusion | the pair | XBUF2 | XBUF4 | XBST's fifth finger,
    then PMOS dummies (the bias row's L and W) until the two sides of the
    pair are equally wide, so the pair sits in the middle of the row.
    N: the loads and the buffers in the middle, NMOS dummies (the row's L
    and W) on both sides, as many on each, until the row is as long as P.
    Every segment keeps its matching (ABBA pair, 11 : 5 : 1, the loads
    between dummies); only the dummy diffusions are new."""
    pair, buf2, buf4 = ROWS["P1"]["segs"]
    bias, bst = ROWS["P2"]["segs"]
    left, right = [bias], [buf2, buf4, bst]
    short = _span(left) - _span(right) - SEG_GAP
    n = _fit(short, bias["L"])
    if n:
        right.append(_dummy_seg("vdd", n, bias["L"], bias["W"]))
    psegs = left + [pair] + right
    nsegs = ROWS["N"]["segs"]
    side = (_span(psegs) - _span(nsegs)) / 2 - SEG_GAP
    m = _fit(side, nsegs[0]["L"])
    if m:
        dn = _dummy_seg("vss", m, nsegs[0]["L"], nsegs[0]["W"])
        nsegs = [dn] + nsegs + [dict(dn)]
    return {"N": dict(kind="n", gates="up", rail="vss", segs=nsegs),
            "P": dict(kind="p", gates="down", rail="vdd", segs=psegs)}


ROWS1 = _rows1()


def fingers(rows=None):
    """Every drawn finger: (row, device, gate, net left, net right, L, W).

    The device name is DUMMY for a dummy. build.py checks the real ones
    against comparator_d device by device. rows: ROWS (default) or ROWS1."""
    out = []
    for rname, row in (rows or ROWS).items():
        for seg in row["segs"]:
            seq = seg["seq"]
            for i in range(1, len(seq), 2):
                dev, g = seq[i]
                out.append((rname, dev, g, seq[i - 1], seq[i + 1], seg["L"], seg["W"]))
    return out


def dummies(rows=None):
    """The dummy fingers as reference devices: (d, g, s, b, model, L, W)."""
    rows = rows or ROWS
    out = []
    for rname, dev, g, nl, nr, L, W in fingers(rows):
        if dev == DUM:
            kind = rows[rname]["kind"]
            out.append((nl, g, nr, "vdd" if kind == "p" else "vss",
                        "pfet_03v3" if kind == "p" else "nfet_03v3", L, W))
    return out


def _color(items):
    """Interval colouring: items (net, x0, x1) -> {net: level}."""
    level_end = []
    out = {}
    for net, x0, x1 in sorted(items, key=lambda t: t[1]):
        for k, end in enumerate(level_end):
            if x0 >= end + GAP:
                level_end[k] = x1
                out[net] = k
                break
        else:
            out[net] = len(level_end)
            level_end.append(x1)
    return out, len(level_end)


@gf.cell
def comparator_d() -> gf.Component:
    """Analog_top's comparator_d: pins inp, inn, ibias, dout (M3, top edge),
    vdd, vss (M1 rails)."""
    c = gf.Component()
    c.name = "comparator_d"

    # ---------------- x placement of the segments
    xs = {}
    p1 = ROWS["P1"]["segs"]
    xs[("P1", 0)] = 0.0
    p1_end = _seg_width(p1[0])
    xs[("P1", 1)] = _snap(p1_end + 3.4)        # room for the outa / vdd verticals
    xs[("P1", 2)] = _snap(xs[("P1", 1)] + _seg_width(p1[1]) + SEG_GAP)
    pc = p1_end / 2
    n = ROWS["N"]["segs"]
    xs[("N", 0)] = _snap(pc - _seg_width(n[0]) / 2)
    b = ROWS["P2"]["segs"]
    xs[("P2", 0)] = _snap(pc - _seg_width(b[0]) / 2)
    xs[("P2", 1)] = _snap(xs[("P2", 0)] + _seg_width(b[0]) + SEG_GAP)
    #- XBUF1's drain (outb) under XBUF2's drain
    _, dx_p1b, _ = _seg_geom(p1[1], xs[("P1", 1)])
    xs[("N", 1)] = _snap(dx_p1b[1] - (ENC + CON / 2))

    geo = {}
    for rname, row in ROWS.items():
        for i, seg in enumerate(row["segs"]):
            gx, dx, xe = _seg_geom(seg, xs[(rname, i)])
            geo[(rname, i)] = dict(seg=seg, x0=xs[(rname, i)], x1=xe, gx=gx, dx=dx)

    def diff_x(rname, net):
        return [x for (r, i), g in geo.items() if r == rname
                for x, nn in zip(g["dx"], g["seg"]["seq"][0::2]) if nn == net]

    def gate_x(rname, net):
        out = []
        for (r, i), g in geo.items():
            if r != rname:
                continue
            L = g["seg"]["L"]
            for x, f in zip(g["gx"], g["seg"]["seq"][1::2]):
                if f[1] == net:
                    out.append(x + L / 2)
        return out

    # ---------------- vertical (M3) positions, one per net that spans rows
    #   (net, preferred x); the spreader keeps VPITCH between neighbours
    g_p1 = geo[("P1", 0)]
    pref = {
        "left": diff_x("N", "left")[0],
        "tail": pc + 1.0,
        "inp": pc - 5.5,
        "inn": pc + 5.5,
        "ibias": diff_x("P2", "ibias")[1],
        "vss": geo[("N", 0)]["x0"] - 0.6,
        "vdd": g_p1["x1"] + 1.0,
        "outa": g_p1["x1"] + 2.2,
        "bst": diff_x("P1", "bst")[0],
        "outb": diff_x("P1", "outb")[0],
        "dout": diff_x("P1", "dout")[0],
    }
    xv = {}
    last = None
    for net, x in sorted(pref.items(), key=lambda t: t[1]):
        x = x if last is None else max(x, last + VPITCH)
        xv[net] = _snap(x)
        last = xv[net]

    # ---------------- per row: which nets need a strap / a track, and their extents
    plan = {}
    for rname, row in ROWS.items():
        straps, tracks = {}, {}
        for (r, i), g in geo.items():
            if r != rname:
                continue
            L = g["seg"]["L"]
            for x, f in zip(g["gx"], g["seg"]["seq"][1::2]):
                straps.setdefault(f[1], []).append(x + L / 2)
            for x, nn in zip(g["dx"], g["seg"]["seq"][0::2]):
                if nn != row["rail"]:
                    tracks.setdefault(nn, []).append(x)
        for d in (straps, tracks):
            for net, xl in d.items():
                if net in xv:
                    xl.append(xv[net])
        s_items = [(n_, min(v) - PAD / 2, max(v) + PAD / 2) for n_, v in straps.items()]
        t_items = [(n_, min(v) - PAD / 2, max(v) + PAD / 2) for n_, v in tracks.items()]
        s_lvl, ns = _color(s_items)
        t_lvl, nt = _color(t_items)
        plan[rname] = dict(straps={n_: (a, b_) for n_, a, b_ in s_items}, s_lvl=s_lvl, ns=ns,
                           tracks={n_: (a, b_) for n_, a, b_ in t_items}, t_lvl=t_lvl, nt=nt)

    # ---------------- y stacking
    def band(n_):            # centre of the outermost level, from the first
        return LEVEL * max(n_ - 1, 0)

    wmax = {r: max(s["W"] for s in ROWS[r]["segs"]) for r in ROWS}
    y = {}
    y["vss"] = (0.0, RAIL)
    # N: tracks down to the vss rail, gates up
    pn = plan["N"]
    et = RAIL + 0.23 + PAD / 2 + band(pn["nt"]) + T0          # COMP bottom
    y["N"] = dict(eg=et + wmax["N"], sg=+1)
    gtop_n = y["N"]["eg"] + G0 + band(pn["ns"]) + HEAD / 2
    # P1: gates down, tracks up
    pp = plan["P1"]
    eg = gtop_n + 1.2 + G0 + band(pp["ns"]) + HEAD / 2
    y["P1"] = dict(eg=eg, sg=-1)
    ttop_p1 = eg + wmax["P1"] + T0 + band(pp["nt"]) + PAD / 2
    # P2: gates down, tracks up to the vdd rail
    pb = plan["P2"]
    eg = ttop_p1 + 0.45 + G0 + band(pb["ns"]) + HEAD / 2
    y["P2"] = dict(eg=eg, sg=-1)
    ttop_p2 = eg + wmax["P2"] + T0 + band(pb["nt"]) + PAD / 2
    yb = _snap(ttop_p2 + 0.23)
    y["vdd"] = (yb, yb + RAIL)
    for r in ("N", "P1", "P2"):
        y[r]["eg"] = _snap(y[r]["eg"])

    def strap_y(r, net):
        return _snap(y[r]["eg"] + y[r]["sg"] * (G0 + LEVEL * plan[r]["s_lvl"][net]))

    def track_y(r, net):
        et_ = y[r]["eg"] - y[r]["sg"] * wmax[r]
        return _snap(et_ - y[r]["sg"] * (T0 + LEVEL * plan[r]["t_lvl"][net]))

    # ---------------- draw the rows
    for (rname, i), g in geo.items():
        seg, row = g["seg"], ROWS[rname]
        L, W = seg["L"], seg["W"]
        eg, sg = y[rname]["eg"], y[rname]["sg"]
        cy0, cy1 = (eg - W, eg) if sg > 0 else (eg, eg + W)
        _rect(c, LAYER.comp, g["x0"], cy0, g["x1"], cy1)
        # contacts and M1 columns on every S/D
        ncon = int((W - 2 * ENC - CON) // CON_PITCH) + 1
        yc0 = (cy0 + cy1) / 2 - (ncon - 1) * CON_PITCH / 2
        rail_lo, rail_hi = y["vss"] if row["rail"] == "vss" else (y["vdd"] if row["rail"] else (0, 0))
        for x, net in zip(g["dx"], seg["seq"][0::2]):
            for k in range(ncon):
                yc = yc0 + k * CON_PITCH
                _rect(c, LAYER.contact, x - CON / 2, yc - CON / 2, x + CON / 2, yc + CON / 2)
            c_lo = yc0 - CON / 2 - 0.06
            c_hi = yc0 + (ncon - 1) * CON_PITCH + CON / 2 + 0.06
            if net == row["rail"]:
                end = rail_hi if sg > 0 else rail_lo
            else:
                end = track_y(rname, net)
                _via(c, 1, x, end)
            lo, hi = (min(c_lo, end), c_hi) if sg > 0 else (c_lo, max(c_hi, end))
            _rect(c, LAYER.metal1, x - COL / 2, lo, x + COL / 2, hi)
        # gates: poly from the track-side end cap to the strap, head + contact there
        for x, f in zip(g["gx"], seg["seq"][1::2]):
            ys = strap_y(rname, f[1])
            pe = cy0 - ENDCAP if sg > 0 else cy1 + ENDCAP
            _rect(c, LAYER.poly2, x, min(pe, ys), x + L, max(pe, ys))
            xc = x + L / 2
            hw = max(L, HEAD) / 2
            _rect(c, LAYER.poly2, xc - hw, ys - HEAD / 2, xc + hw, ys + HEAD / 2)
            _rect(c, LAYER.contact, xc - CON / 2, ys - CON / 2, xc + CON / 2, ys + CON / 2)

    # straps (M1) and tracks (M2)
    for r in ROWS:
        for net, (a, b_) in plan[r]["straps"].items():
            ys = strap_y(r, net)
            _rect(c, LAYER.metal1, a, ys - PAD / 2, b_, ys + PAD / 2)
        for net, (a, b_) in plan[r]["tracks"].items():
            yt = track_y(r, net)
            _rect(c, LAYER.metal2, a, yt - PAD / 2, b_, yt + PAD / 2)

    # ---------------- extents, rails, taps, implants, well
    comps = [(g["x0"], g["x1"]) for g in geo.values()]
    #- 1 um clear of the devices and verticals, then a STRAP-wide zone on
    #- each side for the Metal4 power strap (vdd left, vss right)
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

    bn, b1, b2 = row_box("N"), row_box("P1"), row_box("P2")
    _rect(c, LAYER.nplus, bn[0] - IMP_X, bn[1] - IMP_Y, bn[2] + IMP_X, bn[3] + 0.1)
    p_lo = b1[1] - 0.1
    _rect(c, LAYER.pplus, min(b1[0], b2[0]) - IMP_X, p_lo,
          max(b1[2], b2[2]) + IMP_X, b2[3] + IMP_Y)
    nw_lo = min(p_lo, y["P1"]["eg"] - NW_ENC)
    nw_hi = y["vdd"][1] - 0.2 + NW_ENC
    _rect(c, LAYER.nwell, xmin, nw_lo, xmax, nw_hi)

    # ---------------- verticals (M3) and their landings
    ytop = _snap(nw_hi)
    for net, x in xv.items():
        ys_ = []
        for r in ROWS:
            if net in plan[r]["tracks"]:
                yt = track_y(r, net)
                _via(c, 2, x, yt)
                ys_.append(yt)
            if net in plan[r]["straps"]:
                yg = strap_y(r, net)
                _via(c, 1, x, yg)
                _via(c, 2, x, yg)
                ys_.append(yg)
        if net in ("vss", "vdd"):
            yr = _snap(sum(y[net]) / 2)
            _via(c, 1, x, yr)
            _via(c, 2, x, yr)
            ys_.append(yr)
        if net in SIGNAL_PINS:
            ys_.append(ytop - PAD / 2)
        _vwire(c, LAYER.metal3, x, min(ys_), max(ys_))
        if net in SIGNAL_PINS:
            _rect(c, LAYER.metal3_label, x - PAD / 2, ytop - 0.6, x + PAD / 2, ytop)
            c.add_label(net, position=(x, _snap(ytop - 0.3)), layer=LAYER.metal3_label)

    ybot = _snap(min(-0.2, bn[1] - IMP_Y - 0.2))
    pins = []
    for r_ in ("vss", "vdd"):
        lo, hi = y[r_]
        _rect(c, LAYER.metal1_label, xmin, lo, xmax, hi)
        c.add_label(r_, position=(_snap((xmin + xmax) / 2), _snap((lo + hi) / 2)),
                    layer=LAYER.metal1_label)
        pins.append((r_, "Metal1", xmin, lo, xmax, hi))
        # Metal4 power strap over the whole height, one via stack onto its rail
        sx0 = xmin + 0.5 if r_ == "vdd" else xmax - 0.5 - STRAP_W
        sx1 = sx0 + STRAP_W
        sy0, sy1 = ybot + 0.3, ytop - 0.3
        _rect(c, LAYER.metal4, sx0, sy0, sx1, sy1)
        _rect(c, LAYER.metal4_label, sx0, sy0, sx1, sy1)
        xs_ = _snap((sx0 + sx1) / 2)
        ys_ = _snap((lo + hi) / 2)
        for k in (1, 2, 3):
            _via(c, k, xs_, ys_)
        c.add_label(r_, position=(xs_, _snap(ys_ + 3.0 if r_ == "vss" else ys_ - 3.0)),
                    layer=LAYER.metal4_label)
        pins.append((r_, "Metal4", sx0, sy0, sx1, sy1))
    for net in SIGNAL_PINS:
        pins.append((net, "Metal3", xv[net] - PAD / 2, ytop - 0.6, xv[net] + PAD / 2, ytop))
    #- internal nets by name, on a track that carries them
    for net in INTERNAL_NETS:
        for r in ("P1", "N", "P2"):
            if net in plan[r]["tracks"]:
                c.add_label(net, position=(xv[net], track_y(r, net)), layer=LAYER.metal2_label)
                break

    # ---------------- outline (PR boundary, GDS 0/0), what LibreLane's
    #   Magic.StreamOut and the LEF read as the macro's size
    c.add_polygon([(xmin, ybot), (xmax, ybot), (xmax, ytop), (xmin, ytop)], layer=(0, 0))

    #- move the outline's lower left corner to the origin (LEF ORIGIN 0 0)
    import klayout.db as kdb
    c.kdb_cell.transform(kdb.DTrans(-xmin, -ybot))
    w, h = _snap(xmax - xmin), _snap(ytop - ybot)

    c.info["devices_real"] = sum(1 for f in fingers() if f[1] != DUM)
    c.info["dummies"] = len(dummies())
    c.info["levels"] = {r: (plan[r]["ns"], plan[r]["nt"]) for r in ROWS}
    c.info["size_um"] = [w, h]
    #- (net, LEF layer, x0, y0, x1, y1) in the moved frame, for the LEF
    c.info["pin_shapes"] = [[p[0], p[1], _snap(p[2] - xmin), _snap(p[3] - ybot),
                             _snap(p[4] - xmin), _snap(p[5] - ybot)] for p in pins]
    return c


def _via(c, lower, x, y):
    """via1 (lower=1) or via2 (lower=2) at (x, y) with PAD landings on both metals."""
    lo, hi, cut = {1: (LAYER.metal1, LAYER.metal2, LAYER.via1),
                   2: (LAYER.metal2, LAYER.metal3, LAYER.via2),
                   3: (LAYER.metal3, LAYER.metal4, LAYER.via3)}[lower]
    h, p = VIA / 2, PAD / 2
    _rect(c, cut, x - h, y - h, x + h, y + h)
    _rect(c, lo, x - p, y - p, x + p, y + p)
    _rect(c, hi, x - p, y - p, x + p, y + p)


def _vwire(c, layer, x, y0, y1, w=PAD):
    _rect(c, layer, x - w / 2, min(y0, y1) - w / 2, x + w / 2, max(y0, y1) + w / 2)


def _tap(c, implant, x0, y0, x1, y1):
    """Contacted COMP with its implant under a rail (substrate / well tie)."""
    _rect(c, LAYER.comp, x0, y0, x1, y1)
    _rect(c, implant, x0 - 0.16, y0 - 0.16, x1 + 0.16, y1 + 0.16)
    n = int(((x1 - x0) - 2 * ENC - CON) // 0.5) + 1
    xs = (x0 + x1) / 2 - (n - 1) * 0.5 / 2
    yc = (y0 + y1) / 2
    for i in range(n):
        xc = xs + i * 0.5
        _rect(c, LAYER.contact, xc - CON / 2, yc - CON / 2, xc + CON / 2, yc + CON / 2)


if __name__ == "__main__":
    import gf180mcu

    gf180mcu.PDK.activate()
    comparator_d().show()
