#!/usr/bin/env python3
"""Cut census of midref.gds: how many cuts carry each connection.

    python3 cut_census.py <gds> [--pins-only]

A connection = the cuts inside one connected overlap region of the lower and
the upper conductor (Contact: gate poly / resistor head / S-D COMP split at
the gates / tap COMP against Metal1; ViaN: MetalN against MetalN+1).
A connection with one cut is a single point of failure that LVS and
simulation never see.  Coordinates are those of the GDS (origin at the
PR boundary corner).

Prints per layer the number of connections with 1 / 2 / more cuts,
`midref_single_cut_connections` (Via1..Via4 + gate + resistor-head contacts;
target 0), the S/D singles separately (allowed exception: a 0.50 um finger
holds one contact), one `REPORT:` line per remaining single, and the pin /
outline table used to diff the interface against the previous layout.
"""

import sys

import klayout.db as kdb

L = dict(comp=(22, 0), poly=(30, 0), contact=(33, 0), m1=(34, 0), via1=(35, 0),
         m2=(36, 0), via2=(38, 0), m3=(42, 0), via3=(40, 0), m4=(46, 0),
         via4=(41, 0), m5=(81, 0), ft=(75, 0), resmk=(110, 5), resis=(62, 0), pr=(0, 0))
LABEL_LAYERS = {"m3": (42, 10), "m4": (46, 10)}
SD_REASON = ("S/D of a 0.50 um finger: two contacts need 0.83 um of COMP "
             "(allowed exception; the net's parallel fingers are the redundancy)")


