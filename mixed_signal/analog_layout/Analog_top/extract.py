#!/usr/bin/env python3
"""Parasitic extraction of the analog macro wsa_analog_top (Magic C, flat).

    Analog_top/run_extract.sh [all | flat | magic | emit | smoke | kpex | rc]

Method (the block layouts' method, applied to the whole macro):

  flat   build/extract/wsa_analog_top_flat.gds: the labelled macro flattened
         with KLayout, keeping only the labels of the top cell (the 19 pins
         and the 31 internal nets). Labels inside the blocks are dropped: four
         comparators carry the same label names and a flat extractor would
         join them by name.
  magic  the PDK's Magic extraction of that one flat cell (coupling
         capacitance; the raw .ext is parsed, not ext2spice's output).
  emit   - every extracted device and net is paired with the LVS reference
           build/wsa_analog_top_lvs.spice by KLayout's netlist comparer
           (parallel fingers merged on both sides, series resistors not);
           the labelled nets are tied by name. Block-internal nets get the
           reference's names from that pairing.
         - build/analog_top_pex.spice: the layout's devices (dummies kept,
           drawn S/D area and perimeter, standard cells as their
           transistors) + the extracted capacitors.
         - the checks and tables (census, ports, critical nets, couplings).
  smoke  ngspice: the macro bench with the extracted netlist, 1 us transient.
  kpex   KLayout LVSDB + kpex 2.5D as a cross-check of the totals.
  rc     Magic extresist on the flat cell: which nets it splits (report).

Scalar lines `name = value` and `REPORT:` lines go to stdout; the wrapper
writes them to build/extract.txt.
"""

import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
AL = os.path.dirname(HERE)
MS = os.path.dirname(AL)
BUILD = os.path.join(HERE, "build")
DATA = os.path.join(HERE, "data")
WORK = os.path.join(BUILD, "extract")
NAME = "wsa_analog_top"
GDS = os.path.join(BUILD, "gds", NAME + ".gds")
GDS_LAB = os.path.join(BUILD, "gds", NAME + "_labelled.gds")
GDS_FLAT = os.path.join(WORK, NAME + "_flat.gds")
REF = os.path.join(BUILD, NAME + "_lvs.spice")
MAGICRC = "/foss/pdks/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"
MAGDIR = os.path.join(WORK, "magic")
EXT = os.path.join(MAGDIR, NAME + ".ext")
PEX = os.path.join(BUILD, "analog_top_pex.spice")
PEX_RC = os.path.join(BUILD, "analog_top_pex_rc.spice")
PROBES = os.path.join(BUILD, "analog_top_pex_probes.csv")
CAPS_CSV = os.path.join(DATA, "pex_caps.csv")
SUMMARY = os.path.join(DATA, "pex_summary.json")
TB = os.path.join(MS, "Analog_top", "tb_analog_top.spice")
TB_MEAS = os.path.join(MS, "Analog_top", "tb_measure.inc")

PORTS = "vin ramp_rst cnt_clk acq q0 q1 q2 q3 avdd avss dvdd dvss".split()
STUBS = "ext_ramp amon cmp_out ramp_sel amon_sel0 amon_sel1 cmp_sa_en".split()
SUPPLIES = ("avdd", "avss", "dvdd", "dvss")
GND = "avss"

#- pruning: a coupling capacitor below PRUNE_F between two nets is replaced by
#- one capacitor of the same value from each net to avss (the total C of both
#- nets is kept, the coupling path is lost). Couplings of the nets in KEEP
#- are kept down to KEEP_F.
PRUNE_F = 20e-18
KEEP_F = 1e-18


