#!/usr/bin/env python3
"""KLayout LVS of the analog macro with the PDK deck, and what it found.

    python3 Analog_top/lvs.py                     # build/gds/wsa_analog_top.gds
    python3 Analog_top/lvs.py --control <name>    # build/control_<name>/wsa_analog_top.gds

The deck is the PDK's gf180mcu.lvs with the options the block layouts use
(deep, 5LM, 11K top metal, MIM option B, 3k poly resistor, devices combined);
the reference is build/wsa_analog_top_lvs.spice from make_lvs_ref.py, passed
through the PDK's SPICE converter. Nothing is read from the tool's log: the
verdict and the lines below come from the report database.

Printed for the macro (prefix wsa_analog_top_) or a control (wsa_analog_top_ctl_<name>_):

    lvs = match | mismatch | error
    lvs_devices_layout / lvs_devices_reference      after combining
    lvs_nets_unmatched, lvs_devices_unmatched, lvs_pins_unmatched
    lvs_shorts     layout nets carrying two labels (the names are in the REPORT line)
    lvs_opens      labels found on more than one layout net
    REPORT: ...    the first unmatched nets / devices / pins by name
    rejected = 1   (control only) the wrong layout did not match
"""

import os
import shutil
import sys

import klayout.db as kdb

HERE = os.path.dirname(os.path.abspath(__file__))
AL = os.path.dirname(HERE)
sys.path.insert(0, AL)
import signoff  # noqa: E402

NAME = "wsa_analog_top"
REF = os.path.join(HERE, "build", NAME + "_lvs.spice")
LVS_DECK = f"{signoff.KL}/lvs/gf180mcu.lvs"
WORK = os.path.join(AL, "work", "analog_top")
SHOW = 10


def lvs_view(gds, tag):
    """The layout with the labels of the wiring cell repeated in the top cell.

    The macro keeps the labels of its internal nets (vref, vramp, bot_k,
    pbias_k, ...) in the cell `wsa_analog_top_wires`, because the chip flow
    takes every label of the top cell as a pin. The deck names a net by the
    labels of the top cell, so for LVS the same texts are copied one level up,
    at the same place; no shape is added, moved or removed."""
    ly = kdb.Layout()
    ly.read(gds)
    top, wires = ly.cell(NAME), ly.cell(NAME + "_wires")
    n = 0
    for li in ly.layer_indexes():
        if ly.get_info(li).datatype != 10:
            continue
        for sh in wires.shapes(li).each():
            if sh.is_text():
                top.shapes(li).insert(sh.text)
                n += 1
    #- the macro's view is kept next to the GDS: extraction wants the same names
    out = (os.path.join(HERE, "build", "gds", NAME + "_labelled.gds") if tag == "macro"
           else os.path.join(WORK, f"lvs-view-{tag}.gds"))
    ly.write(out)
    return out, n


def run_lvs(gds, tag):
    os.makedirs(WORK, exist_ok=True)
    gds, n_labels = lvs_view(gds, tag)
    print(f"REPORT: LVS view {tag}: {n_labels} net labels of the wiring cell repeated in the top cell")
    converted = os.path.join(WORK, f"{NAME}-klayout.spice")
    signoff.run(["python3", signoff.SPICE_CONVERT, REF, "-o", converted],
                WORK, os.path.join(WORK, f"{NAME}-spice-convert.txt"))
    if not os.path.exists(converted):
        raise SystemExit(f"FAIL: could not convert {REF}")
    rundir = os.path.join(WORK, f"lvs-{tag}")
    shutil.rmtree(rundir, ignore_errors=True)
    os.makedirs(rundir, exist_ok=True)
    report = os.path.join(rundir, f"{NAME}.lvsdb")
    cmd = ["klayout", "-b", "-r", LVS_DECK,
           "-rd", f"input={os.path.abspath(gds)}",
           "-rd", f"schematic={converted}",
           "-rd", f"report={report}",
           "-rd", f"target_netlist={os.path.join(rundir, NAME + '_extracted.cir')}",
           "-rd", f"topcell={NAME}"]
    for opt in ("thr=4", "run_mode=deep", "metal_top=11K", "mim_option=B", "metal_level=5LM",
                "poly_res=3k", "mim_cap=2", "lvs_sub=gf180mcu_gnd", "combine=true",
                "spice_net_names=true", "spice_comments=false", "scale=false",
                "schematic_simplify=false", "net_only=false", "top_lvl_pins=false",
                "purge=false", "purge_nets=false", "verbose=false"):
        cmd += ["-rd", opt]
    r = signoff.run(cmd, WORK, os.path.join(rundir, "klayout.txt"))
    if "Congratulations! Netlists match" in r.stdout:
        return "match", report
    if "Netlists don't match" in r.stdout:
        return "mismatch", report
    return "error", report


def get(obj, attr):
    v = getattr(obj, attr)
    return v() if callable(v) else v


def name(obj):
    if obj is None:
        return "-"
    n = getattr(obj, "expanded_name", None)
    return n() if callable(n) else (obj.name or "?")


def net_devices(net, limit=3):
    """A few device terminals on a net, to locate it."""
    if net is None:
        return ""
    out = []
    for t in net.each_terminal():
        d = t.device()
        out.append(f"{d.expanded_name()}.{d.device_class().terminal_definitions()[t.terminal_id()].name}")
        if len(out) >= limit:
            break
    return f" [{net.terminal_count()} terminals: {' '.join(out)}]"