def main():
    gds = sys.argv[1]
    pins_only = "--pins-only" in sys.argv
    ly = kdb.Layout()
    ly.read(gds)
    top = ly.top_cell()
    dbu = ly.dbu

    def reg(name):
        r = kdb.Region(top.begin_shapes_rec(ly.layer(*L[name])))
        r.merge()
        return r

    # ---- pins and outline
    pr = reg("pr").bbox()
    print(f"midref_outline_um = {pr.left*dbu:.3f},{pr.bottom*dbu:.3f},{pr.right*dbu:.3f},{pr.top*dbu:.3f}")
    labels = []
    for mname, ld in LABEL_LAYERS.items():
        li = ly.layer(*ld)
        rects = kdb.Region(top.begin_shapes_rec(li))
        rects.merge()
        for sh in top.shapes(li).each():
            if sh.is_text():
                t = sh.text
                labels.append((sh.text_string, mname, t.x, t.y))
                hit = [p.bbox() for p in rects.each()
                       if p.bbox().contains(kdb.Point(t.x, t.y))]
                box = hit[0] if hit else None
                bs = (f"{box.left*dbu:.3f},{box.bottom*dbu:.3f},{box.right*dbu:.3f},{box.top*dbu:.3f}"
                      if box else "none")
                print(f"midref_pin {sh.text_string} layer={ld[0]}/{ld[1]} "
                      f"at={t.x*dbu:.3f},{t.y*dbu:.3f} rect={bs}")
    if pins_only:
        return

    # ---- conductors
    poly_all = reg("poly")
    gate_poly = poly_all - reg("resmk")
    comp = reg("comp")
    sd = comp - poly_all
    cond = {"poly": gate_poly, "sd": sd, "m1": reg("m1"), "m2": reg("m2"),
            "m3": reg("m3"), "m4": reg("m4"), "m5": reg("m5")}
    for r in cond.values():
        r.merge()
    resis = reg("resis")
    tap_comp = comp.not_interacting(poly_all)

    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    cutreg = {k: reg(k) for k in ("contact", "via1", "via2", "via3", "via4")}
    # Via4 on a MIM top plate lands on FuseTop, not on the Metal4 bottom plate
    ft = reg("ft")
    cutreg["via4mim"] = cutreg["via4"].interacting(ft)
    cutreg["via4"] = cutreg["via4"].not_interacting(ft)
    cond["ft"] = ft

    def ckey(k, p):
        b = p.bbox()
        return ("cut", k, b.center().x, b.center().y)

    adj = {"poly": ["contact"], "sd": ["contact"], "m1": ["contact", "via1"],
           "m2": ["via1", "via2"], "m3": ["via2", "via3"], "m4": ["via3", "via4"],
           "m5": ["via4", "via4mim"], "ft": ["via4mim"]}
    polys = {}
    for cname, r in cond.items():
        polys[cname] = list(r.each())
        for i, p in enumerate(polys[cname]):
            pr_ = kdb.Region(p)
            for k in adj[cname]:
                for c in cutreg[k].interacting(pr_).each():
                    union((cname, i), ckey(k, c))

    names = {}
    for text, mname, x, y in labels:
        probe = kdb.Region(kdb.Box(x - 5, y - 5, x + 5, y + 5))
        for i, p in enumerate(polys[mname]):
            if not (kdb.Region(p) & probe).is_empty():
                names.setdefault(find((mname, i)), set()).add(text)

    def net_of(key):
        return "/".join(sorted(names.get(find(key), []))) or "-"

    # ---- connections
    classes = [
        ("Contact(gate)", "contact", gate_poly.not_interacting(resis), cond["m1"]),
        ("Contact(res head)", "contact", gate_poly.interacting(resis), cond["m1"]),
        ("Contact(S/D)", "contact", sd - tap_comp, cond["m1"]),
        ("Contact(tap)", "contact", tap_comp, cond["m1"]),
        ("Via1", "via1", cond["m1"], cond["m2"]),
        ("Via2", "via2", cond["m2"], cond["m3"]),
        ("Via3", "via3", cond["m3"], cond["m4"]),
        ("Via4", "via4", cond["m4"], cond["m5"]),
        ("Via4(MIM top)", "via4mim", ft, cond["m5"]),
    ]
    judged = ("Contact(gate)", "Contact(res head)", "Via1", "Via2", "Via3", "Via4",
              "Via4(MIM top)")
    singles, n_judged, n_sd = [], 0, 0
    seen = {k: 0 for k in cutreg}
    for cls, k, lo, up in classes:
        ov = lo & up
        ov.merge()
        hist = {}
        mincuts = None
        for p in ov.each():
            inside = list(cutreg[k].interacting(kdb.Region(p)).each())
            n = len(inside)
            if n == 0:
                continue
            seen[k] += n
            hist[n] = hist.get(n, 0) + 1
            mincuts = n if mincuts is None else min(mincuts, n)
            if n == 1:
                b = p.bbox()
                singles.append((cls, b.center().x * dbu, b.center().y * dbu,
                                net_of(ckey(k, inside[0]))))
        one = hist.get(1, 0)
        two = hist.get(2, 0)
        more = sum(v for n, v in hist.items() if n > 2)
        tag = cls.replace("(", "_").replace(")", "").replace("/", "").replace(" ", "_").lower()
        print(f"midref_census_{tag} = connections {one + two + more}: 1 cut {one}, "
              f"2 cuts {two}, more {more} (cuts {sum(n * v for n, v in hist.items())})")
        if cls in judged:
            n_judged += one
        elif cls == "Contact(S/D)":
            n_sd = one
    for k, r in cutreg.items():
        tot = r.count()
        if tot != seen[k]:
            print(f"midref_census_unassigned_{k} = {tot - seen[k]}")
    print(f"midref_single_cut_connections = {n_judged}")
    print(f"midref_single_sd_contact_connections = {n_sd}")
    by_net = {}
    for cls, x, y, net in singles:
        if cls == "Contact(S/D)":
            by_net[net] = by_net.get(net, 0) + 1
    print("midref_single_sd_by_net = "
          + (",".join(f"{n}:{c}" for n, c in sorted(by_net.items())) or "none"))
    for cls, x, y, net in singles:
        reason = SD_REASON if cls == "Contact(S/D)" else "NOT DOUBLED"
        print(f"REPORT: single cut layer={cls} x={x:.3f} y={y:.3f} net={net} reason={reason}")


if __name__ == "__main__":
    main()
