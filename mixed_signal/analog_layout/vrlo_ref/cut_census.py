#!/usr/bin/env python3
"""Cut census of a flat gf180mcuD block GDS.

A connection = the cuts inside one connected overlap region of the lower and
the upper conductor (poly & Metal1, COMP-outside-gate & Metal1, MetalN &
MetalN+1, FuseTop & Metal5).  Per class the census prints how many connections
have 1 cut, 2 cuts, more; every single-cut connection is listed as a REPORT:
line with layer, x, y, net and reason.

    python3 cut_census.py <gds> <name>      # no exception list: reason = unexplained

`<name>_single_cut_connections` counts Via1..Via4 and gate / resistor-head
contacts (target 0).  Single S/D contacts are counted separately
(`<name>_single_cut_sd_contacts`): a finger narrower than 0.83 um takes one.
"""

import sys

import klayout.db as kdb

LYR = dict(comp=(22, 0), poly=(30, 0), cont=(33, 0), m1=(34, 0), v1=(35, 0),
           m2=(36, 0), v2=(38, 0), m3=(42, 0), v3=(40, 0), m4=(46, 0),
           v4=(41, 0), m5=(81, 0), fuse=(75, 0), resmk=(110, 5))
METAL_OF_GDS = {34: "m1", 36: "m2", 42: "m3", 46: "m4", 81: "m5"}

# class -> counted in <name>_single_cut_connections
CLASSES = [("GateContact", True), ("ResContact", True), ("SDContact", False),
           ("Via1", True), ("Via2", True), ("Via3", True), ("Via4", True),
           ("Via4_MIM", True)]


def _regions(ly, top):
    r = {}
    for k, (l, d) in LYR.items():
        li = ly.find_layer(l, d)
        r[k] = kdb.Region(top.begin_shapes_rec(li)).merged() if li is not None else kdb.Region()
    return r


def _net_namer(ly, top):
    """Return probe(cls, x_um, y_um) -> net name, from a KLayout connectivity extraction."""
    l2n = kdb.LayoutToNetlist(kdb.RecursiveShapeIterator(ly, top, []))
    r = {}
    for k, (l, d) in LYR.items():
        li = ly.find_layer(l, d)
        r[k] = l2n.make_layer(li, k) if li is not None else l2n.make_layer(k)
    polyc = r["poly"] - r["resmk"]
    sd = r["comp"] - r["poly"]
    v4m = r["v4"] & r["fuse"]
    v4n = r["v4"] - r["fuse"]
    for reg, nm in ((polyc, "polyc"), (sd, "sd"), (v4m, "v4m"), (v4n, "v4n")):
        try:
            l2n.register(reg, nm)
        except Exception:
            pass
    for reg in (polyc, sd, r["cont"], r["m1"], r["v1"], r["m2"], r["v2"], r["m3"],
                r["v3"], r["m4"], v4m, v4n, r["m5"], r["fuse"]):
        l2n.connect(reg)
    for a, b in ((polyc, r["cont"]), (sd, r["cont"]), (r["cont"], r["m1"]),
                 (r["m1"], r["v1"]), (r["v1"], r["m2"]), (r["m2"], r["v2"]),
                 (r["v2"], r["m3"]), (r["m3"], r["v3"]), (r["v3"], r["m4"]),
                 (r["m4"], v4n), (v4n, r["m5"]), (r["fuse"], v4m), (v4m, r["m5"])):
        l2n.connect(a, b)
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        if info.layer in METAL_OF_GDS and info.datatype != 0:
            if any(sh.is_text() for sh in top.shapes(li).each()):
                tl = l2n.make_text_layer(li, f"lbl{info.layer}_{info.datatype}")
                l2n.connect(r[METAL_OF_GDS[info.layer]], tl)
    l2n.extract_netlist()
    probe_layer = dict(GateContact=r["cont"], ResContact=r["cont"], SDContact=r["cont"],
                       Via1=r["v1"], Via2=r["v2"], Via3=r["v3"], Via4=v4n, Via4_MIM=v4m)

    def probe(cls, x, y):
        net = l2n.probe_net(probe_layer[cls], kdb.DPoint(x, y))
        if net is None:
            return "?"
        return net.name or "(unnamed)"

    return probe


