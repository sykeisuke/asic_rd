#!/usr/bin/env python3
"""Netlists of atop_dig, written from the macro's SPICE. Nothing is synthesised.

    python3 atop_dig/gen_netlist.py

Source: mixed_signal/Analog_top/analog_top.spice, subcircuits `sample_seq`,
`seq_clkgen`, `seq_dly` (the sequencer) and `latch` (one per `atop_cell`,
instance XFF, clocked by the same clock as the sequencer in `analog_top`).

atop_dig = sample_seq + the four cell latches. It is cut into four groups,

    group k = XF<k> (dfxtp_2) + XG<k> (seq_clkgen, 31 cells) + XC<k>.XFF (dfxtn_2)

and this script proves the four groups are the same circuit under the net
renaming below, so that one hardened group (`atop_dig_grp`) placed four times
is the schematic cell for cell:

    t<k> -> t      t<k-1> (acq for k = 0) -> tin
    s2_<k> s0_<k> s1_<k> -> s2 s0 s1      d<k> q<k> -> d q

Instance names stay traceable: SPICE XG0.XL1.XD1 is instance XG_XL1_XD1 of
group g0, and device XG0_XL1_XD1_M0 in the LVS reference.

Writes build/atop_dig_grp.v (the group, structural), build/atop_dig.v (four
groups), build/atop_dig_lvs.spice (flat transistor level; every cell expanded
from the library's SPICE, bulks on dvdd / dvss) and build/cells.json (the
schematic's cell count per type). Prints `name = value` lines.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TOP_SPICE = os.path.join(REPO, "mixed_signal", "Analog_top", "analog_top.spice")
LIB = "gf180mcu_as_sc_mcu7t3v3"
STD_SPICE = [f"/foss/pdk_libs/gf180mcuD/libs.ref/{LIB}/spice/{LIB}.spice",
             os.path.join(REPO, ".eda-tools", "pdk", "gf180mcuD", "libs.ref", LIB, "spice",
                          LIB + ".spice")]
BUILD = os.path.join(HERE, "build")
NG = 4
PORTS = (["acq", "clk"] + [f"d{k}" for k in range(NG)] + [f"q{k}" for k in range(NG)]
         + [f"{s}_{k}" for s in ("s2", "s0", "s1") for k in range(NG)]
         + ["dvdd", "dvss", "avss"])
GRP_PORTS = ["tin", "t", "clk", "d", "q", "s2", "s0", "s1"]
#- device model suffix of the extracted devices (set by signoff after looking
#- at what the PDK's KLayout deck extracts inside DNWELL)
MODEL_SUFFIX = os.environ.get("ATOP_DIG_MODEL_SUFFIX", "")


def read_subckts(path):
    """{name: (ports, [(inst, [nets], model, {params})])}, '+' lines joined."""
    lines = []
    for raw in open(path):
        s = raw.rstrip("\n")
        if s.startswith("+") and lines:
            lines[-1] += " " + s[1:]
        else:
            lines.append(s)
    out, cur = {}, None
    for s in lines:
        t = s.split()
        if not t or t[0].startswith("*"):
            continue
        k = t[0].lower()
        if k == ".subckt":
            cur = t[1]
            out[cur] = (t[2:], [])
        elif k == ".ends":
            cur = None
        elif cur and not k.startswith("."):
            pos = [x for x in t[1:] if "=" not in x]
            par = dict(x.split("=", 1) for x in t[1:] if "=" in x)
            out[cur][1].append((t[0], pos[:-1], pos[-1], par))
    return out


def flatten(subs, name, prefix, netmap, out):
    ports, insts = subs[name]
    for inst, nets, model, _par in insts:
        full = prefix + inst
        conn = [netmap.get(n, prefix + n) for n in nets]
        if model.startswith(LIB + "__"):
            out.append((full, conn, model))
        elif model in subs:
            sub_ports = subs[model][0]
            if len(sub_ports) != len(conn):
                raise SystemExit(f"{full}: {len(conn)} nets for {model}'s {len(sub_ports)} ports")
            flatten(subs, model, full + ".", dict(zip(sub_ports, conn)), out)
        else:
            raise SystemExit(f"{full}: unexpected model {model}")


def main():
    subs = read_subckts(TOP_SPICE)
    for need in ("analog_top", "atop_cell", "sample_seq", "seq_clkgen", "seq_dly", "latch"):
        if need not in subs:
            raise SystemExit(f"no .subckt {need} in {TOP_SPICE}")

    # ---- how the macro wires the sequencer and the latches (checked, not assumed)
    top_ports, top_insts = subs["analog_top"]
    seq = [i for i in top_insts if i[2] == "sample_seq"]
    cells = [i for i in top_insts if i[2] == "atop_cell"]
    if len(seq) != 1 or len(cells) != NG:
        raise SystemExit("analog_top: expected one sample_seq and four atop_cell")
    seq_map = dict(zip(subs["sample_seq"][0], seq[0][1]))
    clk_net = seq_map["clk"]
    cell_ports = subs["atop_cell"][0]
    lat = [i for i in subs["atop_cell"][1] if i[2] == "latch"]
    if len(lat) != 1:
        raise SystemExit("atop_cell: expected one latch")
    lat_map = dict(zip(subs["latch"][0], lat[0][1]))       # latch port -> atop_cell net
    bad = 0
    flat = []
    #- sequencer, with the macro's nets renamed to atop_dig's ports
    ren = {clk_net: "clk", "dvdd": "dvdd", "dvss": "dvss", "acq": "acq"}
    flatten(subs, "sample_seq", "", {p: ren.get(n, n) for p, n in seq_map.items()}, flat)
    if seq_map["vdd"] != "dvdd" or seq_map["vss"] != "dvss" or seq_map["acq"] != "acq":
        bad += 1
    for k, (inst, nets, _m, _p) in enumerate(sorted(cells, key=lambda i: i[0])):
        cm = dict(zip(cell_ports, nets))
        if inst != f"XC{k}":
            raise SystemExit(f"atop_cell instance {inst}: expected XC{k}")
        #- the latch's clock, supplies and output, seen from analog_top
        if cm[lat_map["clk"]] != clk_net or cm[lat_map["vdd"]] != "dvdd" \
                or cm[lat_map["vss"]] != "dvss" or cm[lat_map["q"]] != f"q{k}":
            bad += 1
        #- its sequencer nets are this cell's
        for s in ("s0", "s1", "s2"):
            if cm[s] != f"{s}_{k}":
                bad += 1
        flatten(subs, "latch", f"XC{k}.",
                {"d": f"d{k}", "clk": "clk", "q": f"q{k}", "vdd": "dvdd", "vss": "dvss"}, flat)
    print(f"atop_dig_source_wiring_mismatches = {bad}")

    # ---- library cells: ports and devices
    std_path = next((p for p in STD_SPICE if os.path.exists(p)), None)
    if not std_path:
        raise SystemExit("library SPICE not found (make pdk)")
    std = read_subckts(std_path)

    # ---- the four groups, under the generic renaming
    groups = []
    for k in range(NG):
        nmap = {f"t{k}": "t", (f"t{k - 1}" if k else "acq"): "tin", f"d{k}": "d", f"q{k}": "q",
                f"s2_{k}": "s2", f"s0_{k}": "s0", f"s1_{k}": "s1"}
        g = []
        for full, conn, model in flat:
            if full == f"XF{k}":
                gi = "XF"
            elif full.startswith(f"XG{k}."):
                gi = "XG_" + full[len(f"XG{k}."):].replace(".", "_")
            elif full == f"XC{k}.XFF":
                gi = "XFF"
            else:
                continue
            gn = []
            for n in conn:
                if n in nmap:
                    gn.append(nmap[n])
                elif n.startswith(f"XG{k}."):
                    gn.append("XG_" + n[len(f"XG{k}."):].replace(".", "_"))
                elif n in ("clk", "dvdd", "dvss"):
                    gn.append(n)
                else:
                    raise SystemExit(f"group {k}: {full} touches foreign net {n}")
            g.append((gi, tuple(gn), model))
        groups.append(g)
    same = all(sorted(g) == sorted(groups[0]) for g in groups)
    covered = sum(len(g) for g in groups)
    print(f"atop_dig_groups_identical = {1 if same else 0}")
    print(f"atop_dig_cells_schematic = {len(flat)}")
    print(f"atop_dig_cells_in_groups = {covered}")
    if not same or covered != len(flat) or bad:
        raise SystemExit("the four groups are not the same circuit, or cells are left over")
    grp = groups[0]

    counts, gcounts = {}, {}
    for _f, _c, model in flat:
        counts[model[len(LIB) + 2:]] = counts.get(model[len(LIB) + 2:], 0) + 1
    for _f, _c, model in grp:
        gcounts[model[len(LIB) + 2:]] = gcounts.get(model[len(LIB) + 2:], 0) + 1
    clk_counts = {}
    for full, _c, model in flat:
        if full.startswith("XG0."):
            clk_counts[model[len(LIB) + 2:]] = clk_counts.get(model[len(LIB) + 2:], 0) + 1
    for n in sorted(counts):
        print(f"atop_dig_schematic_{n} = {counts[n]}")
    for n in sorted(clk_counts):
        print(f"atop_dig_schematic_clkgen_{n} = {clk_counts[n]}")

    os.makedirs(BUILD, exist_ok=True)

    # ---- structural Verilog of one group
    def vinst(inst, conn, model):
        ports = std[model][0]
        pm = dict(zip(ports, conn))
        if (pm["VDD"], pm["VNW"], pm["VPW"], pm["VSS"]) != ("dvdd", "dvdd", "dvss", "dvss"):
            raise SystemExit(f"{inst}: supplies {pm}")
        sig = ", ".join(f".{p}({pm[p]})" for p in ports if p not in ("VDD", "VNW", "VPW", "VSS"))
        return f"  (* keep *) {model} {inst} ({sig});\n"

    wires = sorted({n for _i, c, _m in grp for n in c} - set(GRP_PORTS) - {"dvdd", "dvss"})
    with open(os.path.join(BUILD, "atop_dig_grp.v"), "w") as fo:
        fo.write("// GENERATED by atop_dig/gen_netlist.py from Analog_top/analog_top.spice -- do not edit.\n"
                 "// One group: shift-register flop XF, clock generator XG_*, cell latch XFF.\n"
                 "module atop_dig_grp (\n  input tin, input clk, input d,\n"
                 "  output t, output q, output s2, output s0, output s1\n);\n")
        fo.write("  wire " + ", ".join(wires) + ";\n")
        for inst, conn, model in grp:
            fo.write(vinst(inst, conn, model))
        fo.write("endmodule\n")
    with open(os.path.join(BUILD, "atop_dig.v"), "w") as fo:
        fo.write("// GENERATED by atop_dig/gen_netlist.py -- the four groups (assembled by wrap.py).\n"
                 "module atop_dig (\n  input acq, input clk,\n"
                 "  input d0, input d1, input d2, input d3,\n"
                 "  output q0, output q1, output q2, output q3,\n"
                 "  output s2_0, output s2_1, output s2_2, output s2_3,\n"
                 "  output s0_0, output s0_1, output s0_2, output s0_3,\n"
                 "  output s1_0, output s1_1, output s1_2, output s1_3\n);\n"
                 "  wire t0, t1, t2, t3;\n")
        for k in range(NG):
            fo.write(f"  atop_dig_grp g{k} (.tin({'t%d' % (k - 1) if k else 'acq'}), .t(t{k}), .clk(clk), "
                     f".d(d{k}), .q(q{k}), .s2(s2_{k}), .s0(s0_{k}), .s1(s1_{k}));\n")
        fo.write("endmodule\n")

    # ---- flat transistor-level LVS reference
    nmos = 0
    with open(os.path.join(BUILD, "atop_dig_lvs.spice"), "w") as fo:
        fo.write("* Flat LVS reference of atop_dig (analog_layout/atop_dig).\n"
                 "* GENERATED by gen_netlist.py from Analog_top/analog_top.spice (sample_seq + 4 x latch)\n"
                 "* and the library's cell SPICE -- do not edit. Bulks: VNW = dvdd, VPW = dvss.\n"
                 "* avss is the guard ring around the DNWELL island (no device on it).\n"
                 f".subckt atop_dig {' '.join(PORTS)}\n")
        for full, conn, model in flat:
            sports, sdev = std[model]
            pm = dict(zip(sports, conn))
            base = full.replace(".", "_")
            for dn, dnets, dmodel, par in sdev:
                nets = [pm[n] if n in pm else f"{base}_{n.replace('#', '')}" for n in dnets]
                p = {a.lower(): b for a, b in par.items()}
                fo.write(f"{base}_{dn.lstrip('X_')} {' '.join(nets)} {dmodel}{MODEL_SUFFIX} "
                         f"L={p['l']} W={p['w']} nf=1\n")
                nmos += 1
        fo.write(".ends atop_dig\n")
    print(f"atop_dig_ref_mos = {nmos}")
    print(f"atop_dig_ref_model_suffix = {MODEL_SUFFIX or 'none'}")

    json.dump(dict(total=counts, group=gcounts, clkgen=clk_counts,
                   group_instances=[[i, m] for i, _c, m in grp]),
              open(os.path.join(BUILD, "cells.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
