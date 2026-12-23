#!/usr/bin/env python3
"""Analog macro `wsa_analog_top`: every block layout placed and wired.

    python3 Analog_top/analog_top_layout.py build            # GDS, pin contract, floorplan, connectivity
    python3 Analog_top/analog_top_layout.py render           # assets/wsa_analog_top.png, _wiring.png
    python3 Analog_top/analog_top_layout.py drc              # KLayout gf180mcu.drc all,-density (+ markers)
    python3 Analog_top/analog_top_layout.py antenna          # the deck's antenna rules alone
    python3 Analog_top/analog_top_layout.py density          # density rules, recorded
    python3 Analog_top/analog_top_layout.py bbox             # PR boundary as Magic.StreamOut reads it
    python3 Analog_top/analog_top_layout.py control <name>   # a deliberately wrong copy (build/control_<name>/)

Run in the container from mixed_signal/analog_layout (run_layout.sh).

Blocks, instanced unchanged from their own signed-off GDS (SOURCES):

    atop_dig        sample_seq + the four latches, one DNWELL island      south
    atop_sw x4      S0 / S1 / S2, inverters, hold MIM of one cell          41.0 um pitch,
    comparator_sk x4  the cell's comparator, 13.0 um east of its atop_sw   aligned to the island
    midref          VDD/2 divider + buffer                                 above the bus channel, centre
    ramp_simple     73 unit MIMs + reset                                   above the bus channel, east
    ic_source       ramp current, mirrored in x (digital pins west)        north-west
    bias_gen_s      bias generator                                         north-east
    vrlo_ref        ramp reset level, transposed (pins west)               south-east

Wiring scheme (every wire is a line of this file):

    signals   horizontal Metal3 on fixed tracks, vertical Metal2
    supplies  vertical Metal4 (the blocks' own straps, extended), horizontal Metal5
              (two avdd and two avss rails over the bus channel, fed from the west
              ring and, through two risers in the column gap, from the north ring;
              two dvdd and two dvss rails over the island, each on its trunk and
              on all four straps)
    vias      arrays of 0.26 um cuts, 0.36 um apart, 0.12 um enclosed; two or
              more cuts on every connection (`via` refuses fewer)

All top-level wiring and the labels of the internal nets are in the child
cell `wsa_analog_top_wires`; the top cell holds the outline, the block
instances and the 19 pin shapes with their labels, which is what the chip
flow reads as the pin list (chip_integration/merged_analog/scripts/macros.py
takes every Metal*/10 label of the top cell as a pin).

Controls (`control <name>`): pbias_swap (pbias0 / pbias1 crossed at the
comparators), vref_vramp_swap (cell 2's S2 on the ramp and S1 on vref),
q_label_swap (q0 / q1 pin labels), avdd_open (comparator 2's AVDD strap not
connected). Each must be rejected by the signoff.
"""

import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

import klayout.db as db

HERE = os.path.dirname(os.path.abspath(__file__))
AL = os.path.dirname(HERE)
NAME = "wsa_analog_top"
WIRES = NAME + "_wires"
BUILD = os.path.join(HERE, "build")
GDS = os.path.join(BUILD, "gds", NAME + ".gds")
CONTRACT = os.path.join(BUILD, NAME + ".pins.csv")
LABELS = os.path.join(BUILD, NAME + ".net_labels.json")
FLOORPLAN = os.path.join(HERE, "data", "floorplan.json")
CONNECT = os.path.join(HERE, "data", "connectivity.csv")
MATCH = os.path.join(HERE, "data", "matching.csv")
RENDER = os.path.join(HERE, "assets", NAME + ".png")
RENDER_W = os.path.join(HERE, "assets", NAME + "_wiring.png")
WORK = os.path.join(AL, "work", "analog_top")
LYP = "/foss/pdks/gf180mcuD/libs.tech/klayout/tech/gf180mcu.lyp"
DECK = "/foss/pdks/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc"
MAGICRC = "/foss/pdks/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"
CONTROLS = ("pbias_swap", "vref_vramp_swap", "q_label_swap", "avdd_open")

W, H = 260.0, 198.0

SOURCES = {
    "comparator_sk": os.path.join(AL, "misc", "build", "gds", "comparator_sk.gds"),
    "atop_sw": os.path.join(AL, "atop_sw", "build", "gds", "atop_sw.gds"),
    "atop_dig": os.path.join(AL, "atop_dig", "build", "gds", "atop_dig.gds"),
    "bias_gen_s": os.path.join(AL, "bias_gen_s", "build", "gds", "bias_gen_s.gds"),
    "midref": os.path.join(AL, "midrail_ref", "build", "gds", "midref.gds"),
    "vrlo_ref": os.path.join(AL, "vrlo_ref", "build", "gds", "vrlo_ref.gds"),
    "ic_source": os.path.join(AL, "ic_source", "build", "gds", "ic_source.gds"),
    "ramp_simple": os.path.join(AL, "ramp_simple", "build", "gds", "ramp_simple.gds"),
}

# ---------------------------------------------------------------- floorplan
#- orientation: (rotation in 90 deg steps, mirrored first about the x axis)
R0, MX, TP = (0, False), (2, True), (1, True)   # as drawn; mirrored in x; transposed
PITCH = 41.0
DIG_AT = (22.5, 9.5)
SW_X0, SW_Y = 16.78, 43.30          # atop_sw of cell 0
CMP_DX, CMP_Y = 13.0, 46.30         # comparator: 1.70 um east of its atop_sw, 3.0 um higher
Y_UP = 92.4                         # bottom edge of midref and ramp_simple
MID_AT = (73.0, Y_UP)
RAMP_AT = (131.8, Y_UP)
IC_AT = (14.7, 118.8)               # mirrored in x
BIAS_AT = (131.8, 137.3)
VRLO_AT = (202.7, 9.0)              # transposed: 48.8 wide, 79.0 high

#- bus channel above the cells: Metal3 tracks (y0, y1)
T_VREFA, T_VREFB = (67.4, 70.4), (71.0, 74.0)
T_SH1, T_VIN, T_SH2 = (74.6, 75.2), (75.8, 77.8), (78.4, 79.0)
T_TRUNK, T_FEED, T_SH3 = (79.6, 81.6), (82.2, 83.2), (83.8, 84.4)
T_PB = [(88.6, 89.2), (87.4, 88.0), (86.2, 86.8), (85.0, 85.6)]   # pbias0..3
T_X1 = (89.8, 90.4)
T_RST, T_RSH = (85.0, 85.6), (86.2, 86.8)       # east of the cells: ramp_rst and its upper shield
#- Metal5 supply rails over the bottom of the channel
#- and a second pair over its middle, so that every strap has two via arrays
R_AVDD, R_AVSS = (67.2, 70.1), (70.8, 73.8)
R_AVDD2, R_AVSS2 = (74.6, 77.4), (78.2, 81.0)
RAILS = {"avdd": (R_AVDD, R_AVDD2), "avss": (R_AVSS, R_AVSS2)}
RAIL_X1 = 198.0
#- Metal5 digital rails over the island
R_DVSS, R_DVDD = (22.0, 25.0), (26.5, 29.5)
#- and a second pair below them: every island strap and both trunks have two via arrays
R_DVSS2, R_DVDD2 = (15.8, 18.2), (18.8, 21.2)
DRAILS = {"dvss": (R_DVSS, R_DVSS2), "dvdd": (R_DVDD, R_DVDD2)}
#- switch-control tracks between the island and the cells
T_S = {"s0": (38.5, 39.0), "s1": (39.5, 40.0), "s2": (40.5, 41.0)}
T_BSH = (41.9, 42.5)                            # avss shield under the bot wire
#- column gap between ic_source / midref and bias_gen_s / ramp_simple
X_GAP = {"ivref": 126.1, "pbias0": 127.0, "pbias1": 127.9, "pbias2": 128.8,
         "pbias3": 129.7, "pbias_r": 130.6}
RISER_AVSS, RISER_AVDD = (124.6, 126.6), (128.6, 130.6)
#- digital trunk on the west side, Metal4
TR_DVSS, TR_CLK, TR_DVDD = (8.5, 9.7), (10.1, 10.5), (10.9, 12.1)
X_VIN = (13.5, 15.5)
X_RST = 200.56

#- pins. West: Metal3. South: Metal2. North: Metal4.
WEST = [("vin", "INPUT", 30.64, "core"), ("ext_ramp", "INPUT", 50.16, "planned"),
        ("amon", "OUTPUT", 64.69, "planned"), ("cmp_out", "OUTPUT", 79.22, "planned")]
SOUTH = [("acq", "INPUT", "core", DIG_AT[0] + 4.5), ("ramp_rst", "INPUT", "core", X_RST),
         ("cnt_clk", "INPUT", "core", DIG_AT[0] + 28.98),
         ("q0", "OUTPUT", "core", DIG_AT[0] + 40.18),
         ("q1", "OUTPUT", "core", DIG_AT[0] + 40.18 + PITCH),
         ("q2", "OUTPUT", "core", DIG_AT[0] + 40.18 + 2 * PITCH),
         ("q3", "OUTPUT", "core", DIG_AT[0] + 40.18 + 3 * PITCH),
         ("ramp_sel", "INPUT", "planned", 152.3), ("amon_sel0", "INPUT", "planned", 171.2),
         ("amon_sel1", "INPUT", "planned", 190.1), ("cmp_sa_en", "INPUT", "planned", 209.0)]
