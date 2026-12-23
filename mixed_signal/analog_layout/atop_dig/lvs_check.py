#!/usr/bin/env python3
"""KLayout LVS of atop_dig (the PDK's run_lvs.py, variant D, --combine) + what it extracted.

    python3 atop_dig/lvs_check.py build/gds/atop_dig.gds
    python3 atop_dig/lvs_check.py build/control/atop_dig.gds --control

Reference: build/atop_dig_lvs.spice (gen_netlist.py). After the verdict the
LVS database is read back: devices per class in the layout and in the
reference (after parallel combination), whether every port is a net of the
layout, and whether avss (the guard ring = the macro substrate) and dvss (the
cells' p-well inside DNWELL) are two nets. `--control` expects a mismatch.
Prints `name = value` lines; exits non-zero on the wrong outcome.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AL = os.path.dirname(HERE)
sys.path.insert(0, AL)

import klayout.db as kdb  # noqa: E402
import signoff  # noqa: E402

CELL = "atop_dig"


def classes(nl):
    circ = next((c for c in nl.each_circuit() if c.name.lower() == CELL), None)
    out, nets = {}, set()
    if circ is None:
        return out, nets, 0
    for dev in circ.each_device():
        n = dev.device_class().name.lower()
        out[n] = out.get(n, 0) + 1
    for net in circ.each_net():
        if net.name:
            nets.add(net.name.lower())
    return out, nets, sum(1 for _ in circ.each_pin())


def main(argv):
    gds = os.path.abspath(argv[0])
    control = "--control" in argv
    tag = "atop_dig_ctl" if control else "atop_dig"
    ref = os.path.join(HERE, "build", "atop_dig_lvs.spice")
    verdict, _ = signoff.lvs(CELL, ref, gds=gds, tag="-ctl" if control else "")
    print(f"{tag}_lvs = {verdict}")
    print(f"{tag}_lvs_match = {1 if verdict == 'match' else 0}")
    print(f"{tag}_lvs_netlist = {os.path.relpath(ref, AL)}")
    lvsdb = os.path.join(signoff.WORK, f"{CELL}-lvs{'-ctl' if control else ''}", CELL + ".lvsdb")
    if os.path.exists(lvsdb):
        lvs = kdb.LayoutVsSchematic()
        lvs.read(lvsdb)
        lay, lnets, _ = classes(lvs.netlist())
        sch, _snets, _ = classes(lvs.reference)
        print(f"{tag}_layout_devices = " + (",".join(f"{k}:{v}" for k, v in sorted(lay.items())) or "none"))
        print(f"{tag}_reference_devices = " + (",".join(f"{k}:{v}" for k, v in sorted(sch.items())) or "none"))
        print(f"{tag}_layout_devices_total = {sum(lay.values())}")
        print(f"{tag}_reference_devices_total = {sum(sch.values())}")
        if not control:
            ports = open(ref).read().split(".subckt atop_dig", 1)[1].split("\n", 1)[0].split()
            missing = [p for p in ports if p.lower() not in lnets]
            print(f"{tag}_ports = {len(ports)}")
            print(f"{tag}_ports_not_in_layout = {','.join(missing) or 'none'}")
            iso = "avss" in lnets and "dvss" in lnets and "dvdd" in lnets
            print(f"{tag}_dnwell_isolated = {1 if iso else 0}")
            if missing or not iso:
                raise SystemExit("ports or isolation check failed")
    else:
        print(f"{tag}_lvsdb_found = 0")
    if not control and verdict != "match":
        raise SystemExit(f"atop_dig LVS: {verdict}")
    if control:
        print(f"{tag}_rejected = {1 if verdict == 'mismatch' else 0}")
        if verdict != "mismatch":
            raise SystemExit(f"negative control: expected mismatch, got {verdict}")


if __name__ == "__main__":
    main(sys.argv[1:])
