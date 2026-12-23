#!/usr/bin/env python3
"""LVS reference of the analog macro `wsa_analog_top`, built from the schematic.

    python3 Analog_top/make_lvs_ref.py            # build/wsa_analog_top_lvs.spice + check lines

Run in the container from mixed_signal/analog_layout (run_layout.sh).

Sources, read at run time (nothing is copied or typed in):

    mixed_signal/Analog_top/analog_top.spice   the schematic netlist: top-level
        connectivity (subckt analog_top), atop_cell, and every block down to
        transistors. The 0 V ammeters VM* are shorts.
    <block>/build/<cell>_lvs.spice              each block layout's own LVS
        reference: the schematic's devices plus that layout's dummy devices,
        in the names the PDK LVS deck extracts.
    gf180mcu_as_sc_mcu7t3v3.spice               the frozen library's cells, to
        expand the standard cells of sample_seq, latch and ic_source.

What it does:

 1. flattens analog_top to devices (standard cells expanded), VM* shorted;
 2. cuts the devices into the block layouts that are instanced in the macro
    (4 x atop_sw, 4 x comparator_sk, atop_dig = sample_seq + the four latches
    moved out of atop_cell, bias_gen_s, midref = midref_div + midref_buf,
    vrlo_ref, ic_source, ramp_simple) and checks that no device is left over;
 3. CHECKS every block: its reference, less the devices whose terminals mark
    them a dummy (MOS with drain = source or gate = bulk, resistor with both
    ends on one net), must be the same circuit as the schematic's devices of
    that block, with the ports tied (KLayout's netlist comparer, devices
    combined; 5 nm or 0.05 % on L / W, which is the layout grid on a
    22.3607 um MIM side and on a 10.7324 um resistor strip). One line per block instance; a size that differs
    inside the tolerance is listed;
 4. writes the flat reference: every block reference line verbatim, its
    ports renamed to the macro's nets, its internal nets prefixed with the
    instance name;
 5. checks that every port and every net of subckt analog_top is in it.

No device, net or size is edited here. `OVERRIDES` is the list of the
exceptions this script applies, printed with their reason; it is empty.
The macro's planned test-access pins (PLANNED) have no circuit: they are
added to the reference as ports with nothing on them, so that the deck's
port check demands their labelled stubs; that is printed too.
"""

import os
import re
import sys

import klayout.db as db

HERE = os.path.dirname(os.path.abspath(__file__))
AL = os.path.dirname(HERE)
MS = os.path.dirname(AL)
TOP_SPICE = os.path.join(MS, "Analog_top", "analog_top.spice")
LIB = "gf180mcu_as_sc_mcu7t3v3"
STD_SPICE = [f"/foss/pdk_libs/gf180mcuD/libs.ref/{LIB}/spice/{LIB}.spice",
             f"/foss/pdks/gf180mcuD/libs.ref/{LIB}/spice/{LIB}.spice"]
NAME = "wsa_analog_top"
OUT = os.path.join(HERE, "build", NAME + "_lvs.spice")

#- block layout -> its own LVS reference
REFS = {
    "comparator_sk": os.path.join(AL, "misc", "build", "comparator_sk.spice"),
    "atop_sw": os.path.join(AL, "atop_sw", "build", "atop_sw_lvs.spice"),
    "atop_dig": os.path.join(AL, "atop_dig", "build", "atop_dig_lvs.spice"),
    "bias_gen_s": os.path.join(AL, "bias_gen_s", "build", "bias_gen_s_lvs.spice"),
    "midref": os.path.join(AL, "midrail_ref", "build", "midref_lvs.spice"),
    "vrlo_ref": os.path.join(AL, "vrlo_ref", "build", "vrlo_ref_lvs.spice"),
    "ic_source": os.path.join(AL, "ic_source", "build", "ic_source_lvs.spice"),
    "ramp_simple": os.path.join(AL, "ramp_simple", "build", "ramp_simple_lvs.spice"),
}
#- macro pins that have no circuit (test access, not designed)
PLANNED = ["ext_ramp", "amon", "cmp_out", "ramp_sel", "amon_sel0", "amon_sel1",
           "cmp_sa_en"]
#- (what, reason): exceptions applied to a device, net or size. None.
OVERRIDES = []

MOS = ("nfet_03v3", "pfet_03v3")
RES = ("ppolyf_u", "ppolyf_u_3k")
CAP_SCH = "cap_mim_2f0_m4m5_noshield"
CAP_REF = "cap_mim_2f0fF"
TOL_UM = 0.005


