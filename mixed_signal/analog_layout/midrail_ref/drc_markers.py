#!/usr/bin/env python3
"""Print rule, count and the first marker boxes of a KLayout DRC report.

    python3 drc_markers.py <report.lyrdb> [max_per_rule]

Debug aid for the generator: coordinates are those of the GDS.
"""

import sys

import klayout.rdb as rdb


def main():
    path = sys.argv[1]
    nmax = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    db = rdb.ReportDatabase("drc")
    db.load(path)
    per = {}
    for item in db.each_item():
        cat = db.category_by_id(item.category_id()).name()
        boxes = per.setdefault(cat, [])
        for v in item.each_value():
            s = str(v)
            boxes.append(s[:110])
            break
    if not per:
        print("midref_drc_markers = none")
    for cat, boxes in sorted(per.items()):
        print(f"midref_drc_marker {cat} n={len(boxes)} first: " + " | ".join(boxes[:nmax]))


if __name__ == "__main__":
    main()