NORTH = [("dvss", "GROUND", 8.5), ("dvdd", "POWER", 19.5),
         ("avss", "GROUND", 189.0), ("avdd", "POWER", 203.0)]

LAYER = {"Metal1": (34, 0), "Via1": (35, 0), "Metal2": (36, 0), "Via2": (38, 0),
         "Metal3": (42, 0), "Via3": (40, 0), "Metal4": (46, 0), "Via4": (41, 0),
         "Metal5": (81, 0)}
PIN = {"Metal1": (34, 10), "Metal2": (36, 10), "Metal3": (42, 10), "Metal4": (46, 10),
       "Metal5": (81, 10)}
NUM2MET = {34: "Metal1", 36: "Metal2", 42: "Metal3", 46: "Metal4", 81: "Metal5"}
VIA_OF = {("Metal1", "Metal2"): "Via1", ("Metal2", "Metal3"): "Via2",
          ("Metal3", "Metal4"): "Via3", ("Metal4", "Metal5"): "Via4"}
NOTE = (63, 63)
BOUNDARY = (0, 0)
#- sheet resistance, ohm / square, typical (the PDK's Magic tech file: `resist`)
RSH = {"Metal1": 0.090, "Metal2": 0.090, "Metal3": 0.090, "Metal4": 0.090, "Metal5": 0.040}

VIA, VSP, ENC = 0.26, 0.36, 0.12
RING_OUT, RING_IN = (1.0, 3.5), (4.5, 7.0)
SUP_W, SUP_H = 10.0, 8.0
STUB_A, STUB_D, STUB_LEN, PIN_DEPTH = 2.0, 0.5, 7.6, 2.0


def snap(v):
    return round(v / 0.005) * 0.005


