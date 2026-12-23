#!/usr/bin/env python3
"""Build one misc/ cell headlessly: GDS plus a KLayout render of that GDS.

    make gf-inverter        # scripts/run-gf-inverter.sh:   python3 misc/build.py
    make gf-comparator      # scripts/run-gf-comparator.sh: python3 misc/build.py CMP_LP
                            #   then python3 misc/build.py --control CMP_LP

Runs inside the pinned IIC-OSIC-TOOLS container with the gf180mcu plugin
from .eda-tools/ (`make tools`). Writes, GDSFactory+ style, under build/:

    build/gds/<CELL>.gds
    build/render/<CELL>.png
    build/<CELL>.spice      (CMP_LP only) the LVS reference, generated
    build/control/<CELL>.gds  (--control) the same GDS with inp/inn swapped

Every figure of merit is one `name = value` line on stdout, which the
cell's check-*.awk turns into PASS/FAIL and scripts/sim.sh folds into
metrics.json. DRC and LVS are ../signoff.py's, run by the shell script.
"""

import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = os.path.dirname(HERE)
OUT = os.path.join(HERE, "build")
CMP_SOURCE = os.path.join(BLOCK, "..", "comparator_lp", "cmp_lp.spice")

sys.path.insert(0, HERE)

import gdsfactory as gf  # noqa: E402
import gf180mcu  # noqa: E402

from gfp_misc.cells import comparator_d as cmpd  # noqa: E402
from gfp_misc.cells import comparator_opt as cmpo  # noqa: E402
from gfp_misc.cells import comparator_opt12 as cmpo12  # noqa: E402
from gfp_misc.cells import comparator_sk as cmpsk  # noqa: E402
from gfp_misc.cells.comparator import CMP_LP, DEVICES  # noqa: E402
from gfp_misc.cells.inverter import INV_GF  # noqa: E402

#- ports the layout draws, in cmp_lp.spice's order; clk and nbias are ports
#- of the subcircuit that no device connects to
CMP_PINS = ("inp", "inn", "dout", "vdd", "vss", "pbias")

#- comparator_d: the Analog_top comparator, read from the macro's netlist
ATOP_SOURCE = os.path.join(BLOCK, "..", "Analog_top", "analog_top.spice")

# cell name -> (factory, transistor count, pin names)
CELLS = {"INV_GF": (INV_GF, 2, ("A", "Y", "VDD", "VSS")),
         "CMP_LP": (CMP_LP, len(DEVICES), CMP_PINS),
         "comparator_d": (cmpd.comparator_d, len(cmpd.fingers()), cmpd.PORTS),
         "comparator_opt": (cmpo.comparator_opt, len(cmpo.fingers()), cmpd.PORTS),
         "comparator_opt12": (cmpo12.comparator_opt12, len(cmpo12.fingers()), cmpd.PORTS),
         "comparator_sk": (cmpsk.comparator_sk, len(cmpsk.fingers()), cmpd.PORTS)}
#- the generator-routed comparator cells and the row set each is drawn from.
#- comparator_d / comparator_opt are drawings of the 11-device comparator_d
#- (before 2026-11-18); comparator_opt12 is of the 13-device one that
#- analog_top.spice had from 2026-11-18 (12-device comparator + XREFP);
#- comparator_sk is of the one it has since 2026-11-29 (the skewed-inverter
#- comparator, 11 devices, + XREFP).
CMPD_ROWS = {"comparator_d": cmpd.ROWS, "comparator_opt": cmpo.ROWS,
             "comparator_opt12": cmpo12.ROWS, "comparator_sk": cmpsk.ROWS}


#- layers left out of a cell's picture only (the GDS keeps them): the n-well
#- (21/0) hatch covers the PMOS rows of comparator_opt / _opt12 and hides the wiring
RENDER_HIDE = {"comparator_opt": "21/0", "comparator_opt12": "21/0", "comparator_sk": "21/0"}