def census(gds, name, exceptions=()):
    """Print the census; return the number of single-cut connections (vias + gate contacts).

    exceptions: [(cls, x0, y0, x1, y1, reason), ...] in final GDS um; a single-cut
    connection whose cut centre lies in a box takes its reason.
    """
    ly = kdb.Layout()
    ly.read(gds)
    top = ly.top_cell()
    dbu = ly.dbu
    r = _regions(ly, top)
    poly_res = r["poly"].interacting(r["resmk"])
    poly_gate = r["poly"] - poly_res
    v4m = r["v4"] & r["fuse"]
    v4n = r["v4"] - r["fuse"]
    conn = {
        "GateContact": ((poly_gate & r["m1"]).merged(), r["cont"]),
        "ResContact":  ((poly_res & r["m1"]).merged(), r["cont"]),
        "SDContact":   (((r["comp"] - r["poly"]) & r["m1"]).merged(), r["cont"]),
        "Via1":        ((r["m1"] & r["m2"]).merged(), r["v1"]),
        "Via2":        ((r["m2"] & r["m3"]).merged(), r["v2"]),
        "Via3":        ((r["m3"] & r["m4"]).merged(), r["v3"]),
        "Via4":        ((r["m4"] & r["m5"]).merged(), v4n),
        "Via4_MIM":    ((r["fuse"] & r["m5"]).merged(), v4m),
    }
    singles = []
    total = {}
    for cls, _cnt in CLASSES:
        reg, cuts = conn[cls]
        n1 = n2 = nm = ncut = 0
        for p in reg.each():
            inside = cuts & kdb.Region(p)
            n = inside.count()
            if n == 0:
                continue
            ncut += n
            if n == 1:
                n1 += 1
                b = inside.bbox()
                singles.append((cls, (b.left + b.right) / 2 * dbu, (b.bottom + b.top) / 2 * dbu))
            elif n == 2:
                n2 += 1
            else:
                nm += 1
        total[cls] = (n1, n2, nm, ncut)
        print(f"{name}_census_{cls} = 1cut:{n1} 2cut:{n2} more:{nm} (connections {n1 + n2 + nm}, cuts {ncut})")

    counted = {c for c, k in CLASSES if k}
    n_single = sum(total[c][0] for c in counted)
    print(f"{name}_single_cut_connections = {n_single}")
    print(f"{name}_single_cut_sd_contacts = {total['SDContact'][0]}")
    if singles:
        try:
            probe = _net_namer(ly, top)
        except Exception as e:  # the census itself does not depend on the net names
            print(f"{name}_census_netnames = failed ({type(e).__name__}: {e})")
            probe = lambda cls, x, y: "?"  # noqa: E731
        for cls, x, y in singles:
            reason = "unexplained"
            for ecls, x0, y0, x1, y1, why in exceptions:
                if ecls == cls and x0 <= x <= x1 and y0 <= y <= y1:
                    reason = why
                    break
            print(f"REPORT: single cut {cls} x={x:.3f} y={y:.3f} net={probe(cls, x, y)} reason={reason}")
    return n_single


def pins(gds):
    """Print the outline, every text label and every shape on a label layer (datatype 10)."""
    ly = kdb.Layout()
    ly.read(gds)
    top = ly.top_cell()
    dbu = ly.dbu
    b = top.bbox()
    print(f"bbox = {b.left * dbu:.3f} {b.bottom * dbu:.3f} {b.right * dbu:.3f} {b.top * dbu:.3f}")
    out = []
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        for sh in top.shapes(li).each():
            if sh.is_text():
                t = sh.text
                out.append(f"text {info.layer}/{info.datatype} {sh.text_string} {t.x * dbu:.3f} {t.y * dbu:.3f}")
            elif info.datatype == 10 or (info.layer, info.datatype) == (0, 0):
                bb = sh.bbox()
                out.append(f"shape {info.layer}/{info.datatype} {bb.left * dbu:.3f} {bb.bottom * dbu:.3f} "
                           f"{bb.right * dbu:.3f} {bb.top * dbu:.3f}")
    for line in sorted(out):
        print(line)


if __name__ == "__main__":
    if sys.argv[2] == "--pins":
        pins(sys.argv[1])
    else:
        census(sys.argv[1], sys.argv[2])