def summary(report, tag):
    if not os.path.exists(report):
        print(f"REPORT: {tag}: no report database")
        return 0
    lvs = kdb.LayoutVsSchematic()
    lvs.read(report)
    lay, ref = get(lvs, "netlist"), get(lvs, "reference")
    top_l = next((c for c in lay.each_circuit() if c.name.lower() == NAME), None)
    top_r = next((c for c in ref.each_circuit() if c.name.lower() == NAME), None)
    for label, c in (("layout", top_l), ("reference", top_r)):
        by = {}
        if c is not None:
            for d in c.each_device():
                by[d.device_class().name] = by.get(d.device_class().name, 0) + 1
        print(f"{tag}_lvs_devices_{label} = {sum(by.values())}")
        print(f"REPORT: {tag} LVS {label} devices: "
              + ", ".join(f"{k} {v}" for k, v in sorted(by.items())))
    print(f"{tag}_lvs_circuits_layout = {sum(1 for _ in lay.each_circuit())}")
    #- shorts and opens by label
    shorts, names = [], {}
    if top_l is not None:
        for n in top_l.each_net():
            if n.name and "," in n.name:
                shorts.append(n.name)
            if n.name:
                for part in n.name.split(","):
                    names.setdefault(part.lower(), []).append(n)
    opens = {k: v for k, v in names.items() if len(v) > 1}
    print(f"{tag}_lvs_shorts = {len(shorts)}")
    for s in shorts[:SHOW]:
        print(f"REPORT: {tag} LVS short (one layout net, labels): {s}")
    print(f"{tag}_lvs_opens = {len(opens)}")
    for k, v in sorted(opens.items())[:SHOW]:
        print(f"REPORT: {tag} LVS open: label {k} on {len(v)} layout nets:"
              + "".join(net_devices(n, 2) for n in v[:4]))
    #- the comparer's verdict per object
    xr = get(lvs, "xref")
    ok = (kdb.NetlistCrossReference.Match, kdb.NetlistCrossReference.MatchWithWarning)
    bad_n, bad_d, bad_p, bad_name, named = [], [], [], [], 0
    if xr is not None:
        for cp in xr.each_circuit_pair():
            if cp.status() not in ok:
                print(f"REPORT: {tag} LVS circuit pair {name(cp.first())} / {name(cp.second())}: "
                      f"not matched")
            #- a label of the macro must sit on the reference net of that name: the
            #- comparer goes by topology, and identical branches (the four bias
            #- outputs, the four cells) can be exchanged without changing it
            for p in xr.each_net_pair(cp):
                a, b = p.first(), p.second()
                if a is None or b is None or not a.name or a.name.startswith("$"):
                    continue
                named += 1
                if a.name.lower() != (b.name or "").lower():
                    bad_name.append(f"layout label {a.name} is on reference net {b.name}")
            for p in xr.each_net_pair(cp):
                if p.status() not in ok:
                    bad_n.append(f"layout {name(p.first())}{net_devices(p.first())} / "
                                 f"reference {name(p.second())}{net_devices(p.second())}")
            for p in xr.each_device_pair(cp):
                if p.status() not in ok:
                    def dv(d):
                        if d is None:
                            return "-"
                        dc = d.device_class()
                        nets = " ".join(name(d.net_for_terminal(t.id()))
                                        for t in dc.terminal_definitions())
                        return f"{d.expanded_name()} {dc.name} ({nets})"
                    bad_d.append(f"layout {dv(p.first())} / reference {dv(p.second())}")
            for p in xr.each_pin_pair(cp):
                if p.status() not in ok:
                    bad_p.append(f"layout {name(p.first())} / reference {name(p.second())}")
    print(f"{tag}_lvs_labelled_nets = {named}")
    print(f"{tag}_lvs_names_mismatched = {len(bad_name)}")
    for s_ in bad_name[:SHOW]:
        print(f"REPORT: {tag} LVS name: {s_}")
    pins = [ln.split(",") for ln in open(os.path.join(HERE, "build", NAME + ".pins.csv"))
            if not ln.startswith("#")]
    absent = [p[0] for p in pins if p[0] not in names]
    print(f"{tag}_lvs_pin_labels_without_net = {len(absent)}")
    print(f"REPORT: {tag} LVS pin labels that name no extracted net: {' '.join(absent) or 'none'}")
    print(f"{tag}_lvs_nets_unmatched = {len(bad_n)}")
    print(f"{tag}_lvs_devices_unmatched = {len(bad_d)}")
    print(f"{tag}_lvs_pins_unmatched = {len(bad_p)}")
    for kind, items in (("net", bad_n), ("device", bad_d), ("pin", bad_p)):
        for s in items[:SHOW]:
            print(f"REPORT: {tag} LVS unmatched {kind}: {s[:330]}")
    return len(bad_name)


def main(argv):
    ctl = argv[argv.index("--control") + 1] if "--control" in argv else ""
    gds = os.path.join(HERE, "build", "control_" + ctl if ctl else "gds", NAME + ".gds")
    tag = f"{NAME}_ctl_{ctl}" if ctl else NAME
    if not os.path.exists(gds):
        raise SystemExit(f"FAIL: no layout {gds}")
    verdict, report = run_lvs(gds, ctl or "macro")
    print(f"{tag}_lvs = {verdict}")
    bad_names = summary(report, tag)
    if ctl:
        how = [h for h, on in (("LVS mismatch", verdict == "mismatch"),
                               ("label on the wrong net", bad_names > 0)) if on]
        print(f"{tag}_rejected = {1 if how else 0}")
        print(f"REPORT: {tag} rejected by: {', '.join(how) or 'nothing'}")
    else:
        print(f"{tag}_lvs_netlist = Analog_top/build/{NAME}_lvs.spice")


if __name__ == "__main__":
    main(sys.argv[1:])
