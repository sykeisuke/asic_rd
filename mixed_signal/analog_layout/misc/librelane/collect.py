#!/usr/bin/env python3
"""After LibreLane: the routed GDS, ready for the PDK's KLayout signoff.

    python3 misc/librelane/collect.py [pnr|pnrc]

(variant as in build_pnr.py: run misc/build/<v>/runs/<v>, cell comparator_<v>,
every line prefixed `<v>_`)

- finds the streamed-out GDS of the run (final/ if the flow wrote it, else
  the KLayout.StreamOut step directory) and LibreLane's own figures
  (route DRC, KLayout DRC) from the last step's state;
- flattens it into misc/build/gds/comparator_pnr.gds, so that KLayout LVS
  compares one transistor-level circuit against the flat reference;
- the top-level port labels: counts the ones the stream-out wrote and, for
  any port without one, adds a label at the DEF pin's placement point on
  the pin layer's label datatype (10).

Prints `name = value` lines only.
"""

import glob
import json
import os
import re
import sys

import klayout.db as kdb

HERE = os.path.dirname(os.path.abspath(__file__))
MISC = os.path.dirname(HERE)
VAR = sys.argv[1] if len(sys.argv) > 1 else "pnr"   # build_pnr.py's variant
RUN = os.path.join(MISC, "build", VAR, "runs", VAR)
TOP = "comparator_" + VAR
PORTS = ("inp", "inn", "ibias", "dout", "vdd", "vss")
LABEL = {"Metal1": (34, 10), "Metal2": (36, 10), "Metal3": (42, 10),
         "Metal4": (46, 10), "Metal5": (81, 10)}


def newest(pattern):
    hits = sorted(glob.glob(os.path.join(RUN, pattern)))
    return hits[-1] if hits else None


def def_pins(path):
    """{port: (layer, x, y)} from a DEF's PINS section, in um."""
    text = open(path).read()
    units = float(re.search(r"UNITS DISTANCE MICRONS (\d+)", text).group(1))
    sec = re.search(r"\nPINS \d+ ;(.*?)\nEND PINS", text, re.S).group(1)
    out = {}
    for rec in sec.split("\n    - ") if "\n    - " in sec else sec.split("- ")[1:]:
        m = re.match(r"\s*(\S+)", rec)
        lay = re.search(r"\+ LAYER (\S+)", rec)
        pl = re.search(r"\+ (?:PLACED|FIXED) \( (-?\d+) (-?\d+) \)", rec)
        if m and lay and pl:
            out[m.group(1)] = (lay.group(1), int(pl.group(1)) / units, int(pl.group(2)) / units)
    return out


def main():
    #- LibreLane's deferred errors, as the chip flow reports them (one line
    #- each, cut short); the logs themselves stay unread
    err = os.path.join(RUN, "error.log")
    if os.path.exists(err):
        lines = [ln.strip() for ln in open(err) if ln.strip()]
        print(f"{VAR}_error_lines = {len(lines)}")
        for ln in lines[:4]:
            print("REPORT: librelane error: " + ln[:240])
    gds = os.path.join(RUN, "final", "gds", TOP + ".gds")
    if not os.path.exists(gds):
        gds = newest(f"*-klayout-streamout/{TOP}*.gds")
    print(f"{VAR}_gds_found = {1 if gds and os.path.exists(gds) else 0}")
    state = newest("*/state_out.json")
    if state:
        met = json.load(open(state)).get("metrics", {})
        for key, name in (("route__drc_errors", VAR + "_route_drc_errors"),
                          ("klayout__drc_error__count", VAR + "_librelane_klayout_drc"),
                          ("design__instance__count", VAR + "_instances"),
                          ("route__wirelength", VAR + "_wirelength_um")):
            if key in met:
                print(f"{name} = {met[key]}")
    if not gds or not os.path.exists(gds):
        return

    layout = kdb.Layout()
    layout.read(gds)
    top = layout.cell(TOP) or layout.top_cell()
    have = set()
    for li in layout.layer_indexes():
        for sh in top.shapes(li).each():
            if sh.is_text() and sh.text_string in PORTS:
                have.add(sh.text_string)
    print(f"{VAR}_top_labels_streamed = {len(have)}")
    added = 0
    deff = os.path.join(RUN, "final", "def", TOP + ".def")
    if not os.path.exists(deff):
        deff = newest(f"*/{TOP}.def")
    if len(have) < len(PORTS) and deff:
        pins = def_pins(deff)
        for p in PORTS:
            if p in have or p not in pins:
                continue
            lay, x, y = pins[p]
            li = layout.layer(*LABEL[lay])
            top.shapes(li).insert(kdb.DText(p, kdb.DTrans(x, y)))
            added += 1
    print(f"{VAR}_top_labels_added = {added}")
    top.flatten(-1, True)
    for ci in [c.cell_index() for c in layout.each_cell() if c.cell_index() != top.cell_index()]:
        layout.delete_cell(ci)
    top.name = TOP
    #- wiring per metal (drawing datatype 0), so a routing-layer limit is
    #- seen in the record, not assumed
    for lay, (ln, _) in LABEL.items():
        li = layout.find_layer(ln, 0)
        n = 0 if li is None else top.shapes(li).size()
        print(f"{VAR}_{lay.lower()}_shapes = {n}")
    out = os.path.join(MISC, "build", "gds", TOP + ".gds")
    layout.write(out)
    print(f"{VAR}_flat_gds_bytes = {os.path.getsize(out)}")


if __name__ == "__main__":
    main()
