#!/usr/bin/env python3
"""DRC triage for bias_gen_s: per rule, the count and the first markers
(um, cell coordinates) from the KLayout report database of the last run.

    python3 drc_markers.py [report.lyrdb] [markers per rule]
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
rep = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "work", "bias_gen_s-drc.lyrdb")
nmax = int(sys.argv[2]) if len(sys.argv) > 2 else 4
by = {}
for item in ET.parse(rep).getroot().iter("item"):
    name = (item.findtext("category") or "?").strip("'")
    vals = [v.text or "" for v in item.iter("value")]
    by.setdefault(name, []).append(vals[0] if vals else "")
for name in sorted(by):
    print(f"{name}: {len(by[name])}")
    for v in by[name][:nmax]:
        nums = [float(t) for t in re.findall(r"-?\d+\.?\d*", v)]
        print("   ", v.split(":")[0], " ".join(f"{t:.3f}" for t in nums[:8]))
