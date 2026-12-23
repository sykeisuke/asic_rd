#!/usr/bin/env python3
"""atop_dig: four routed groups + island (KLayout; no router at this level).

    python3 atop_dig/wrap.py             -> build/gds/atop_dig.gds (flat)
    python3 atop_dig/wrap.py --control   -> build/control/atop_dig.gds, labels
                                            s0_0 <-> s1_0 swapped (LVS must fail)

The LibreLane cell `atop_dig_grp` (build/gds/atop_dig_grp.gds) is placed four
times at a pitch of exactly 41.0 um; the groups' cells and wiring are the
same polygons. What is drawn here, all rectangles:

    between groups   Metal1 rail bridges over the 0.68 um gap (the n-wells
                     and LVPWELLs of the end taps overlap by themselves);
                     Metal3 strap t<k> -> tin of group k+1 on one track
    acq              Metal3 from group 0's tin to a Via2, Metal2 to the south edge
    clk              Metal2 from each group's pin to a Metal3 trunk under the
                     rows; group 0's Metal2 goes on to the south edge
    q<k>             the group's Metal2 pin, extended to the south edge
    s2 s0 s1 d       the group's Metal2 pin, extended to the north edge, with
                     a Metal2 + Via2 + Metal3 landing there (label on Metal3)
    dvdd dvss        the groups' Metal4 straps, extended to the north edge
                     (labelled on group 0 only: LVS then proves the rails
                     join the four groups)
    island           DNWELL around all cell wells (as ic_source: wells + 2.62),
                     closed avss P+ guard ring 2.60 outside it

Prints `name = value` lines: size, the pin table, the cell count per type
against the schematic, and the XOR of every group's wiring against group 0.
"""

import json
import os
import sys

import klayout.db as kdb

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
LIB = "gf180mcu_as_sc_mcu7t3v3__"
NG, PITCH = 4, 41.0
WELL = 0.43        # cell wells beyond the cell boundary
DNW_ENC = 2.62     # DNWELL beyond the wells (LPW.3 >= 2.5; ic_source's value)
RING_SP = 2.60     # P+ ring to DNWELL (DF.18 >= 2.5)
RING_W = 0.40
EDGE = 0.25        # ring to the cell boundary
M = round(WELL + DNW_ENC + RING_SP + RING_W + EDGE, 3)     # die of group 0 at (M, M)
CON, CON_PITCH = 0.22, 0.47
VIA, PAD = 0.26, 0.38
VIA2_P = 0.52                  # cut pitch of the wrapper's two-cut Via2 (V2.2a: 0.26 space)
VIA2_L = VIA2_P + VIA + 0.12   # pad length over both cuts, 0.06 beyond each
L = dict(comp=(22, 0), poly=(30, 0), pplus=(31, 0), con=(33, 0), m1=(34, 0), v1=(35, 0), m2=(36, 0),
         v2=(38, 0), m3=(42, 0), v3=(40, 0), m4=(46, 0), dnwell=(12, 0), bnd=(0, 0),
         m1t=(34, 10), m2t=(36, 10), m3t=(42, 10), m4t=(46, 10))


CUTS = (("contact", "con", ("comp", "poly"), "m1"), ("via1", "v1", ("m1",), "m2"),
        ("via2", "v2", ("m2",), "m3"), ("via3", "v3", ("m3",), "m4"))


