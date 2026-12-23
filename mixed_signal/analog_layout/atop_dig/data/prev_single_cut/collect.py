#!/usr/bin/env python3
"""After LibreLane: what the run of atop_dig_grp did, as scalars.

    python3 atop_dig/collect.py

- the flow's own figures (route DRC, antenna, wire length) from the last
  step's state, its error lines if any;
- the placed DEF against gen_pnr.py's plan: how many of the 33 cells are not
  where the script put them (must be 0), where the tap cells are (must be the
  plan's TAPS), cell count per type against the schematic (build/cells.json);
- the routed length of every net (ReportWireLength), the three outputs first;
- the streamed-out GDS copied to build/gds/atop_dig_grp.gds, with the cell
  instances counted again in the GDS itself and the Metal4 strap boxes.

Prints `name = value` lines only; exits non-zero if a cell was added, lost
or moved.
"""

import glob
import json
import os
import re
import shutil
import sys

import klayout.db as kdb

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
RUN = os.path.join(HERE, "work", "pnr", "runs", "grp")
TOP = "atop_dig_grp"
LIB = "gf180mcu_as_sc_mcu7t3v3__"


def newest(pattern):
    hits = sorted(glob.glob(os.path.join(RUN, pattern)))
    return hits[-1] if hits else None


def def_components(path):
    text = open(path).read()
    units = float(re.search(r"UNITS DISTANCE MICRONS (\d+)", text).group(1))
    sec = re.search(r"\nCOMPONENTS \d+ ;(.*?)\nEND COMPONENTS", text, re.S).group(1)
    out = {}
    for m in re.finditer(r"-\s+(\S+)\s+(\S+)(.*?);", sec, re.S):
        pl = re.search(r"\+ (PLACED|FIXED) \( (-?\d+) (-?\d+) \) (\S+)", m.group(3))
        if pl:
            out[m.group(1)] = (m.group(2), int(pl.group(2)) / units, int(pl.group(3)) / units,
                               pl.group(4))
    return out


def def_net_lengths(path):
    """{net: routed centre-line length in um} from the DEF NETS section."""
    text = open(path).read()
    units = float(re.search(r"UNITS DISTANCE MICRONS (\d+)", text).group(1))
    m = re.search(r"\nNETS \d+ ;(.*?)\nEND NETS", text, re.S)
    out = {}
    if not m:
        return out
    for rec in re.finditer(r"\n\s*-\s+(\S+)(.*?);", m.group(1), re.S):
        body = rec.group(2)
        if "+ ROUTED" not in body:
            out[rec.group(1)] = 0.0
            continue
        route = re.sub(r"RECT \([^)]*\)", "", body.split("+ ROUTED", 1)[1])
        total = 0
        for seg in re.split(r"\bNEW\b", route):
            prev = None
            for px, py in re.findall(r"\(\s*(\S+)\s+(\S+)(?:\s+\S+)?\s*\)", seg):
                x = prev[0] if px == "*" else int(px)
                y = prev[1] if py == "*" else int(py)
                if prev is not None:
                    total += abs(x - prev[0]) + abs(y - prev[1])
                prev = (x, y)
        out[rec.group(1)] = total / units
    return out