class Top:
    def __init__(self, control=""):
        self.control = control
        self.ly = db.Layout()
        self.ly.dbu = 0.001
        self.top = self.ly.create_cell(NAME)
        self.wires = self.ly.create_cell(WIRES)
        self.top.insert(db.DCellInstArray(self.wires.cell_index(), db.DTrans()))
        self.li = {k: self.ly.layer(*v) for k, v in LAYER.items()}
        self.pli = {k: self.ly.layer(*v) for k, v in PIN.items()}
        self.note = self.ly.layer(*NOTE)
        self.pins = []
        self.blocks = []
        self.cells = {}
        self.cpins = {}       # block cell -> {(pin, layer): [boxes in cell coordinates]}
        self.cpoly = {}       # block cell -> {(pin, layer): [polygons, dbu]} (pin_north)
        self.trans = {}       # instance -> DTrans
        self.inst_cell = {}
        self.net = {}         # net -> {"segs": [(layer, length, width)], "vias": {layer: n}, "pins": []}
        self.labels = []      # internal net labels (wires cell)
        self.paths = []       # (group, name, [(layer, length, width)])

    # ---- primitives ---------------------------------------------------
    def _n(self, net):
        return self.net.setdefault(net, {"segs": [], "vias": {}, "pins": []})

    def w(self, net, layer, x0, y0, x1, y1):
        """A wire rectangle of `net`."""
        x0, x1 = sorted((snap(x0), snap(x1)))
        y0, y1 = sorted((snap(y0), snap(y1)))
        if x1 - x0 < 0.279 or y1 - y0 < 0.279:
            raise SystemExit(f"FAIL: {net} {layer} wire thinner than 0.28 um at {x0} {y0}")
        self.wires.shapes(self.li[layer]).insert(db.DBox(x0, y0, x1, y1))
        self._n(net)["segs"].append((layer, max(x1 - x0, y1 - y0), min(x1 - x0, y1 - y0)))

    def via(self, net, layer, x0, y0, x1, y1, enc=ENC, need=2):
        """Cuts filling the box; fewer than `need` is an error."""
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        w, h = x1 - x0 - 2 * enc, y1 - y0 - 2 * enc
        nx = max(1, int((w - VIA) / (VIA + VSP) + 1e-9) + 1)
        ny = max(1, int((h - VIA) / (VIA + VSP) + 1e-9) + 1)
        if nx * ny < need:
            raise SystemExit(f"FAIL: {net} {layer} at {x0:.2f} {y0:.2f}: {nx * ny} cut(s), need {need}")
        ox = x0 + (x1 - x0 - (nx * VIA + (nx - 1) * VSP)) / 2
        oy = y0 + (y1 - y0 - (ny * VIA + (ny - 1) * VSP)) / 2
        for i in range(nx):
            for j in range(ny):
                x, y = snap(ox + i * (VIA + VSP)), snap(oy + j * (VIA + VSP))
                self.wires.shapes(self.li[layer]).insert(db.DBox(x, y, x + VIA, y + VIA))
        v = self._n(net)["vias"]
        v[layer] = v.get(layer, 0) + nx * ny

    def lab(self, net, layer, x, y):
        self.wires.shapes(self.pli[layer]).insert(db.DText(net, db.DTrans(snap(x), snap(y))))
        self.labels.append({"net": net, "layer": layer, "x": round(x, 3), "y": round(y, 3)})

    def conn(self, net, what):
        self._n(net)["pins"].append(what)

    def path(self, group, name, segs):
        self.paths.append((group, name, segs))

    def foot(self, net, x, track, direction, wide=0.44):
        """Metal2 foot on a Metal3 track: two Via2 along the track."""
        y0, y1 = track
        a, b = (x - wide / 2, x + 1.0) if direction > 0 else (x - 1.0, x + wide / 2)
        self.w(net, "Metal2", a, y0, b, y1)
        self.via(net, "Via2", a, y0, b, y1, enc=min(ENC, (y1 - y0 - VIA) / 2))

    def pad(self, net, x, y0, y1, wide=0.44):
        """Metal3 pad continuing a block pin outwards, two Via2 down to Metal2."""
        self.w(net, "Metal3", x - wide / 2, y0, x + wide / 2, y1)

    # ---- blocks -------------------------------------------------------
    def load(self):
        for name, path in SOURCES.items():
            if not os.path.isfile(path):
                raise SystemExit(f"FAIL: no layout {path}")
            src = db.Layout()
            src.read(path)
            st = src.cell(name)
            c = self.ly.create_cell(name)
            c.copy_tree(st)
            self.cells[name] = c
            pins = {}
            polys = {}
            merged = {}
            for num, met in NUM2MET.items():
                lt = src.find_layer(num, 10)
                if lt is None:
                    continue
                it = st.begin_shapes_rec(lt)
                while not it.at_end():
                    s = it.shape()
                    if s.is_text():
                        if num not in merged:
                            l0 = src.find_layer(num, 0)
                            merged[num] = db.Region(st.begin_shapes_rec(l0)).merged()
                        p = it.trans() * s.text_pos
                        hit = merged[num].interacting(
                            db.Region(db.Box(p.x - 1, p.y - 1, p.x + 1, p.y + 1)))
                        for poly in hit.each():
                            polys.setdefault((s.text_string, met), []).append(poly.dup())
                            b = poly.bbox()
                            pins.setdefault((s.text_string, met), []).append(
                                db.DBox(b.left * src.dbu, b.bottom * src.dbu,
                                        b.right * src.dbu, b.top * src.dbu))
                    it.next()
            self.cpins[name] = pins
            self.cpoly[name] = polys

    def place(self, key, cell, x, y, orient=R0):
        c = self.cells[cell]
        t = db.DTrans(orient[0], orient[1], snap(x), snap(y))
        self.top.insert(db.DCellInstArray(c.cell_index(), t))
        self.trans[key] = t
        self.inst_cell[key] = cell
        b = t * c.dbbox()
        self.blocks.append({"name": key, "cell": cell, "kind": "layout",
                            "x": round(b.left, 3), "y": round(b.bottom, 3),
                            "w": round(b.width(), 3), "h": round(b.height(), 3),
                            "orientation": {R0: "R0", MX: "MY (mirrored in x)",
                                            TP: "transposed (x <-> y)"}[orient],
                            "source": os.path.relpath(SOURCES[cell], AL)})
        return b

    def pin(self, key, name, layer="Metal3", index=0):
        """Shape of a block pin in macro coordinates."""
        boxes = self.cpins[self.inst_cell[key]].get((name, layer))
        if not boxes:
            raise SystemExit(f"FAIL: {key}: no pin {name} on {layer}")
        boxes = sorted(boxes, key=lambda b: (b.left, b.bottom))
        return self.trans[key] * boxes[index]

    def pin_north(self, key, name, layer="Metal3", depth=0.3):
        """The part of a block pin within `depth` of the block's north edge, in macro
        coordinates: a pin drawn in one piece with a wider landing lower in the block
        is taken where it leaves the block, not at the bounding box of the piece."""
        cell = self.inst_cell[key]
        t = self.trans[key]
        if t.rot != 0 or t.is_mirror():
            raise SystemExit(f"FAIL: pin_north on {key}: not R0")
        polys = self.cpoly[cell].get((name, layer))
        if not polys:
            raise SystemExit(f"FAIL: {key}: no pin {name} on {layer}")
        top = self.cells[cell].bbox().top
        reg = db.Region()
        for q in polys:
            reg.insert(q)
        reg &= db.Region(db.Box(-10 ** 8, top - int(round(depth / self.ly.dbu)), 10 ** 8, top))
        if reg.is_empty():
            raise SystemExit(f"FAIL: {key}: pin {name} does not reach the north edge")
        b = reg.bbox()
        u = self.ly.dbu
        return t * db.DBox(b.left * u, b.bottom * u, b.right * u, b.top * u)

    # ---- frame and macro pins -------------------------------------------
    def frame(self):
        self.top.shapes(self.ly.layer(*BOUNDARY)).insert(db.DBox(0, 0, W, H))
        for net, (a, b) in (("avss", RING_OUT), ("avdd", RING_IN)):
            self.w(net, "Metal3", a, a, W - a, b)
            self.w(net, "Metal3", a, H - b, W - a, H - a)
            self.w(net, "Metal4", a, a, b, H - a)
            self.w(net, "Metal4", W - b, a, W - a, H - a)
            for x0, x1 in ((a, b), (W - b, W - a)):
                for y0, y1 in ((a, b), (H - b, H - a)):
                    self.via(net, "Via3", x0, y0, x1, y1)

    def mpin(self, name, direction, use, layer, r, status):
        """Pin shape and label in the top cell (the chip flow's pin list)."""
        label = name
        if self.control == "q_label_swap" and name in ("q0", "q1"):
            label = "q1" if name == "q0" else "q0"
        r = tuple(round(snap(v), 3) for v in r)
        self.top.shapes(self.pli[layer]).insert(db.DBox(*r))
        self.top.shapes(self.pli[layer]).insert(
            db.DText(label, db.DTrans(snap((r[0] + r[2]) / 2), snap((r[1] + r[3]) / 2))))
        self.pins.append({"name": name, "direction": direction, "use": use,
                          "layer": layer, "rect": list(r), "status": status})

    def macro_pins(self):
        for name, direction, y, status in WEST:
            y0, y1 = y - STUB_A / 2, y + STUB_A / 2
            if status == "planned":
                self.w("planned:" + name, "Metal3", 0, y0, STUB_LEN, y1)
            self.mpin(name, direction, "SIGNAL", "Metal3", (0, y0, PIN_DEPTH, y1), status)
        for name, direction, status, x in SOUTH:
            if status == "planned":
                self.w("planned:" + name, "Metal2", x - STUB_D / 2, 0, x + STUB_D / 2, STUB_LEN)
            self.mpin(name, direction, "SIGNAL", "Metal2",
                      (x - STUB_D / 2, 0, x + STUB_D / 2, PIN_DEPTH), status)
        for name, use, x0 in NORTH:
            self.mpin(name, "INOUT", use, "Metal4", (x0, H - SUP_H, x0 + SUP_W, H), "core")

    # ---- the cells ------------------------------------------------------
    def cell_wiring(self, k):
        S, C = SW_X0 + k * PITCH, SW_X0 + CMP_DX + k * PITCH
        X = DIG_AT[0] + k * PITCH
        sw, cmp_ = f"sw{k}", f"cmp{k}"
        y_it = DIG_AT[1] + 28.28
        sw_top, cmp_top = SW_Y + 16.8, CMP_Y + 19.49

        # switch controls: island north pin -> Metal2 -> Metal3 track -> Metal2 -> atop_sw south pin
        for s, xi in (("s0", 14.98), ("s1", 21.14), ("s2", 9.94)):
            net = f"{s}_{k}"
            tr = T_S[s]
            ps = self.pin(sw, s)
            xs = (ps.left + ps.right) / 2
            xl = X + xi
            self.w(net, "Metal3", xs - 0.22, SW_Y - 1.3, xs + 0.22, SW_Y + 0.3)
            self.via(net, "Via2", xs - 0.22, SW_Y - 1.3, xs + 0.22, SW_Y - 0.08)
            self.w(net, "Metal2", xs - 0.22, tr[0], xs + 0.22, SW_Y - 0.08)
            self.foot(net, xs, tr, +1)
            self.w(net, "Metal3", xs - 0.22, tr[0], xl + 0.22, tr[1])
            self.foot(net, xl, tr, -1)
            self.w(net, "Metal2", xl - 0.22, y_it - 0.3, xl + 0.22, tr[1])
            self.lab(net, "Metal3", (xs + xl) / 2, (tr[0] + tr[1]) / 2)
            self.conn(net, f"atop_dig.{net}")
            self.conn(net, f"{sw}.{s}")
            self.path("s-control", net, [("Metal2", SW_Y - 0.08 - tr[0], 0.44),
                                         ("Metal3", xl - xs, tr[1] - tr[0]),
                                         ("Metal2", tr[1] - y_it, 0.44)])

        # dout: comparator south pin straight down onto the island's Metal3 landing
        pd = self.pin(cmp_, "dout")
        pl = self.pin("dig", f"d{k}")
        net = f"dout_{k}"
        if abs((pd.left + pd.right) - (pl.left + pl.right)) > 0.01:
            raise SystemExit(f"FAIL: comparator {k} dout is not above the island's d{k}")
        self.w(net, "Metal3", pd.left, pl.top - 0.6, pd.right, CMP_Y + 0.3)
        self.lab(net, "Metal3", (pd.left + pd.right) / 2, (y_it + CMP_Y) / 2)
        self.conn(net, f"{cmp_}.dout")
        self.conn(net, f"atop_dig.d{k}")
        self.path("dout", net, [("Metal3", CMP_Y - y_it, pd.width())])

        # bot: atop_sw east pin -> comparator inp, Metal3 only
        pb, pi = self.pin(sw, "bot"), self.pin(cmp_, "inp")
        net = f"bot_{k}"
        self.w(net, "Metal3", pb.right - 0.3, pb.bottom, pi.right, pb.top)
        self.w(net, "Metal3", pi.left, pb.bottom, pi.right, CMP_Y + 0.3)
        self.lab(net, "Metal3", (pb.right + pi.left) / 2, (pb.bottom + pb.top) / 2)
        self.conn(net, f"{sw}.bot")
        self.conn(net, f"{cmp_}.inp")
        self.path("bot", net, [("Metal3", pi.right - pb.right, pb.height()),
                               ("Metal3", CMP_Y - pb.top, pi.width())])

        # avss shield between the control tracks and the bot wire, tied to the comparator's vss strap
        vs = self.pin(cmp_, "vss", "Metal4")
        self.w("avss", "Metal3", S + 3.4, T_BSH[0], C + 21.2, T_BSH[1])
        self.w("avss", "Metal3", C + 21.2, T_BSH[0] - 0.2, C + 22.4, T_BSH[1] + 0.2)
        self.via("avss", "Via3", C + 21.2, T_BSH[0] - 0.2, C + 22.4, T_BSH[1] + 0.2, enc=0.1)
        self.w("avss", "Metal4", C + 21.2, T_BSH[0] - 0.2, vs.right, T_BSH[1] + 0.2)
        self.w("avss", "Metal4", vs.left, T_BSH[0] - 0.2, vs.right, vs.bottom + 0.3)

        # ---- north side: pins of atop_sw and of the comparator up to the bus channel
        swap = self.control == "vref_vramp_swap" and k == 2
        tref = T_VREFA if k in (1, 2) else T_VREFB
        # vin
        p = self.pin(sw, "vfe")
        x = (p.left + p.right) / 2
        self.pad("vin", x, sw_top - 0.3, sw_top + 1.3)
        self.via("vin", "Via2", x - 0.22, sw_top + 0.02, x + 0.22, sw_top + 1.22)
        self.w("vin", "Metal2", x - 0.3, sw_top, x + 0.3, T_VIN[1])
        self.via("vin", "Via2", x - 0.3, T_VIN[0], x + 0.3, T_VIN[1])
        self.conn("vin", f"{sw}.vfe")
        self.path("vin", f"vin cell {k}", [("Metal3", x - X_VIN[1], T_VIN[1] - T_VIN[0]),
                                           ("Metal2", T_VIN[0] - sw_top, 0.6)])
        self.x_vfe.append(x)
        # vramp
        p = self.pin(sw, "vramp")
        x = (p.left + p.right) / 2
        dest, dnet = (tref, "vref") if swap else (T_TRUNK, "vramp")
        self.pad(dnet, x, sw_top - 0.3, sw_top + 1.3)
        self.via(dnet, "Via2", x - 0.22, sw_top + 0.02, x + 0.22, sw_top + 1.22)
        self.w(dnet, "Metal2", x - 0.22, sw_top, x + 0.22, dest[1])
        self.via(dnet, "Via2", x - 0.22, dest[0], x + 0.22, dest[1])
        self.conn(dnet, f"{sw}.vramp")
        self.path("vramp", f"vramp stub cell {k}", [("Metal2", T_TRUNK[0] - sw_top, 0.44)])
        self.x_vramp.append(x)
        # vref -> S2
        p = self.pin_north(sw, "vref")
        x = (p.left + p.right) / 2
        if k == 0 and not self.control:
            print(f"REPORT: atop_sw.vref at the north edge: x {p.left - S:.3f} .. {p.right - S:.3f} "
                  f"in the block; Metal2 riser {x - 0.5 - self.x_vramp[-1] - 0.22:.3f} um from the vramp stub")
        dest, dnet = (T_TRUNK, "vramp") if swap else (tref, "vref")
        self.pad(dnet, x, sw_top - 0.3, sw_top + 1.3)
        self.via(dnet, "Via2", x - 0.22, sw_top + 0.02, x + 0.22, sw_top + 1.22)
        self.w(dnet, "Metal2", x - 0.5, sw_top, x + 0.5, dest[1])
        self.via(dnet, "Via2", x - 0.5, dest[0], x + 0.5, dest[1])
        self.conn(dnet, f"{sw}.vref")
        self.x_ref[k] = [x]
        self.path("vref", f"vref cell {k} S2",
                  [("Metal2", Y_UP - 0.1 - tref[0], 3.0), ("Metal3", abs(self.x_stem - x), 3.0),
                   ("Metal2", tref[0] - sw_top, 1.0)])
        # vref -> comparator inn
        p = self.pin(cmp_, "inn")
        x = (p.left + p.right) / 2
        self.pad("vref", x, cmp_top - 0.3, cmp_top + 1.2)
        self.via("vref", "Via2", x - 0.22, cmp_top + 0.02, x + 0.22, cmp_top + 1.2)
        self.w("vref", "Metal2", x - 0.5, cmp_top, x + 0.5, tref[1])
        self.via("vref", "Via2", x - 0.5, tref[0], x + 0.5, tref[1])
        self.conn("vref", f"{cmp_}.inn")
        self.x_ref[k].append(x)
        self.path("vref", f"vref cell {k} inn",
                  [("Metal2", Y_UP - 0.1 - tref[0], 3.0), ("Metal3", abs(self.x_stem - x), 3.0),
                   ("Metal2", tref[0] - cmp_top, 1.0)])
        # bias
        kb = {0: 1, 1: 0}.get(k, k) if self.control == "pbias_swap" else k
        net = f"pbias{kb}"
        p = self.pin(cmp_, "ibias")
        x = (p.left + p.right) / 2
        self.pad(net, x, cmp_top - 0.3, cmp_top + 1.2)
        self.via(net, "Via2", x - 0.22, cmp_top + 0.02, x + 0.22, cmp_top + 1.2)
        self.w(net, "Metal2", x - 0.22, cmp_top, x + 0.22, T_PB[kb][1])
        self.foot(net, x, T_PB[kb], +1 if x < X_GAP[net] else -1)
        self.conn(net, f"{cmp_}.ibias")
        self.x_bias[kb] = x

        # ---- supplies: the blocks' Metal4 straps up to the Metal5 rails
        vd = self.pin(sw, "vdd", "Metal4")
        self.w("avdd", "Metal4", vd.left, vd.top - 0.5, vd.right, R_AVDD2[1])
        for rail in RAILS["avdd"]:
            self.via("avdd", "Via4", vd.left, rail[0], vd.right, rail[1])
        self.conn("avdd", f"{sw}.vdd")
        vs2 = self.pin(sw, "vss", "Metal4")
        self.sup_up("avss", vs2.left, vs2.right, vs2.top - 0.5, f"{sw}.vss")
        vd = self.pin(cmp_, "vdd", "Metal4")
        if not (self.control == "avdd_open" and k == 2):
            self.w("avdd", "Metal4", vd.left, vd.top - 0.5, vd.right, R_AVDD2[1])
            for rail in RAILS["avdd"]:
                self.via("avdd", "Via4", vd.left, rail[0], vd.right, rail[1])
        self.conn("avdd", f"{cmp_}.vdd")
        self.sup_up("avss", vs.left, vs.right, vs.top - 0.5, f"{cmp_}.vss")

    def sup_up(self, net, x0, x1, y_from, what, y_to=None):
        """avss Metal4 strap up to its rail and on to the shield tracks."""
        self.w(net, "Metal4", x0, y_from, x1, y_to or T_SH3[1])
        for rail in RAILS[net]:
            self.via(net, "Via4", x0, rail[0], x1, rail[1])
        for tr in (T_SH1, T_SH2, T_SH3):
            self.via(net, "Via3", x0, tr[0], x1, tr[1])
        self.conn(net, what)

    # ---- everything ---------------------------------------------------
    def build(self):
        self.load()
        self.frame()
        self.place("dig", "atop_dig", *DIG_AT)
        for k in range(4):
            self.place(f"sw{k}", "atop_sw", SW_X0 + k * PITCH, SW_Y)
            self.place(f"cmp{k}", "comparator_sk", SW_X0 + CMP_DX + k * PITCH, CMP_Y)
        self.place("midref", "midref", *MID_AT)
        self.place("ramp", "ramp_simple", *RAMP_AT)
        bi = self.place("bias", "bias_gen_s", *BIAS_AT)
        bic = self.place("ic", "ic_source", IC_AT[0] + 109.1, IC_AT[1], MX)
        bv = self.place("vrlo", "vrlo_ref", VRLO_AT[0], VRLO_AT[1], TP)
        if abs(bic.left - IC_AT[0]) > 0.01 or abs(bv.width() - 48.8) > 0.01:
            raise SystemExit(f"FAIL: orientation: ic_source at {bic}, vrlo_ref {bv}")
        self.macro_pins()

        po = self.pin("midref", "out")
        self.x_stem = (po.left + po.right) / 2
        self.x_vfe, self.x_vramp, self.x_ref, self.x_bias = [], [], {}, {}
        for k in range(4):
            self.cell_wiring(k)
        self.channel(po)
        self.bias_lines(bi)
        self.ramp_nets()
        self.supplies()
        self.digital()
        self.write()

    def channel(self, po):
        """Bus channel above the cells: vref star, vin, vramp trunk, shields, rails."""
        xs = self.x_stem
        # vref: one Metal2 stem under the buffer output, two Metal3 tracks, four arms
        self.w("vref", "Metal3", po.left, Y_UP - 0.4, po.right, Y_UP + 0.3)
        self.w("vref", "Metal3", xs - 1.5, Y_UP - 1.5, xs + 1.5, Y_UP - 0.1)
        self.via("vref", "Via2", xs - 1.5, Y_UP - 1.5, xs + 1.5, Y_UP - 0.1)
        self.w("vref", "Metal2", xs - 1.5, T_VREFA[0], xs + 1.5, Y_UP - 0.1)
        for tr, cells in ((T_VREFA, (1, 2)), (T_VREFB, (0, 3))):
            xa = min(min(self.x_ref[c]) for c in cells) - 0.5
            xb = max(max(self.x_ref[c]) for c in cells) + 0.5
            if self.control == "vref_vramp_swap" and 2 in cells:
                xa = min(xa, self.x_vramp[2] - 0.5)
            self.w("vref", "Metal3", xa, tr[0], xb, tr[1])
            self.via("vref", "Via2", xs - 1.5, tr[0], xs + 1.5, tr[1])
        self.lab("vref", "Metal3", xs + 4.0, sum(T_VREFA) / 2)
        self.conn("vref", "midref.out")
        # vin: west pin (Metal3) -> Metal2 under the digital trunk -> Metal2 riser -> Metal3 track
        yv = WEST[0][2]
        self.w("vin", "Metal3", 0, yv - 1.0, 8.2, yv + 1.0)
        self.via("vin", "Via2", 6.2, yv - 1.0, 8.2, yv + 1.0)
        self.w("vin", "Metal2", 6.2, yv - 1.0, X_VIN[1], yv + 1.0)
        self.w("vin", "Metal2", X_VIN[0], yv - 1.0, X_VIN[1], T_VIN[1])
        self.via("vin", "Via2", X_VIN[0], T_VIN[0], X_VIN[1], T_VIN[1])
        self.w("vin", "Metal3", X_VIN[0], T_VIN[0], max(self.x_vfe) + 0.5, T_VIN[1])
        self.conn("vin", "pin vin")
        self.path("vin", "vin pin to the track",
                  [("Metal3", 8.2, 2.0), ("Metal2", X_VIN[0] - 6.2, 2.0),
                   ("Metal2", T_VIN[0] - yv, X_VIN[1] - X_VIN[0])])
        # vramp: trunk along the cells, fed at its centre from the feed track
        xa, xb = min(self.x_vramp) - 0.5, max(self.x_vramp) + 0.5
        if self.control == "vref_vramp_swap":
            xb = max(xb, self.x_ref[2][0] + 0.6)
        xc = (min(self.x_vramp) + max(self.x_vramp)) / 2
        self.x_feed = xc
        self.w("vramp", "Metal3", xa, T_TRUNK[0], xb, T_TRUNK[1])
        self.w("vramp", "Metal2", xc - 0.6, T_TRUNK[0], xc + 0.6, T_FEED[1])
        self.via("vramp", "Via2", xc - 0.6, T_TRUNK[0], xc + 0.6, T_TRUNK[1], enc=0.06)
        self.via("vramp", "Via2", xc - 0.6, T_FEED[0], xc + 0.6, T_FEED[1], enc=0.06)
        self.lab("vramp", "Metal3", xc + 6.0, sum(T_TRUNK) / 2)
        for k, x in enumerate(self.x_vramp):
            self.path("vramp", f"vramp trunk centre to cell {k}",
                      [("Metal2", T_FEED[0] - T_TRUNK[1] + 1.0, 1.2),
                       ("Metal3", abs(x - xc), T_TRUNK[1] - T_TRUNK[0]),
                       ("Metal2", T_TRUNK[0] - (SW_Y + 16.8), 0.44)])
        # shields between vref | vin | vramp | bias, tied to avss by the cells' vss straps
        x_e = SW_X0 + CMP_DX + 3 * PITCH + 26.27
        for tr in (T_SH1, T_SH2):
            self.w("avss", "Metal3", 17.0, tr[0], x_e, tr[1])
        self.w("avss", "Metal3", 17.0, T_SH3[0], 199.9, T_SH3[1])
        # supply rails, Metal5, from the west ring
        for net, ring in (("avdd", RING_IN), ("avss", RING_OUT)):
            for rail in RAILS[net]:
                self.w(net, "Metal5", ring[0], rail[0], RAIL_X1, rail[1])
                self.via(net, "Via4", ring[0], rail[0], ring[1], rail[1])

    def bias_lines(self, bi):
        """bias_gen_s outputs: Metal3 L from each pin, Metal2 down the column gap."""
        y_b = BIAS_AT[1]
        tracks = {"icmp0": (135.4, 135.9), "icmp1": (134.5, 135.0), "icmp2": (133.6, 134.1),
                  "icmp3": (132.7, 133.2), "iramp": (131.8, 132.3)}
        for pin_, net in (("icmp0", "pbias0"), ("icmp1", "pbias1"), ("icmp2", "pbias2"),
                          ("icmp3", "pbias3"), ("iramp", "pbias_r")):
            p = self.pin("bias", pin_)
            tr = tracks[pin_]
            xg = X_GAP[net]
            self.w(net, "Metal3", p.left, tr[0], p.right, y_b + 0.3)
            self.w(net, "Metal3", xg - 0.22, tr[0], p.right, tr[1])
            self.foot(net, xg, tr, +1)
            self.conn(net, f"bias_gen_s.{pin_}")
            self.lab(net, "Metal3", xg + 6.0, (tr[0] + tr[1]) / 2)
            if net == "pbias_r":
                # down to the gap between midref and ic_source, west to ic_source.ibias
                pi = self.pin("ic", "ibias")
                t2 = (116.9, 117.4)
                self.w(net, "Metal2", xg - 0.22, t2[0], xg + 0.22, tr[1])
                self.foot(net, xg, t2, +1)
                self.w(net, "Metal3", pi.left, t2[0], xg + 1.0, t2[1])
                self.w(net, "Metal3", pi.left, t2[0], pi.right, IC_AT[1] + 0.3)
                self.conn(net, "ic_source.ibias")
                self.path("bias", net, [("Metal3", p.left - xg, 0.5), ("Metal2", tr[0] - t2[1], 0.44),
                                        ("Metal3", xg - pi.left, 0.5)])
                continue
            kb = int(net[-1])
            tc = T_PB[kb]
            xk = self.x_bias[kb]
            self.w(net, "Metal2", xg - 0.22, tc[0], xg + 0.22, tr[1])
            self.foot(net, xg, tc, -1 if xk < xg else +1)
            self.w(net, "Metal3", min(xk, xg) - 1.0, tc[0], max(xk, xg) + 1.0, tc[1])
            self.path("bias", net, [("Metal3", p.left - xg, 0.5), ("Metal2", tr[0] - tc[1], 0.44),
                                    ("Metal3", abs(xk - xg), 0.6),
                                    ("Metal2", tc[0] - (CMP_Y + 19.49), 0.44)])
        # ivref: top pin -> north gap west -> gap -> track X1 -> midref.ib
        p = self.pin("bias", "ivref")
        pm = self.pin("midref", "ib")
        tn = (189.0, 189.5)
        xg = X_GAP["ivref"]
        self.w("ivref", "Metal3", p.left, bi.top - 0.3, p.right, tn[1])
        self.w("ivref", "Metal3", xg - 1.0, tn[0], p.right, tn[1])
        self.foot("ivref", xg, tn, -1)
        self.w("ivref", "Metal2", xg - 0.22, T_X1[0], xg + 0.22, tn[1])
        self.foot("ivref", xg, T_X1, -1)
        self.w("ivref", "Metal3", pm.left, T_X1[0], xg + 0.22, T_X1[1])
        self.w("ivref", "Metal3", pm.left, T_X1[0], pm.right, Y_UP + 0.3)
        self.lab("ivref", "Metal3", xg + 6.0, sum(tn) / 2)
        self.conn("ivref", "bias_gen_s.ivref")
        self.conn("ivref", "midref.ib")
        self.path("bias", "ivref", [("Metal3", p.left - xg, 0.5), ("Metal2", tn[0] - T_X1[1], 0.44),
                                    ("Metal3", xg - pm.left, 0.6)])
        # ivrlo: top pin -> north gap east -> down the east side -> vrlo_ref.ib (west edge)
        p = self.pin("bias", "ivrlo")
        pv = self.pin("vrlo", "ib")
        tn = (189.9, 190.4)
        xe, xw, te = 233.5, 194.0, (89.0, 89.5)
        self.w("ivrlo", "Metal3", p.left, bi.top - 0.3, p.right, tn[1])
        self.w("ivrlo", "Metal3", p.left, tn[0], xe + 1.0, tn[1])
        self.foot("ivrlo", xe, tn, +1)
        self.w("ivrlo", "Metal2", xe - 0.22, te[0], xe + 0.22, tn[1])
        self.foot("ivrlo", xe, te, -1)
        self.w("ivrlo", "Metal3", xw - 1.0, te[0], xe + 0.22, te[1])
        self.foot("ivrlo", xw, te, -1)
        yp = (pv.bottom + pv.top) / 2
        self.w("ivrlo", "Metal2", xw - 0.22, yp - 0.25, xw + 0.22, te[1])
        self.foot("ivrlo", xw, (yp - 0.25, yp + 0.25), -1)
        self.w("ivrlo", "Metal3", xw - 1.0, yp - 0.25, pv.left - 0.3, yp + 0.25)
        self.w("ivrlo", "Metal3", pv.left - 0.4, pv.bottom, pv.left + 0.3, pv.top)
        self.lab("ivrlo", "Metal3", 210.0, sum(tn) / 2)
        self.conn("ivrlo", "bias_gen_s.ivrlo")
        self.conn("ivrlo", "vrlo_ref.ib")
        self.path("bias", "ivrlo", [("Metal3", xe - p.left, 0.5), ("Metal2", tn[0] - te[1], 0.44),
                                    ("Metal3", xe - xw, 0.5), ("Metal2", te[0] - yp, 0.44),
                                    ("Metal3", pv.left - xw, 0.5)])

    def ramp_nets(self):
        """vramp feed, vrlo, ramp_rst."""
        # ramp_simple.vramp and ic_source.iout onto the feed track
        p = self.pin("ramp", "vramp")
        x0, x1 = p.left, p.right
        self.w("vramp", "Metal3", x0, Y_UP - 1.5, x1, Y_UP + 0.3)
        self.via("vramp", "Via2", x0, Y_UP - 1.5, x1, Y_UP - 0.1, enc=0.06)
        self.w("vramp", "Metal2", x0, T_FEED[0], x1, Y_UP - 0.1)
        self.via("vramp", "Via2", x0, T_FEED[0], x1, T_FEED[1], enc=0.06)
        pi = self.pin("ic", "iout")
        xi = (pi.left + pi.right) / 2
        self.pad("vramp", xi, IC_AT[1] - 1.2, IC_AT[1] + 0.3)
        self.via("vramp", "Via2", xi - 0.22, IC_AT[1] - 1.2, xi + 0.22, IC_AT[1] - 0.02)
        self.w("vramp", "Metal2", xi - 0.22, T_FEED[0], xi + 0.22, IC_AT[1] - 0.02)
        self.foot("vramp", xi, T_FEED, +1)
        self.w("vramp", "Metal3", xi - 0.22, T_FEED[0], x1, T_FEED[1])
        self.conn("vramp", "ramp_simple.vramp")
        self.conn("vramp", "ic_source.iout")
        self.path("vramp", "vramp ramp_simple to the trunk centre",
                  [("Metal2", Y_UP - T_FEED[1], 1.0), ("Metal3", x0 - self.x_feed, 1.0)])
        self.path("vramp", "vramp ic_source.iout to the trunk centre",
                  [("Metal2", IC_AT[1] - T_FEED[1], 0.44), ("Metal3", self.x_feed - xi, 1.0)])
        # vrlo: vrlo_ref (west edge) -> Metal3 west -> Metal2 up -> ramp_simple.vrlo
        pv, pr = self.pin("vrlo", "vrlo"), self.pin("ramp", "vrlo")
        xr = (pr.left + pr.right) / 2
        self.w("vrlo", "Metal3", xr - 0.5, pv.bottom, pv.left + 0.3, pv.top)
        self.via("vrlo", "Via2", xr - 0.5, pv.bottom, xr + 0.5, pv.top, enc=0.06)
        self.w("vrlo", "Metal2", xr - 0.5, pv.bottom, xr + 0.5, Y_UP - 0.1)
        self.pad("vrlo", xr, Y_UP - 1.5, Y_UP + 0.3)
        self.via("vrlo", "Via2", xr - 0.22, Y_UP - 1.5, xr + 0.22, Y_UP - 0.1)
        self.lab("vrlo", "Metal3", 195.0, (pv.bottom + pv.top) / 2)
        self.conn("vrlo", "vrlo_ref.vrlo")
        self.conn("vrlo", "ramp_simple.vrlo")
        self.path("vrlo", "vrlo", [("Metal3", pv.left - xr, pv.height()),
                                   ("Metal2", Y_UP - pv.top, 1.0)])
        # ramp_rst: south pin, Metal2 -> Metal4 -> Metal5 -> Metal3 (one layer per
        # section: no layer of the gate's net is long enough for ANT.16), avss both sides
        pr = self.pin("ramp", "rst")
        x, h = X_RST, 0.25
        y24, y45, yt = 37.0, 71.9, T_RST
        net = "ramp_rst"
        self.w(net, "Metal2", x - h, 0, x + h, y24 + 1.2)
        for lay in ("Metal3", "Metal4"):
            self.w(net, lay, x - h, y24, x + h, y24 + 1.2)
        self.via(net, "Via2", x - h, y24, x + h, y24 + 1.2)
        self.via(net, "Via3", x - h, y24, x + h, y24 + 1.2)
        self.w(net, "Metal4", x - h, y24, x + h, y45 + 1.2)
        self.via(net, "Via4", x - h - 0.05, y45, x + h + 0.05, y45 + 1.2, enc=0.14)
        pa, pb = yt[0] - 1.4, yt[0] - 0.2
        self.w(net, "Metal5", x - h - 0.05, y45, x + h + 0.05, pb)
        self.via(net, "Via4", x - h - 0.05, pa, x + h + 0.05, pb, enc=0.14)
        self.w(net, "Metal4", x - h, pa, x + h, pb)
        self.via(net, "Via3", x - h, pa, x + h, pb)
        self.w(net, "Metal3", x - h, pa, x + h, yt[1])
        self.w(net, "Metal3", pr.left, yt[0], x + h, yt[1])
        self.w(net, "Metal3", pr.left, yt[0], pr.right, Y_UP + 0.3)
        self.conn(net, "pin ramp_rst")
        self.conn(net, "ramp_simple.rst")
        self.path("ramp_rst", net, [("Metal2", y24, 0.5), ("Metal4", y45 - y24, 0.5),
                                    ("Metal5", yt[0] - y45, 0.6), ("Metal3", x - pr.left, 0.6),
                                    ("Metal3", Y_UP - yt[1], pr.width())])
        # shields: Metal2 lines from the south avss ring, Metal4 lines beside the Metal4 section,
        # Metal3 strips below and above the Metal3 section and beside the pin stub
        for xs in (x - 0.95, x + 0.95):
            self.w("avss", "Metal2", xs - 0.2, RING_OUT[0], xs + 0.2, T_RSH[1])
            self.via("avss", "Via2", xs - 0.2, RING_OUT[0], xs + 0.2, RING_OUT[1], enc=0.07)
            self.w("avss", "Metal4", xs - 0.2, y24 - 1.0, xs + 0.2, y45 + 1.6)
            for ya in (40.0, 68.0):
                self.w("avss", "Metal3", xs - 0.2, ya, xs + 0.2, ya + 1.2)
                self.via("avss", "Via2", xs - 0.2, ya, xs + 0.2, ya + 1.2, enc=0.07)
                self.via("avss", "Via3", xs - 0.2, ya, xs + 0.2, ya + 1.2, enc=0.07)
        xw = x - 0.95
        self.w("avss", "Metal3", pr.right + 0.78, T_RSH[0], xw + 0.3, T_RSH[1])
        self.w("avss", "Metal3", pr.right + 0.78, T_RSH[0], pr.right + 1.18, Y_UP - 0.5)
        self.w("avss", "Metal3", pr.left - 1.18, T_SH3[0], pr.left - 0.78, Y_UP - 0.5)
        self.w("avss", "Metal2", xw - 1.0, T_RSH[0], xw + 0.2, T_RSH[1])
        self.via("avss", "Via2", xw - 1.0, T_RSH[0], xw + 0.2, T_RSH[1], enc=0.07)

    def supplies(self):
        """avdd / avss of the blocks outside the cell row."""
        # midref: both straps down to the rails
        vs, vd = self.pin("midref", "vss", "Metal4"), self.pin("midref", "vdd", "Metal4")
        self.sup_drop("avss", vs.left, vs.left + 1.2, Y_UP + 0.8, "midref.vss", shields=True)
        self.sup_drop("avdd", vd.left, vd.right, Y_UP + 0.8, "midref.vdd")
        # ramp_simple: west strap down to the avss rail, east strap up to the north ring
        vw, ve = self.pin("ramp", "vss", "Metal4", 0), self.pin("ramp", "vss", "Metal4", 1)
        self.sup_drop("avss", vw.left, vw.right, Y_UP + 0.8, "ramp_simple.vss (west)", shields=True)
        self.w("avss", "Metal4", ve.left, ve.top - 0.5, ve.right, H - RING_OUT[0])
        self.via("avss", "Via3", ve.left, H - RING_OUT[1], ve.right, H - RING_OUT[0])
        self.conn("avss", "ramp_simple.vss (east)")
        # ic_source (mirrored): avdd strap down to the rail; avss strap to the avss riser
        vd, vs = self.pin("ic", "avdd", "Metal4"), self.pin("ic", "avss", "Metal4")
        self.sup_drop("avdd", vd.left, vd.right, vd.bottom + 0.6, "ic_source.avdd")
        # risers in the column gap, from the rails to the north ring
        a0, a1 = RISER_AVSS
        self.w("avss", "Metal4", a0, R_AVSS[0], a1, H - RING_OUT[0])
        for rail in RAILS["avss"]:
            self.via("avss", "Via4", a0, rail[0], a1, rail[1])
        self.via("avss", "Via3", a0, H - RING_OUT[1], a1, H - RING_OUT[0])
        d0, d1 = RISER_AVDD
        self.w("avdd", "Metal4", d0, R_AVDD[0], d1, H - RING_IN[0])
        for rail in RAILS["avdd"]:
            self.via("avdd", "Via4", d0, rail[0], d1, rail[1])
        self.via("avdd", "Via3", d0, H - RING_IN[1], d1, H - RING_IN[0])
        for y in (125.0, 150.0, 175.0):
            self.w("avss", "Metal4", vs.left + 0.6, y, a0 + 0.4, y + 3.0)
        self.conn("avss", "ic_source.avss")
        # bias_gen_s: vss strap onto ramp_simple's west strap and by Metal5 to the avss riser;
        # vdd strap by two Metal5 jumpers to the avdd riser
        bs, bd = self.pin("bias", "vss", "Metal4"), self.pin("bias", "vdd", "Metal4")
        xl, xr = max(bs.left, vw.left), min(bs.right, vw.right)
        self.w("avss", "Metal4", xl, vw.top - 0.5, xr, bs.bottom + 0.5)
        self.w("avss", "Metal5", a0, 143.0, bs.right, 146.0)
        self.via("avss", "Via4", a0, 143.0, a1, 146.0)
        self.via("avss", "Via4", bs.left, 143.0, bs.right, 146.0)
        self.conn("avss", "bias_gen_s.vss")
        for y in (150.0, 170.0):
            self.w("avdd", "Metal5", d0, y, bd.right, y + 3.0)
            self.via("avdd", "Via4", d0, y, d1, y + 3.0)
            self.via("avdd", "Via4", bd.left, y, bd.right, y + 3.0)
        self.conn("avdd", "bias_gen_s.vdd")
        # vrlo_ref (transposed): avss strap along its south edge down to the south ring,
        # avdd strap at its top west to a Metal4 drop onto the avdd rail
        vs, vd = self.pin("vrlo", "avss", "Metal4"), self.pin("vrlo", "avdd", "Metal4")
        for xa in (214.0, 238.0):
            self.w("avss", "Metal4", xa, RING_OUT[0], xa + 2.0, vs.bottom + 0.6)
            self.via("avss", "Via3", xa, RING_OUT[0], xa + 2.0, RING_OUT[1])
        self.conn("avss", "vrlo_ref.avss")
        self.w("avdd", "Metal4", 196.0, vd.bottom, vd.left + 0.6, vd.top)
        self.w("avdd", "Metal4", 196.0, R_AVDD[0], 197.2, vd.top)
        for rail in RAILS["avdd"]:
            self.via("avdd", "Via4", 196.0, rail[0], 197.2, rail[1])
        self.conn("avdd", "vrlo_ref.avdd")
        # north pins onto the rings
        for name, _use, x0 in NORTH[2:]:
            a, b = RING_OUT if name == "avss" else RING_IN
            self.w(name, "Metal4", x0, H - SUP_H, x0 + SUP_W, H)
            self.via(name, "Via3", x0, H - b, x0 + SUP_W, H - a)
            self.conn(name, f"pin {name}")
        # the island's guard ring (Metal1) to the south avss ring
        for dx in (15.0, 60.0, 100.0, 140.0):
            x = DIG_AT[0] + dx
            self.w("avss", "Metal2", x - 0.6, RING_OUT[0], x + 0.6, DIG_AT[1] + 0.55)
            self.via("avss", "Via2", x - 0.6, RING_OUT[0], x + 0.6, RING_OUT[1])
            self.w("avss", "Metal1", x - 0.6, DIG_AT[1] + 0.15, x + 0.6, DIG_AT[1] + 0.55)
            self.via("avss", "Via1", x - 0.6, DIG_AT[1] + 0.15, x + 0.6, DIG_AT[1] + 0.55, enc=0.07)
        self.conn("avss", "atop_dig.avss (guard ring, 4 ties)")
        # resistance of the supply paths (rail from the west ring; block strap to the rail)
        for name, x, strap in (("cell 0", SW_X0 + 9, 8), ("cell 3", SW_X0 + 3 * PITCH + 9, 8),
                               ("midref", MID_AT[0] + 49.6, 24), ("ic_source", 24.0, 52),
                               ("vrlo_ref", 196.6, 26)):
            self.path("supply", f"avdd ring to {name}",
                      [("Metal5", x - RING_IN[0], R_AVDD[1] - R_AVDD[0]), ("Metal4", strap, 1.2)])
        self.path("supply", "avdd ring to bias_gen_s",
                  [("Metal4", H - RING_IN[0] - 171.5, 2.0), ("Metal5", 6.8, 3.0)])
        self.path("supply", "avss ring to cell 3",
                  [("Metal5", SW_X0 + 3 * PITCH + 10 - RING_OUT[0], 3.0), ("Metal4", 12, 1.2)])

    def sup_drop(self, net, x0, x1, y_from, what, shields=False):
        self.w(net, "Metal4", x0, RAILS[net][0][0], x1, y_from)
        for rail in RAILS[net]:
            self.via(net, "Via4", x0, rail[0], x1, rail[1])
        if shields:
            for tr in (T_SH1, T_SH2, T_SH3):
                self.via(net, "Via3", x0, tr[0], x1, tr[1])
        self.conn(net, what)

    def digital(self):
        """dvdd / dvss / cnt_clk trunk on the west side, rails over the island, south pins."""
        x0d, y0d = DIG_AT
        # rails over the island, on all eight straps
        pd, ps = self.pin("dig", "dvdd", "Metal4"), self.pin("dig", "dvss", "Metal4")
        for net, tr, pp in (("dvss", TR_DVSS, ps), ("dvdd", TR_DVDD, pd)):
            for rail in DRAILS[net]:
                self.w(net, "Metal5", tr[0], rail[0], x0d + 151.0, rail[1])
                for k in range(4):
                    dx = k * PITCH
                    self.via(net, "Via4", pp.left + dx, rail[0], pp.right + dx, rail[1])
        self.conn("dvdd", "atop_dig.dvdd (4 straps)")
        self.conn("dvss", "atop_dig.dvss (4 straps)")
        # trunks from the north pins
        self.w("dvss", "Metal4", NORTH[0][2], H - SUP_H, NORTH[0][2] + SUP_W, H)
        self.w("dvss", "Metal4", TR_DVSS[0], R_DVSS2[0], TR_DVSS[1], H - SUP_H)
        for rail in DRAILS["dvss"]:
            self.via("dvss", "Via4", TR_DVSS[0], rail[0], TR_DVSS[1], rail[1])
        self.w("dvdd", "Metal4", NORTH[1][2], H - SUP_H - 0.5, NORTH[1][2] + SUP_W, H)
        self.w("dvdd", "Metal4", TR_DVDD[0], H - SUP_H - 1.3, NORTH[1][2] + SUP_W, H - SUP_H - 0.5)
        self.w("dvdd", "Metal4", TR_DVDD[0], R_DVDD2[0], TR_DVDD[1], H - SUP_H - 0.5)
        for rail in DRAILS["dvdd"]:
            self.via("dvdd", "Via4", TR_DVDD[0], rail[0], TR_DVDD[1], rail[1])
        self.conn("dvdd", "pin dvdd")
        self.conn("dvss", "pin dvss")
        # ic_source's digital pins (west edge after mirroring)
        p = self.pin("ic", "dvdd", "Metal4")
        self.w("dvdd", "Metal4", TR_DVDD[1] - 0.3, p.bottom, p.left + 0.5, p.top)
        self.conn("dvdd", "ic_source.dvdd")
        p = self.pin("ic", "dvss", "Metal4")
        yb = p.bottom - 1.2                 # pads 2.0 um high: 6 cuts at each end, not 2
        self.w("dvss", "Metal4", 13.0, p.bottom, p.left + 0.5, p.top)
        self.w("dvss", "Metal4", 13.0, yb, 14.3, p.top)
        self.via("dvss", "Via3", 13.0, yb, 14.3, p.top, need=6)
        self.w("dvss", "Metal3", TR_DVSS[0], yb, 14.3, p.top)
        self.via("dvss", "Via3", TR_DVSS[0], yb, TR_DVSS[1], p.top, need=6)
        self.conn("dvss", "ic_source.dvss")
        # cnt_clk: south pin -> island clk; Metal3 west -> Metal4 up the trunk -> ic_source.clk
        net = "cnt_clk"
        xc = x0d + 28.98
        yc = (7.9, 8.4)
        self.w(net, "Metal2", xc - 0.25, 0, xc + 0.25, y0d - 0.1)
        self.w(net, "Metal2", xc - 0.14, y0d - 0.4, xc + 0.14, y0d + 0.4)
        self.w(net, "Metal3", xc - 0.3, 7.5, xc + 0.3, 8.8)
        self.via(net, "Via2", xc - 0.25, 7.5, xc + 0.25, 8.8)
        self.w(net, "Metal3", TR_CLK[0], yc[0], xc + 0.3, yc[1])
        self.w(net, "Metal4", TR_CLK[0], yc[0], TR_CLK[0] + 1.3, yc[1])
        self.via(net, "Via3", TR_CLK[0], yc[0], TR_CLK[0] + 1.3, yc[1], enc=0.1)
        p = self.pin("ic", "clk", "Metal4")
        self.w(net, "Metal4", TR_CLK[0], yc[0], TR_CLK[1], p.top + 0.3)
        self.w(net, "Metal4", TR_CLK[0] - 0.1, p.bottom - 0.3, TR_CLK[1] + 0.1, p.top + 0.3)
        self.via(net, "Via3", TR_CLK[0] - 0.1, p.bottom - 0.3, TR_CLK[1] + 0.1, p.top + 0.3)
        self.w(net, "Metal3", TR_CLK[0] - 0.2, p.bottom - 0.3, TR_CLK[1] + 0.2, p.top + 0.3)
        self.w(net, "Metal3", TR_CLK[0] - 0.2, p.bottom, 14.3, p.top)
        self.w(net, "Metal4", 13.0, p.bottom, p.left + 0.5, p.top)
        self.via(net, "Via3", 13.0, p.bottom, 14.3, p.top)
        self.lab(net, "Metal3", 30.0, sum(yc) / 2)
        self.conn(net, "pin cnt_clk")
        self.conn(net, "atop_dig.clk")
        self.conn(net, "ic_source.clk")
        self.path("clock", "cnt_clk pin to ic_source.clk",
                  [("Metal3", xc - TR_CLK[0], 0.5), ("Metal4", p.top - yc[0], 0.4),
                   ("Metal3", 14.3 - TR_CLK[0], 0.6)])
        # acq, q0..q3: straight Metal2 from the south edge to the island's south pins
        for name, _d, status, x in SOUTH:
            if status != "core" or name in ("ramp_rst", "cnt_clk"):
                continue
            self.w(name, "Metal2", x - 0.25, 0, x + 0.25, y0d - 0.1)
            self.w(name, "Metal2", x - 0.14, y0d - 0.4, x + 0.14, y0d + 0.4)
            self.conn(name, f"pin {name}")
            self.conn(name, f"atop_dig.{name}")
            self.path("digital pin", name, [("Metal2", y0d, 0.5)])

    # ---- outputs --------------------------------------------------------
    def write(self):
        out = GDS
        if self.control:
            out = os.path.join(BUILD, "control_" + self.control, NAME + ".gds")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        self.ly.write(out)
        if self.control:
            print(f"{NAME}_ctl_{self.control}_built = 1")
            return
        os.makedirs(os.path.dirname(FLOORPLAN), exist_ok=True)
        order = [p[0] for p in WEST] + [p[0] for p in SOUTH] + [p[0] for p in NORTH]
        by = {p["name"]: p for p in self.pins}
        with open(CONTRACT, "w") as f:
            f.write("# name,direction,use,status  (port order = row order)\n")
            for n in order:
                p = by[n]
                f.write(f"{n},{p['direction']},{p['use']},{p['status']}\n")
        with open(LABELS, "w") as f:
            json.dump(self.labels, f, indent=1)
        routed = sorted(n for n in self.net if not n.startswith("planned:"))
        with open(CONNECT, "w") as f:
            f.write("net,connects,metal_um_by_layer,min_width_um,cuts_by_layer\n")
            for n in routed:
                d = self.net[n]
                ln, wd = {}, 1e9
                for lay, length, width in d["segs"]:
                    ln[lay] = ln.get(lay, 0.0) + length
                    wd = min(wd, width)
                f.write(f"{n},{' | '.join(d['pins'])},"
                        f"{' '.join(f'{k}:{v:.1f}' for k, v in sorted(ln.items()))},{wd:.2f},"
                        f"{' '.join(f'{k}:{v}' for k, v in sorted(d['vias'].items()))}\n")
        rows = []
        for group, name, segs in self.paths:
            length = sum(s[1] for s in segs)
            r = sum(RSH[s[0]] * s[1] / s[2] for s in segs)
            rows.append((group, name, length, r, "+".join(sorted({s[0] for s in segs}))))
        with open(MATCH, "w") as f:
            f.write("group,path,length_um,r_ohm,layers\n")
            for g, n, ln, r, lays in rows:
                f.write(f"{g},{n},{ln:.2f},{r:.2f},{lays}\n")
        with open(FLOORPLAN, "w") as f:
            json.dump({"cell": NAME, "width_um": W, "height_um": H,
                       "units": "um, macro frame", "routed": True,
                       "blocks": self.blocks, "pins": [by[n] for n in order],
                       "routed_nets": routed}, f, indent=1)
        a_real = sum(b["w"] * b["h"] for b in self.blocks)
        print(f"{NAME}_width_um = {W:.2f}")
        print(f"{NAME}_height_um = {H:.2f}")
        print(f"{NAME}_pins = {len(self.pins)}")
        print(f"{NAME}_pins_planned = {sum(1 for p in self.pins if p['status'] == 'planned')}")
        print(f"{NAME}_blocks = {len(self.blocks)}")
        print(f"{NAME}_placeholders = 0")
        print(f"{NAME}_block_area_pct = {100 * a_real / (W * H):.1f}")
        print(f"{NAME}_routed_nets = {len(routed)}")
        print(f"{NAME}_net_labels = {len(self.labels)}")
        print(f"{NAME}_cuts = {sum(sum(d['vias'].values()) for d in self.net.values())}")
        for b in self.blocks:
            print(f"REPORT: placed {b['name']} ({b['cell']}, {b['orientation']}) at "
                  f"{b['x']:.2f} {b['y']:.2f}, {b['w']:.2f} x {b['h']:.2f} um")
        #- matching: the four cells' paths of one kind must be one length
        for group, want0 in (("bot", True), ("dout", True), ("s-control", True)):
            per = {}
            for g, n, ln, r, _l in rows:
                if g == group:
                    per.setdefault(n.rsplit("_", 1)[0], []).append(ln)
            spread = max(max(v) - min(v) for v in per.values())
            print(f"{NAME}_spread_{group.replace('-', '_')}_um = {spread:.3f}")
        for g, n, ln, r, lays in rows:
            if g in ("vref", "vramp", "vin", "supply", "bot", "ramp_rst", "vrlo"):
                print(f"REPORT: path {n}: {ln:.1f} um, {r:.2f} ohm ({lays})")
        for key in ("S2", "inn"):
            v = [r for g, n, ln, r, _l in rows if g == "vref" and n.endswith(key)]
            print(f"{NAME}_vref_{key.lower()}_r_ohm_min_max = {min(v):.2f} {max(v):.2f}")
        v = [r for g, n, ln, r, _l in rows if n.startswith("vramp trunk centre")]
        print(f"{NAME}_vramp_cell_r_ohm_min_max = {min(v):.2f} {max(v):.2f}")
        print(f"GDS: {GDS}")
        print(f"Pins: {CONTRACT}")
        print(f"Connectivity: {CONNECT}")
        print(f"Matching: {MATCH}")