def P(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------ flat view
def step_flat():
    import klayout.db as kdb
    src = GDS_LAB if os.path.exists(GDS_LAB) else GDS
    ly = kdb.Layout()
    ly.read(src)
    top = ly.cell(NAME)
    #- labels: only those of the top cell stay
    n_top = n_drop = 0
    for c in ly.each_cell():
        for li in ly.layer_indexes():
            sh = c.shapes(li)
            texts = [s for s in sh.each() if s.is_text()]
            if c.cell_index() == top.cell_index():
                n_top += len(texts)
                continue
            for s in texts:
                sh.erase(s)
                n_drop += 1
    n_cells = ly.cells()
    top.flatten(True)
    ly.cleanup()
    opt = kdb.SaveLayoutOptions()
    opt.select_cell(top.cell_index())
    ly.write(GDS_FLAT, opt)
    sha = hashlib.sha256(open(GDS, "rb").read()).hexdigest()[:16]
    P(f"pex_gds_sha256 = {sha}")
    P(f"pex_flat_source = {os.path.relpath(src, HERE)}")
    P(f"pex_flat_cells_in = {n_cells}")
    P(f"pex_flat_top_labels_kept = {n_top}")
    P(f"pex_flat_block_labels_dropped = {n_drop}")
    b = top.dbbox()
    P(f"pex_flat_bbox_um = {b.width():.3f} x {b.height():.3f}")


# ------------------------------------------------------------------ Magic
def run_magic(tcl, log):
    t0 = time.time()
    r = subprocess.run(["magic", "-dnull", "-noconsole", "-rcfile", MAGICRC],
                       input=tcl, cwd=MAGDIR, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    open(os.path.join(MAGDIR, log), "w").write(r.stdout)
    return r, time.time() - t0


def step_magic():
    if not os.path.exists(GDS_FLAT):
        raise SystemExit("FAIL: no flat view; run step flat")
    shutil.rmtree(MAGDIR, ignore_errors=True)
    os.makedirs(MAGDIR)
    tcl = f"""gds read {GDS_FLAT}
load {NAME}
select top cell
extract do local
extract all
quit -noprompt
"""
    r, dt = run_magic(tcl, "magic.log")
    if r.returncode != 0 or not os.path.exists(EXT):
        raise SystemExit(f"FAIL: Magic extraction (rc={r.returncode}):\n{r.stdout[-1500:]}")
    v = subprocess.run(["magic", "--version"], text=True, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT).stdout.strip().splitlines()
    P(f"pex_magic_version = {v[-1].strip() if v else 'unknown'}")
    P(f"pex_magic_seconds = {dt:.0f}")
    P(f"pex_magic_ext_bytes = {os.path.getsize(EXT)}")
    warn = sum(1 for ln in r.stdout.splitlines() if "warning" in ln.lower())
    err = sum(1 for ln in r.stdout.splitlines() if "error" in ln.lower())
    P(f"pex_magic_log_warning_lines = {warn}")
    P(f"pex_magic_log_error_lines = {err}")


def q(s):
    return s.strip('"')


def parse_ext(path):
    """Raw Magic .ext of the flat cell: devices, node C, coupling C."""
    scale = 5e-9
    cscale = 1.0
    devs, other = [], defaultdict(int)
    node_c, coup = {}, defaultdict(float)
    uf = {}

    def find(x):
        while uf.get(x, x) != x:
            uf[x] = uf.get(uf[x], uf[x])
            x = uf[x]
        return x

    sub = None
    style = "?"
    for raw in open(path):
        t = raw.split()
        if not t:
            continue
        k = t[0]
        if k == "scale":
            cscale = float(t[2])
            scale = float(t[3]) * 1e-8
        elif k == "style":
            style = t[1]
        elif k == "substrate":
            sub = q(t[1])
            node_c.setdefault(sub, 0.0)
        elif k == "node":
            node_c[q(t[1])] = float(t[3]) * cscale * 1e-18
        elif k == "equiv":
            a, b = find(q(t[1])), find(q(t[2]))
            if a != b:
                uf[b] = a
        elif k == "cap":
            a, b = q(t[1]), q(t[2])
            coup[(a, b)] += float(t[3]) * cscale * 1e-18
        elif k == "device":
            kind, model = t[1], t[2].lower()
            i = 7
            par = {}
            while i < len(t) and not t[i].startswith('"'):
                if "=" in t[i]:
                    a, b = t[i].split("=", 1)
                    par[a] = float(b)
                i += 1
            rest = t[i:]
            if kind not in ("msubckt", "rsubckt", "csubckt"):
                other[f"{kind} {model}"] += 1
                continue
            sb, gate = q(rest[0]), q(rest[1])
            terms = []
            j = 4
            while j + 2 < len(rest) + 1 and j < len(rest):
                nm = q(rest[j])
                ap = rest[j + 2] if j + 2 < len(rest) else "0"
                if "," in ap:
                    ar, pe = (float(x) for x in ap.split(",")[:2])
                else:
                    ar = pe = 0.0
                terms.append((nm, ar * scale * scale, pe * scale))
                j += 3
            devs.append(dict(kind=kind[0], model=model, l=par.get("l", 0.0) * scale,
                             w=par.get("w", 0.0) * scale, sub=sb, gate=gate, terms=terms,
                             x=float(t[3]) * scale * 1e6, y=float(t[4]) * scale * 1e6))
    return dict(devs=devs, node_c=node_c, coup=coup, find=find, sub=sub, other=other,
                style=style, scale=scale)


# ------------------------------------------------------------------ reference
SI = {"a": 1e-18, "f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3}


def si(tok):
    m = re.fullmatch(r"([-+0-9.eE]+)(meg|[afpnumk])?", tok.strip().lower())
    if not m:
        raise ValueError(f"not a number: {tok}")
    return float(m.group(1)) * (1e6 if m.group(2) == "meg" else SI.get(m.group(2) or "", 1.0))


def parse_ref(path):
    """The flat LVS reference: MOS (d g s b), resistors (a b bulk), MIMs (top bottom)."""
    devs, ports = [], []
    for raw in open(path):
        t = raw.split()
        if not t or t[0].startswith("*"):
            continue
        if t[0].lower() == ".subckt":
            ports = [x.lower() for x in t[2:]]
            continue
        if t[0].startswith("."):
            continue
        par = {k.lower(): v for k, v in (x.split("=", 1) for x in t if "=" in x)}
        pos = [x for x in t[1:] if "=" not in x]
        model = pos[-1].lower()
        nets = pos[:-1]
        if model in ("nfet_03v3", "pfet_03v3"):
            d, g, s, b = nets
            nf = int(float(par.get("nf", "1")))
            m = int(float(par.get("m", "1")))
            devs.append(dict(kind="m", model=model, name=t[0], d=d, g=g, s=s, b=b,
                             l=si(par["l"]), w=si(par["w"]) * m, n=nf * m,
                             wi=si(par["w"]), nfi=nf))
        elif model.startswith("ppolyf"):
            a, b, bulk = nets
            m = int(float(par.get("m", "1")))
            devs.append(dict(kind="r", model=model, name=t[0], a=a, b=b, bulk=bulk,
                             l=si(par["r_length"]), w=si(par["r_width"]), n=m))
        elif model.startswith("cap_mim"):
            a, b = nets
            m = int(float(par.get("m", "1")))
            devs.append(dict(kind="c", model=model, name=t[0], a=a, b=b,
                             l=si(par["l"]), w=si(par["w"]), n=m))
        else:
            raise SystemExit(f"FAIL: reference device of unknown model: {raw.strip()[:120]}")
    return ports, devs


#- Magic's device names -> the reference's (LVS) names. The Magic tech file
#- extracts the 3 kohm/sq strip (ppolyf_u under the RES_MK + the high-R
#- implant) under the name ppolyf_u_1k; the layout is LVS-clean as
#- ppolyf_u_3k with the KLayout deck, and that is the model written.
MAGIC_MODEL = {"ppolyf_u_1k": "ppolyf_u_3k", "cap_mim_2f0_m4m5_noshield": "cap_mim_2f0ff",
               "nfet_03v3_dn": "nfet_03v3", "pfet_03v3_dn": "pfet_03v3"}
NGSPICE_MODEL = {"cap_mim_2f0ff": "cap_mim_2f0_m4m5_noshield"}


def nm(x):
    return int(round(x * 1e9))


def groups_of(devs):
    """Parallel devices merged: what the comparer sees. key -> dict."""
    out = {}
    for i, d in enumerate(devs):
        if d["kind"] == "m":
            key = ("m", d["model"], nm(d["l"]), d["g"], d["b"], frozenset((d["d"], d["s"])))
        elif d["kind"] == "r":
            key = ("r", d["model"], nm(d["l"]), nm(d["w"]), d["bulk"], frozenset((d["a"], d["b"])))
        else:
            key = ("c", d["model"], frozenset((d["a"], d["b"])))
        g = out.setdefault(key, dict(kind=d["kind"], model=d["model"], members=[], val=0.0))
        g["members"].append(i)
        if d["kind"] == "m":
            g["val"] += d["w"]
        elif d["kind"] == "r":
            g["val"] += d["n"] * d["w"] / d["l"]      # conductance in squares^-1
        else:
            g["val"] += d["n"] * d["w"] * d["l"]
    return out


def build_netlist(devs, groups):
    import klayout.db as kdb
    nl = kdb.Netlist()
    c = kdb.Circuit()
    c.name = "TOP"
    nl.add(c)
    cls, nets, dev_of = {}, {}, {}

    def net(n):
        if n not in nets:
            nets[n] = c.create_net(n)
        return nets[n]

    for gi, (key, g) in enumerate(groups.items()):
        d0 = devs[g["members"][0]]
        k = g["kind"]
        cname = g["model"].upper()
        if cname not in cls:
            if k == "m":
                kc = kdb.DeviceClassMOS4Transistor()
                kc.equal_parameters = (kdb.EqualDeviceParameters(kc.PARAM_L, 0.0, 0.002)
                                       + kdb.EqualDeviceParameters(kc.PARAM_W, 0.0, 0.002))
            elif k == "r":
                kc = kdb.DeviceClassResistorWithBulk()
                kc.equal_parameters = kdb.EqualDeviceParameters(kc.PARAM_R, 0.0, 0.002)
            else:
                kc = kdb.DeviceClassCapacitor()
                kc.equal_parameters = kdb.EqualDeviceParameters(kc.PARAM_C, 0.0, 0.002)
            kc.name = cname
            nl.add(kc)
            cls[cname] = kc
        dv = c.create_device(cls[cname], f"G{gi}")
        if k == "m":
            dv.connect_terminal("S", net(d0["s"]))
            dv.connect_terminal("D", net(d0["d"]))
            dv.connect_terminal("G", net(d0["g"]))
            dv.connect_terminal("B", net(d0["b"]))
            dv.set_parameter("L", d0["l"] * 1e6)
            dv.set_parameter("W", g["val"] * 1e6)
        elif k == "r":
            dv.connect_terminal("A", net(d0["a"]))
            dv.connect_terminal("B", net(d0["b"]))
            dv.connect_terminal("W", net(d0["bulk"]))
            dv.set_parameter("R", 1.0 / g["val"])
        else:
            dv.connect_terminal("A", net(d0["a"]))
            dv.connect_terminal("B", net(d0["b"]))
            dv.set_parameter("C", g["val"] * 1e12)
        dev_of[f"G{gi}"] = key
    return nl, c, nets, dev_of


def pair_with_reference(mdevs, rdevs, ties=None):
    """KLayout's comparer on (Magic devices, reference devices).

    Returns net map Magic -> reference, group map Magic key -> reference key,
    and the counts of what did not pair."""
    import klayout.db as kdb
    mg, rg = groups_of(mdevs), groups_of(rdevs)
    nl_m, c_m, nets_m, dev_m = build_netlist(mdevs, mg)
    nl_r, c_r, nets_r, dev_r = build_netlist(rdevs, rg)
    netmap, devmap = {}, {}
    bad_n, bad_d, warn = [], [], [0]

    def ds(d, devs, table, grp):
        if d is None:
            return "-"
        g = grp[table[d.name]]
        d0 = devs[g["members"][0]]
        return (f"{d0.get('name', '')} {g['model']} x{len(g['members'])} "
                + " ".join(str(d0.get(k)) for k in ("d", "g", "s", "a", "b") if d0.get(k))
                + (f" @({d0['x']:.2f},{d0['y']:.2f})" if "x" in d0 else ""))

    class Log(kdb.GenericNetlistCompareLogger):
        def match_nets(self, a, b):
            netmap[a.name] = b.name

        def match_ambiguous_nets(self, a, b, msg):
            netmap[a.name] = b.name
            warn[0] += 1

        def net_mismatch(self, a, b, msg):
            bad_n.append((a.name if a else "-", b.name if b else "-"))

        def match_devices(self, a, b):
            devmap[dev_m[a.name]] = dev_r[b.name]

        def match_devices_with_different_parameters(self, a, b):
            bad_d.append((ds(a, mdevs, dev_m, mg) + " (parameters)", ds(b, rdevs, dev_r, rg)))

        def match_devices_with_different_device_classes(self, a, b):
            bad_d.append((ds(a, mdevs, dev_m, mg) + " (class)", ds(b, rdevs, dev_r, rg)))

        def device_mismatch(self, a, b, msg):
            bad_d.append((ds(a, mdevs, dev_m, mg), ds(b, rdevs, dev_r, rg)))

    log = Log()
    cmp = kdb.NetlistComparer(log)
    cmp.max_depth = 64
    cmp.max_branch_complexity = 4096
    tied = 0
    for n, a in nets_m.items():
        if not n.endswith("#") and n in nets_r:
            cmp.same_nets(a, nets_r[n])
            tied += 1
    for a, b in (ties or {}).items():
        if a in nets_m and b in nets_r and a.endswith("#"):
            cmp.same_nets(nets_m[a], nets_r[b])
    ok = cmp.compare(nl_m, nl_r)
    warn = warn[0]
    return dict(ok=ok, netmap=netmap, devmap=devmap, bad_nets=bad_n, bad_devs=bad_d,
                tied=tied, warn=warn, mg=mg, rg=rg,
                n_nets=(len(nets_m), len(nets_r)), n_groups=(len(mg), len(rg)))


def series_merge(mdevs, cand):
    """Resistor strips in series through a net of `cand` that carries nothing
    else become one resistor for the comparison (the reference has midref's
    divider as two resistors, the layout draws each as four strips).
    Returns the comparison device list and {inner net: chain index}."""
    on = defaultdict(list)
    for i, d in enumerate(mdevs):
        for k in ("d", "g", "s", "b", "a", "bulk"):
            if d.get(k):
                on[d[k]].append((i, k))
    chains = {i: dict(d, src=[i], inner=[]) for i, d in enumerate(mdevs) if d["kind"] == "r"}
    owner = {i: i for i in chains}
    for n in sorted(cand):
        t = on.get(n, [])
        if len(t) != 2 or any(mdevs[i]["kind"] != "r" or k not in ("a", "b") for i, k in t):
            continue
        c1, c2 = owner[t[0][0]], owner[t[1][0]]
        if c1 == c2:
            continue
        r1, r2 = chains[c1], chains[c2]
        if (r1["model"], nm(r1["w"]), r1["bulk"]) != (r2["model"], nm(r2["w"]), r2["bulk"]):
            continue
        e1 = r1["b"] if r1["a"] == n else r1["a"]
        e2 = r2["b"] if r2["a"] == n else r2["a"]
        r1.update(a=e1, b=e2, l=r1["l"] + r2["l"], src=r1["src"] + r2["src"],
                  inner=r1["inner"] + [n] + r2["inner"])
        for i in r2["src"]:
            owner[i] = c1
        del chains[c2]
    return [chains.get(i, d) for i, d in enumerate(mdevs) if d["kind"] != "r" or i in chains]


def magic_devices(e):
    """Magic's devices on canonical node names, models as the reference names them."""
    find, sub = e["find"], e["sub"]

    def cn(n):
        return find(n)

    out, body = [], {}
    for d in e["devs"]:
        model = MAGIC_MODEL.get(d["model"], d["model"])
        t = [(cn(n), a, p) for n, a, p in d["terms"]]
        if d["kind"] == "m":
            if len(t) == 1:
                t = t + [(t[0][0], 0.0, 0.0)]
            out.append(dict(kind="m", model=model, magic_model=d["model"], g=cn(d["gate"]),
                            b=cn(d["sub"]), d=t[0][0], s=t[1][0], l=d["l"], w=d["w"], n=1,
                            ap=t, x=d["x"], y=d["y"]))
        elif d["kind"] == "r":
            out.append(dict(kind="r", model=model, magic_model=d["model"], a=t[0][0], b=t[1][0],
                            bulk=cn(d["sub"]), l=d["l"], w=d["w"], n=1, x=d["x"], y=d["y"]))
            body[cn(d["gate"])] = (t[0][0], t[1][0])
        else:
            out.append(dict(kind="c", model=model, magic_model=d["model"], a=cn(d["gate"]),
                            b=t[0][0], l=d["l"], w=d["w"], n=1, x=d["x"], y=d["y"]))
    return out, body


def census(devs):
    c = defaultdict(lambda: [0, 0.0, 0.0])
    for d in devs:
        k = c[d["model"]]
        k[0] += d["n"]
        if d["kind"] == "m":
            k[1] += d["w"] * 1e6
        elif d["kind"] == "r":
            k[1] += d["n"] * d["l"] * 1e6
        else:
            k[1] += d["n"] * d["l"] * d["w"] * 1e12
        k[2] += 1
    return c


def clean(n):
    """A reference net name as it is written in the extracted netlist."""
    n = n.lower()
    m = re.fullmatch(r"sw(\d)\.top", n)
    if m:
        return f"top_{m.group(1)}"
    if n == "midref.vin":          # the divider tap inside midref: analog_top's net vmid
        return "vmid"
    return re.sub(r"[^a-z0-9_]", "_", n)


def fmt(v, unit, scale):
    return f"{v / scale:.6g}{unit}"


# ------------------------------------------------------------------ emit
CELLS = range(4)
KEEP = set(["vramp", "vref", "vin", "vrlo", "vmid"]
           + [f"{p}_{k}" for p in ("bot", "top", "dout", "s0", "s1", "s2") for k in CELLS])


def cap_table(e, netmap, body):
    """Magic's capacitances on the netlist's names.

    Returns caps {(a, b): F} with a < b, and what was moved:
      - a resistor's body node: half to each end of the strip;
      - a node with no device on it (floating metal, the planned pin stubs):
        left out, its capacitors go to avss at the other end."""
    find, sub = e["find"], find_sub(e)
    raw = defaultdict(float)
    for n, c in e["node_c"].items():
        a = find(n)
        if c > 0 and a != sub:
            raw[(a, sub)] += c
    for (a, b), c in e["coup"].items():
        a, b = find(a), find(b)
        if a != b and c > 0:
            raw[(a, b)] += c

    stats = dict(body_f=0.0, float_f=0.0, float_nodes=set(), stub_f=defaultdict(float))

    def res(n):
        """-> list of (name, weight)"""
        if n in netmap:
            return [(clean(netmap[n]), 1.0)]
        if n in body:
            return [(clean(netmap[t]), 0.5) for t in body[n] if t in netmap] or [(GND, 1.0)]
        return None

    caps = defaultdict(float)
    for (a, b), c in raw.items():
        ra, rb = res(a), res(b)
        if a in body or b in body:
            stats["body_f"] += c
        if ra is None or rb is None:
            stats["float_f"] += c
            for x in (a, b):
                if res(x) is None:
                    stats["float_nodes"].add(x)
                    if not x.endswith("#"):
                        stats["stub_f"][x] += c
            if ra is None and rb is None:
                continue
            ra = ra or [(GND, 1.0)]
            rb = rb or [(GND, 1.0)]
        for na, wa in ra:
            for nb, wb in rb:
                if na != nb:
                    caps[tuple(sorted((na, nb)))] += c * wa * wb
    return caps, stats


def find_sub(e):
    return e["find"](e["sub"])


def totals(caps):
    tot = defaultdict(float)
    part = defaultdict(dict)
    for (a, b), c in caps.items():
        tot[a] += c
        tot[b] += c
        part[a][b] = part[a].get(b, 0.0) + c
        part[b][a] = part[b].get(a, 0.0) + c
    return tot, part


def prune(caps):
    out = defaultdict(float)
    lumped = 0.0
    n_l = 0
    for (a, b), c in caps.items():
        if GND in (a, b):
            out[(a, b)] += c
            continue
        thr = KEEP_F if (a in KEEP or b in KEEP) else PRUNE_F
        if c < thr:
            lumped += c
            n_l += 1
            for x in (a, b):
                out[tuple(sorted((x, GND)))] += c
        else:
            out[(a, b)] += c
    return {k: v for k, v in out.items() if v >= 1e-19}, lumped, n_l


def emit_devices(mdevs, netmap, pr, rdevs):
    """SPICE lines of the layout's devices, named after the reference device
    each one pairs with. MOS fingers of one device (same model, L, finger W,
    nets) are one line with nf; resistors and MIMs one line per drawn unit."""
    lines, n_dev = [], defaultdict(int)
    n_fallback = [0]
    rg = pr["rg"]
    used = defaultdict(int)

    def refname(key_m):
        key_r = pr["devmap"].get(key_m)
        if key_r is None:
            return "XUNPAIRED", None
        d0 = rdevs[rg[key_r]["members"][0]]
        return "X" + re.sub(r"[^A-Za-z0-9_]", "_", d0["name"][1:]), d0

    def N(n):
        return clean(netmap[n])

    mos = defaultdict(list)
    for d in mdevs:
        if d["kind"] == "m":
            mos[(d["model"], nm(d["l"]), nm(d["w"]), d["g"], d["b"],
                 frozenset((d["d"], d["s"])))].append(d)
    for key, fs in mos.items():
        model, l_nm, w_nm, g, b, ds = key
        name, d0 = refname(("m", model, l_nm, g, b, ds))
        used[name] += 1
        if used[name] > 1:
            name = f"{name}_w{used[name]}"
        dn = fs[0]["d"]
        if d0 is not None:
            for cand in ds:
                if netmap[cand] == d0["d"]:
                    dn = cand
        sn = next((x for x in ds if x != dn), dn)
        ad = as_ = pd = ps = 0.0
        for f in fs:
            (n1, a1, p1), (n2, a2, p2) = f["ap"][0], f["ap"][1]
            if dn == sn:
                ad, pd, as_, ps = ad + a1, pd + p1, as_ + a2, ps + p2
            else:
                for n_, a_, p_ in ((n1, a1, p1), (n2, a2, p2)):
                    if n_ == dn:
                        ad, pd = ad + a_, pd + p_
                    else:
                        as_, ps = as_ + a_, ps + p_
        w = sum(f["w"] for f in fs)
        #- one instance = the reference device's own W and nf (the schematic's
        #- binning: the models have no bin above W = 100 um), the rest is m.
        #- S/D area and perimeter are per instance: the drawn total / m.
        mult = 1
        nfi = d0["nfi"] if d0 is not None else 0
        if nfi and len(fs) % nfi == 0 and nm(d0["wi"]) == nfi * w_nm:
            mult = len(fs) // nfi
        else:
            n_fallback[0] += 1
            while w / mult > 100e-6 or len(fs) % mult:
                mult += 1
        wi = w / mult
        lines.append(
            f"{name} {N(dn)} {N(g)} {N(sn)} {N(b)} {model} L={fmt(l_nm * 1e-9, 'u', 1e-6)} "
            f"W={fmt(wi, 'u', 1e-6)} nf={len(fs) // mult} m={mult} "
            f"ad={fmt(ad / mult, 'p', 1e-12)} pd={fmt(pd / mult, 'u', 1e-6)} "
            f"as={fmt(as_ / mult, 'p', 1e-12)} ps={fmt(ps / mult, 'u', 1e-6)} "
            f"nrd={(ad / w) / w * mult:.4g} nrs={(as_ / w) / w * mult:.4g}")
        n_dev[model] += 1
    for d in mdevs:
        if d["kind"] == "r":
            name, _ = refname(d.get("ckey") or ("r", d["model"], nm(d["l"]), nm(d["w"]), d["bulk"],
                                                frozenset((d["a"], d["b"]))))
            used[name] += 1
            if used[name] > 1:
                name = f"{name}_u{used[name]}"
            lines.append(f"{name} {N(d['a'])} {N(d['b'])} {N(d['bulk'])} {d['model']} "
                         f"r_width={fmt(d['w'], 'u', 1e-6)} r_length={fmt(d['l'], 'u', 1e-6)}")
            n_dev[d["model"]] += 1
        elif d["kind"] == "c":
            name, _ = refname(("c", d["model"], frozenset((d["a"], d["b"]))))
            used[name] += 1
            if used[name] > 1:
                name = f"{name}_u{used[name]}"
            model = NGSPICE_MODEL.get(d["model"], d["model"])
            lines.append(f"{name} {N(d['a'])} {N(d['b'])} {model} "
                         f"c_width={fmt(d['w'], 'u', 1e-6)} c_length={fmt(d['l'], 'u', 1e-6)}")
            n_dev[model] += 1
    return lines, n_dev, n_fallback[0]


#- The schematic's 0 V ammeters, one per AVDD branch (analog_top.spice). The
#- layout has one avdd net; the branch of a device is the block it belongs
#- to, which its name carries (the LVS reference's instance prefix).
BRANCH = {"bias": ("VMBG", "avdd_bg"), "midref": ("VMREF", "avdd_ref"),
          "vrlo": ("VMVRLO", "avdd_vrlo"), "ic": ("VMRAMP", "avdd_ramp")}
for _k in range(4):
    BRANCH[f"sw{_k}"] = BRANCH[f"cmp{_k}"] = (f"VMC{_k}", f"avdd_c{_k}")
MODELS = ("nfet_03v3", "pfet_03v3", "ppolyf_u", "ppolyf_u_3k", "cap_mim_2f0_m4m5_noshield")


def read_matching():
    r = {}
    for row in csv.DictReader(open(os.path.join(DATA, "matching.csv"))):
        r[row["path"]] = float(row["r_ohm"])
    return r


def write_netlist(path, dev_lines, caps, sha, rc):
    """The .subckt. rc=False: devices + capacitors + the 0 V ammeters.
    rc=True: the same with lumped wire resistors on the top-level nets that
    data/matching.csv has a path resistance for (sheet values of the drawn
    wires, vias not counted): the vref arms, the vramp feed / trunk / stubs,
    the vin track and the avdd rail to each block. Every capacitor stays on
    the net's main node (the driver's end)."""
    R = read_matching() if rc else {}
    res_lines, moved = [], defaultdict(int)
    arms = 0

    def rname(a, b, val):
        res_lines.append(f"RW{len(res_lines) + 1} {a} {b} {val:.4g}")

    if rc:
        r0, r3 = R["avdd ring to cell 0"], R["avdd ring to cell 3"]
        r_avdd = {f"avdd_c{k}": r0 + (r3 - r0) * k / 3 for k in range(4)}
        r_avdd.update(avdd_bg=R["avdd ring to bias_gen_s"], avdd_ref=R["avdd ring to midref"],
                      avdd_vrlo=R["avdd ring to vrlo_ref"], avdd_ramp=R["avdd ring to ic_source"])
    out = []
    for ln in dev_lines:
        t = ln.split()
        im = next(i for i, x in enumerate(t) if x in MODELS)
        blk = t[0][1:].split("_")[0].lower()
        for i in range(1, im):
            if t[i] == "avdd" and blk in BRANCH:
                t[i] = BRANCH[blk][1]
                moved[BRANCH[blk][1]] += 1
            elif rc and re.fullmatch(r"(sw|cmp)\d", blk):
                k = blk[-1]
                new = None
                if t[i] == "vref":
                    new = f"vref_s2_{k}" if blk.startswith("sw") else f"vref_inn_{k}"
                elif t[i] == "vramp":
                    new = f"vramp_{k}"
                elif t[i] == "vin":
                    new = f"vin_{k}"
                if new:
                    t[i] = new
                    arms += 1
            elif rc and blk == "ic" and t[i] == "vramp":
                t[i] = "vramp_ic"
                arms += 1
        out.append(" ".join(t))
    with open(path, "w") as fo:
        fo.write(
            "* analog_top extracted from the layout wsa_analog_top (analog_layout/Analog_top, gf180mcuD).\n"
            "* GENERATED by analog_layout/Analog_top/extract.py -- do not edit.\n"
            f"* Layout GDS sha256 {sha}. Capacitors: Magic flat extraction (node and coupling C).\n"
            "* Devices: every device of the layout, dummies included, standard cells as their\n"
            "* transistors, drawn S/D area and perimeter; named after the LVS reference device.\n"
            "* Nets: the LVS reference's names, '.' written as '_'; sw<k>.top is top_<k>,\n"
            "* midref.vin is vmid. The seven planned pin stubs are left out.\n"
            "* VM*: the schematic's 0 V ammeters. The layout has ONE avdd net; the avdd\n"
            "* terminals of each block's devices are collected on the schematic's branch node.\n"
            "* Not in this netlist: well / DNWELL junctions, substrate resistance"
            + (".\n" if rc else ", wiring resistance.\n"))
        if rc:
            fo.write(
                "* RW*: LUMPED WIRE RESISTORS, NOT EXTRACTED: path values of data/matching.csv\n"
                "* (sheet resistance of the drawn top-level wires, vias not counted). vref star arms,\n"
                "* vramp feed + trunk + stubs, vin track + drops, avdd rail to each block. The\n"
                "* capacitors of each net stay on its main node (vref, vramp, vin, avdd).\n")
        fo.write(f".subckt analog_top {' '.join(PORTS)}\n")
        for src, node in sorted(set(BRANCH.values())):
            if rc:
                fo.write(f"{src} avdd {node}_r 0\n")
                rname(f"{node}_r", node, r_avdd[node])
            else:
                fo.write(f"{src} avdd {node} 0\n")
        if rc:
            rname("vramp", "vramp_c", R["vramp ramp_simple to the trunk centre"])
            rname("vramp_ic", "vramp_c", R["vramp ic_source.iout to the trunk centre"])
            for k in range(4):
                rname("vref", f"vref_s2_{k}", R[f"vref cell {k} S2"])
                rname("vref", f"vref_inn_{k}", R[f"vref cell {k} inn"])
                rname("vramp_c", f"vramp_{k}", R[f"vramp trunk centre to cell {k}"])
                rname("vin", f"vin_{k}", R["vin pin to the track"] + R[f"vin cell {k}"])
            for ln in res_lines:
                fo.write(ln + "\n")
        for ln in out:
            fo.write(ln + "\n")
        for i, ((a, b), v) in enumerate(sorted(caps.items()), 1):
            fo.write(f"CP{i} {a} {b} {fmt(v, 'f', 1e-15)}\n")
        fo.write(".ends analog_top\n")
    if rc:
        return dict(_resistors=len(res_lines), _arms=arms)
    return moved


def probe_map(nets):
    """tb_measure.inc's vectors -> the extracted netlist's (with the bench's xdut. prefix)."""
    text = open(TB_MEAS).read().lower()
    vecs = sorted(set(re.findall(r"\b[vi]\([^()\s]*\)", text)))
    rows, missing, lost = [], [], []
    for v in vecs:
        kind, node = v[0], v[2:-1]
        if kind == "i":
            if node.startswith("v.xdut."):
                rows.append((v, v, "0 V ammeter re-inserted: the avdd terminals of that block's "
                                   "devices (the layout has one avdd net; capacitor currents "
                                   "to avdd are not in it)"))
            else:
                rows.append((v, v, "bench source"))
            continue
        if not node.startswith("xdut."):
            rows.append((v, v, "bench node"))
            continue
        h = node[5:]
        m = re.fullmatch(r"xc(\d)\.(\w+)", h)
        s = re.fullmatch(r"xseq\.(\w+)\.(\w+)", h)
        if m:
            k, n = m.group(1), m.group(2)
            pn = {"bot": f"bot_{k}", "top": f"top_{k}", "dout": f"dout_{k}"}.get(n, f"sw{k}_{n}")
        elif s:
            pn = f"dig_{s.group(1)}_{s.group(2)}"
        else:
            pn = clean(h)
        if pn in nets:
            rows.append((v, f"v(xdut.{pn})", ""))
        else:
            rows.append((v, "", "no net of that name in the extracted netlist"))
            missing.append(v)
    return rows, missing, lost


def step_emit():
    if not os.path.exists(EXT):
        raise SystemExit("FAIL: no Magic .ext; run step magic")
    e = parse_ext(EXT)
    sub = find_sub(e)
    ref_ports, rdevs = parse_ref(REF)
    mdevs, body = magic_devices(e)
    P(f"pex_magic_substrate_node = {sub}")
    P(f"pex_magic_other_devices = {sum(e['other'].values())}")
    for k, v in e["other"].items():
        P(f"REPORT: Magic device of a kind not used: {k} x {v}")

    #- census: reference against Magic, by model
    cr, cm = census(rdevs), census(mdevs)
    bad_census = 0
    unit = {"m": "W um", "r": "L um", "c": "area um2"}
    kind_of = {d["model"]: d["kind"] for d in rdevs + mdevs}
    for model in sorted(set(cr) | set(cm)):
        r, m = cr[model], cm[model]
        k = kind_of[model]
        same_n = (r[0] == m[0]) or k in ("m", "r")   # r: strips in series are one reference device
        same_v = abs(r[1] - m[1]) <= 1e-3 * max(r[1], 1e-12)
        if not (same_n and same_v):
            bad_census += 1
        P(f"REPORT: census {model}: reference {r[0]} units in {int(r[2])} devices, {unit[k]} {r[1]:.3f}; "
          f"layout (Magic) {m[0]} units, {unit[k]} {m[1]:.3f}")
        P(f"pex_census_{model}_ref = {r[1]:.3f}")
        P(f"pex_census_{model}_layout = {m[1]:.3f}")
    P(f"pex_census_models_differing = {bad_census}")
    P(f"pex_devices_reference = {len(rdevs)}")
    P(f"pex_device_units_reference = {sum(d['n'] for d in rdevs)}")
    P(f"pex_device_units_layout = {len(mdevs)}")
    P("REPORT: Magic model names: " + ", ".join(
        f"{k} {v}" for k, v in sorted(defaultdict(int, {
            mm: sum(1 for d in mdevs if d['magic_model'] == mm)
            for mm in set(d['magic_model'] for d in mdevs)}).items())))

    #- pairing with the reference
    pr = pair_with_reference(mdevs, rdevs)
    n_chain = n_inner = 0
    if not pr["ok"]:
        cdevs = series_merge(mdevs, set(a for a, _ in pr["bad_nets"]))
        pr2 = pair_with_reference(cdevs, rdevs, pr["netmap"])
        if not pr2["ok"]:
            P(f"REPORT: after merging series strips ({len(mdevs) - len(cdevs)} merges): "
              f"{len(pr2['bad_nets'])} nets, {len(pr2['bad_devs'])} devices unpaired")
            for a, b in pr2["bad_devs"][:6]:
                P(f"REPORT: (merged) unpaired device: layout {a} / reference {b}")
        if pr2["ok"]:
            pr = pr2
            for d in cdevs:
                if d["kind"] != "r" or len(d.get("src", [])) < 2:
                    continue
                key = ("r", d["model"], nm(d["l"]), nm(d["w"]), d["bulk"], frozenset((d["a"], d["b"])))
                rname = rdevs[pr["rg"][pr["devmap"][key]]["members"][0]]["name"][1:]
                n_chain += 1
                for j, n in enumerate(d["inner"], 1):
                    pr["netmap"][n] = f"{rname}.s{j}"
                    n_inner += 1
                for i in d["src"]:
                    mdevs[i]["ckey"] = key
    P(f"pex_series_resistor_chains_merged = {n_chain}")
    P(f"pex_series_resistor_inner_nets = {n_inner}")
    netmap = pr["netmap"]
    P(f"pex_pairing = {'match' if pr['ok'] else 'mismatch'}")
    P(f"pex_pairing_nets_layout = {pr['n_nets'][0]}")
    P(f"pex_pairing_nets_reference = {pr['n_nets'][1]}")
    P(f"pex_pairing_groups_layout = {pr['n_groups'][0]}")
    P(f"pex_pairing_groups_reference = {pr['n_groups'][1]}")
    P(f"pex_pairing_nets_tied_by_label = {pr['tied']}")
    P(f"pex_pairing_nets_unpaired = {len(pr['bad_nets'])}")
    P(f"pex_pairing_devices_unpaired = {len(pr['bad_devs'])}")
    P(f"pex_pairing_ambiguous_nets = {pr['warn']}")
    for a, b in pr["bad_nets"][:12]:
        P(f"REPORT: unpaired net: layout {a} / reference {b}")
    for a, b in pr["bad_devs"][:12]:
        P(f"REPORT: unpaired device: layout {a} / reference {b}")
    wrong = [(a, b) for a, b in netmap.items() if not a.endswith("#") and a.lower() != b.lower()]
    P(f"pex_pairing_labels_on_other_net = {len(wrong)}")
    for a, b in wrong[:8]:
        P(f"REPORT: label {a} paired with reference net {b}")
    dev_nets = set()
    for d in mdevs:
        for k in ("d", "g", "s", "b", "a", "bulk"):
            if d.get(k):
                dev_nets.add(d[k])
    dev_nets.discard("None")
    lost_nets = sorted(n for n in dev_nets if n not in netmap)
    P(f"pex_device_nets_without_name = {len(lost_nets)}")
    if lost_nets or not pr["ok"]:
        P("FAIL: the extracted devices do not pair with the LVS reference; no netlist written")
        return 1

    json.dump(netmap, open(os.path.join(WORK, "netmap.json"), "w"))
    #- the layout's devices, unit by unit, on the netlist's names (kpex's LVS reference)
    json.dump([dict(kind=d["kind"], model=d["model"], l=d["l"], w=d["w"],
                    nets=[clean(netmap[d[k]]) for k in
                          (("d", "g", "s", "b") if d["kind"] == "m" else
                           ("a", "b", "bulk") if d["kind"] == "r" else ("a", "b"))])
               for d in mdevs], open(os.path.join(WORK, "layout_devices.json"), "w"))

    #- names
    names = {}
    for a, b in netmap.items():
        names.setdefault(clean(b), set()).add(b)
    clash = {k: v for k, v in names.items() if len(v) > 1}
    P(f"pex_name_collisions = {len(clash)}")
    for k, v in list(clash.items())[:5]:
        P(f"REPORT: name collision {k}: {sorted(v)}")
    nets = set(names)

    #- ports
    port_nodes = {}
    for p in PORTS:
        port_nodes[p] = [a for a, b in netmap.items() if b.lower() == p]
    absent = [p for p in PORTS if len(port_nodes[p]) != 1]
    P(f"pex_ports = {len(PORTS)}")
    P(f"pex_ports_absent = {len(absent)}")
    if absent:
        P("REPORT: ports without exactly one extracted net: " + " ".join(absent))
    shorted = len(PORTS) - len(set(x for v in port_nodes.values() for x in v))
    P(f"pex_ports_shorted = {shorted}")
    sup = set(x for p in SUPPLIES for x in port_nodes[p])
    P(f"pex_supplies_distinct = {len(sup)}")
    stub_nodes = [s for s in STUBS if e["find"](s) in e["node_c"] or s in e["node_c"]]
    P(f"pex_planned_stubs_found = {len(stub_nodes)}")

    #- capacitors
    caps, st = cap_table(e, netmap, body)
    tot, part = totals(caps)
    pruned, lumped, n_l = prune(caps)
    P(f"pex_cap_pairs_extracted = {len(caps)}")
    P(f"pex_cap_total_ff = {sum(caps.values()) * 1e15:.2f}")
    P(f"pex_cap_ground_ff = {sum(v for (a, b), v in caps.items() if GND in (a, b)) * 1e15:.2f}")
    P(f"pex_cap_coupling_ff = {sum(v for (a, b), v in caps.items() if GND not in (a, b)) * 1e15:.2f}")
    P(f"pex_cap_resistor_body_ff = {st['body_f'] * 1e15:.3f}")
    P(f"pex_floating_nodes = {len(st['float_nodes'])}")
    P(f"pex_cap_floating_to_ground_ff = {st['float_f'] * 1e15:.3f}")
    for s_, v in sorted(st["stub_f"].items()):
        P(f"REPORT: planned stub {s_}: {v * 1e15:.3f} fF to its neighbours, left out (counted to avss at the neighbour)")
    unl = sorted(x for x in st["float_nodes"] if x.endswith("#"))
    P(f"REPORT: floating nodes without a label: {len(unl)}" + (": " + " ".join(unl[:8]) if unl else ""))
    P(f"pex_prune_threshold_af = {PRUNE_F * 1e18:.0f}")
    P(f"pex_prune_threshold_critical_af = {KEEP_F * 1e18:.0f}")
    P(f"pex_prune_pairs_lumped = {n_l}")
    P(f"pex_prune_coupling_lumped_ff = {lumped * 1e15:.4f}")

    #- devices and file
    dev_lines, n_dev, n_fb = emit_devices(mdevs, netmap, pr, rdevs)
    P(f"pex_netlist_mos_lines_not_in_reference_shape = {n_fb}")
    sha = hashlib.sha256(open(GDS, "rb").read()).hexdigest()[:16]
    moved = write_netlist(PEX, dev_lines, pruned, sha, rc=False)
    P(f"pex_netlist_avdd_terminals_on_ammeter_branches = {sum(moved.values())}")
    P("REPORT: avdd device terminals per ammeter branch: "
      + ", ".join(f"{k} {v}" for k, v in sorted(moved.items())))
    rc_n = write_netlist(PEX_RC, dev_lines, pruned, sha, rc=True)
    P(f"pex_rc_netlist = {os.path.relpath(PEX_RC, AL)}")
    P(f"pex_rc_netlist_resistors = {rc_n['_resistors']}")
    P(f"pex_rc_netlist_terminals_moved = {rc_n['_arms']}")
    P(f"pex_rc_netlist_bytes = {os.path.getsize(PEX_RC)}")
    P(f"pex_netlist = {os.path.relpath(PEX, AL)}")
    P(f"pex_netlist_device_lines = {len(dev_lines)}")
    for k, v in sorted(n_dev.items()):
        P(f"pex_netlist_lines_{k} = {v}")
    P(f"pex_netlist_capacitors = {len(pruned)}")
    P(f"pex_netlist_cap_total_ff = {sum(pruned.values()) * 1e15:.2f}")
    P(f"pex_netlist_nets = {len(nets)}")
    P(f"pex_netlist_bytes = {os.path.getsize(PEX)}")

    #- every net pair, for the record
    with open(CAPS_CSV, "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["net_a", "net_b", "magic_ff"])
        for (a, b), v in sorted(caps.items()):
            w.writerow([a, b, f"{v * 1e15:.5f}"])

    report_tables(tot, part, nets)

    #- probes
    rows, missing, lost = probe_map(nets)
    with open(PROBES, "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["schematic_vector", "extracted_vector", "note"])
        for r in rows:
            w.writerow(r)
        w.writerow(["# documented nets (inside .subckt analog_top; bench prefix xdut.)", "", ""])
        for k in CELLS:
            for n in ("bot", "top", "dout", "s0", "s1", "s2"):
                w.writerow([f"cell {k} {n}", f"v(xdut.{n}_{k})", "" if f"{n}_{k}" in nets else "ABSENT"])
        for n in ["vramp", "vref", "vrlo", "vmid", "pbias0", "pbias1", "pbias2", "pbias3",
                  "pbias_r", "ivref", "ivrlo"]:
            w.writerow([n, f"v(xdut.{n})", "" if n in nets else "ABSENT"])
    doc = ([f"{n}_{k}" for k in CELLS for n in ("bot", "top", "dout", "s0", "s1", "s2")]
           + ["vramp", "vref", "vrlo", "vmid", "pbias0", "pbias1", "pbias2", "pbias3",
              "pbias_r", "ivref", "ivrlo", "q0", "q1", "q2", "q3"])
    #- the same table in the form of the post-layout bench (mixed_signal/Analog_top/pex,
    #- probes_<netlist name>.tsv: bench vector, must|opt, vector in this DUT), made
    #- from that bench's own probes_schematic.tsv when it is there
    src = os.path.join(MS, "Analog_top", "pex", "probes_schematic.tsv")
    if os.path.exists(src):
        byv = {r[0]: r[1] for r in rows}
        dnames = defaultdict(list)
        for ln in dev_lines:
            n = ln.split()[0].lower()
            dnames[re.sub(r"_(w|u)\d+$", "", n)].append(n)
        n_dash = n_rows = 0
        out = ["# probe map of mixed_signal/analog_layout/Analog_top/build/analog_top_pex.spice",
               "# (and analog_top_pex_rc.spice: same names). GENERATED by extract.py from",
               "# mixed_signal/Analog_top/pex/probes_schematic.tsv; copy to that folder as",
               "# probes_analog_top_pex.tsv.",
               "#   <vector in ../tb_measure.inc>   <must|opt>   <vector in this DUT, or ->"]
        for raw in open(src):
            t = raw.split()
            if not t or t[0].startswith("#") or len(t) < 3:
                continue
            vec, need = t[0].lower(), t[1]
            tgt = byv.get(vec, "")
            m = re.fullmatch(r"@m\.xdut\.xbg\.(\w+)\.m0\[id\]", vec)
            if m:
                tgt = ""
                for cand in (f"xbias_{m.group(1)[1:]}", f"xbias_{m.group(1)[1:]}_0"):
                    if dnames.get(cand) == [cand]:
                        tgt = f"@m.xdut.{cand}.m0[id]"
            n_rows += 1
            n_dash += 0 if tgt else 1
            out.append(f"{t[0]:<28} {need:<5} {tgt or '-'}")
        open(os.path.join(BUILD, "probes_analog_top_pex.tsv"), "w").write("\n".join(out) + "\n")
        P(f"pex_bench_probe_rows = {n_rows}")
        P(f"pex_bench_probe_rows_without_vector = {n_dash}")
        #- the bench's own copies (one per netlist name) and its generator on them
        std = "/foss/pdk_libs/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/spice/gf180mcu_as_sc_mcu7t3v3.spice"
        gen = os.path.join(MS, "Analog_top", "pex", "gen_tb.py")
        for tag, dut in (("analog_top_pex", PEX), ("analog_top_pex_rc", PEX_RC)):
            #- run_extract.sh copies this file to the bench's folder
            #- (mixed_signal/Analog_top/pex/probes_analog_top_pex.tsv)
            tsv = os.path.join(BUILD, "probes_analog_top_pex.tsv")
            od = os.path.join(WORK, f"gen_tb_{tag}")
            shutil.rmtree(od, ignore_errors=True)
            r = subprocess.run([sys.executable, gen, "--dut", dut, "--probes", tsv,
                                "--pdk-root", "/path/to/pdk",   # the generator's Mars path
                                "--stdcell", std, "--out", od], text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            rep = os.path.join(od, "gen_report.txt")
            drop = [ln.strip() for ln in open(rep) if "drop" in ln.lower()] if os.path.exists(rep) else []
            P(f"pex_gen_tb_{tag} = {'pass' if r.returncode == 0 and os.path.exists(os.path.join(od, 'tb_pex.spice')) else 'fail'}")
            P(f"pex_gen_tb_{tag}_dropped_lines = {len(drop)}")
            if r.returncode != 0:
                P(f"REPORT: gen_tb.py on {tag}: {r.stdout.strip()[-300:]}")
            for ln in drop[:4]:
                P(f"REPORT: gen_tb.py on {tag}: {ln[:200]}")
    P(f"pex_probe_vectors = {len(rows)}")
    P(f"pex_probe_vectors_unmapped = {len(missing)}")
    P(f"pex_probe_vectors_not_available = {len(lost)}")
    P("REPORT: bench vectors not available on the extracted netlist: " + (" ".join(lost) or "none"))
    if missing:
        P("REPORT: bench vectors with no extracted net: " + " ".join(missing))
    P(f"pex_documented_nets_absent = {sum(1 for n in doc if n not in nets)}")
    P(f"pex_probes = {os.path.relpath(PROBES, AL)}")
    return 0


def report_tables(tot, part, nets):
    ff = 1e15

    def top3(n, k=3):
        return ", ".join(f"{b} {c * ff:.3f}" for b, c in
                         sorted(part.get(n, {}).items(), key=lambda x: -x[1])[:k])

    def cc(a, b):
        return part.get(a, {}).get(b, 0.0)

    crit = (["vramp", "vref", "vin", "vrlo", "vmid", "ramp_rst", "cnt_clk", "acq",
             "pbias0", "pbias1", "pbias2", "pbias3", "pbias_r", "ivref", "ivrlo"]
            + [f"{p}_{k}" for p in ("bot", "top", "dout", "s0", "s1", "s2") for k in CELLS]
            + ["q0", "q1", "q2", "q3"])
    summary = dict(ctot_ff={}, top_partners={}, couplings_ff={}, spread_pct={})
    for n in crit:
        P(f"pex_c_{n}_ff = {tot.get(n, 0.0) * ff:.3f}")
        P(f"REPORT: C {n}: total {tot.get(n, 0.0) * ff:.3f} fF; largest: {top3(n)}")
        summary["ctot_ff"][n] = round(tot.get(n, 0.0) * ff, 4)
        summary["top_partners"][n] = top3(n, 5)
    worst = 0.0
    for p in ("bot", "top", "dout", "s0", "s1", "s2"):
        v = [tot.get(f"{p}_{k}", 0.0) * ff for k in CELLS]
        mean = sum(v) / 4
        spread = 100 * (max(v) - min(v)) / mean if mean else 0.0
        P(f"pex_spread_{p}_pct = {spread:.3f}")
        P(f"REPORT: four-cell {p}: " + " / ".join(f"{x:.3f}" for x in v) + f" fF, spread {spread:.2f} %")
        summary["spread_pct"][p] = round(spread, 4)
    v = [tot.get(f"pbias{k}", 0.0) * ff for k in CELLS]
    P("REPORT: four-cell pbias: " + " / ".join(f"{x:.3f}" for x in v) + " fF (not identical wires)")

    #- the couplings that decide performance
    digital = sorted(n for n in nets if n.startswith("dig_") or n in
                     ("cnt_clk", "acq", "dvdd", "dvss", "q0", "q1", "q2", "q3")
                     or re.fullmatch(r"(s[012]|dout)_\d", n)
                     or re.fullmatch(r"ic_(clkb?|p[12]b?|phi[12])", n))
    for k in CELLS:
        for agg in (f"s0_{k}", f"s1_{k}", f"s2_{k}", f"dout_{k}", "vramp", "vref", "vin",
                    f"top_{k}", f"sw{k}_s0b", f"sw{k}_s1b", f"sw{k}_s2b"):
            P(f"pex_cc_bot_{k}__{agg}_af = {cc(f'bot_{k}', agg) * 1e18:.1f}")
            summary["couplings_ff"][f"bot_{k}__{agg}"] = round(cc(f"bot_{k}", agg) * ff, 5)
    for a, b in (("vramp", "ramp_rst"), ("vramp", "cnt_clk"), ("vramp", "vin"), ("vramp", "vref"),
                 ("vin", "vref"), ("avdd", "dvdd"), ("avss", "dvss"), ("avdd", "dvss"),
                 ("avss", "dvdd"), ("vref", "avss"), ("vramp", "avss"), ("vin", "avss")):
        P(f"pex_cc_{a}__{b}_af = {cc(a, b) * 1e18:.1f}")
        summary["couplings_ff"][f"{a}__{b}"] = round(cc(a, b) * ff, 5)
    for a in ("vref", "vin", "vramp", "vrlo", "vmid"):
        dsum = sum(cc(a, d) for d in digital)
        big = sorted(((d, cc(a, d)) for d in digital if cc(a, d) > 0), key=lambda x: -x[1])[:4]
        P(f"pex_cc_{a}__digital_af = {dsum * 1e18:.1f}")
        P(f"REPORT: {a} to digital nets ({len(digital)} nets): {dsum * ff:.4f} fF; largest: "
          + (", ".join(f"{d} {c * ff:.4f}" for d, c in big) or "none"))
        summary["couplings_ff"][f"{a}__digital"] = round(dsum * ff, 5)

    block_table(tot, summary)
    json.dump(summary, open(SUMMARY, "w"), indent=1)


def block_table(tot, summary):
    """Macro net against the block-level extractions (Magic totals of each block)."""
    ff = 1e15

    def blk(folder, key, net):
        try:
            j = json.load(open(os.path.join(AL, folder, "data", "pex_summary.json")))
            return float(j[key][net])
        except Exception:
            return None

    rows = [
        ("vramp", [("ramp_simple", "by_net_magic_ff", "vramp"), ("ic_source", "ctot_magic_ff", "iout")]),
        ("vref", [("midrail_ref", "by_net_magic_ff", "out")]),
        ("vmid", [("midrail_ref", "by_net_magic_ff", "vin")]),
        ("vrlo", [("vrlo_ref", "by_net_magic_ff", "vrlo"), ("ramp_simple", "by_net_magic_ff", "vrlo")]),
        ("ramp_rst", [("ramp_simple", "by_net_magic_ff", "rst")]),
        ("pbias_r", [("ic_source", "ctot_magic_ff", "ibias")]),
        ("ivref", [("midrail_ref", "by_net_magic_ff", "ib")]),
        ("ivrlo", [("vrlo_ref", "by_net_magic_ff", "ib")]),
        ("cnt_clk", [("ic_source", "ctot_magic_ff", "clk")]),
        ("ic_ct", [("ic_source", "ctot_magic_ff", "ct")]),
        ("ic_a", [("ic_source", "ctot_magic_ff", "a")]),
        ("ic_vg", [("ic_source", "ctot_magic_ff", "vg")]),
        ("ic_nb", [("ic_source", "ctot_magic_ff", "nb")]),
        ("ic_vref", [("ic_source", "ctot_magic_ff", "vref")]),
        ("midref_p", [("midrail_ref", "by_net_magic_ff", "p")]),
        ("midref_n", [("midrail_ref", "by_net_magic_ff", "n")]),
        ("midref_a", [("midrail_ref", "by_net_magic_ff", "a")]),
        ("midref_b", [("midrail_ref", "by_net_magic_ff", "b")]),
    ]
    #- drawn top-level wire length per net (data/connectivity.csv)
    wires = {}
    for row in csv.DictReader(open(os.path.join(DATA, "connectivity.csv"))):
        wires[row["net"]] = sum(float(x.split(":")[1]) for x in row["metal_um_by_layer"].split() if ":" in x)
    #- comparator_sk: misc/REPORT_SK.md, "Critical nets" (its extraction, kpex 2.5D)
    sk = {"outa": 6.28, "outb": 3.56, "outc": 3.05}
    out = []
    for net, parts in rows:
        vals = [blk(*p) for p in parts]
        if any(v is None for v in vals):
            P(f"REPORT: macro vs blocks {net}: block value missing "
              + ", ".join(f"{p[0]}.{p[2]}" for p, v in zip(parts, vals) if v is None))
            continue
        s = sum(vals)
        m = tot.get(net, 0.0) * ff
        wire = wires.get(net)
        P(f"REPORT: macro vs blocks {net}: macro {m:.2f} fF, blocks {s:.2f} fF ("
          + " + ".join(f"{p[0]}.{p[2]} {v:.2f}" for p, v in zip(parts, vals))
          + f"), difference {m - s:+.2f} fF"
          + (f"; top wire {wire:.0f} um = {(m - s) / wire:.3f} fF/um" if wire else "; no top-level wire"))
        P(f"pex_blocks_{net}_macro_ff = {m:.3f}")
        P(f"pex_blocks_{net}_blocks_ff = {s:.3f}")
        out.append(dict(net=net, macro_ff=round(m, 3), blocks_ff=round(s, 3)))
    for n, v in sk.items():
        ms = [tot.get(f"cmp{k}_{n}", 0.0) * ff for k in CELLS]
        P(f"REPORT: macro vs blocks cmp<k>.{n}: macro " + " / ".join(f"{x:.2f}" for x in ms)
          + f" fF, comparator_sk report {v:.2f} fF (kpex 2.5D)")
        out.append(dict(net=f"cmp_{n}", macro_ff=[round(x, 3) for x in ms], blocks_ff=v))
    summary["macro_vs_blocks"] = out


# ------------------------------------------------------------------ smoke test
SMOKE_T = "1u"
SMOKE_VEC = [("vref", "xdut.vref", "xdut.vref"), ("vmid", "xdut.vmid", "xdut.vmid"),
             ("vrlo", "xdut.vrlo", "xdut.vrlo"), ("vramp", "xdut.vramp", "xdut.vramp"),
             ("pbias0", "xdut.pbias0", "xdut.pbias0"), ("bot0", "xdut.xc0.bot", "xdut.bot_0"),
             ("top0", "xdut.xc0.top", "xdut.top_0"), ("dout0", "xdut.xc0.dout", "xdut.dout_0"),
             ("q0", "q0", "q0")]


#- the bench's optional probes: the eight ammeters and bias_gen's output devices
SMOKE_CUR = ([(f"i_{n}", f"i(v.xdut.{n})", f"i(v.xdut.{n})") for n in
              ("vmbg", "vmref", "vmvrlo", "vmramp", "vmc0", "vmc1", "vmc2", "vmc3")]
             + [(f"id_{n}", f"@m.xdut.xbg.x{n}.m0[id]", f"@m.xdut.xbias_{p}.m0[id]") for n, p in
                (("oc0", "oc0"), ("oc1", "oc1"), ("oc2", "oc2"), ("oc3", "oc3"), ("or", "or"),
                 ("ov", "ov_0"), ("ol", "ol"), ("mn1", "mn1"))])


def smoke_deck(tag, dut, col):
    """The macro bench (tb_analog_top.spice: sources, loads, rshunt, models)
    with its DUT file exchanged and a 1 us transient from the cold supply."""
    d = os.path.join(WORK, "smoke")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, ".spiceinit"), "w").write("set num_threads=1\n")
    out = []
    for ln in open(TB):
        if "tb_measure.inc" in ln or ln.strip().lower() == ".end":
            continue
        if ln.strip().endswith("/Analog_top/analog_top.spice"):
            ln = f".include {dut}\n"
        out.append(ln)
    out.append(".options reltol=1e-4 gmin=1e-15\n")
    out.append(f".tran 0.1n {SMOKE_T}\n")
    for name, a, b in SMOKE_VEC:
        out.append(f".measure tran sm_{name} find v({(a, b)[col]}) at=0.999u\n")
    out.append(".measure tran sm_iavdd avg i(vavdd) from=0.9u to=0.999u\n")
    out.append(".measure tran sm_idvdd avg i(vdvdd) from=0.9u to=0.999u\n")
    save = ["i(vavdd)", "i(vdvdd)"] + [f"v({(a, b)[col]})" for _n, a, b in SMOKE_VEC]
    for name, a, b in SMOKE_CUR:
        vec = (a, b)[col]
        save.append(vec)
        out.append(f".measure tran sm_{name} avg {vec} from=0.9u to=0.999u\n")
    out.append(".save " + " ".join(save) + "\n")
    out.append(".end\n")
    deck = os.path.join(d, f"smoke_{tag}.spice")
    open(deck, "w").writelines(out)
    t0 = time.time()
    r = subprocess.run(["ngspice", "-b", deck], cwd=d, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    open(os.path.join(d, f"smoke_{tag}.txt"), "w").write(r.stdout)
    vals = {}
    for m in re.finditer(r"^(sm_\w+)\s*=\s*([-+0-9.eE]+)", r.stdout, re.M):
        vals[m.group(1)] = float(m.group(2))
    low = r.stdout.lower()
    problems = [k for k in ("singular matrix", "timestep too small", "no such vector",
                            "unknown subckt", "could not find", "simulation(s) aborted",
                            "fatal") if k in low]
    return vals, problems, time.time() - t0, r.returncode


def step_smoke():
    if not os.path.exists(PEX):
        raise SystemExit("FAIL: no extracted netlist; run step emit")
    ver = subprocess.run(["ngspice", "--version"], text=True, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT).stdout
    m = re.search(r"ngspice-?\s*([0-9.+]+)", ver)
    P(f"pex_ngspice_version = {m.group(1) if m else 'unknown'}")
    sch, p_s, t_s, _ = smoke_deck("schematic", os.path.join(MS, "Analog_top", "analog_top.spice"), 0)
    pex, p_p, t_p, _ = smoke_deck("pex", PEX, 1)
    n = len(SMOKE_VEC) + 2 + len(SMOKE_CUR)
    amm = sum(pex.get(f"sm_i_{x}", 0.0) for x in
              ("vmbg", "vmref", "vmvrlo", "vmramp", "vmc0", "vmc1", "vmc2", "vmc3"))
    if "sm_iavdd" in pex:
        P(f"pex_smoke_ammeter_sum_ua = {amm * 1e6:.3f}")
        P(f"pex_smoke_avdd_pin_ua = {-pex['sm_iavdd'] * 1e6:.3f}")
    P(f"pex_smoke_measures_expected = {n}")
    P(f"pex_smoke_measures_pex = {len(pex)}")
    P(f"pex_smoke_measures_schematic = {len(sch)}")
    P(f"pex_smoke_problems_pex = {len(p_p)}")
    P(f"pex_smoke_seconds_pex = {t_p:.0f}")
    P(f"pex_smoke_seconds_schematic = {t_s:.0f}")
    if p_p:
        P("REPORT: smoke (extracted) messages: " + ", ".join(p_p))
    if p_s:
        P("REPORT: smoke (schematic) messages: " + ", ".join(p_s))
    for k in sorted(set(sch) | set(pex)):
        a, b = sch.get(k), pex.get(k)
        P(f"REPORT: smoke at {SMOKE_T} {k}: schematic {a if a is None else format(a, '.5g')}, "
          f"extracted {b if b is None else format(b, '.5g')}")
        if b is not None:
            P(f"pex_{k} = {b:.6g}")
    P(f"pex_smoke = {'pass' if (len(pex) == n and not p_p) else 'fail'}")
    #- the per-branch ammeters: their sum is the avdd pin current
    #- the RC variant: same bench; it must agree with the C netlist
    if os.path.exists(PEX_RC):
        rcv, p_r, t_r, _ = smoke_deck("pex_rc", PEX_RC, 1)
        worst = max((abs(rcv[k] - pex[k]) for k in rcv if k in pex and k.startswith("sm_v")
                     or k in ("sm_bot0", "sm_top0", "sm_pbias0")), default=9.9)
        P(f"pex_rc_smoke_measures = {len(rcv)}")
        P(f"pex_rc_smoke_problems = {len(p_r)}")
        P(f"pex_rc_smoke_seconds = {t_r:.0f}")
        P(f"pex_rc_smoke_max_dv_mv = {worst * 1e3:.4f}")
        for k in ("sm_iavdd", "sm_vref", "sm_vramp", "sm_vrlo"):
            if k in rcv:
                P(f"REPORT: smoke at {SMOKE_T} {k}: RC variant {rcv[k]:.5g}")
        P(f"pex_rc_smoke = {'pass' if (len(rcv) == n and not p_r) else 'fail'}")


# ------------------------------------------------------------------ Magic extresist (report)
RCDIR = os.path.join(WORK, "magic_rc")
RC_RESULT = os.path.join(WORK, "rc-result.txt")
RC_TIMEOUT_S = 1800


def step_rc():
    """Magic extresist on the flat cell, the blocks' recipe: which nets it
    splits and how much resistance it puts in them. A report; the RC netlist
    does not use it."""
    shutil.rmtree(RCDIR, ignore_errors=True)
    os.makedirs(RCDIR)
    tcl = f"""gds read {GDS_FLAT}
load {NAME}
select top cell
extract do local
extract all
ext2sim labels on
ext2sim
extresist tolerance 10
extresist
ext2spice default
ext2spice format ngspice
ext2spice scale off
ext2spice cthresh infinite
ext2spice rthresh 1
ext2spice extresist on
ext2spice subcircuits top on
ext2spice -o {NAME}_magic_rc.spice
quit -noprompt
"""
    sha = hashlib.sha256(open(GDS, "rb").read()).hexdigest()[:16]
    lines = [f"pex_magic_rc_gds_sha256 = {sha}"]
    t0 = time.time()
    status = "done"
    try:
        r = subprocess.run(["magic", "-dnull", "-noconsole", "-rcfile", MAGICRC],
                           input=tcl, cwd=RCDIR, text=True, timeout=RC_TIMEOUT_S,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        open(os.path.join(RCDIR, "magic.txt"), "w").write(r.stdout)
    except subprocess.TimeoutExpired:
        status = "timeout"
    lines.append(f"pex_magic_rc_seconds = {time.time() - t0:.0f}")
    rc_path = os.path.join(RCDIR, f"{NAME}_magic_rc.spice")
    if status == "done" and not os.path.exists(rc_path):
        status = "error"
    if status == "done":
        rs = defaultdict(list)
        cur = ""
        rows = []
        for raw in open(rc_path):
            s = raw.rstrip("\n")
            if s.startswith("+"):
                cur += " " + s[1:]
                continue
            rows.append(cur)
            cur = s
        rows.append(cur)
        for s in rows:
            t = s.split()
            if len(t) >= 4 and t[0][0] in "Rr" and not any("ppolyf" in x.lower() for x in t):
                try:
                    v = si(t[3])
                except ValueError:
                    continue
                rs[re.split(r"\.[nt]?\d*$", t[1])[0].split(".")[0].lower()].append(v)
        #- unlabelled nets by the name the pairing gave them (step emit)
        nmp = {}
        if os.path.exists(os.path.join(WORK, "netmap.json")):
            nmp = {k.lower().rstrip("#"): clean(v) for k, v in
                   json.load(open(os.path.join(WORK, "netmap.json"))).items()}
        rs2 = defaultdict(list)
        for k, v in rs.items():
            rs2[nmp.get(k.rstrip("#"), k)] += v
        rs = rs2
        named = {k: v for k, v in rs.items() if not re.fullmatch(r"a_\d+_\d+#?", k)}
        lines.append(f"pex_magic_rc_resistors = {sum(len(v) for v in rs.values())}")
        lines.append(f"pex_magic_rc_nets_split = {len(rs)}")
        lines.append(f"pex_magic_rc_labelled_nets_split = {len(named)}")
        sig = sorted(k for k in named if k not in SUPPLIES)
        lines.append("REPORT: Magic extresist splits these labelled signal nets: " + (" ".join(sig) or "none"))
        for k in sorted(named):
            v = named[k]
            lines.append(f"REPORT: Magic extresist {k}: {len(v)} resistors, sum {sum(v):.1f} ohm, "
                         f"largest {max(v):.1f} ohm")
    lines.append(f"pex_magic_rc = {status}")
    open(RC_RESULT, "w").write("\n".join(lines) + "\n")
    for ln in lines:
        P(ln)


# ------------------------------------------------------------------ kpex cross-check
KDIR = os.path.join(WORK, "kpex")
KPEX_RESULT = os.path.join(WORK, "kpex-result.txt")
KPEX_TIMEOUT_S = 3 * 3600


LVS_ONLY = False


def step_kpex_lvs():
    """Debug: kpex's LVS alone and what did not pair."""
    global LVS_ONLY
    LVS_ONLY = True
    step_kpex_run()


def kname(n):
    return n.replace("\\", "").strip('"')


def step_kpex_run():
    """In a process of its own (step kpex starts it with a time limit)."""
    from klayout_pex.kpex_cli import KpexCLI
    from klayout_pex.pdk_config import PDK
    from klayout_pex.tech_info import TechInfo
    sys.path.insert(0, AL)
    import signoff

    shutil.rmtree(KDIR, ignore_errors=True)
    os.makedirs(KDIR)
    #- the reference as kpex's LVS deck extracts the layout: the devices in
    #- the DNWELL islands (bulk dvdd / dvss) are *_dn, and the substrate is a
    #- net of its own (gf180mcu_gnd), not avss
    #- and uncombined, so the reference here is the layout's own unit list
    #- (every finger, strip and MIM unit of the Magic extraction, on the names
    #- the pairing with the LVS reference gave: step emit)
    SUBK = "gf180mcu_gnd"
    conv = os.path.join(KDIR, "ref-kpex.spice")
    devs = json.load(open(os.path.join(WORK, "layout_devices.json")))
    with open(conv, "w") as fo:
        fo.write(f".subckt {NAME} {' '.join(PORTS + [SUBK])}\n")
        for i, d in enumerate(devs):
            n = d["nets"]
            if d["kind"] == "m":
                model = d["model"] + ("_dn" if n[3] in ("dvdd", "dvss") else "")
                b = SUBK if (n[3] == GND and d["model"].startswith("n")) else n[3]
                fo.write(f"M{i} {n[0]} {n[1]} {n[2]} {b} {model} L={d['l'] * 1e6:g}u W={d['w'] * 1e6:g}u\n")
            elif d["kind"] == "r":
                b = SUBK if n[2] == GND else n[2]
                fo.write(f"R{i} {n[0]} {n[1]} {b} {d['model']} W={d['w'] * 1e6:g}u L={d['l'] * 1e6:g}u\n")
            else:
                fo.write(f"C{i} {n[0]} {n[1]} cap_mim_2f0_m4m5_noshield W={d['w'] * 1e6:g}u L={d['l'] * 1e6:g}u\n")
        fo.write(f".ends {NAME}\n")
    cfg = PDK.GF180MCUD.config
    lvs_dir = os.path.dirname(cfg.pex_lvs_script_path)
    src = open(cfg.pex_lvs_script_path).read()
    src = src.replace("# %include ", f"# %include {lvs_dir}/")
    src = src.replace("name(eval(l), l)", "v_ = eval(l); name(v_, l) if v_")
    deck = os.path.join(KDIR, "gf180mcu_5lm.lvs")
    open(deck, "w").write(src)
    lvsdb = os.path.join(KDIR, f"{NAME}.lvsdb")
    t0 = time.time()
    r = subprocess.run([
        "klayout", "-b", "-r", deck,
        "-rd", f"input={GDS_FLAT}", "-rd", f"report={lvsdb}",
        "-rd", f"schematic={conv}",
        "-rd", f"target_netlist={os.path.join(KDIR, NAME + '_extracted.cir')}",
        "-rd", f"topcell={NAME}",
        "-rd", "thr=8", "-rd", "run_mode=deep",
        "-rd", "metal_level=5LM", "-rd", "metal_top=11K",
        "-rd", "mim_option=B", "-rd", "mim_cap=2", "-rd", "poly_res=3k",
        "-rd", "lvs_sub=gf180mcu_gnd",
        "-rd", "spice_net_names=true", "-rd", "spice_comments=false",
        "-rd", "scale=false", "-rd", "verbose=false",
        "-rd", "schematic_simplify=false", "-rd", "net_only=false",
        "-rd", "top_lvl_pins=true", "-rd", "combine=false",
        "-rd", "purge=false", "-rd", "purge_nets=false",
    ], cwd=KDIR, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    open(os.path.join(KDIR, "lvs-5lm.txt"), "w").write(r.stdout)
    verdict = ("match" if "Congratulations! Netlists match" in r.stdout
               else "mismatch" if "Netlists don't match" in r.stdout else "error")
    P(f"pex_kpex_lvs = {verdict}")
    P(f"pex_kpex_lvs_seconds = {time.time() - t0:.0f}")
    if not os.path.exists(lvsdb):
        raise SystemExit("FAIL: kpex LVS wrote no database")
    if LVS_ONLY:
        sys.path.insert(0, HERE)
        import lvs as lvsmod
        lvsmod.summary(lvsdb, "kpexlvs")
        return

    orig = TechInfo.from_json

    @classmethod
    def patched(cls, jsonpb_path, dielectric_filter):
        ti = orig.__func__(cls, jsonpb_path, dielectric_filter)
        for lyr in ti.tech.lvs_computed_layers:
            if lyr.layer_info.name == "metal5_con" and lyr.original_layer_name == "MetalTop":
                lyr.original_layer_name = "Metal5"
        return ti

    TechInfo.from_json = patched
    t0 = time.time()
    out = os.path.join(KDIR, "cc")
    try:
        KpexCLI().main(["kpex", "--pdk", "gf180mcuD", "--lvsdb", lvsdb, "--cell", NAME,
                        "--out_dir", out, "--blackbox", "True", "--2.5D", "--mode", "CC",
                        "--log_level", "warning"])
    finally:
        TechInfo.from_json = orig
    P(f"pex_kpex_seconds = {time.time() - t0:.0f}")


def kpex_tables():
    import klayout.db as kdb
    import klayout.rdb as rdb
    sub = os.path.join(KDIR, "cc", f"{NAME}__{NAME}")
    net_path = os.path.join(sub, f"{NAME}_k25d_pex_netlist.spice")
    rdb_path = os.path.join(sub, f"{NAME}_k25d_pex_report.rdb.gz")
    #- layout net -> reference net, from the comparer's cross-reference
    lvs = kdb.LayoutVsSchematic()
    lvs.read(os.path.join(KDIR, f"{NAME}.lvsdb"))
    xr = lvs.xref if not callable(lvs.xref) else lvs.xref()
    lmap = {}
    for cp in xr.each_circuit_pair():
        for p in xr.each_net_pair(cp):
            a, b = p.first(), p.second()
            if a is not None and b is not None:
                for nme in (a.expanded_name(), a.name):
                    if nme:
                        lmap[nme.lower()] = clean(b.name)

    def res(n):
        n = kname(n).lower()
        if n in ("0", "gf180mcu_gnd", "vsubs"):
            return GND
        if n in lmap:
            return GND if lmap[n] == "gf180mcu_gnd" else lmap[n]
        if not n.startswith("$"):
            return clean(n)          # a labelled net keeps its label
        return None

    n_named = len(lmap)
    caps = defaultdict(float)
    unm = 0.0
    cur = ""
    for raw in open(net_path):
        s = raw.rstrip("\n")
        if s.startswith("+"):
            cur += " " + s[1:]
            continue
        for ln in ([cur] if cur else []):
            t = ln.split()
            if t and t[0].upper().startswith("CEXT") and len(t) >= 4:
                a, b = res(t[1]), res(t[2])
                v = si(t[3])
                if a is None or b is None:
                    unm += v
                    a, b = a or "k" + kname(t[1]), b or "k" + kname(t[2])
                if a != b:
                    caps[tuple(sorted((a, b)))] += v
        cur = s
    t = cur.split()
    if t and t[0].upper().startswith("CEXT") and len(t) >= 4:
        a, b = res(t[1]) or GND, res(t[2]) or GND
        if a != b:
            caps[tuple(sorted((a, b)))] += si(t[3])

    #- the plate overlap inside the MIMs is the device, not a parasitic: the
    #- Metal4 / Metal5 overlap terms of every (top plate, bottom plate) pair
    #- of the reference's MIMs are taken out
    _ports, rdevs = parse_ref(REF)
    mim_pairs = set(tuple(sorted((clean(d["a"]), clean(d["b"])))) for d in rdevs if d["kind"] == "c")
    db = rdb.ReportDatabase("kpex")
    db.load(rdb_path)
    mim_ov = defaultdict(float)

    def walk(cat, path_):
        p = path_ + [cat.name()]
        m = re.search(r"([0-9.eE+-]+) fF", cat.name())
        if not m:
            for s_ in cat.each_sub_category():
                walk(s_, p)
            return
        if p[0].endswith("Sidewall") or "Fringe" in p[0]:
            return
        kv = dict(s_.split("=", 1) for s_ in p[1:-1] if "=" in s_)
        lay = "_".join(v.lower() for k, v in sorted(kv.items()) if "layer" in k)
        if not lay:
            lay = re.sub(r"[^a-z0-9]+", "_", p[0].lower())
        parts = [s_.strip() for s_ in re.split(r"\s[–-]\s", p[-2])]
        if len(parts) < 2 or "metal4" not in lay or "metal5" not in lay:
            return
        a, b = res(parts[0]), res(parts[1])
        if a and b and a != b:
            mim_ov[tuple(sorted((a, b)))] += float(m.group(1)) * 1e-15

    for cat in db.each_category():
        walk(cat, [])
    removed = 0.0
    for pr_ in mim_pairs:
        v = min(mim_ov.get(pr_, 0.0), caps.get(pr_, 0.0))
        if v > 0:
            caps[pr_] -= v
            removed += v
    return caps, unm, removed, len(mim_pairs), n_named


def step_kpex():
    if not os.path.exists(GDS_FLAT):
        raise SystemExit("FAIL: no flat view; run step flat")
    sha = hashlib.sha256(open(GDS, "rb").read()).hexdigest()[:16]
    lines = [f"pex_kpex_gds_sha256 = {sha}"]
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "kpex_run"], text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=KPEX_TIMEOUT_S)
        open(os.path.join(WORK, "kpex-run.txt"), "w").write(r.stdout)
        lines += [ln for ln in r.stdout.splitlines() if ln.startswith(("pex_kpex", "FAIL"))]
        status = "done" if r.returncode == 0 else "error"
    except subprocess.TimeoutExpired:
        status = "timeout"
    lines.append(f"pex_kpex_wall_seconds = {time.time() - t0:.0f}")
    if status == "done":
        try:
            lines += kpex_compare()
        except Exception as ex:  # the cross-check must not hide the primary result
            status = "error"
            lines.append(f"REPORT: kpex tables failed: {type(ex).__name__}: {str(ex)[:200]}")
    lines.append(f"pex_kpex = {status}")
    open(KPEX_RESULT, "w").write("\n".join(lines) + "\n")
    for ln in lines:
        P(ln)


def kpex_compare():
    caps_k, unm, removed, n_mim, n_named = kpex_tables()
    caps_m = {}
    for row in csv.DictReader(open(CAPS_CSV)):
        caps_m[(row["net_a"], row["net_b"])] = float(row["magic_ff"]) * 1e-15
    tk, pk = totals(caps_k)
    tm, pm = totals(caps_m)
    out = [f"pex_kpex_cap_pairs = {len(caps_k)}",
           f"pex_kpex_cap_total_ff = {sum(caps_k.values()) * 1e15:.2f}",
           f"pex_kpex_nets_paired_with_reference = {n_named}",
           f"pex_kpex_unmapped_ff = {unm * 1e15:.3f}",
           f"pex_kpex_mim_plate_overlap_removed_ff = {removed * 1e15:.2f}",
           f"pex_kpex_mim_net_pairs = {n_mim}"]
    crit = (["vramp", "vref", "vin", "vrlo", "vmid", "ramp_rst", "cnt_clk",
             "pbias0", "pbias1", "pbias2", "pbias3", "pbias_r"]
            + [f"{p}_{k}" for p in ("bot", "top", "dout", "s0", "s1", "s2") for k in CELLS])
    ratios = []
    for n in crit:
        a, b = tm.get(n, 0.0) * 1e15, tk.get(n, 0.0) * 1e15
        r = b / a if a else 0.0
        ratios.append(r)
        out.append(f"REPORT: Magic vs kpex {n}: Magic {a:.3f} fF, kpex {b:.3f} fF, kpex / Magic {r:.3f}")
        out.append(f"pex_kpex_ratio_{n} = {r:.3f}")
    out.append(f"pex_kpex_ratio_min = {min(ratios):.3f}")
    out.append(f"pex_kpex_ratio_max = {max(ratios):.3f}")
    for a, b in [(f"bot_{k}", f"s2_{k}") for k in CELLS] + [("bot_0", "vref"), ("bot_0", "top_0"),
                                                             ("vramp", "vref"), ("vramp", "vin"),
                                                             ("vramp", "ramp_rst"), ("vin", "vref")]:
        out.append(f"REPORT: Magic vs kpex coupling {a}-{b}: Magic {pm.get(a, {}).get(b, 0.0) * 1e18:.1f} aF, "
                   f"kpex {pk.get(a, {}).get(b, 0.0) * 1e18:.1f} aF")
    with open(os.path.join(DATA, "pex_caps_kpex.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["net_a", "net_b", "kpex_ff"])
        for (a, b), v in sorted(caps_k.items()):
            if v > 1e-19:
                w.writerow([a, b, f"{v * 1e15:.5f}"])
    return out


def step_peek():
    e = parse_ext(EXT)
    by = defaultdict(int)
    for d in e["devs"]:
        by[f"{d['kind']} {d['model']} nterm={len(d['terms'])}"] += 1
    P("devices", dict(by), "other", dict(e["other"]))
    P("substrate", e["sub"], "style", e["style"], "scale", e["scale"])
    P("nodes", len(e["node_c"]), "coup", len(e["coup"]))
    named = sorted(n for n in e["node_c"] if not n.endswith("#"))
    P("named", len(named), " ".join(named))
    pre = defaultdict(int)
    for n in e["node_c"]:
        if n.endswith("#"):
            pre[n.split("_")[0]] += 1
    P("unnamed prefixes", dict(pre))
    P("sum node C fF", sum(e["node_c"].values()) * 1e15, "sum coup fF", sum(e["coup"].values()) * 1e15)
    for d in e["devs"][:3] + [x for x in e["devs"] if x["kind"] != "m"][:4]:
        P(d)


STEPS = {}


def main(argv):
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    step = argv[0] if argv else "all"
    todo = ["flat", "magic", "emit", "smoke"] if step == "all" else [step]
    for s in todo:
        globals()["step_" + s]()
    if step == "all":
        #- the two slow steps are run on their own; their result files are
        #- taken if they belong to this layout
        sha = hashlib.sha256(open(GDS, "rb").read()).hexdigest()[:16]
        for path, key in ((KPEX_RESULT, "pex_kpex"), (RC_RESULT, "pex_magic_rc")):
            lines = open(path).read().splitlines() if os.path.exists(path) else []
            if lines and lines[0].endswith(f"= {sha}"):
                for ln in lines:
                    P(ln)
            else:
                P(f"{key} = {'stale' if lines else 'not_run'}")


if __name__ == "__main__":
    main(sys.argv[1:])