def main():
    fail = 0
    err = os.path.join(RUN, "error.log")
    if os.path.exists(err):
        lines = [ln.strip() for ln in open(err) if ln.strip()]
        print(f"grp_error_lines = {len(lines)}")
        for ln in lines[:6]:
            print("REPORT: librelane error: " + ln[:300])
    steps = sorted(os.path.basename(d) for d in glob.glob(os.path.join(RUN, "[0-9]*-*")))
    print(f"grp_last_step = {steps[-1] if steps else 'none'}")
    state = newest("*/state_out.json")
    if state:
        met = json.load(open(state)).get("metrics", {})
        for key, name in (("route__drc_errors", "grp_route_drc_errors"),
                          ("antenna__violating__nets", "grp_antenna_nets"),
                          ("antenna__violating__pins", "grp_antenna_pins"),
                          ("design__instance__count", "grp_instances"),
                          ("route__wirelength", "grp_wirelength_um"),
                          ("design__disconnected_pin__count", "grp_disconnected_pins"),
                          ("design__instance__displacement__total", "grp_dpl_displacement_um")):
            if key in met:
                print(f"{name} = {met[key]}")

    plan = json.load(open(os.path.join(BUILD, "plan.json")))
    cells = json.load(open(os.path.join(BUILD, "cells.json")))
    deff = newest("*/" + TOP + ".def")
    if deff:
        comp = def_components(deff)
        moved = [n for n, v in plan["place"].items()
                 if n not in comp or comp[n][0] != v["master"] or abs(comp[n][1] - v["x"]) > 1e-6
                 or abs(comp[n][2] - v["y"]) > 1e-6 or comp[n][3] != v["orient"]]
        print(f"grp_cells_not_as_planned = {len(moved)}")
        if moved:
            fail = 1
            print("REPORT: moved or missing: " + ",".join(
                f"{n}@{comp[n][1]:.2f}/{comp[n][2]:.2f}/{comp[n][3]}" if n in comp else n + "@none"
                for n in moved[:8]))
        taps = {}
        counts = {}
        for n, (m, x, y, _o) in comp.items():
            counts[m[len(LIB):]] = counts.get(m[len(LIB):], 0) + 1
            if m.endswith("__tap_2"):
                taps.setdefault(int(round(y / 3.92)), []).append(int(round(x / 0.56)))
        for r in sorted(taps):
            print(f"grp_taps_row{r} = {','.join(str(s) for s in sorted(taps[r]))}")
        ok = all(sorted(taps.get(int(r), [])) == sorted(v) for r, v in plan["taps"].items())
        print(f"grp_taps_as_planned = {1 if ok else 0}")
        fail |= 0 if ok else 1
        extra = {k: v for k, v in counts.items()
                 if not (k.startswith("fill_") or k == "tap_2") and cells["group"].get(k) != v}
        lost = {k: v for k, v in cells["group"].items() if counts.get(k) != v}
        for k in sorted(counts):
            print(f"grp_def_{k} = {counts[k]}" + (f" (schematic {cells['group'][k]})"
                                                  if k in cells["group"] else " (physical only)"))
        print(f"grp_cell_count_mismatches = {len(extra) + len(lost)}")
        fail |= 1 if (extra or lost) else 0
    else:
        print("grp_def_found = 0")
        fail = 1

    #- routed length per net, from the DEF's wire segments (centre lines)
    lens = def_net_lengths(deff) if deff else {}
    print(f"grp_routed_nets = {len(lens)}")
    if lens:
        for n in ("s2", "s0", "s1", "d", "q", "clk", "tin", "t"):
            if n in lens:
                print(f"grp_wire_um_{n} = {lens[n]:.2f}")
        rest = sorted((v, k) for k, v in lens.items()
                      if k not in ("s2", "s0", "s1", "d", "q", "clk", "tin", "t"))
        if rest:
            print(f"grp_wire_um_internal_max = {rest[-1][0]:.2f} ({rest[-1][1]})")
            print(f"grp_wire_um_internal_total = {sum(v for v, _ in rest):.2f}")

    gds = os.path.join(RUN, "final", "gds", TOP + ".gds")
    if not os.path.exists(gds):
        gds = newest(f"*-klayout-streamout/{TOP}*.gds")
    print(f"grp_gds_found = {1 if gds and os.path.exists(gds) else 0}")
    if not gds or not os.path.exists(gds):
        sys.exit(1)
    out = os.path.join(BUILD, "gds", TOP + ".gds")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copy(gds, out)
    layout = kdb.Layout()
    layout.read(out)
    top = layout.cell(TOP)
    gc = {}
    for inst in top.each_inst():
        n = inst.cell.name
        gc[n] = gc.get(n, 0) + inst.size()
    print("grp_gds_instances = " + ",".join(f"{k.replace(LIB, '')}:{v}" for k, v in sorted(gc.items())))
    print(f"grp_gds_bbox_um = {top.dbbox()}")
    for name, (ln, dt) in (("Metal1", (34, 0)), ("Metal2", (36, 0)), ("Metal3", (42, 0)),
                           ("Metal4", (46, 0)), ("Metal5", (81, 0))):
        li = layout.find_layer(ln, dt)
        reg = kdb.Region(top.shapes(li)) if li is not None else kdb.Region()
        print(f"grp_{name.lower()}_top_shapes = {reg.count()}")
        if name == "Metal4":
            for p in reg.merged().each():
                print(f"grp_metal4_box = {p.bbox().to_dtype(layout.dbu)}")
    labels = []
    for li in layout.layer_indexes():
        info = layout.get_info(li)
        for sh in top.shapes(li).each():
            if sh.is_text():
                labels.append(f"{sh.text_string}@{info.layer}/{info.datatype}")
    print("grp_gds_labels = " + ",".join(sorted(labels)))
    sys.exit(fail)


if __name__ == "__main__":
    main()