# ---------------------------------------------------------------------- render
def render():
    """The GDS with the PDK colours and a frame per block (render-only copy).
    Second picture: Metal4, Metal5 and the MIM layers hidden, so the signal
    wiring shows."""
    import klayout.lay as lay
    with open(FLOORPLAN) as f:
        fp = json.load(f)
    ly = db.Layout()
    ly.read(GDS)
    top = ly.cell(NAME)
    lr = ly.layer(63, 1)
    note = ly.layer(*NOTE)
    for b in fp["blocks"]:
        r = db.DBox(b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"])
        frame = (db.Region(r.to_itype(ly.dbu))
                 - db.Region(r.enlarged(-0.15, -0.15).to_itype(ly.dbu)))
        top.shapes(lr).insert(frame)
        if b["w"] > 30:
            top.shapes(note).insert(db.DText(b["name"], db.DTrans(b["x"] + 1.0, b["y"] + 1.0)))
    os.makedirs(WORK, exist_ok=True)
    tmp = os.path.join(WORK, NAME + "_render.gds")
    ly.write(tmp)
    os.makedirs(os.path.dirname(RENDER), exist_ok=True)
    for png, hide in ((RENDER, ()), (RENDER_W, ((46, 0), (46, 10), (81, 0), (81, 10), (75, 0),
                                                 (117, 5), (117, 10), (41, 0), (21, 0), (12, 0),
                                                 (204, 0)))):
        lv = lay.LayoutView()
        lv.load_layout(tmp, True)
        if os.path.exists(LYP):
            lv.load_layer_props(LYP)
        lv.add_missing_layers()
        it = lv.begin_layers()
        while not it.at_end():
            p = it.current()
            key = (p.source_layer, p.source_datatype)
            if key in ((0, 0), (63, 1)):
                p.dither_pattern = 1
                p.frame_color = {(0, 0): 0x808080, (63, 1): 0x202020}[key]
                p.fill_color = p.frame_color
                p.width = 2
                lv.set_layer_properties(it, p)
            elif key in hide:
                p.visible = False
                lv.set_layer_properties(it, p)
            it.next()
        for k, v in (("text-color", "#000000"), ("background-color", "#ffffff"),
                     ("text-visible", "true"), ("default-text-size", "1.6"),
                     ("text-lazy-rendering", "false"), ("grid-visible", "false")):
            lv.set_config(k, v)
        lv.max_hier()
        lv.zoom_box(db.DBox(-4, -4, W + 4, H + 4))
        lv.save_image(png, 3960, 3090)
        print(f"Render: {png}")


# ---------------------------------------------------------------------- checks
def run_deck(decks, tag):
    os.makedirs(WORK, exist_ok=True)
    rep = os.path.join(WORK, f"{NAME}-{tag}.lyrdb")
    if os.path.exists(rep):
        os.remove(rep)
    r = subprocess.run(["klayout", "-b", "-r", DECK, "-rd", "input=" + GDS,
                        "-rd", "report=" + rep, "-rd", "variant=gf180mcuD",
                        "-rd", "topcell=" + NAME, "-rd", "run_mode=deep",
                        "-rd", "decks=" + decks],
                       cwd=WORK, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    with open(os.path.join(WORK, f"{NAME}-{tag}.txt"), "w") as f:
        f.write(r.stdout)
    if "DRC RESULT" not in r.stdout:
        raise SystemExit(f"FAIL: KLayout DRC ({tag}) did not finish")
    by, where = {}, {}
    for it in ET.parse(rep).getroot().iter("item"):
        c = (it.findtext("category") or "?").strip("'")
        by[c] = by.get(c, 0) + 1
        if len(where.setdefault(c, [])) < 4:
            v = it.find("values/value")
            where[c].append((v.text or "")[:70] if v is not None else "")
    return by, where


def drc():
    geom, where = run_deck("all,-density", "drc")
    for c, n in sorted(geom.items()):
        print(f"REPORT: {NAME} DRC {c}: {n} (first: {' | '.join(where[c])})")
    print(f"{NAME}_drc_violations = {sum(geom.values())}")
    print(f"{NAME}_drc_rules = {','.join(f'{k}:{v}' for k, v in sorted(geom.items())) or 'none'}")


def antenna():
    ant, where = run_deck("antenna", "antenna")
    for c, n in sorted(ant.items()):
        print(f"REPORT: {NAME} antenna {c}: {n} (first: {' | '.join(where[c])})")
    print(f"{NAME}_antenna_violations = {sum(ant.values())}")


def density():
    dens, _ = run_deck("density", "density")
    print(f"{NAME}_density_violations = {sum(dens.values())}")
    print(f"REPORT: {NAME} density rules (die-level, the chip fill resolves): "
          + (", ".join(sorted(dens)) or "none"))


def bbox():
    import librelane
    tcl = os.path.join(os.path.dirname(librelane.__file__), "scripts", "magic", "get_bbox.tcl")
    env = dict(os.environ, _GDS_IN=GDS, _MACRO_NAME_IN=NAME)
    r = subprocess.run(["magic", "-dnull", "-noconsole", "-rcfile", MAGICRC, tcl],
                       env=env, stdin=subprocess.DEVNULL, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    lines = [ln for ln in r.stdout.splitlines()
             if ln.startswith("%OL_METRIC_I ") and ln.split()[1] in ("llx", "lly", "urx", "ury")]
    print(f"{NAME}_magic_bbox_fields = {len(lines)}")


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "build"
    if step == "control":
        if sys.argv[2] not in CONTROLS:
            raise SystemExit(f"unknown control {sys.argv[2]}")
        Top(sys.argv[2]).build()
    else:
        {"build": lambda: Top().build(), "render": render, "drc": drc, "antenna": antenna,
         "density": density, "bbox": bbox}[step]()
