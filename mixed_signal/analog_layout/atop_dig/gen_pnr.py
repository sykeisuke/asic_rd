#!/usr/bin/env python3
"""Inputs of the LibreLane run of one atop_dig group (`atop_dig_grp`).

    python3 atop_dig/gen_pnr.py

One group = XF (dfxtp_2) + the 31 cells of seq_clkgen + XFF (dfxtn_2), 33
frozen cells in four rows of 72 sites (40.32 x 15.68 um). The four groups of
atop_dig are this one routed cell placed at a pitch of 41.0 um (wrap.py), so
their cell placement AND their wiring are the same polygons.

Everything is fixed here, nothing is left to a placer:

    ROWS      the cell order of every row (signal flow in the comments);
              cells are packed left to right from the row's start site and
              step over the tap columns (TAPS: where OpenROAD's tapcell puts
              tap_2, checked after the run by collect.py)
    pins      north Metal2: s2, s0, s1, d (west to east); south Metal2: clk,
              q; west / east Metal3 on the same track: tin / t (the shift
              register chains by abutment); each on a routing track above
              the cell pin it serves
    supplies  Metal1 rails + one Metal4 strap each (dvdd, dvss side by side
              over the mid tap column), by the flow PDN step

Writes work/pnr/{config.yaml, template.def, atop_dig_grp.v} and
build/plan.json. Prints `name = value` lines.
"""

import json
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
PNR = os.path.join(HERE, "work", "pnr")
LIB = "gf180mcu_as_sc_mcu7t3v3"
SITE, ROW_H = 0.56, 3.92
NSITES, NROWS = 72, 4
DIE_W, DIE_H = round(NSITES * SITE, 2), round(NROWS * ROW_H, 2)
DBU = 2000
WIDTH = {"inv_2": 4, "inv_4": 7, "inv_8": 13, "nand2_2": 7, "dfxtp_2": 27, "dfxtn_2": 27}
#- tap_2 columns per row (first site of each 2-site tap): tapcell's result
#- for this floorplan (endcaps + FP_TAPCELL_DIST), asserted by collect.py
TAPS = {0: [0, 34, 68, 70], 1: [0, 70], 2: [0, 35, 70], 3: [0, 34, 68, 70]}
#- (start site, cells left to right; a number = that many sites left free,
#- which the flow fills with fill cells: room beside the nand2_2 cells for
#- the second cuts of the pins next to them)
ROWS = {
    #- n1 -> m1 -> m2 -> m3 runs right to left towards XI9 above; the flop
    #- on the right: its Q (t) next to the east edge and to XI1
    #- XI2 west of XN1 (was east of it): an inverter's input pin directly east
    #- of a nand2_2 has that cell's Metal1 0.49 um from it and no room for the
    #- second cut of its access via (redundant_vias.py)
    0: (2, ["XG_XI7", "XG_XI5", "XG_XI3", "XG_XI2", "XG_XN1", "XG_XI1", "XF"]),
    #- a1 (XI9) under XI11; S2 -> the XL1 delay -> XI13 -> b1 -> XN3 / XN2 -> XL2
    1: (2, ["XG_XI9", "XG_XL1_XD1", "XG_XL1_XD2", "XG_XL1_XD3", "XG_XL1_XD4", "XG_XI13",
            1, "XG_XN3", 1, "XG_XN2", 1, "XG_XL2_XD1", "XG_XL2_XD2", "XG_XL2_XD3", "XG_XL2_XD4"]),
    #- XI15 (y1 -> y1b) under XI17; n2d enters on the right, k1..k3 -> a2 run
    #- right to left to XI12 above; S1 -> the XL3 delay -> XI14 -> b2 -> XN1 (row 0)
    2: (9, ["XG_XI15", "XG_XI14", "XG_XL3_XD4", "XG_XL3_XD3", "XG_XL3_XD2", "XG_XL3_XD1",
            "XG_XI10", "XG_XI8", "XG_XI6", "XG_XI4"]),
    #- the three output drivers and the latch under their north pins
    3: (2, ["XG_XI11", "XG_XI17", "XG_XI12", "XFF"]),
}
#- supplies: Metal4 strap width and the x of the two strap centres (dvdd,
#- dvss), side by side over the mid tap column, clear of the north / south pins
STRAP_W = 1.6
STRAP_X = (17.10, 20.40)
#- Metal2 routing obstructions (group um): the track next to a cell pin kept
#- free, so that redundant_vias.py finds room for the second cut of that
#- pin's access via. (layer, llx, lly, urx, ury, the pin it is for)
OBSTRUCTIONS = [
    ("Metal2", 22.54, 9.20, 22.82, 10.20, "XG_k3 pin at 23.24, 9.80: track to its west"),
    ("Metal2", 14.70, 9.20, 14.98, 10.20, "XG_XL3_d2 pin at 15.40, 9.80: track to its west"),
    ("Metal2", 13.86, 9.18, 14.14, 9.78, "XG_x2 pin at 14.00, 8.68: its own track north of the via"),
    ("Metal2", 20.30, 9.20, 20.58, 10.20, "s1 pin at 21.00, 9.80: track to its west"),
    #- tried and dropped: ("Metal2", 23.66, 5.10, 23.94, 6.10) for the XG_b1 pin at
    #- 24.36, 5.88. It freed that pin and the re-route then left five other pins single.
]
if os.environ.get("ATOP_DIG_NO_OBS"):
    OBSTRUCTIONS = []