def render(cell, gds, png):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    hide = ["-rd", "hide=" + RENDER_HIDE[cell]] if cell in RENDER_HIDE else []
    r = subprocess.run(["klayout", "-z", "-rd", "input=" + gds, "-rd", "out=" + png,
                        *hide, "-r", os.path.join(BLOCK, "klayout", "render.rb")],
                       cwd=HERE, env=env, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    with open(os.path.join(OUT, f"render-{cell}.log"), "w") as fo:
        fo.write(r.stdout)
    return os.path.getsize(png) if os.path.exists(png) else 0


def cmp_reference(path):
    """The LVS reference for CMP_LP, generated from cmp_lp.spice.

    The transistor lines are copied verbatim. What changes, and why:
    COUTA is dropped -- it is the recipe's stand-in for layout parasitics,
    which extraction of this layout now supplies; the subcircuit is named
    after the layout cell and carries the six ports the layout draws.
    Returns (transistor count, dropped element names)."""
    body, dropped, ports = [], [], None
    inside = False
    for line in open(CMP_SOURCE):
        s = line.strip()
        if s.lower().startswith(".subckt cmp"):
            inside = True
            ports = s.split()[2:]
            continue
        if not inside:
            continue
        if s.lower().startswith(".ends"):
            break
        if not s or s.startswith("*"):
            continue
        if s[0] in "Xx" and re.search(r"\b[np]fet_03v3\b", s):
            body.append(s)
        else:
            dropped.append(s.split()[0])
    missing = [p for p in CMP_PINS if p not in (ports or [])]
    if missing:
        raise SystemExit(f"cmp_lp.spice has no port(s) {missing}")
    with open(path, "w") as fo:
        fo.write("* LVS reference for misc/gfp_misc/cells/comparator.py (CMP_LP).\n"
                 "* GENERATED by misc/build.py from comparator_lp/cmp_lp.spice -- do not edit.\n"
                 f"* Dropped: {' '.join(dropped) or 'nothing'} (routing-load stand-in; "
                 "extraction supplies it).\n"
                 f"* Ports not drawn: {' '.join(p for p in ports if p not in CMP_PINS)} "
                 "(no device connects to them).\n"
                 f".subckt CMP_LP {' '.join(CMP_PINS)}\n")
        for s in body:
            fo.write(s + "\n")
        fo.write(".ends CMP_LP\n")
    return len(body), dropped


def _subckt(path, name):
    """Ports and transistors (name, d, g, s, b, model, L, W, nf) of one
    subcircuit, continuation lines joined."""
    lines, cur = [], ""
    for raw in open(path):
        s = raw.rstrip("\n")
        if s.startswith("+"):
            cur += " " + s[1:]
            continue
        if cur:
            lines.append(cur)
        cur = s
    lines.append(cur)
    ports, devs, inside = None, [], False
    for s in lines:
        t = s.split()
        if not t:
            continue
        if t[0].lower() == ".subckt" and t[1] == name:
            ports, inside = t[2:], True
            continue
        if inside and t[0].lower() == ".ends":
            break
        if inside and t[0][0] in "Xx" and len(t) > 5 and re.fullmatch(r"[np]fet_03v3", t[5]):
            kv = dict(re.findall(r"\b(L|W|nf)=([0-9.]+)u?\b", s))
            devs.append((t[0], *t[1:6], float(kv["L"]), float(kv["W"]), int(kv["nf"])))
    if ports is None:
        raise SystemExit(f"{path} has no .subckt {name}")
    return ports, devs


def cmpd_reference(path, rows=None, cell="comparator_d", key="comparator_d"):
    """The LVS reference for comparator_d: the macro's transistors as they
    stand in Analog_top/analog_top.spice (L, W, nf; the S/D geometry
    expressions are the simulator's, not the layout's), plus the dummy
    fingers the layout declares (`comparator_d.dummies()`), all of them
    off: gate on the row's supply, both S/D on one net or on the supply.

    Also checks the drawing against the netlist finger by finger: every
    real finger's gate and S/D nets are its device's, and the fingers of a
    device add up to its W at its L. Prints `name = value` lines, prefixed
    `key`. rows: comparator_d.ROWS (default) or ROWS1 (the two-row layout);
    cell: the subcircuit name written (the routed top's)."""
    ports, devs = _subckt(ATOP_SOURCE, "comparator_d")
    if tuple(ports) != tuple(cmpd.PORTS):
        raise SystemExit(f"comparator_d ports {ports} != layout {cmpd.PORTS}")
    by_name = {d[0]: d for d in devs}
    drawn = {}
    bad = []
    dums = cmpd.dummies(rows)
    for _row, dev, g, nl, nr, L, W in cmpd.fingers(rows):
        if dev == cmpd.DUM:
            continue
        if dev not in by_name:
            bad.append(f"{dev}:not-in-netlist")
            continue
        _, d, gn, s, _b, _m, Ln, _Wn, _nf = by_name[dev]
        if g != gn or {nl, nr} != {d, s} or abs(L - Ln) > 1e-9:
            bad.append(f"{dev}:terminals")
        drawn.setdefault(dev, []).append(W)
    for name, d in by_name.items():
        wsum = round(sum(drawn.get(name, [])), 6)
        if abs(wsum - d[7]) > 1e-9:
            bad.append(f"{name}:W{wsum}!={d[7]}")
        if len(drawn.get(name, [])) != d[8]:
            bad.append(f"{name}:fingers{len(drawn.get(name, []))}!=nf{d[8]}")
    with open(path, "w") as fo:
        fo.write(f"* LVS reference for misc/gfp_misc/cells/comparator_d.py ({cell}).\n"
                 "* GENERATED by misc/build.py from Analog_top/analog_top.spice -- do not edit.\n"
                 "* Devices: the macro's, L/W/nf only. XDUM*: the layout's dummy fingers, off.\n"
                 f".subckt {cell} {' '.join(ports)}\n")
        for name, d, g, s, b, m, L, W, nf in devs:
            fo.write(f"{name} {d} {g} {s} {b} {m} L={L:g}u W={W:g}u nf={nf}\n")
        for i, (d, g, s, b, m, L, W) in enumerate(dums):
            fo.write(f"XDUM{i} {d} {g} {s} {b} {m} L={L:g}u W={W:g}u nf=1\n")
        fo.write(f".ends {cell}\n")
    print(f"{key}_ref_devices = {len(devs)}")
    print(f"{key}_ref_dummies = {len(dums)}")
    print(f"{key}_finger_mismatches = {len(bad)}")
    print(f"{key}_finger_detail = {','.join(bad) or 'none'}")
    return len(devs) + len(dums)


def swapped_pins_control(gds, out, a="inp", b="inn"):
    """A copy of `gds` with the texts of pins `a` and `b` exchanged.

    Nothing about the geometry changes, so it is exactly as DRC clean as
    the real cell; LVS has to call it a mismatch, or a match on the real
    cell says nothing about the pins. inp and inn are not interchangeable
    in the circuit (inp drives the side whose drain is the diode node), so
    a comparison that reads the pin names must tell them apart."""
    import klayout.db as kdb
    layout = kdb.Layout()
    layout.read(gds)
    top = layout.top_cell()
    swapped = 0
    for li in layout.layer_indexes():
        for sh in top.shapes(li).each():
            if sh.is_text() and sh.text_string in (a, b):
                t = sh.text
                t.string = b if sh.text_string == a else a
                sh.text = t
                swapped += 1
    os.makedirs(os.path.dirname(out), exist_ok=True)
    layout.write(out)
    return swapped


#- GDS layer numbers of gf180mcuD used by the cut census (read from the GDS,
#- independent of the generator's own bookkeeping)
_GL = {"comp": (22, 0), "poly2": (30, 0), "contact": (33, 0), "metal1": (34, 0),
       "via1": (35, 0), "metal2": (36, 0), "via2": (38, 0), "metal3": (42, 0),
       "via3": (40, 0), "metal4": (46, 0), "via4": (41, 0), "metal5": (81, 0)}
#- (name, lower conductor, upper conductor, cut, counted in single_cut_connections)
_CONN = (("gate_contact", "poly2", "metal1", "contact", True),
         ("sd_tap_contact", "comp", "metal1", "contact", False),
         ("via1", "metal1", "metal2", "via1", True),
         ("via2", "metal2", "metal3", "via2", True),
         ("via3", "metal3", "metal4", "via3", True),
         ("via4", "metal4", "metal5", "via4", True))


def cut_census(cell, gds, sites=()):
    """Cuts per connection, read from the GDS. A connection is the set of
    cuts inside one connected overlap region of the lower and the upper
    conductor. `sites`: the generator's (kind, x, y, net, reason) records,
    used only to name the net and the reason of a remaining single."""
    import klayout.db as kdb
    layout = kdb.Layout()
    layout.read(gds)
    top = layout.top_cell()
    dbu = layout.dbu

    def reg(name):
        li = layout.find_layer(*_GL[name])
        r = kdb.Region()
        if li is not None:
            r = kdb.Region(top.begin_shapes_rec(li))
        return r.merged()

    def near(kind, x, y, box):
        best = None
        for k, sx, sy, net, why in sites:
            if k != kind:
                continue
            inside = box.left * dbu - 0.01 <= sx <= box.right * dbu + 0.01 and \
                box.bottom * dbu - 0.01 <= sy <= box.top * dbu + 0.01
            d = (0 if inside else 1, abs(sx - x) + abs(sy - y))
            if best is None or d < best[0]:
                best = (d, net, why)
        if best is None or best[0][0] or best[0][1] > 2.0:
            return ("?", "not recorded by the generator") if best is None or best[0][0] else best[1:]
        return best[1:]

    total_single = 0
    singles = []
    for kind, lo, hi, cut, counted in _CONN:
        cuts = reg(cut)
        ov = (reg(lo) & reg(hi)).merged()
        hist = {1: 0, 2: 0, 3: 0}
        used = 0
        for poly in ov.each():
            n = cuts.inside(kdb.Region(poly)).count()
            if not n:
                continue
            used += n
            hist[min(n, 3)] += 1
            if n == 1:
                b = poly.bbox()
                x, y = round(b.center().x * dbu, 3), round(b.center().y * dbu, 3)
                singles.append((kind, x, y) + tuple(near(kind, x, y, b)))
        if kind in ("gate_contact", "sd_tap_contact"):
            stray = 0       # a contact is on poly or on COMP, never both
        else:
            stray = cuts.count() - used
        print(f"{cell}_census_{kind}_1cut = {hist[1]}")
        print(f"{cell}_census_{kind}_2cut = {hist[2]}")
        print(f"{cell}_census_{kind}_more = {hist[3]}")
        print(f"{cell}_census_{kind}_cuts = {used}")
        print(f"{cell}_census_{kind}_stray_cuts = {stray}")
        print(f"REPORT: {cell} cut census {kind}: connections with 1 / 2 / more cuts "
              f"{hist[1]} / {hist[2]} / {hist[3]} ({used} cuts)")
        if counted:
            total_single += hist[1]
    print(f"{cell}_single_cut_connections = {total_single}")
    print(f"{cell}_single_sd_contact_connections = "
          f"{sum(1 for s_ in singles if s_[0] == 'sd_tap_contact')}")
    if len(singles) <= 48:
        for kind, x, y, net, why in singles:
            print(f"REPORT: {cell} single cut: {kind} at ({x}, {y}) net {net}: {why}")
    else:
        print(f"REPORT: {cell} single cuts: {len(singles)} connections, not listed (more than 48)")


AREA_NETS = ("inp", "inn", "outa", "outb", "outc", "tail", "left", "dout", "ibias")
PREV_SK = os.path.join(HERE, "data", "prev_single_cut", "comparator_sk.py")


def metal_areas(gds):
    """Drawn metal area (um^2, merged) per labelled net on Metal1..Metal3,
    and its via cuts: metal-only connectivity from the net's label."""
    import klayout.db as kdb
    layout = kdb.Layout()
    layout.read(gds)
    top = layout.top_cell()
    dbu = layout.dbu
    l2n = kdb.LayoutToNetlist(kdb.RecursiveShapeIterator(layout, top, []))
    lay = {}
    for name in ("metal1", "via1", "metal2", "via2", "metal3", "via3", "metal4"):
        lay[name] = l2n.make_layer(layout.layer(*_GL[name]), name)
    for name in lay:
        l2n.connect(lay[name])
    for a, b in zip(list(lay), list(lay)[1:]):
        l2n.connect(lay[a], lay[b])
    l2n.extract_netlist()
    texts = {}
    for li in layout.layer_indexes():
        for sh in top.shapes(li).each():
            if sh.is_text() and sh.text_string in AREA_NETS:
                t = sh.text
                texts.setdefault(sh.text_string, kdb.DPoint(t.x * dbu, t.y * dbu))
    out = {}
    for net in AREA_NETS:
        if net not in texts:
            continue
        found = None
        for name in ("metal3", "metal2", "metal1"):
            found = l2n.probe_net(lay[name], texts[net])
            if found is not None:
                break
        if found is None:
            continue
        row = {}
        for name in ("metal1", "metal2", "metal3"):
            row[name] = round(l2n.shapes_of_net(found, lay[name], True).merged().area()
                              * dbu * dbu, 3)
        for name in ("via1", "via2"):
            row[name] = l2n.shapes_of_net(found, lay[name], True).merged().count()
        out[net] = row
    return out


def metal_area_report(cell, gds):
    """REPORT lines: metal area per net of this layout and of the single-cut
    generator kept in data/prev_single_cut (drawn in a second process)."""
    now = metal_areas(gds)
    prev = {}
    if os.path.exists(PREV_SK):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--prev-areas"],
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        for line in r.stdout.splitlines():
            if line.startswith("PREV "):
                _, net, layer, val = line.split()
                prev.setdefault(net, {})[layer] = float(val)
    for net, row in now.items():
        parts = []
        for layer in ("metal1", "metal2", "metal3"):
            a = row[layer]
            if net in prev and layer in prev[net]:
                parts.append(f"{layer} {prev[net][layer]:.3f} -> {a:.3f} ({a - prev[net][layer]:+.3f})")
            else:
                parts.append(f"{layer} {a:.3f}")
        cuts_ = ", ".join(
            (f"{k} {int(prev[net][k])} -> {row[k]}" if net in prev and k in prev[net] else f"{k} {row[k]}")
            for k in ("via1", "via2"))
        print(f"REPORT: {cell} metal area um^2, single-cut generator -> now, net {net}: "
              f"{'; '.join(parts)}; cuts {cuts_}")


def prev_areas():
    """Draw the kept single-cut generator and print its per-net metal areas."""
    import importlib.util
    gf180mcu.PDK.activate()
    name = "gfp_misc.cells.comparator_sk_prev"
    spec = importlib.util.spec_from_file_location(name, PREV_SK)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    c = mod.comparator_sk()
    gds = os.path.join(OUT, "gds", "comparator_sk_prev.gds")
    c.write_gds(gds)
    for net, row in metal_areas(gds).items():
        for layer, val in row.items():
            print(f"PREV {net} {layer} {val}")


def drc_markers(cell):
    """Rule, count and first marker positions of the KLayout DRC report the
    signoff step wrote, as REPORT lines (nothing when the report is clean)."""
    import klayout.rdb as krdb
    path = os.path.join(BLOCK, "work", f"{cell}-drc.lyrdb")
    if not os.path.exists(path):
        return
    rdb = krdb.ReportDatabase("drc")
    rdb.load(path)
    for cat in rdb.each_category():
        pts = []
        for item in rdb.each_item_per_category(cat.rdb_id()):
            for v in item.each_value():
                b = None
                if v.is_box():
                    b = v.box()
                elif v.is_polygon():
                    b = v.polygon().bbox()
                elif v.is_edge_pair():
                    b = v.edge_pair().bbox()
                elif v.is_edge():
                    b = v.edge().bbox()
                if b is not None:
                    pts.append(f"({b.left:.3f},{b.bottom:.3f};{b.right:.3f},{b.top:.3f})")
        if pts:
            print(f"REPORT: {cell} DRC {cat.name()} x{len(pts)}: {' '.join(pts[:8])}")


def main():
    if sys.argv[1:2] == ["--prev-areas"]:
        prev_areas()
        return
    if sys.argv[1:2] == ["--control"]:
        cell = sys.argv[2]
        if cell == "comparator_sk":
            try:
                drc_markers(cell)
            except Exception as exc:  # the marker listing is a debugging aid only
                print(f"REPORT: {cell} DRC marker listing failed: {type(exc).__name__}: {exc}")
        gds = os.path.join(OUT, "gds", cell + ".gds")
        out = os.path.join(OUT, "control", cell + ".gds")
        print(f"{cell.lower()}_ctl_swapped_labels = {swapped_pins_control(gds, out)}")
        return
    cell = sys.argv[1] if len(sys.argv) > 1 else "INV_GF"
    if cell not in CELLS:
        raise SystemExit(f"unknown cell {cell}; one of {', '.join(CELLS)}")
    factory, want, pins = CELLS[cell]
    gf180mcu.PDK.activate()
    for d in ("gds", "render"):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)

    c = factory()
    if c.name != cell:
        raise SystemExit(f"cell is named {c.name}, signoff expects {cell}")
    gds = os.path.join(OUT, "gds", cell + ".gds")
    c.write_gds(gds)

    if cell in CMPD_ROWS:
        #- drawn from layers, not plugin instances: count fingers
        devices = len(cmpd.fingers(CMPD_ROWS[cell]))
        print(f"{cell}_levels = {c.info['levels']}")
        for k in ("cuts", "side_tap_contacts", "sd_contacts_min", "track_um", "vertical_um",
                  "pin_dx", "shared_levels", "narrow_devices"):
            if k in c.info:
                print(f"{cell}_{k} = {c.info[k]}")
        if cell == "comparator_sk":
            print(f"REPORT: {cell} pin shapes (layer, x0, y0, x1, y1, um) {c.info['pin_shapes']}")
            print(f"REPORT: {cell} M3 verticals x (um) {cmpsk.DEBUG.get('xv')}")
            print(f"REPORT: {cell} Metal3 over the loads' gates, width of the covered strip (um) "
                  f"[XLOADD, XLOADM] {c.info['load_m3_um']}")
            cut_census(cell, gds, getattr(cmpsk, "SITES", ()))
            try:
                metal_area_report(cell, gds)
            except Exception as exc:  # a report, never a gate
                print(f"REPORT: {cell} metal area report failed: {type(exc).__name__}: {exc}")
    else:
        devices = sum(1 for inst in c.insts if inst.cell.name.startswith(("nfet", "pfet")))
    labels = sorted(_labels(c))
    low = cell.lower()
    print(f"# gdsfactory {gf.__version__}, gf180mcu {gf180mcu.__version__}")
    print(f"{low}_devices = {devices}")
    print(f"{low}_devices_expected = {want}")
    #- a pin is a label named after a port; any other label names an
    #- internal net for the extracted netlist
    print(f"{low}_pins = {sum(1 for p in pins if p in labels)}")
    print(f"{low}_pins_expected = {len(pins)}")
    print(f"{low}_pin_names = {','.join(p for p in pins if p in labels)}")
    print(f"{low}_net_labels = {','.join(n for n in labels if n not in pins) or 'none'}")
    print(f"{low}_width_um = {c.dxsize:.3f}")
    print(f"{low}_height_um = {c.dysize:.3f}")
    print(f"{low}_area_um2 = {c.dxsize * c.dysize:.1f}")
    print(f"{low}_gds_bytes = {os.path.getsize(gds)}")
    print(f"{low}_render_bytes = "
          f"{render(cell, gds, os.path.join(OUT, 'render', cell + '.png'))}")
    if cell == "CMP_LP":
        n, dropped = cmp_reference(os.path.join(OUT, cell + ".spice"))
        print(f"{low}_ref_devices = {n}")
        print(f"{low}_ref_dropped = {','.join(dropped) or 'none'}")
    if cell in CMPD_ROWS:
        cmpd_reference(os.path.join(OUT, cell + ".spice"), rows=CMPD_ROWS[cell],
                       cell=cell, key=cell)


def _labels(c):
    """Text labels on the cell's own shapes (the pins)."""
    layout = c.kcl.layout
    for li in layout.layer_indexes():
        for sh in c.kdb_cell.shapes(li).each():
            if sh.is_text():
                yield sh.text_string


if __name__ == "__main__":
    main()
