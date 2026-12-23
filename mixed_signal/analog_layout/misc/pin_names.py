#!/usr/bin/env python3
"""Net-name check of a layout against its LVS reference, device by device.

    python3 misc/pin_names.py comparator_d misc/build/gds/comparator_d.gds
    python3 misc/pin_names.py comparator_d misc/build/control/comparator_d.gds --control

KLayout's LVS pairs top-level nets by topology. inp and inn sit on two
symmetric halves of the input pair, so a GDS whose inp / inn labels are
exchanged still "matches" (measured for CMP_LP, ADR 0010). This check
reads the extracted netlist by NAME: every extracted transistor must equal
a reference device in model, L, gate net name and the set of its two S/D
net names, and every reference device must be covered by extracted width.

The real cell is read from the LVS run signoff.py already made
(work/<cell>-lvs/<cell>.lvsdb); --control runs the same LVS on the control
GDS into work/<cell>-lvs-ctl/ and must FAIL the name check (and is
expected to pass the topological LVS, which is what makes the check
necessary). Only `name = value` lines are printed.
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = os.path.dirname(HERE)
sys.path.insert(0, BLOCK)

import klayout.db as kdb  # noqa: E402

import signoff  # noqa: E402


def reference(path):
    devs = []
    for s in open(path):
        t = s.split()
        if t and t[0][0] in "Xx" and len(t) > 5:
            kv = dict(re.findall(r"\b(L|W)=([0-9.]+)u", s))
            devs.append(dict(name=t[0], d=t[1], g=t[2], s=t[3], model=t[5].lower(),
                             L=float(kv["L"]), W=float(kv["W"])))
    return devs


def extracted(lvsdb, cell):
    lvs = kdb.LayoutVsSchematic()
    lvs.read(lvsdb)
    nl = lvs.netlist()
    circ = next(c for c in nl.each_circuit() if c.name.lower() == cell.lower())
    out = []
    for dev in circ.each_device():
        dc = dev.device_class()
        term = {t.name: dev.net_for_terminal(t.id()) for t in dc.terminal_definitions()}
        name = lambda n: (n.name or "") if n is not None else ""  # noqa: E731
        out.append(dict(model=dc.name.lower(), g=name(term["G"]), d=name(term["D"]),
                        s=name(term["S"]), L=dev.parameter("L"), W=dev.parameter("W")))
    return out


def check(ref, ext):
    """(unmatched extracted devices, reference devices short of width)."""
    cover = {r["name"]: 0.0 for r in ref}
    bad = 0
    for e in ext:
        hit = [r for r in ref if r["model"] == e["model"] and r["g"] == e["g"]
               and {r["d"], r["s"]} == {e["d"], e["s"]} and abs(r["L"] - e["L"]) < 1e-3]
        if not hit:
            bad += 1
            continue
        #- identical reference devices (two dummies on the same nets) share width
        for r in hit:
            cover[r["name"]] += e["W"] / len(hit)
    short = sum(1 for r in ref if cover[r["name"]] < r["W"] - 1e-3)
    return bad, short


def main(argv):
    cell, gds = argv[0], os.path.abspath(argv[1])
    control = "--control" in argv
    ref_path = os.path.join(HERE, "build", cell + ".spice")
    ref = reference(ref_path)
    if control:
        verdict, _ = signoff.lvs(cell, ref_path, gds=gds, tag="-ctl")
        lvsdb = os.path.join(signoff.WORK, f"{cell}-lvs-ctl", cell + ".lvsdb")
        tag = f"{cell}_ctl"
        print(f"{tag}_lvs = {verdict}")
    else:
        lvsdb = os.path.join(signoff.WORK, f"{cell}-lvs", cell + ".lvsdb")
        tag = cell
    if not os.path.exists(lvsdb):
        raise SystemExit(f"no LVS database {lvsdb}; run signoff.py lvs first")
    ext = extracted(lvsdb, cell)
    bad, short = check(ref, ext)
    print(f"{tag}_names_devices = {len(ext)}")
    print(f"{tag}_names_unmatched = {bad}")
    print(f"{tag}_names_short = {short}")


if __name__ == "__main__":
    main(sys.argv[1:])