#- experiment only (ATOP_DIG_TWO_CUT_LEF=1): a private copy of the tech LEF in
#- work/pnr with the Via1 / Via2 2CUT definitions marked DEFAULT
TWO_CUT_LEF = bool(os.environ.get("ATOP_DIG_TWO_CUT_LEF"))
TLEF = "/foss/pdk_libs/gf180mcuD/libs.ref/" + LIB + "/techlef/" + LIB + "__{c}.tlef"


def track(x):
    """Nearest routing track (0.28 + n 0.56) to x."""
    return round(0.28 + round((x - 0.28) / SITE) * SITE, 2)


def main():
    cells = json.load(open(os.path.join(BUILD, "cells.json")))
    master = {i: m for i, m in cells["group_instances"]}
    place = {}
    for r, (start, names) in ROWS.items():
        cur = start
        for n in names:
            if isinstance(n, int):
                cur += n
                continue
            w = WIDTH[master[n][len(LIB) + 2:]]
            moved = True
            while moved:
                moved = False
                for t in TAPS[r]:
                    if cur < t + 2 and cur + w > t:
                        cur, moved = t + 2, True
            place[n] = dict(row=r, site=cur, x=round(cur * SITE, 2), y=round(r * ROW_H, 2),
                            orient="N" if r % 2 == 0 else "FS", master=master[n])
            cur += w
        if cur > NSITES:
            raise SystemExit(f"row {r} overflows: ends at site {cur}")
        print(f"grp_row{r}_sites_used = {sum(WIDTH[master[n][len(LIB) + 2:]] for n in names if not isinstance(n, int))}")
        print(f"grp_row{r}_end_site = {cur}")
    if set(place) != set(master):
        raise SystemExit(f"cells not placed: {sorted(set(master) - set(place))}")
    print(f"grp_cells_placed = {len(place)}")

    # ---- pins, on tracks, above the cell pin they serve (cell-local x from the LEF)
    px = dict(s2=track(place["XG_XI11"]["x"] + 2.5), s0=track(place["XG_XI17"]["x"] + 3.6),
              s1=track(place["XG_XI12"]["x"] + 2.5), d=track(place["XFF"]["x"] + 4.2),
              q=track(place["XFF"]["x"] + 13.83), clk=track(place["XF"]["x"] + 0.5))
    yt = track(1.96)
    pins = {
        "s2": ("OUTPUT", "Metal2", px["s2"], DIE_H - 0.5, "N"),
        "s0": ("OUTPUT", "Metal2", px["s0"], DIE_H - 0.5, "N"),
        "s1": ("OUTPUT", "Metal2", px["s1"], DIE_H - 0.5, "N"),
        "d": ("INPUT", "Metal2", px["d"], DIE_H - 0.5, "N"),
        "clk": ("INPUT", "Metal2", px["clk"], 0.5, "S"),
        "q": ("OUTPUT", "Metal2", px["q"], 0.5, "S"),
        "tin": ("INPUT", "Metal3", 0.5, yt, "W"),
        "t": ("OUTPUT", "Metal3", DIE_W - 0.5, yt, "E"),
    }
    order = [pins[p][2] for p in ("s2", "s0", "s1", "d")]
    if order != sorted(order):
        raise SystemExit(f"north pins out of order: {order}")
    for p, (_d, lay, x, y, e) in pins.items():
        print(f"grp_pin_{p} = {lay} {x:.2f} {y:.2f} {e}")
        if e in "NS" and (abs(x - STRAP_X[0]) < 2.1 or abs(x - STRAP_X[1]) < 2.1):
            raise SystemExit(f"pin {p} under a supply strap")

    os.makedirs(PNR, exist_ok=True)
    shutil.copy(os.path.join(BUILD, "atop_dig_grp.v"), os.path.join(PNR, "atop_dig_grp.v"))

    def u(v):
        return int(round(v * DBU))

    with open(os.path.join(PNR, "template.def"), "w") as fo:
        fo.write('VERSION 5.8 ;\nDIVIDERCHAR "/" ;\nBUSBITCHARS "[]" ;\nDESIGN atop_dig_grp ;\n'
                 f"UNITS DISTANCE MICRONS {DBU} ;\n"
                 f"DIEAREA ( 0 0 ) ( {u(DIE_W)} {u(DIE_H)} ) ;\n"
                 f"PINS {len(pins)} ;\n")
        for p, (d, lay, x, y, e) in pins.items():
            hw, hl = u(0.14), u(0.5)
            box = (-hw, -hl, hw, hl) if e in "NS" else (-hl, -hw, hl, hw)
            fo.write(f"    - {p} + NET {p} + DIRECTION {d} + USE SIGNAL\n      + PORT\n"
                     f"        + LAYER {lay} ( {box[0]} {box[1]} ) ( {box[2]} {box[3]} )\n"
                     f"        + PLACED ( {u(x)} {u(y)} ) N ;\n")
        fo.write("END PINS\nEND DESIGN\n")

    extra = ""
    if OBSTRUCTIONS:
        extra += "\nROUTING_OBSTRUCTIONS:\n" + "".join(
            f"- [{o[0]}, {o[1]:.2f}, {o[2]:.2f}, {o[3]:.2f}, {o[4]:.2f}]\n" for o in OBSTRUCTIONS)
        for o in OBSTRUCTIONS:
            print(f"grp_obstruction = {o[0]} {o[1]:.2f} {o[2]:.2f} {o[3]:.2f} {o[4]:.2f} ({o[5]})")
    print(f"grp_routing_obstructions = {len(OBSTRUCTIONS)}")
    if TWO_CUT_LEF:
        extra += "\nTECH_LEFS:\n"
        for c in ("nom", "min", "max"):
            text = open(TLEF.format(c=c)).read()
            text, n = re.subn(r"(\n[ \t]*VIA[ \t]+Via[12]_2CUT_[HV])[ \t]*\n", r"\1 DEFAULT\n", text)
            with open(os.path.join(PNR, f"tech_2cut_{c}.tlef"), "w") as fo:
                fo.write(text)
            extra += f'  "{c}_*": dir::tech_2cut_{c}.tlef\n'
            print(f"grp_two_cut_lef_{c}_vias_made_default = {n}")
    mgp = "".join(f"  {n}:\n    location: [{v['x']:.2f}, {v['y']:.2f}]\n    orientation: {v['orient']}\n"
                  for n, v in place.items())
    with open(os.path.join(PNR, "config.yaml"), "w") as fo:
        fo.write(CONFIG.format(w=DIE_W, h=DIE_H, mgp=mgp, lib=LIB, sw=STRAP_W,
                               off=STRAP_X[0],
                               sp=STRAP_X[1] - STRAP_X[0] - STRAP_W, extra=extra))
    json.dump(dict(die=[DIE_W, DIE_H], place=place, pins=pins, taps=TAPS, strap_x=STRAP_X,
                   strap_w=STRAP_W, yt=yt), open(os.path.join(BUILD, "plan.json"), "w"), indent=1)
    print(f"grp_die_um = {DIE_W:.2f}x{DIE_H:.2f}")


