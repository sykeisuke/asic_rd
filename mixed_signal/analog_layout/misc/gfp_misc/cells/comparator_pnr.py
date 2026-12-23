"""comparator_d for LibreLane place and route: one gdsfactory macro per row.

The split of work follows K. Guan, "A Procedural Approach to Mixed-Signal
Layout: Hybrid GDSFactory and OpenROAD Integration with Fine-Grained LEF
Abstraction" (ICCAD 2026): gdsfactory draws the devices, OpenROAD (inside
LibreLane) places the blocks and routes between them, and the two exchange
nothing but GDS and LEF.

Here the blocks are the three finger rows of ./comparator_d.py, drawn by
the same row description (`ROWS`, same devices, same dummies, so the same
LVS reference). What each row macro adds over the row in the hand-routed
cell:

- its own supply rail on the track side with a tap under it (N: vss over
  a P+ substrate tap; P1, P2: vdd over an N+ well tap, each P row in its
  own n-well), so the row is a complete block;
- every net that leaves the row, the supply included, on ONE Metal3 pin at
  the gate-side edge: an M3 stub from the net's landings (via2 on its
  track, via1+via2 on its strap, the via stack on the rail) out to the
  edge. A net that has a strap and a track in the same row (left, outa,
  outb in N; outa, outb in P1; ibias in P2; the dummies' supply strap) is
  joined by that stub inside the macro.

Pins sit on the routing grid of gf180mcu_as_sc_mcu7t3v3 (Metal3 x offset
0.28, pitch 0.56); LibreLane places each macro at a multiple of 0.56.
The supplies are routed by the signal router like any other net: these
blocks draw microamps and there are no standard cells to power.
"""

from __future__ import annotations

import gdsfactory as gf
from gf180mcu import LAYER

from .comparator_d import (G0, HEAD, IMP_X, IMP_Y, LEVEL, NW_ENC, PAD, RAIL, ROWS, ROWS1, SD, SEG_GAP, T0,  # noqa: F401
                           CON, CON_PITCH, COL, ENC, ENDCAP, _color, _seg_geom, _tap, _via, _vwire)
from .inverter import _rect, _snap

TRACK = 0.56            # Metal3 routing pitch (as_sc tracks.info)
TOFF = 0.28             # Metal3 track offset
PIN_PITCH = 2 * TRACK   # one free track between two stubs
PIN_LEN = 0.80          # pin rectangle, inward from the edge
PIN_ZONE = 1.00         # from the gate band to the edge
MARGIN = 1.00           # devices / stubs to the side edges

RAIL_NET = {"N": "vss", "P1": "vdd", "P2": "vdd"}
NAMES = {"N": "cmp_row_n", "P1": "cmp_row_p1", "P2": "cmp_row_p2"}
#- ROWS1 (comparator_d.py): one NMOS row, one PMOS row, for comparator_pnr1
NAMES1 = {"N": "cmp_row1_n", "P": "cmp_row1_p"}


def _band(n):
    return LEVEL * max(n - 1, 0)


def row_nets(rname, rows=None):
    """Nets the row touches, in a fixed order: its pins."""
    seen = []
    for seg in (rows or ROWS)[rname]["segs"]:
        for i, item in enumerate(seg["seq"]):
            net = item[1] if i % 2 else item
            if net not in seen:
                seen.append(net)
    return seen