def um(v):
    """'12u' / '0.500u' / '4.423u' -> um."""
    v = v.strip().strip("'")
    m = re.fullmatch(r"([0-9.eE+-]+)(u?)", v)
    if not m:
        raise SystemExit(f"FAIL: cannot read the size {v!r}")
    return float(m.group(1)) * (1.0 if m.group(2) else 1e6)


def read_subckts(path):
    """{name: (ports, [(inst, [nets], model, {param: text})])}.  '+' lines
    joined; a quoted expression is one token."""
    lines = []
    for raw in open(path):
        s = raw.rstrip("\n")
        if s.startswith("+") and lines:
            lines[-1] += " " + s[1:]
        else:
            lines.append(s)
    out, cur = {}, None
    for s in lines:
        t = re.findall(r"[^\s=]+\s*=\s*'[^']*'|[^\s=]+=\S+|\S+", s)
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
            par = {}
            for x in t[1:]:
                if "=" in x:
                    a, b = x.split("=", 1)
                    par[a.strip().lower()] = b.strip()
            if t[0][0] in "Vv":
                out[cur][1].append((t[0], pos[:2], "__vsource__", {"v": pos[2]}))
            else:
                out[cur][1].append((t[0], pos[:-1], pos[-1], par))
    return out


class Short:
    def __init__(self):
        self.p = {}

    def find(self, a):
        while self.p.get(a, a) != a:
            a = self.p[a]
        return a

    def join(self, keep, drop):
        self.p[self.find(drop)] = self.find(keep)


def device(path, model, nets, par):
    """One device record from a schematic or reference line."""
    ml = model.lower()
    if ml in MOS:
        m = int(par.get("m", "1"))
        return dict(path=path, kind="mos", model=ml, nets=nets[:4],
                    L=um(par["l"]), W=um(par["w"]) * m)
    if ml in RES:
        return dict(path=path, kind="res", model=ml, nets=nets[:3],
                    L=um(par["r_length"]), W=um(par["r_width"]))
    if ml in (CAP_SCH, CAP_REF.lower()):
        w = um(par.get("c_width", par.get("w")))
        ln = um(par.get("c_length", par.get("l")))
        return dict(path=path, kind="cap", model=CAP_REF, nets=nets[:2], L=ln, W=w,
                    m=int(par.get("m", "1")))
    raise SystemExit(f"FAIL: {path}: unexpected device model {model}")


def flatten(subs, std, name, prefix, netmap, short, out):
    for inst, nets, model, par in subs[name][1]:
        full = prefix + inst
        conn = [netmap.get(n, prefix + n) for n in nets]
        if model == "__vsource__":
            if float(par["v"]) != 0.0:
                raise SystemExit(f"FAIL: {full}: a source that is not a 0 V ammeter")
            short.join(conn[0], conn[1])
        elif model in subs:
            ports = subs[model][0]
            if len(ports) != len(conn):
                raise SystemExit(f"FAIL: {full}: {len(conn)} nets, {model} has {len(ports)} ports")
            flatten(subs, std, model, full + ".", dict(zip(ports, conn)), short, out)
        elif model in std:
            ports = std[model][0]
            if len(ports) != len(conn):
                raise SystemExit(f"FAIL: {full}: {len(conn)} nets, {model} has {len(ports)} ports")
            flatten(std, {}, model, full + ".", dict(zip(ports, conn)), short, out)
        else:
            d = device(full, model, conn, par)
            if d["kind"] == "cap" and d["m"] > 1:
                for i in range(d["m"]):
                    out.append(dict(d, path=f"{full}[{i}]", m=1))
            else:
                out.append(d)


def read_ref(path, cell):
    subs = read_subckts(path)
    if cell not in subs:
        raise SystemExit(f"FAIL: no .subckt {cell} in {path}")
    ports, body = subs[cell]
    devs = []
    for inst, nets, model, par in body:
        d = device(inst, model, nets, par)
        d["line"] = (inst, nets, model, par)
        devs.append(d)
    return ports, devs


def is_dummy(d):
    n = d["nets"]
    if d["kind"] == "mos":
        return n[0] == n[2] or n[1] == n[3]
    if d["kind"] == "res":
        return n[0] == n[1]
    return False