CONFIG = """\
# GENERATED by atop_dig/gen_pnr.py -- LibreLane run of one atop_dig group.
# The netlist is frozen cell for cell (the S2 -> S0 -> S1 gaps are inverter
# chains, ADR 0031): the step list has no mapping, no resizer, no CTS, no
# buffer or diode insertion. Placement is the script's; DetailedPlacement
# only has to find it legal (collect.py checks that nothing moved).
meta:
  version: 3
  flow:
  - Yosys.Synthesis
  - OpenROAD.Floorplan
  - Odb.ApplyDEFTemplate
  - OpenROAD.TapEndcapInsertion
  - Odb.ManualGlobalPlacement
  - OpenROAD.DetailedPlacement
  - OpenROAD.GeneratePDN
  - Odb.AddRoutingObstructions
  - OpenROAD.GlobalRouting
  - OpenROAD.DetailedRouting
  - Checker.TrDRC
  - OpenROAD.CheckAntennas
  - Odb.ReportWireLength
  - OpenROAD.FillInsertion
  - Odb.CellFrequencyTables
  - KLayout.StreamOut

DESIGN_NAME: atop_dig_grp
VERILOG_FILES: [dir::atop_dig_grp.v]
SYNTH_ELABORATE_ONLY: true
CLOCK_PORT: clk
CLOCK_PERIOD: 50

FP_SIZING: absolute
DIE_AREA: [0, 0, {w:.2f}, {h:.2f}]
CORE_AREA: [0, 0, {w:.2f}, {h:.2f}]
FP_DEF_TEMPLATE: dir::template.def
FP_TAPCELL_DIST: 20
PL_OPTIMIZE_MIRRORING: false

VDD_NETS: [dvdd]
GND_NETS: [dvss]

# supplies: Metal1 rails and two Metal4 straps (dvdd, dvss)
PDN_MULTILAYER: false
PDN_VWIDTH: {sw}
PDN_VOFFSET: {off:.2f}
PDN_VSPACING: {sp:.2f}
PDN_VPITCH: 100

# signals on Metal1..Metal3 only: Metal4 carries the straps, Metal5 is free
RT_MAX_LAYER: Metal3
GRT_ALLOW_CONGESTION: true
DRT_OPT_ITERS: 64

# fill cells without devices only (no decap cells: the LVS reference is the
# schematic's 132 cells)
DECAP_CELLS: ["{lib}__fill_*"]
{extra}
MANUAL_GLOBAL_PLACEMENTS:
{mgp}"""


if __name__ == "__main__":
    main()
