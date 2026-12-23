"""Run the layout generators on the host with gdsfactory replaced by a recorder.

The generators in mixed_signal/analog_layout/misc/gfp_misc/cells/ only call
Component.add_polygon / add_label and LAYER.<name>; this stub records every
rectangle (layer name, x0, y0, x1, y1) and every label, so the figures show
the generator's own geometry without the container. The GDS of record is the
container build (`./scripts/sim.sh comparator-layout`); `extract.py` checks
that the stub's cell size equals that record's.
"""
import os
import sys
import types

MISC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "..", "..", "..", "analog_layout", "misc"))


class _Layers:
    def __getattr__(self, name):
        return name


class Component:
    def __init__(self, *a, **k):
        self.name = "stub"
        self.info = {}
        self.rects = []
        self.labels = []

    def add_polygon(self, pts, layer=None):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        self.rects.append((str(layer), min(xs), min(ys), max(xs), max(ys)))

    def add_label(self, text, position=(0, 0), layer=None, **k):
        self.labels.append((str(text), float(position[0]), float(position[1]), str(layer)))

    @property
    def kdb_cell(self):
        return self

    def transform(self, t):
        """Only the shift the generators use: kdb.DTrans(dx, dy)."""
        dx, dy = t
        self.rects = [(l, x0 + dx, y0 + dy, x1 + dx, y1 + dy) for l, x0, y0, x1, y1 in self.rects]
        self.labels = [(s, x + dx, y + dy, l) for s, x, y, l in self.labels]


def _cell(*a, **k):
    if a and callable(a[0]) and not k:
        return a[0]
    return lambda f: f


def install():
    gf = types.ModuleType("gdsfactory")
    gf.Component = Component
    gf.cell = _cell
    gf.__version__ = "stub"
    pdk = types.ModuleType("gf180mcu")
    pdk.LAYER = _Layers()
    cells = types.ModuleType("gf180mcu.cells")
    cells.nfet = cells.pfet = None
    pdk.cells = cells
    kdb = types.ModuleType("klayout.db")
    kdb.LayerInfo = lambda *a, **k: None
    kdb.DTrans = lambda dx, dy: (dx, dy)
    kl = types.ModuleType("klayout")
    kl.db = kdb
    sys.modules.update({"gdsfactory": gf, "gf180mcu": pdk, "gf180mcu.cells": cells,
                        "klayout": kl, "klayout.db": kdb})
    if MISC not in sys.path:
        sys.path.insert(0, MISC)