def netlist(name, pins, devs):
    """KLayout netlist of one circuit; pins = [(pin name, net name)]."""
    nl = db.Netlist()
    c = db.Circuit()
    c.name = name
    nl.add(c)
    cls, nets = {}, {}

    def net(n):
        if n not in nets:
            nets[n] = c.create_net(n)
        return nets[n]

    def klass(d):
        if d["model"] not in cls:
            k = {"mos": db.DeviceClassMOS4Transistor, "res": db.DeviceClassResistorWithBulk,
                 "cap": db.DeviceClassCapacitor}[d["kind"]]()
            k.name = d["model"]
            nl.add(k)
            cls[d["model"]] = k
        return cls[d["model"]]

    for pn, nn in pins:
        c.connect_pin(c.create_pin(pn), net(nn))
    for d in devs:
        dev = c.create_device(klass(d), d["path"])
        if d["kind"] == "mos":
            for t, n in zip(("D", "G", "S", "B"), d["nets"]):
                dev.connect_terminal(t, net(n))
            dev.set_parameter("L", d["L"])
            dev.set_parameter("W", d["W"])
        elif d["kind"] == "res":
            for t, n in zip(("A", "B", "W"), d["nets"]):
                dev.connect_terminal(t, net(n))
            dev.set_parameter("L", d["L"])
            dev.set_parameter("W", d["W"])
            dev.set_parameter("R", d["L"] / d["W"])
        else:
            for t, n in zip(("A", "B"), d["nets"]):
                dev.connect_terminal(t, net(n))
            dev.set_parameter("A", d["L"] * d["W"])
            dev.set_parameter("P", 2 * (d["L"] + d["W"]))
            dev.set_parameter("C", d["L"] * d["W"])
    return nl, c, nets


def tolerant(nl):
    for k in nl.each_device_class():
        eq = None
        for p in k.parameter_definitions():
            if p.name in ("L", "W"):
                e = db.EqualDeviceParameters(p.id(), TOL_UM, 0.0005)
            elif p.name in ("R", "A", "P", "C"):
                e = db.EqualDeviceParameters(p.id(), 0.0, 0.002)
            else:
                e = db.EqualDeviceParameters.ignore(p.id())
            eq = e if eq is None else eq + e
        k.equal_parameters = eq


def sizes(devs):
    """Sorted multiset of (model, L, total W or count) for the size listing."""
    acc = {}
    for d in devs:
        if d["kind"] == "mos":
            k = (d["model"], round(d["L"], 4))
            acc[k] = acc.get(k, 0.0) + d["W"]
        else:
            k = (d["model"], round(d["L"], 4), round(d["W"], 4))
            acc[k] = acc.get(k, 0) + 1
    return acc


def check_block(tag, sch_devs, pins_top, ref_ports, ref_devs):
    """Schematic devices of one block against its reference less dummies."""
    dummies = [d for d in ref_devs if is_dummy(d)]
    real = [d for d in ref_devs if not is_dummy(d)]
    a, ca, na = netlist(tag, [(p, pins_top[p]) for p in ref_ports], sch_devs)
    b, cb, nb = netlist(tag, [(p, p) for p in ref_ports], real)
    tolerant(a)
    tolerant(b)
    a.combine_devices()
    b.combine_devices()
    cmp_ = db.NetlistComparer()
    for p in ref_ports:
        if pins_top[p] in na and p in nb:
            cmp_.same_nets(ca, cb, na[pins_top[p]], nb[p])
    same = cmp_.compare(a, b)
    #- sizes that differ but pass inside the tolerance
    sa, sb = sizes(sch_devs), sizes(real)
    diff = []
    for k in sorted(set(sa) | set(sb), key=str):
        if k not in sa or k not in sb or abs(sa[k] - sb.get(k, 0)) > 1e-9:
            diff.append(f"{'/'.join(str(x) for x in k)}: schematic {sa.get(k, 0):g} "
                        f"reference {sb.get(k, 0):g}")
    kinds = {}
    for d in dummies:
        kinds[d["kind"]] = kinds.get(d["kind"], 0) + 1
    print(f"REPORT: reference {tag}: {'same circuit' if same else 'DIFFERENT'}; "
          f"schematic {len(sch_devs)} devices, reference {len(real)} + "
          f"{len(dummies)} dummies ({', '.join(f'{v} {k}' for k, v in sorted(kinds.items())) or 'none'})")
    for line in diff:
        print(f"REPORT: reference {tag}: size inside {TOL_UM * 1000:.0f} nm: {line}")
    return same, len(dummies), len(diff)


