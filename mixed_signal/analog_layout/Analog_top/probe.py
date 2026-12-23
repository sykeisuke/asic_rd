#!/usr/bin/env python3
"""What a block GDS offers the top: cell, extent, layers, pin labels.

    python3 Analog_top/probe.py <gds> [<gds> ...]

Prints `name = value` lines only; the GDS itself is never opened by hand.
Run in the container from mixed_signal/analog_layout (run_layout.sh probe).
"""

import os
import sys

import klayout.db as db

#- gf180mcuD GDS numbers of the layers a neighbour has to keep clear of
NAMES = {(22, 0): "COMP", (21, 0): "Nwell", (12, 0): "DNWELL",
         (30, 0): "Poly2", (34, 0): "Metal1", (36, 0): "Metal2",
         (42, 0): "Metal3", (46, 0): "Metal4", (81, 0): "Metal5",
         (75, 0): "FuseTop", (117, 5): "CAP_MK", (0, 0): "PR_bndry",
         (204, 0): "LVPWELL", (112, 1): "Dualgate"}
LABEL_DT = (10, 0)


def probe(path, cell=None):
    ly = db.Layout()
    ly.read(path)
    top = ly.cell(cell) if cell else ly.top_cell()
    um = ly.dbu
    tag = cell or os.path.splitext(os.path.basename(path))[0]
    b = top.bbox()
    print(f"{tag}_top = {top.name}")
    print(f"{tag}_cells = {ly.cells()}")
    print(f"{tag}_bbox_um = {b.left * um:.3f} {b.bottom * um:.3f} "
          f"{b.right * um:.3f} {b.top * um:.3f}")
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        key = (info.layer, info.datatype)
        bb = top.bbox_per_layer(li)
        if bb.empty():
            continue
        name = NAMES.get(key, "")
        if name:
            print(f"{tag}_layer_{name} = {bb.left * um:.3f} {bb.bottom * um:.3f} "
                  f"{bb.right * um:.3f} {bb.top * um:.3f}")
    #- labels, anywhere in the hierarchy, in top coordinates
    seen = []
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        it = top.begin_shapes_rec(li)
        while not it.at_end():
            s = it.shape()
            if s.is_text():
                p = it.trans() * s.text_pos
                seen.append((s.text_string, info.layer, info.datatype,
                             p.x * um, p.y * um, it.cell().name))
            it.next()
    for t, l, d, x, y, c in sorted(seen):
        print(f"REPORT: {tag} label {t} on {l}/{d} at {x:.3f} {y:.3f} in {c}")
    #- the merged metal polygon under each label: what a top-level wire lands on
    merged = {}
    for t, l, d, x, y, c in sorted(seen):
        if d != 10 or (l, 0) not in NAMES or not NAMES[(l, 0)].startswith("Metal"):
            continue
        if l not in merged:
            li0 = ly.find_layer(l, 0)
            merged[l] = (db.Region(top.begin_shapes_rec(li0)).merged()
                         if li0 is not None else db.Region())
        px, py = round(x / um), round(y / um)
        hit = merged[l].interacting(db.Region(db.Box(px - 1, py - 1, px + 1, py + 1)))
        for poly in hit.each():
            bb = poly.bbox()
            print(f"REPORT: {tag} pin {t} {NAMES[(l, 0)]} shape {bb.left * um:.3f} "
                  f"{bb.bottom * um:.3f} {bb.right * um:.3f} {bb.top * um:.3f} "
                  f"box={int(poly.is_box())}")
    print(f"{tag}_labels = {len(seen)}")


if __name__ == "__main__":
    args = sys.argv[1:]
    cell = None
    if args and args[0] == "--cell":
        cell, args = args[1], args[2:]
    for g in args:
        probe(g, cell)