def cut_census(ly, grp, top):
    """Cuts per connection, per cut layer, by who drew them.

    A connection is the set of cuts that join the same lower polygon and the
    same upper polygon (contacts: a source / drain or tap diffusion, or a
    poly shape, to its Metal1). `library` = cuts inside a standard cell,
    `router` = the group cell's own cuts (the detailed router's vias, the
    second cuts of redundant_vias.py and the PDN stacks), `wrapper` = cuts
    drawn in this script. Group connections are counted in the group cell and
    multiplied by four; wrapper connections on the whole island.
    """
    def merged(cell, name):
        return kdb.Region(cell.begin_shapes_rec(ly.layer(*L[name]))).merged()

    def pid(reg):
        return tuple(sorted((q.bbox().left, q.bbox().bottom, q.bbox().right, q.bbox().top, q.area())
                            for q in reg.each()))

    def lower_of(cell, lows):
        if lows == ("comp", "poly"):
            poly = merged(cell, "poly")
            return [(merged(cell, "comp") - poly).merged(), poly]
        return [merged(cell, lows[0])]

    def count(cuts, lows, up, origin_of):
        con = {}
        for c in cuts.each():
            r = kdb.Region(c)
            key = tuple(pid(lo.interacting(r)) for lo in lows) + (pid(up.interacting(r)),)
            con.setdefault(key, []).append(origin_of(c))
        out = {}
        for who in con.values():
            o = "wrapper" if "wrapper" in who else ("router" if "router" in who else "library")
            n = out.setdefault(o, [0, 0, 0])
            n[min(len(who), 3) - 1] += 1
        return out

    single = dict(library=0, router=0, wrapper=0)
    for name, cut, lows, up in CUTS:
        li = ly.layer(*L[cut])
        own = kdb.Region(grp.shapes(li))
        for inst in grp.each_inst():
            if not inst.cell.name.startswith(LIB):
                own += kdb.Region(inst.cell.begin_shapes_rec(li)).transformed(inst.trans)
        own = own.merged()
        g = count(merged(grp, cut), lower_of(grp, lows), merged(grp, up),
                  lambda c, own=own: "library" if (own & kdb.Region(c)).is_empty() else "router")
        wcuts = kdb.Region(top.shapes(li)).merged()
        w = count(wcuts, lower_of(top, lows), merged(top, up), lambda c: "wrapper") if not wcuts.is_empty() else {}
        parts = []
        for o in ("library", "router", "wrapper"):
            n = [NG * q for q in g.get(o, [0, 0, 0])] if o != "wrapper" else w.get(o, [0, 0, 0])
            single[o] += n[0]
            parts.append(f"{o} {n[0]} / {n[1]} / {n[2]}")
        print(f"atop_dig_cuts_{name} = " + ", ".join(parts) + "  (connections with 1 / 2 / more cuts)")
    print(f"atop_dig_single_cut_library = {single['library']}")
    print(f"atop_dig_single_cut_router = {single['router']}")
    print(f"atop_dig_single_cut_wrapper = {single['wrapper']}")

    #- the router's vias left single: where, on which net, why (redundant_vias.py)
    path = os.path.join(BUILD, "redundant_vias.json")
    left = [v for v in json.load(open(path))["vias"] if v["result"] == "single"] if os.path.exists(path) else []
    print(f"atop_dig_single_cut_router_listed = {NG * len(left)}")
    for v in left:
        xs = " / ".join(f"{M + k * PITCH + v['x']:.3f}" for k in range(NG))
        print(f"REPORT: atop_dig single {v['layer']} x {xs} y {M + v['y']:.3f} net {v['net']} "
              f"of groups 0..3 ({v['net_class']}): {v['reason']}"[:420])