def main():
    subs = read_subckts(TOP_SPICE)
    std_path = next((p for p in STD_SPICE if os.path.exists(p)), None)
    if std_path is None:
        raise SystemExit("FAIL: library SPICE not found (make pdk)")
    std = read_subckts(std_path)
    for need in ("analog_top", "atop_cell"):
        if need not in subs:
            raise SystemExit(f"FAIL: no .subckt {need} in {TOP_SPICE}")
    top_ports = subs["analog_top"][0]
    short = Short()
    flat = []
    flatten(subs, std, "analog_top", "", {p: p for p in top_ports}, short, flat)
    for d in flat:
        d["nets"] = [short.find(n) for n in d["nets"]]
    #- macro net names: the cell's own nets get the cell index as a suffix
    cells = sorted(i[0] for i in subs["analog_top"][1] if i[2] == "atop_cell")
    if cells != [f"XC{k}" for k in range(4)]:
        raise SystemExit(f"FAIL: atop_cell instances are {cells}")

    def top_name(n):
        m = re.fullmatch(r"XC(\d)\.(bot|dout)", n)
        return f"{m.group(2)}_{m.group(1)}" if m else n

    for d in flat:
        d["nets"] = [top_name(n) for n in d["nets"]]
    shorted = sorted(n for n in short.p if short.find(n) != n)
    print(f"REPORT: ammeters shorted: {', '.join(f'{n} = {short.find(n)}' for n in shorted)}")

    #- the block instances of the layout: tag -> (cell, device filter, ports -> macro nets)
    inst = {i[0]: i for i in subs["analog_top"][1]}

    def bound(iname, sub=None):
        i = inst[iname]
        return dict(zip(subs[sub or i[2]][0], [top_name(short.find(n)) for n in i[1]]))

    blocks = []
    for k in range(4):
        cm = bound(f"XC{k}")
        blocks.append((f"sw{k}", "atop_sw",
                       lambda p, k=k: p.startswith(f"XC{k}.") and not p.startswith(
                           (f"XC{k}.XCMP.", f"XC{k}.XFF.")),
                       {"vfe": cm["vfe"], "vramp": cm["vramp"], "s0": cm["s0"], "s1": cm["s1"],
                        "s2": cm["s2"], "vref": cm["vref"], "bot": f"bot_{k}",
                        "vdd": cm["vdd"], "vss": cm["vss"]}))
        cmpi = next(i for i in subs["atop_cell"][1] if i[0] == "XCMP")
        loc = dict(zip(subs[cmpi[2]][0], cmpi[1]))
        cell_net = lambda n, k=k, cm=cm: cm.get(n, top_name(f"XC{k}.{n}"))
        blocks.append((f"cmp{k}", "comparator_sk", lambda p, k=k: p.startswith(f"XC{k}.XCMP."),
                       {p: cell_net(n) for p, n in loc.items()}))
    seq = bound("XSEQ")
    dig = {"acq": seq["acq"], "clk": seq["clk"], "dvdd": seq["vdd"], "dvss": seq["vss"],
           "avss": "avss"}
    for k in range(4):
        cm = bound(f"XC{k}")
        dig.update({f"d{k}": f"dout_{k}", f"q{k}": cm["q"]})
        for s in ("s0", "s1", "s2"):
            dig[f"{s}_{k}"] = seq[f"{s}_{k}"]
            if seq[f"{s}_{k}"] != cm[s]:
                raise SystemExit(f"FAIL: cell {k} {s} is {cm[s]}, the sequencer's is {seq[s + '_' + str(k)]}")
        if cm["clk"] != seq["clk"] or cm["dvdd"] != seq["vdd"] or cm["dvss"] != seq["vss"]:
            raise SystemExit(f"FAIL: cell {k}: the latch is not on the sequencer's clock / supply")
    blocks.append(("dig", "atop_dig",
                   lambda p: p.startswith("XSEQ.") or re.match(r"XC\d\.XFF\.", p) is not None, dig))
    blocks.append(("bias", "bias_gen_s", lambda p: p.startswith("XBG."), bound("XBG")))
    div, buf = bound("XDIV"), bound("XVREF")
    if div["vin"] != buf["vin"] or div["vdd"] != buf["vdd"] or div["vss"] != buf["vss"]:
        raise SystemExit("FAIL: midref_div and midref_buf do not share vin / vdd / vss")
    blocks.append(("midref", "midref", lambda p: p.startswith(("XDIV.", "XVREF.")),
                   {"out": buf["out"], "ib": buf["ib"], "vdd": buf["vdd"], "vss": buf["vss"]}))
    blocks.append(("vrlo", "vrlo_ref", lambda p: p.startswith("XVRLO."), bound("XVRLO")))
    blocks.append(("ic", "ic_source", lambda p: p.startswith("XIC."), bound("XIC")))
    blocks.append(("ramp", "ramp_simple", lambda p: p.startswith("XRAMP."), bound("XRAMP")))

    used = set()
    bad = 0
    n_dummy = n_size = 0
    lines = []
    ref_nets = set()
    n_ref_dev = 0
    for tag, cell, pick, pins in blocks:
        mine = [d for d in flat if pick(d["path"])]
        for d in mine:
            if id(d) in used:
                raise SystemExit(f"FAIL: {d['path']} belongs to two blocks")
            used.add(id(d))
        ports, ref = read_ref(REFS[cell], cell)
        miss = [p for p in ports if p not in pins]
        if miss:
            raise SystemExit(f"FAIL: {tag}: reference ports {miss} have no macro net")
        same, nd, ns = check_block(tag, mine, pins, ports, ref)
        bad += 0 if same else 1
        n_dummy += nd
        n_size += ns
        for d in ref:
            name, nets, model, par = d["line"]
            new = [pins[n] if n in pins else f"{tag}.{n}" for n in nets]
            ref_nets.update(new)
            body = " ".join(f"{k.upper() if k in ('l', 'w') else k}={v}" for k, v in par.items())
            first = name[0] if name[0] in "XC" else "X"
            lines.append(f"{first}{tag}_{name[1:]} {' '.join(new)} {model} {body}")
            n_ref_dev += 1
    left = [d["path"] for d in flat if id(d) not in used]
    print(f"{NAME}_ref_blocks = {len(blocks)}")
    print(f"{NAME}_ref_blocks_different = {bad}")
    print(f"{NAME}_ref_schematic_devices = {len(flat)}")
    print(f"{NAME}_ref_schematic_devices_unplaced = {len(left)}")
    if left:
        print(f"REPORT: schematic devices in no block: {', '.join(left[:8])}")
    print(f"{NAME}_ref_devices = {n_ref_dev}")
    print(f"{NAME}_ref_dummies = {n_dummy}")
    print(f"{NAME}_ref_size_notes = {n_size}")

    #- every port and net of subckt analog_top is in the reference
    top_nets = set()
    for _i, nets, model, _p in subs["analog_top"][1]:
        top_nets.update(top_name(short.find(n)) for n in nets)
    top_nets.discard("0")
    #- vmid is inside the midref layout (its `vin`)
    inside = {"vmid": "midref.vin"}
    missing = sorted(n for n in top_nets if n not in ref_nets and inside.get(n) not in ref_nets)
    ports_missing = sorted(p for p in top_ports if p not in ref_nets)
    print(f"{NAME}_ref_top_nets = {len(top_nets)}")
    print(f"{NAME}_ref_top_nets_missing = {len(missing) + len(ports_missing)}")
    if missing or ports_missing:
        print(f"REPORT: nets of analog_top not in the reference: {missing + ports_missing}")
    for n, m in inside.items():
        if n in top_nets:
            print(f"REPORT: net {n} of analog_top is inside a block layout: {m}")

    print(f"{NAME}_ref_overrides = {len(OVERRIDES)}")
    for what, why in OVERRIDES:
        print(f"REPORT: override: {what}: {why}")
    print(f"{NAME}_ref_planned_ports = {len(PLANNED)}")
    print(f"REPORT: planned pins added to the reference as ports with no device: "
          f"{' '.join(PLANNED)}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write(f"* LVS reference of {NAME} (mixed_signal/analog_layout/Analog_top).\n"
                "* GENERATED by make_lvs_ref.py from mixed_signal/Analog_top/analog_top.spice\n"
                "* (top-level nets) and each block layout's own LVS reference (devices and\n"
                "* dummies, verbatim). Do not edit.\n"
                f".subckt {NAME} {' '.join(top_ports + PLANNED)}\n")
        for ln in lines:
            f.write(ln + "\n")
        f.write(f".ends {NAME}\n")
    print(f"Reference: {OUT}")
    if bad or left or missing or ports_missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
