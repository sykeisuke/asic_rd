#!/usr/bin/env python3
"""Inputs of the LibreLane place-and-route of comparator_d.

    python3 misc/librelane/build_pnr.py [pnr|pnrc|pnr2|pnr1]

Three floorplans of the same three row macros, and one two-row set
(`VARIANTS` below):

    pnr    comparator_pnr: wide channels (12 tracks) between the rows and
           to the die edge; every row in orientation N
    pnrc   comparator_pnrc, compact: the hand-routed cell's floorplan.
           N, then P1 a few tracks above it, then P2 MIRRORED (FS) and
           abutting P1, so the two vdd rails sit back to back and the two
           n-wells merge into one, as in comparator_d; a small edge for the
           I/O pins. Between the rows the router has the N-P1 channel and
           Metal4 over the macros (their LEF blocks Metal1-3).
    pnr2   comparator_pnr2, two bands: P2 (mirrored, pins up) and N side by
           side at the bottom, tops aligned; P1 above one channel, pins down.
           The narrow N (10.4 um) and P2 (21.0 um) together match P1's
           29.2 um, and every inter-row net crosses the one channel.
    pnr1   comparator_pnr1, one NMOS row under one PMOS row (macros
           cmp_row1_n / cmp_row1_p from comparator_d.ROWS1): every PMOS
           together, the pair in the middle of its row; the N devices in the
           middle of theirs, dummy fingers on both sides to P's length. Own
           LVS reference (ROWS1's dummies), written here by build.py.

Writes, under misc/build/<variant>/ (git-ignored):

    macros/<row>/<row>.gds   the three gdsfactory row macros (comparator_pnr.py)
    macros/<row>/<row>.lef   SIZE, one INOUT pin per net (the Metal3 pin
                             rectangle), OBS on Metal1/Metal2 over the whole
                             macro and on Metal3 everywhere but around the
                             pins: the router stays out of the devices
    macros/<row>/<row>.v     black box
    comparator_pnr.v         the top: three row instances, nets by name
    config.yaml              LibreLane: the step list, die, macro locations
    ../comparator_pnr.spice  the LVS reference: comparator_d's (build.py),
                             the subcircuit renamed to the routed top cell

Floorplan: the three rows stacked as in the hand-routed cell (N, P1, P2
from the bottom), centred on P1, with a routing channel between rows and
a margin for the I/O pins; every coordinate a multiple of the 0.56 um
routing pitch so the macro pins land on tracks.

Prints `name = value` lines.
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MISC = os.path.dirname(HERE)
sys.path.insert(0, MISC)

import gf180mcu  # noqa: E402
import klayout.db as kdb  # noqa: E402

from gfp_misc.cells import comparator_pnr as pnr  # noqa: E402

PITCH = 0.56
PORTS = ("inp", "inn", "ibias", "dout", "vdd", "vss")
#- channel: (N-P1, P1-P2); None = abut P2 on P1 exactly. p2: P2's orientation.
#- core: die edge to core area (x, y); the core must hold the macros.
#- top: highest routing layer (None = the flow's default, Metal5). pnrc stops
#- at Metal4 like the hand-routed cell: Metal5 stays free for the chip PDN, and
#- kpex 0.3.12's gf180 table has no Metal1-MetalTop capacitance, so a Metal5
#- route beside Metal1 stops the 2.5D extraction (KeyError 'Metal1').
VARIANTS = {
    "pnr": dict(channel=(12 * PITCH, 12 * PITCH), edge=12 * PITCH, p2="N", core=(3.36, 3.92),
                top=None),
    "pnrc": dict(channel=(int(os.environ.get("PNRC_CH", "1")) * PITCH, None),
                 edge=int(os.environ.get("PNRC_EDGE", "2")) * PITCH, p2="FS", core=(PITCH, PITCH),
                 top="Metal4"),
    #- two bands: [P2 mirrored | N] at the bottom, P1 on top; every pin edge
    #- faces the one channel between the bands. hgap: P2 to N inside the band.
    "pnr2": dict(channel=(int(os.environ.get("PNR2_CH", "1")) * PITCH,),
                 edge=int(os.environ.get("PNR2_EDGE", "2")) * PITCH, p2="FS", core=(PITCH, PITCH),
                 top="Metal4", hgap=int(os.environ.get("PNR2_HGAP", "0")) * PITCH,
                 bands=(("P2", "N"), ("P1",))),
    #- one NMOS row, one PMOS row (comparator_d.ROWS1: P1 + P2 merged, the
    #- N row padded with dummies on both sides to P's length), N below P
    "pnr1": dict(channel=(int(os.environ.get("PNR1_CH", "1")) * PITCH,),
                 edge=int(os.environ.get("PNR1_EDGE", "2")) * PITCH, p2="N", core=(PITCH, PITCH),
                 top="Metal4", hgap=0.0, bands=(("N",), ("P",)), rows="ROWS1"),
}
VARIANT = sys.argv[1] if len(sys.argv) > 1 else "pnr"
if VARIANT not in VARIANTS:
    raise SystemExit(f"variant {VARIANT}: not one of {', '.join(VARIANTS)}")
V = VARIANTS[VARIANT]
CHANNEL = V["channel"][0]
EDGE = V["edge"]
TOP = "comparator_" + VARIANT
OUT = os.path.join(MISC, "build", VARIANT)


def up(v):
    return round(-(-round(v / PITCH, 6) // 1) * PITCH, 2)


def lef(name, info):
    w, h = info["size_um"]
    out = [f"VERSION 5.7 ;", 'BUSBITCHARS "[]" ;', 'DIVIDERCHAR "/" ;', "",
           f"MACRO {name}", "  CLASS BLOCK ;", f"  FOREIGN {name} ;", "  ORIGIN 0 0 ;",
           f"  SIZE {w:.3f} BY {h:.3f} ;"]
    holes = kdb.Region()
    for net, layer, x0, y0, x1, y1 in info["pin_shapes"]:
        out += [f"  PIN {net}", "    DIRECTION INOUT ;", "    USE SIGNAL ;", "    PORT",
                f"      LAYER {layer} ;", f"        RECT {x0:.3f} {y0:.3f} {x1:.3f} {y1:.3f} ;",
                "    END", f"  END {net}"]
        holes.insert(kdb.DBox(x0, y0, x1, y1).enlarged(0.3, 0.3).to_itype(0.001))
    full = kdb.Region(kdb.DBox(0, 0, w, h).to_itype(0.001))
    out += ["  OBS"]
    for layer in ("Metal1", "Metal2"):
        out += [f"    LAYER {layer} ;", f"      RECT 0.000 0.000 {w:.3f} {h:.3f} ;"]
    out += ["    LAYER Metal3 ;"]
    for poly in (full - holes).decompose_trapezoids_to_region().each():
        b = poly.bbox().to_dtype(0.001)
        out += [f"      RECT {b.left:.3f} {b.bottom:.3f} {b.right:.3f} {b.top:.3f} ;"]
    out += ["  END", f"END {name}", "", "END LIBRARY", ""]
    return "\n".join(out)


def main():
    gf180mcu.PDK.activate()
    os.makedirs(OUT, exist_ok=True)
    cells = {}
    macros, names = ((pnr.MACROS1, pnr.NAMES1) if V.get("rows") == "ROWS1"
                     else (pnr.MACROS, pnr.NAMES))
    for rname, factory in macros.items():
        c = factory()
        name = names[rname]
        d = os.path.join(OUT, "macros", name)
        os.makedirs(d, exist_ok=True)
        c.write_gds(os.path.join(d, name + ".gds"))
        with open(os.path.join(d, name + ".lef"), "w") as fo:
            fo.write(lef(name, c.info))
        nets = [p[0] for p in c.info["pin_shapes"]]
        with open(os.path.join(d, name + ".v"), "w") as fo:
            fo.write("(* blackbox *)\n"
                     f"module {name} ({', '.join('inout ' + n for n in nets)});\n"
                     "endmodule\n")
        cells[rname] = dict(name=name, w=c.info["size_um"][0], h=c.info["size_um"][1], nets=nets)
        print(f"{name}_size_um = {c.info['size_um'][0]:.2f}x{c.info['size_um'][1]:.2f}")
        print(f"{name}_pins = {len(nets)}")

    # ---- floorplan: rows stacked, centred on the widest
    wmax = max(up(v["w"]) for v in cells.values())
    if "bands" in V:
        die_w, die_h = bands(cells)
    else:
        die_w, die_h = stack(cells, wmax)
    print(f"{VARIANT}_die_um = {die_w:.2f}x{die_h:.2f}")
    print(f"{VARIANT}_die_area_um2 = {die_w * die_h:.1f}")
    write_rest(cells, die_w, die_h)


def bands(cells):
    """Rows side by side in bands, bottom band first. The bottom band's rows
    align their tops and the top band's their bottoms, so every pin edge
    sits on the channel between them. x on the 0.56 grid (pins on tracks)."""
    hg = V["hgap"]
    widths = [sum(cells[r]["w"] for r in b) + hg * (len(b) - 1) for b in V["bands"]]
    inner = max(up(w) for w in widths)
    y = EDGE
    for i, (band, bw) in enumerate(zip(V["bands"], widths)):
        hb = max(cells[r]["h"] for r in band)
        x = EDGE + up((inner - bw) / 2 - PITCH / 2)
        for r in band:
            v = cells[r]
            v["x"] = round(x, 2)
            v["y"] = round(y + (hb - v["h"] if i == 0 else 0.0), 3)
            v["orient"] = V["p2"] if r == "P2" else "N"
            x = up(x + v["w"] + hg)
        y = up(y + hb) + (V["channel"][0] if i + 1 < len(V["bands"]) else 0)
    return round(EDGE * 2 + inner, 2), round(up(y) + EDGE, 2)


def stack(cells, wmax):
    """The rows one above the other (pnr, pnrc)."""
    y = EDGE
    for rname, ch in zip(("N", "P1", "P2"), V["channel"] + (None,)):
        v = cells[rname]
        v["x"] = round(EDGE + up((wmax - v["w"]) / 2 - PITCH / 2), 2)
        v["y"] = round(y, 3)
        v["orient"] = V["p2"] if rname == "P2" else "N"
        #- x on the 0.56 grid keeps the (vertical) Metal3 pins on tracks; an
        #- abutted row (ch None) takes the exact y, so the wells and rails touch
        y = y + v["h"] if ch is None else up(y + v["h"]) + ch
    return round(EDGE * 2 + wmax, 2), round(up(y) + EDGE, 2)


def write_rest(cells, die_w, die_h):
    # ---- top netlist
    internal = sorted({n for v in cells.values() for n in v["nets"]} - set(PORTS))
    with open(os.path.join(OUT, TOP + ".v"), "w") as fo:
        fo.write(f"// GENERATED by misc/librelane/build_pnr.py: comparator_d as three row macros\n"
                 f"module {TOP} ({', '.join('inout ' + p for p in PORTS)});\n")
        if internal:
            fo.write(f"  wire {', '.join(internal)};\n")
        for rname, v in cells.items():
            conns = ", ".join(f".{n}({n})" for n in v["nets"])
            fo.write(f"  {v['name']} u_{rname.lower()} ({conns});\n")
        fo.write("endmodule\n")

    # ---- LibreLane config
    m = []
    for rname, v in cells.items():
        n = v["name"]
        m += [f"  {n}:",
              f"    gds: [dir::macros/{n}/{n}.gds]",
              f"    lef: [dir::macros/{n}/{n}.lef]",
              f"    vh: [dir::macros/{n}/{n}.v]",
              f"    instances:",
              f"      u_{rname.lower()}:",
              f"        location: [{v['x']:.2f}, {v['y']:.3f}]",
              f"        orientation: {v['orient']}"]
    cx, cy = V["core"]
    cfg = CONFIG.format(top=TOP, w=die_w, h=die_h, cx=cx, cy=cy, cw=die_w - cx, ch=die_h - cy,
                        macros="\n".join(m))
    if V["top"]:
        cfg += f"\n# highest routing layer (VARIANTS in build_pnr.py)\nRT_MAX_LAYER: {V['top']}\n"
    with open(os.path.join(OUT, "config.yaml"), "w") as fo:
        fo.write(cfg)

    # ---- LVS reference for the routed top
    if V.get("rows") == "ROWS1":
        #- its own dummies: generated from analog_top.spice + ROWS1, with
        #- build.py's finger-by-finger check of the two-row drawing
        import build
        from gfp_misc.cells import comparator_d as cmpd
        build.cmpd_reference(os.path.join(MISC, "build", TOP + ".spice"), cmpd.ROWS1, TOP, VARIANT)
        print(f"{VARIANT}_internal_nets = {','.join(internal)}")
        return
    #- the three-row variants: comparator_d's, renamed
    src = os.path.join(MISC, "build", "comparator_d.spice")
    if not os.path.exists(src):
        raise SystemExit("no misc/build/comparator_d.spice: run the cell stage first")
    text = open(src).read()
    text = re.sub(r"(?m)^(\.subckt|\.ends) comparator_d\b", rf"\1 {TOP}", text)
    with open(os.path.join(MISC, "build", TOP + ".spice"), "w") as fo:
        fo.write(text.replace("(comparator_d).", f"(comparator_d), as {TOP}."))
    print(f"{VARIANT}_internal_nets = {','.join(internal)}")


CONFIG = """\
# GENERATED by misc/librelane/build_pnr.py -- LibreLane place and route of
# comparator_d from three gdsfactory row macros. No standard cells: the
# step list is placement of the macros, I/O pins, global and detailed
# routing, stream-out and LibreLane's KLayout DRC. The verdicts are the
# PDK decks' through ../../../signoff.py on the streamed-out GDS.
meta:
  version: 3
  flow:
  - Yosys.Synthesis
  - OpenROAD.Floorplan
  - Odb.ManualMacroPlacement
  - OpenROAD.IOPlacement
  - OpenROAD.GlobalRouting
  - OpenROAD.DetailedRouting
  - Checker.TrDRC
  - KLayout.StreamOut
# KLayout.DRC is left out: in this LibreLane (3.1.0.dev2) the step stops on
# this macro-only design without writing an error line (run
# 20261112T023147Z). The same deck, gf180mcu.drc, is the verdict anyway,
# through signoff.py on the streamed-out GDS.

DESIGN_NAME: {top}
VERILOG_FILES: [dir::{top}.v]
SYNTH_ELABORATE_ONLY: true
CLOCK_PORT: null
CLOCK_PERIOD: 50

FP_SIZING: absolute
DIE_AREA: [0, 0, {w:.2f}, {h:.2f}]
CORE_AREA: [{cx:.2f}, {cy:.2f}, {cw:.2f}, {ch:.2f}]

# the supplies are routed as signals (no standard cells, microamps)
VDD_NETS: [VPWR_UNUSED]
GND_NETS: [VGND_UNUSED]

GRT_ALLOW_CONGESTION: true
DRT_OPT_ITERS: 64

MACROS:
{macros}
"""


if __name__ == "__main__":
    main()