def main():
    control = "--control" in sys.argv
    plan = json.load(open(os.path.join(BUILD, "plan.json")))
    cells = json.load(open(os.path.join(BUILD, "cells.json")))
    dw, dh = plan["die"]
    width = round(2 * M + (NG - 1) * PITCH + dw, 3)
    height = round(2 * M + dh, 3)

    ly = kdb.Layout()
    ly.read(os.path.join(BUILD, "gds", "atop_dig_grp.gds"))
    dbu = ly.dbu
    grp = ly.cell("atop_dig_grp")
    #- the group's own port labels would name four nets alike, and the library
    #- cells' pin labels (A, Y, VDD ...) would name every cell's nets alike
    #- once flat: drop every text below the top
    for cell in ly.each_cell():
        for li in ly.layer_indexes():
            for sh in [s for s in cell.shapes(li).each() if s.is_text()]:
                cell.shapes(li).erase(sh)
    top = ly.create_cell("atop_dig")
    for k in range(NG):
        top.insert(kdb.DCellInstArray(grp.cell_index(), kdb.DTrans(M + k * PITCH, M)))

    # ---- cell count per type, in the layout, against the schematic
    cnt = {}
    for inst in grp.each_inst():
        n = inst.cell.name
        if n.startswith(LIB):
            cnt[n[len(LIB):]] = cnt.get(n[len(LIB):], 0) + NG * inst.size()
    bad = 0
    for n in sorted(set(cnt) | set(cells["total"])):
        phys = n.startswith("fill_") or n == "tap_2"
        want = cells["total"].get(n)
        print(f"atop_dig_layout_{n} = {cnt.get(n, 0)}"
              + (" (physical only, no device)" if phys else f" (schematic {want})"))
        if not phys and cnt.get(n, 0) != want:
            bad += 1
    print(f"atop_dig_cell_count_mismatches = {bad}")
    print(f"atop_dig_logic_cells = {sum(v for n, v in cnt.items() if not (n.startswith('fill_') or n == 'tap_2'))}")

    def box(layer, x0, y0, x1, y1):
        top.shapes(ly.layer(*L[layer])).insert(
            kdb.DBox(round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)))

    def label(layer, name, x, y):
        top.shapes(ly.layer(*L[layer])).insert(kdb.DText(name, kdb.DTrans(round(x, 3), round(y, 3))))

    def via2(x, y, axis):
        """Two Via2 cuts 0.52 um apart along `axis` (0.26 space), centred on
        (x, y); Metal2 and Metal3 0.06 beyond the cuts on every side."""
        ax, ay = (VIA2_L / 2, PAD / 2) if axis == "x" else (PAD / 2, VIA2_L / 2)
        for s in (-VIA2_P / 2, VIA2_P / 2):
            cx, cy = (x + s, y) if axis == "x" else (x, y + s)
            box("v2", cx - VIA / 2, cy - VIA / 2, cx + VIA / 2, cy + VIA / 2)
        box("m2", x - ax, y - ay, x + ax, y + ay)
        box("m3", x - ax, y - ay, x + ax, y + ay)

    pins = []          # (name, layer, x, y, edge)
    pp = plan["pins"]
    yt = M + plan["yt"]
    hw = 0.14

    # ---- between groups: rails and the shift-register chain
    for k in range(NG - 1):
        x0, x1 = M + k * PITCH + dw, M + (k + 1) * PITCH
        for r in range(5):
            y = M + r * 3.92
            box("m1", x0 - 0.10, y - 0.30, x1 + 0.10, y + 0.30)
        box("m3", x0 - 0.50, yt - hw, x1 + 0.50, yt + hw)

    # ---- acq: Metal3 west of group 0's tin, Via2, Metal2 to the south edge
    xa = round(M - 1.80, 3)
    box("m3", xa - PAD / 2, yt - hw, M + 0.50, yt + hw)
    via2(xa, yt, "x")
    box("m2", xa - hw, 0.0, xa + hw, yt + PAD / 2)
    pins.append(("acq", "Metal2", xa, 0.0, "S"))
    label("m2t", "acq", xa, 0.30)

    # ---- clk: Metal3 trunk under the rows
    ytr = round(M - 1.50, 3)
    xc = [M + k * PITCH + pp["clk"][2] for k in range(NG)]
    box("m3", xc[0] - PAD / 2, ytr - 0.20, xc[-1] + PAD / 2, ytr + 0.20)
    for k in range(NG):
        via2(xc[k], ytr, "y")
        box("m2", xc[k] - hw, (0.0 if k == 0 else ytr - PAD / 2), xc[k] + hw, M + 0.50)
    pins.append(("clk", "Metal2", xc[0], 0.0, "S"))
    label("m2t", "clk", xc[0], 0.30)

    for k in range(NG):
        gx = M + k * PITCH
        # ---- q: to the south edge
        x = gx + pp["q"][2]
        box("m2", x - hw, 0.0, x + hw, M + 0.50)
        pins.append((f"q{k}", "Metal2", x, 0.0, "S"))
        label("m2t", f"q{k}", x, 0.30)
        # ---- north pins: Metal2 to the edge, Metal2 + Via2 + Metal3 landing
        for p in ("s2", "s0", "s1", "d"):
            x = gx + pp[p][2]
            name = f"d{k}" if p == "d" else f"{p}_{k}"
            box("m2", x - hw, M + dh - 0.50, x + hw, height)
            box("m2", x - 0.30, height - 1.20, x + 0.30, height)
            box("m3", x - 0.30, height - 1.20, x + 0.30, height)
            for yv in (height - 0.94, height - 0.38):
                box("v2", x - VIA / 2, yv - VIA / 2, x + VIA / 2, yv + VIA / 2)
            pins.append((name, "Metal3", x, height, "N"))
            if control and name in ("s0_0", "s1_0"):
                name = "s1_0" if name == "s0_0" else "s0_0"
            label("m3t", name, x, height - 0.30)
        # ---- supplies: the Metal4 straps to the north edge
        for net, xs in zip(("dvdd", "dvss"), plan["strap_x"]):
            x = gx + xs
            box("m4", x - plan["strap_w"] / 2, M + dh - 0.30, x + plan["strap_w"] / 2, height)
            pins.append((f"{net}" + (f" (group {k})" if k else ""), "Metal4", x, height, "N"))
            if k == 0:
                label("m4t", net, x, height - 0.50)

    # ---- island: DNWELL, closed avss P+ ring
    d0 = M - WELL - DNW_ENC
    box("dnwell", d0, d0, width - d0, height - d0)
    r0, r1 = EDGE, EDGE + RING_W
    ncon = 0
    for y0 in (r0, height - r1):                       # south, north bars
        box("comp", r0, y0, width - r0, y0 + RING_W)
        box("pplus", r0 - 0.18, y0 - 0.18, width - r0 + 0.18, y0 + RING_W + 0.18)
        box("m1", r0, y0 - 0.10, width - r0, y0 + RING_W + 0.10)
        n = int((width - 2 * r0 - 2 * 0.10 - CON) // CON_PITCH) + 1
        xc0 = width / 2 - (n - 1) * CON_PITCH / 2
        for i in range(n):
            x = xc0 + i * CON_PITCH
            box("con", x - CON / 2, y0 + RING_W / 2 - CON / 2, x + CON / 2, y0 + RING_W / 2 + CON / 2)
            ncon += 1
    for x0 in (r0, width - r1):                        # west, east bars
        box("comp", x0, r0, x0 + RING_W, height - r0)
        box("pplus", x0 - 0.18, r0 - 0.18, x0 + RING_W + 0.18, height - r0 + 0.18)
        box("m1", x0, r0, x0 + RING_W, height - r0)
        n = int((height - 2 * r1 - 0.60 - CON) // CON_PITCH) + 1
        yc0 = height / 2 - (n - 1) * CON_PITCH / 2
        for i in range(n):
            y = yc0 + i * CON_PITCH
            box("con", x0 + RING_W / 2 - CON / 2, y - CON / 2, x0 + RING_W / 2 + CON / 2, y + CON / 2)
            ncon += 1
    label("m1t", "avss", r0 + RING_W / 2, height / 2)
    pins.append(("avss", "Metal1", r0 + RING_W / 2, height / 2, "ring"))
    print(f"atop_dig_ring_contacts = {ncon}")

    # ---- the four groups' wiring, as drawn: XOR against group 0 inside the die window
    xor_total = 0
    for name in ("m1", "v1", "m2", "v2", "m3", "v3", "m4"):
        li = ly.layer(*L[name])
        ref = None
        for k in range(NG):
            win = kdb.DBox(M + k * PITCH, M - 0.30, M + k * PITCH + dw, M + dh + 0.30).to_itype(dbu)
            reg = kdb.Region(top.begin_shapes_rec_touching(li, win)).merged() & kdb.Region(win)
            reg = reg.moved(-int(round(k * PITCH / dbu)), 0)
            if k == 0:
                ref = reg
            else:
                xor_total += (reg ^ ref).area()
    print(f"atop_dig_group_wiring_xor_um2 = {xor_total * dbu * dbu:.4f}")
    print("atop_dig_group_output_wire_spread_um = 0.00 (s2, s0, s1: one routed cell, four instances)")

    if not control:
        cut_census(ly, grp, top)

    # ---- flat cell, one boundary
    top.flatten(-1, True)
    for ci in [c.cell_index() for c in ly.each_cell() if c.cell_index() != top.cell_index()]:
        ly.delete_cell(ci)
    top.shapes(ly.layer(*L["bnd"])).clear()
    box("bnd", 0, 0, width, height)

    out = os.path.join(BUILD, "control" if control else "gds", "atop_dig.gds")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    ly.write(out)
    if control:
        print("atop_dig_ctl_swapped = s0_0<->s1_0")
        return
    print(f"atop_dig_size_um = {width:.3f}x{height:.3f}")
    print(f"atop_dig_area_um2 = {width * height:.1f}")
    print(f"atop_dig_group_pitch_um = {PITCH:.3f}")
    print(f"atop_dig_dnwell_um = {d0:.3f},{d0:.3f},{width - d0:.3f},{height - d0:.3f}")
    for name, lay, x, y, e in pins:
        print(f"atop_dig_pin {name} = {lay} x {x:.3f} y {y:.3f} {e}")
    json.dump(dict(size=[width, height], pins=pins, origin_group0=[M, M], pitch=PITCH,
                   dnwell=[d0, d0, round(width - d0, 3), round(height - d0, 3)]),
              open(os.path.join(BUILD, "pins.json"), "w"), indent=1)
    #- outline, pins, DNWELL against the single-cut layout (data/prev_single_cut)
    prev_path = os.path.join(HERE, "data", "prev_single_cut", "pins.json")
    if os.path.exists(prev_path):
        prev = json.load(open(prev_path))
        now = json.load(open(os.path.join(BUILD, "pins.json")))
        diff = [k for k in sorted(set(prev) | set(now)) if k != "pins" and prev.get(k) != now.get(k)]
        pa, pb = {p[0]: p[1:] for p in prev["pins"]}, {p[0]: p[1:] for p in now["pins"]}
        diff += [n for n in sorted(set(pa) | set(pb)) if pa.get(n) != pb.get(n)]
        print(f"atop_dig_pin_diff_vs_prev = {len(diff)}" + (" (" + ",".join(diff[:8]) + ")" if diff else ""))
    for name in ("m1", "m2", "m3", "m4"):
        print(f"atop_dig_{name}_shapes = {kdb.Region(top.shapes(ly.layer(*L[name]))).merged().count()}")
    m5 = ly.find_layer(81, 0)
    print(f"atop_dig_metal5_shapes = {0 if m5 is None else top.shapes(m5).size()}")


if __name__ == "__main__":
    main()
