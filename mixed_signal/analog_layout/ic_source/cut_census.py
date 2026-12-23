#!/usr/bin/env python3
"""Cut census of ic_source: how many cuts carry each connection.

    python3 cut_census.py GDS [--tags build/cut_tags.json] [--prefix ic_source]
                              [--ref PREV_GDS]      # pin / outline comparison
    python3 cut_census.py --drc REPORT.lyrdb        # rule, count, first markers

A connection = the cuts inside one connected overlap region of the lower and the
upper conductor (merged shapes). Layers: contact on gate poly, on resistor poly,
on S/D diffusion, on taps; Via1..Via4 (Via4 on a MIM top plate counted apart).
Contacts inside the standard-cell box are library internals and counted apart.
`<prefix>_single_cut_connections` = single-cut connections on Via1..Via4 and on
gate poly heads outside the library cells; each is printed as a REPORT: line.
"""

import json
import sys
import xml.etree.ElementTree as ET

import klayout.db as kdb

L_COMP, L_POLY, L_CONT = (22, 0), (30, 0), (33, 0)
L_M = {1: (34, 0), 2: (36, 0), 3: (42, 0), 4: (46, 0), 5: (81, 0)}
L_V = {1: (35, 0), 2: (38, 0), 3: (40, 0), 4: (41, 0)}
L_FUSE = (75, 0)
L_RESMK = (110, 5)
L_PR = (0, 0)
LABEL_DT = 10


def drc_markers(path):
    rules = {}
    for item in ET.parse(path).getroot().iter("item"):
        name = (item.findtext("category") or "?").strip("'")
        vals = [v.text or "" for v in item.iter("value")]
        rules.setdefault(name, []).append(vals[0][:90] if vals else "")
    for name in sorted(rules):
        print(f"DRC {name}: {len(rules[name])}")
        for v in rules[name][:4]:
            print(f"    {v}")


def region(top, ly, layer):
    li = ly.find_layer(*layer)
    if li is None:
        return kdb.Region()
    return kdb.Region(top.begin_shapes_rec(li)).merged()


def connections(cuts, lower, upper):
    """[(n_cuts, x, y)] per connected overlap region of lower & upper that holds a cut."""
    ov = (lower & upper).merged()
    out = []
    used = 0
    for poly in ov.each():
        n = cuts.interacting(kdb.Region(poly)).count()
        if n:
            b = poly.bbox()
            out.append((n, (b.left + b.right) / 2, (b.bottom + b.top) / 2))
            used += n
    return out, used


def census(gds, tags, prefix):
    ly = kdb.Layout()
    ly.read(gds)
    top = ly.top_cell()
    dbu = ly.dbu
    comp, poly, cont = (region(top, ly, L) for L in (L_COMP, L_POLY, L_CONT))
    met = {k: region(top, ly, L) for k, L in L_M.items()}
    via = {k: region(top, ly, L) for k, L in L_V.items()}
    fuse = region(top, ly, L_FUSE)
    resmk = region(top, ly, L_RESMK)

    std = tags.get("std_box")
    if std:
        lib = kdb.Region(kdb.Box(*(int(round(v / dbu)) for v in std))).sized(int(round(0.3 / dbu)))
    else:                                    # previous GDS: same box, the island did not move
        lib = kdb.Region()
    cont_lib = cont & lib if not lib.is_empty() else kdb.Region()
    cont_own = cont - cont_lib

    gate_poly = poly.interacting(comp)                   # poly shapes that form a gate
    res_poly = poly.interacting(resmk)
    sd = comp - poly
    sd_dev = sd.interacting(comp.interacting(poly))      # diffusion of a transistor
    tap = sd - sd_dev

    classes = [
        ("contact_gate", cont_own, gate_poly - res_poly, met[1], True),
        ("contact_res", cont_own, res_poly, met[1], False),
        ("contact_sd", cont_own, sd_dev, met[1], False),
        ("contact_tap", cont_own, tap, met[1], False),
        ("contact_lib", cont_lib, (poly + comp).merged(), met[1], False),
        ("via1", via[1], met[1], met[2], True),
        ("via2", via[2], met[2], met[3], True),
        ("via3", via[3], met[3], met[4], True),
        ("via4", via[4] - fuse, met[4], met[5], True),
        ("via4_mim", via[4] & fuse, fuse, met[5], False),
    ]
    vtags = tags.get("vias", [])
    sd_single = tags.get("sd_single", [])
    total_single = 0
    reports = []
    for name, cuts, lower, upper, counted in classes:
        if name == "contact_sd":
            # an S/D column is one connection even where its diffusion is one strip per finger
            conns, used = connections(cuts, lower, upper)
        else:
            conns, used = connections(cuts, lower, upper)
        n1 = sum(1 for c in conns if c[0] == 1)
        n2 = sum(1 for c in conns if c[0] == 2)
        n3 = sum(1 for c in conns if c[0] > 2)
        tail = f" unplaced:{cuts.count() - used}" if name.startswith("via") else ""
        print(f"{prefix}_census_{name} = cuts:{used} connections:{len(conns)} "
              f"single:{n1} two:{n2} more:{n3}{tail}")
        if counted:
            total_single += n1
        if name in ("contact_gate", "contact_sd", "via1", "via2", "via3", "via4"):
            for n, x, y in conns:
                if n != 1:
                    continue
                xu, yu = x * dbu, y * dbu
                net, why = "?", "not classified"
                if name.startswith("via"):
                    k = int(name[3])
                    best = None
                    for t in vtags:
                        if t["k"] != k:
                            continue
                        d = abs(t["x"] - xu) + abs(t["y"] - yu)
                        if best is None or d < best[0]:
                            best = (d, t)
                    if best and best[0] < 0.8:
                        t = best[1]
                        net = t["net"] or "?"
                        why = ("no 2-cut bar passes spacing to another net in any direction "
                               f"({t['order']})" if t["dir"] == "1" else f"bar {t['dir']} split")
                elif name == "contact_sd":
                    best = None
                    for t in sd_single:
                        d = abs(t["x"] - xu) + abs(t["y"] - yu)
                        if best is None or d < best[0]:
                            best = (d, t)
                    if best and best[0] < 0.5:
                        net = best[1]["net"]
                        why = (f"allowed exception: {best[1]['row']} dog-bone head 0.36 um "
                               "takes one contact (W 0.22 / 0.30 um device)")
                reports.append(f"REPORT: {prefix} single cut {name} x={xu:.3f} y={yu:.3f} "
                               f"net={net} reason={why}")
    print(f"{prefix}_single_cut_connections = {total_single}")
    for r in reports:
        print(r)
    if vtags:
        dirs = {}
        for t in vtags:
            dirs[t["dir"]] = dirs.get(t["dir"], 0) + 1
        print(f"{prefix}_via_bar_directions = "
              + " ".join(f"{d}:{n}" for d, n in sorted(dirs.items())))
        per = {}
        for t in vtags:
            key = t.get("group") or ("split:" + t["split"] if t.get("split") else "")
            if key:
                per.setdefault(key, {}).setdefault(t["dir"], 0)
                per[key][t["dir"]] += 1
        print(f"{prefix}_sd_row_via1_dirs = "
              + " ".join(f"{n}:" + "/".join(f"{d}{c}" for d, c in sorted(v.items()))
                         for n, v in sorted(per.items())))
        print(f"{prefix}_gate_heads = {tags.get('gate_heads')} "
              f"min_contacts_per_head = {tags.get('gate_head_contacts_min')}")
    return ly, top