def _row_cell(rname: str, rows=None, names=None) -> gf.Component:
    rows, names = rows or ROWS, names or NAMES
    row = rows[rname]
    rail = row.get("rail") or RAIL_NET[rname]
    sg = +1 if row["gates"] == "up" else -1
    c = gf.Component()
    c.name = names[rname]

    # ---- x: segments left to right
    geo, x = [], MARGIN + 0.5
    for seg in row["segs"]:
        gx, dx, xe = _seg_geom(seg, _snap(x))
        geo.append(dict(seg=seg, x0=_snap(x), x1=xe, gx=gx, dx=dx))
        x = xe + SEG_GAP

    straps, tracks = {}, {}
    for g in geo:
        L = g["seg"]["L"]
        for gx, f in zip(g["gx"], g["seg"]["seq"][1::2]):
            straps.setdefault(f[1], []).append(gx + L / 2)
        for dx, net in zip(g["dx"], g["seg"]["seq"][0::2]):
            if net != rail:
                tracks.setdefault(net, []).append(dx)

    # ---- one stub per net, on the Metal3 grid, PIN_PITCH apart
    nets = row_nets(rname, rows)
    pref = {}
    for net in nets:
        xs = straps.get(net, []) + tracks.get(net, [])
        pref[net] = sum(xs) / len(xs) if xs else geo[0]["x0"]
    xv, last = {}, None
    for net, p in sorted(pref.items(), key=lambda t: t[1]):
        k = max(round((p - TOFF) / TRACK), 2)
        xk = TOFF + k * TRACK
        if last is not None and xk < last + PIN_PITCH - 1e-9:
            xk = last + PIN_PITCH
        xv[net] = _snap(xk)
        last = xv[net]
    for d in (straps, tracks):
        for net, xl in d.items():
            xl.append(xv[net])

    s_items = [(n, min(v) - PAD / 2, max(v) + PAD / 2) for n, v in straps.items()]
    t_items = [(n, min(v) - PAD / 2, max(v) + PAD / 2) for n, v in tracks.items()]
    s_lvl, ns = _color(s_items)
    t_lvl, nt = _color(t_items)

    # ---- y: the gate-side edge carries the pins, the rail is on the track side
    wmax = max(s["W"] for s in row["segs"])
    if sg > 0:                                   # N: rail at the bottom
        rail_y = (0.0, RAIL)
        et = RAIL + 0.23 + PAD / 2 + _band(nt) + T0
        eg = _snap(et + wmax)
        gfar = eg + G0 + _band(ns) + HEAD / 2
        y_edge = _snap(gfar + PIN_ZONE)          # top edge, pins
        y_lo, y_hi = 0.0, y_edge
    else:                                        # P: pins at the bottom, rail on top
        eg = _snap(PIN_ZONE + HEAD / 2 + _band(ns) + G0)
        gfar = eg - (G0 + _band(ns) + HEAD / 2)
        ttop = eg + wmax + T0 + _band(nt) + PAD / 2
        rl = _snap(ttop + 0.23)
        rail_y = (rl, rl + RAIL)
        y_edge = 0.0
        y_lo, y_hi = 0.0, _snap(rl + RAIL - 0.2 + NW_ENC)

    def strap_y(net):
        return _snap(eg + sg * (G0 + LEVEL * s_lvl[net]))

    def track_y(net):
        return _snap(eg - sg * wmax - sg * (T0 + LEVEL * t_lvl[net]))

    # ---- devices (as comparator_d draws them)
    for g in geo:
        seg = g["seg"]
        L, W = seg["L"], seg["W"]
        cy0, cy1 = (eg - W, eg) if sg > 0 else (eg, eg + W)
        _rect(c, LAYER.comp, g["x0"], cy0, g["x1"], cy1)
        ncon = int((W - 2 * ENC - CON) // CON_PITCH) + 1
        yc0 = (cy0 + cy1) / 2 - (ncon - 1) * CON_PITCH / 2
        for dx, net in zip(g["dx"], seg["seq"][0::2]):
            for k in range(ncon):
                yc = yc0 + k * CON_PITCH
                _rect(c, LAYER.contact, dx - CON / 2, yc - CON / 2, dx + CON / 2, yc + CON / 2)
            c_lo = yc0 - CON / 2 - 0.06
            c_hi = yc0 + (ncon - 1) * CON_PITCH + CON / 2 + 0.06
            if net == rail:
                end = rail_y[1] - 0.1 if sg > 0 else rail_y[0] + 0.1
            else:
                end = track_y(net)
                _via(c, 1, dx, end)
            lo, hi = (min(c_lo, end), c_hi) if sg > 0 else (c_lo, max(c_hi, end))
            _rect(c, LAYER.metal1, dx - COL / 2, lo, dx + COL / 2, hi)
        for gx, f in zip(g["gx"], seg["seq"][1::2]):
            ys = strap_y(f[1])
            pe = cy0 - ENDCAP if sg > 0 else cy1 + ENDCAP
            _rect(c, LAYER.poly2, gx, min(pe, ys), gx + L, max(pe, ys))
            xc = gx + L / 2
            hw = max(L, HEAD) / 2
            _rect(c, LAYER.poly2, xc - hw, ys - HEAD / 2, xc + hw, ys + HEAD / 2)
            _rect(c, LAYER.contact, xc - CON / 2, ys - CON / 2, xc + CON / 2, ys + CON / 2)

    for net, a, b in s_items:
        ys = strap_y(net)
        _rect(c, LAYER.metal1, a, ys - PAD / 2, b, ys + PAD / 2)
    for net, a, b in t_items:
        yt = track_y(net)
        _rect(c, LAYER.metal2, a, yt - PAD / 2, b, yt + PAD / 2)

    # ---- extents, rail, tap, implant, well
    x_hi = _snap(max(max(g["x1"] for g in geo), max(xv.values()) + PAD / 2) + MARGIN)
    _rect(c, LAYER.metal1, 0, rail_y[0], x_hi, rail_y[1])
    _tap(c, LAYER.pplus if rail == "vss" else LAYER.nplus,
         0.4, rail_y[0] + 0.2, x_hi - 0.4, rail_y[1] - 0.2)
    x0d, x1d = min(g["x0"] for g in geo), max(g["x1"] for g in geo)
    cfar = eg - sg * wmax
    imp = LAYER.nplus if row["kind"] == "n" else LAYER.pplus
    if sg > 0:
        _rect(c, imp, x0d - IMP_X, cfar - IMP_Y, x1d + IMP_X, gfar + 0.1)
    else:
        _rect(c, imp, x0d - IMP_X, gfar - 0.1, x1d + IMP_X, cfar + IMP_Y)
        _rect(c, LAYER.nwell, 0, gfar - 0.1, x_hi, y_hi)

    # ---- stubs and pins
    pins = []
    for net in nets:
        x = xv[net]
        ys_ = [y_edge]
        if net in tracks:
            _via(c, 2, x, track_y(net))
            ys_.append(track_y(net))
        if net in straps:
            _via(c, 1, x, strap_y(net))
            _via(c, 2, x, strap_y(net))
            ys_.append(strap_y(net))
        if net == rail:
            yr = _snap(sum(rail_y) / 2)
            _via(c, 1, x, yr)
            _via(c, 2, x, yr)
            ys_.append(yr)
        lo, hi = min(ys_), max(ys_)
        #- the stub ends exactly on the edge, not PAD/2 past it
        _rect(c, LAYER.metal3, x - PAD / 2, lo if lo == y_edge else lo - PAD / 2,
              x + PAD / 2, hi if hi == y_edge else hi + PAD / 2)
        p0, p1 = (y_edge - PIN_LEN, y_edge) if sg > 0 else (y_edge, y_edge + PIN_LEN)
        _rect(c, LAYER.metal3_label, x - PAD / 2, p0, x + PAD / 2, p1)
        c.add_label(net, position=(x, _snap((p0 + p1) / 2)), layer=LAYER.metal3_label)
        pins.append([net, "Metal3", _snap(x - PAD / 2), _snap(p0), _snap(x + PAD / 2), _snap(p1)])

    c.add_polygon([(0, y_lo), (x_hi, y_lo), (x_hi, y_hi), (0, y_hi)], layer=(0, 0))
    c.info["size_um"] = [x_hi, _snap(y_hi - y_lo)]
    c.info["pin_shapes"] = pins
    c.info["pin_edge"] = "top" if sg > 0 else "bottom"
    return c


@gf.cell
def cmp_row_n() -> gf.Component:
    """N row: XLOADD / XLOADM between dummies, XBUF1 / XBUF3; vss rail."""
    return _row_cell("N")


@gf.cell
def cmp_row_p1() -> gf.Component:
    """P1 row: XINP / XINN ABBA x3 with end dummies, XBUF2, XBUF4; vdd rail."""
    return _row_cell("P1")


@gf.cell
def cmp_row_p2() -> gf.Component:
    """P2 row: XTAIL / XBST / XREFP 11 : 5 : 1 with end dummies; vdd rail."""
    return _row_cell("P2")


MACROS = {"N": cmp_row_n, "P1": cmp_row_p1, "P2": cmp_row_p2}


@gf.cell
def cmp_row1_n() -> gf.Component:
    """Two-row layout, N: loads and buffers centred, NMOS dummies both sides."""
    return _row_cell("N", ROWS1, NAMES1)


@gf.cell
def cmp_row1_p() -> gf.Component:
    """Two-row layout, P: bias | pair | buffers | XBST | PMOS dummies; vdd rail."""
    return _row_cell("P", ROWS1, NAMES1)


MACROS1 = {"N": cmp_row1_n, "P": cmp_row1_p}