def pins(ly, top):
    out = set()
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        for sh in top.shapes(li).each():
            if sh.is_text():
                t = sh.text
                out.add((sh.text_string, info.layer, info.datatype, t.x, t.y))
            elif info.datatype == LABEL_DT or (info.layer, info.datatype) == L_PR:
                b = sh.bbox()
                out.add(("#shape", info.layer, info.datatype, b.left, b.bottom, b.right, b.top))
    return out


def compare(ly, top, ref_gds, prefix):
    ry = kdb.Layout()
    ry.read(ref_gds)
    rt = ry.top_cell()
    a, b = pins(ly, top), pins(ry, rt)
    ports = ("iout", "ibias", "clk", "avdd", "avss", "dvdd", "dvss")
    pa = {i for i in a if i[0] in ports or i[0] == "#shape"}
    pb = {i for i in b if i[0] in ports or i[0] == "#shape"}
    print(f"{prefix}_pin_items = {len(pa)}  (7 port labels + pin-layer shapes + PR boundary)")
    print(f"{prefix}_pin_items_changed = {len(pa ^ pb)}")
    for it in sorted(pa ^ pb, key=str)[:10]:
        print(f"REPORT: {prefix} pin item differs: {it}")
    moved = sorted({i[0] for i in (a ^ b) - (pa ^ pb)})
    print(f"{prefix}_internal_net_labels_moved = {','.join(moved) or 'none'}")
    bb, rb = top.bbox(), rt.bbox()
    print(f"{prefix}_bbox_same = {int(bb == rb)}")
    # metal at the edges the macro lands on: Metal3 bottom edge, Metal4 east edge, Metal4 straps
    dbu = ly.dbu
    W, H = bb.width(), bb.height()
    wins = [("m3_bottom_edge", L_M[3], kdb.Box(0, 0, W, int(1.0 / dbu))),
            ("m4_east_edge", L_M[4], kdb.Box(W - int(1.0 / dbu), 0, W, H)),
            ("m4_all_pin_shapes", (46, LABEL_DT), kdb.Box(0, 0, W, H)),
            ("m3_all_pin_shapes", (42, LABEL_DT), kdb.Box(0, 0, W, H))]
    for name, layer, box in wins:
        x = (region(top, ly, layer) & kdb.Region(box)) ^ (region(rt, ry, layer) & kdb.Region(box))
        print(f"{prefix}_xor_{name}_um2 = {x.area() * dbu * dbu:.4f}")


def main(argv):
    if argv[1:2] == ["--drc"]:
        drc_markers(argv[2])
        return
    gds = argv[1]
    tags, prefix, ref = {}, "ic_source", None
    if "--tags" in argv:
        tags = json.load(open(argv[argv.index("--tags") + 1]))
    if "--prefix" in argv:
        prefix = argv[argv.index("--prefix") + 1]
    if "--ref" in argv:
        ref = argv[argv.index("--ref") + 1]
    if "--std-from" in argv:
        tags = dict(std_box=json.load(open(argv[argv.index("--std-from") + 1]))["std_box"])
    ly, top = census(gds, tags, prefix)
    if ref:
        compare(ly, top, ref, prefix)


if __name__ == "__main__":
    main(sys.argv)
