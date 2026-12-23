#!/usr/bin/env python3
"""Parasitic extraction of the comparator_d layout, as a drop-in netlist.

comparator_d is the skewed-inverter comparator (PMOS 5T OTA + three plain
skewed inverters INV1..INV3, 11 devices) + XREFP, as analog_top.spice has it
since 2026-11-29, plate on inp. Adapted from the 12-device record's flow
(comparator_opt12, REPORT_OPT12.md), itself from the 10-device record's
(comparator_bkp/comparator_10dev/pex).

    python3 pex/extract.py            # from mixed_signal/comparator, in the container

Layouts (built by `./scripts/sim.sh comparator-layout`, ADR 0030):

    sk     analog_layout/misc/build/gds/comparator_sk.gds
           (STAGE=sk; comparator_opt12's floorplan for the skewed-inverter cell)

Engine: kpex 0.3.12 (gf180mcuD), two runs per layout:

- CC, kpex's 2.5D analytical engine (capacitance to ground and between
  nets) -> the netlist the benches simulate,
  pex/build/<layout>/comparator_d_pex.spice;
- RC, kpex's Magic engine (kpex's 2.5D RC mode writes every resistor as
  0 ohm in 0.3.12, measured) -> REPORTED ONLY, never simulated and never a
  verdict: which nets Magic split into resistors (at its default
  tolerance only the supplies; other tolerances fail in kpex 0.3.12).

Wiring resistance is not simulated. Its effect is bounded from geometry
(rc_bound): the PDK's sheet and via resistances times a generous path,
times the largest signal-net capacitance, against the 12.5 ns budget.

The drop-in keeps `comparator_d`'s name and port order
(Analog_top/analog_top.spice), so a bench includes it in place of the
pre-layout subcircuit. kpex writes one transistor per drawn finger; the
fingers of each device are merged back into ONE call with the summed W,
nf = finger count and the summed drawn junction geometry (AS/AD/PS/PD),
so ngspice picks the same model bin as for the pre-layout line (it bins on
the device's W). Fingers are assigned to devices by net NAMES and model,
L, gate and bulk: a finger that fits no device stops the script. The
dummy fingers (declared in comparator_d.py) are written as off devices,
merged per signature. The substrate (kpex's own net) is vss, where the
layouts tap it.

Not extracted: the n-well-to-substrate junctions (vdd to vss, a supply
capacitance; the benches' supplies are ideal).

Prints `name = value` lines; every file goes under pex/build/.
"""

import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = os.path.dirname(HERE)                         # mixed_signal/comparator
MS = os.path.dirname(BLOCK)                           # mixed_signal
MISC = os.path.join(MS, "analog_layout", "misc")
BUILD = os.path.join(HERE, "build")
ATOP = os.path.join(MS, "Analog_top", "analog_top.spice")
LAYOUTS = {"sk": ("comparator_sk",
                  os.path.join(MISC, "build", "gds", "comparator_sk.gds"))}
#- the row set each layout is drawn from (its fingers and dummies): (module, attribute)
ROWSET = {"sk": ("comparator_sk", "ROWS")}
PORTS = ["inp", "inn", "ibias", "dout", "vdd", "vss"]
LABELLED = ["left", "tail", "outa", "outb", "outc"]     # internal nets the layouts label
SUB = "gf180mcu_gnd"                                   # kpex's substrate net
SI = {"a": 1e-18, "f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3,
      "meg": 1e6, "g": 1e9}

sys.path.insert(0, MISC)


def si(tok):
    m = re.fullmatch(r"([-+0-9.e]+)(meg|[afpnumkg])?", tok.strip().lower())
    if not m:
        raise ValueError(f"not a number: {tok}")
    return float(m.group(1)) * SI.get(m.group(2) or "", 1.0)


def logical_lines(path):
    out = []
    for raw in open(path):
        s = raw.rstrip("\n")
        if s.startswith("+") and out:
            out[-1] += " " + s[1:].strip()
        elif s.strip() and not s.lstrip().startswith("*"):
            out.append(s.strip())
    return out


def params(tokens):
    return {k.lower(): v for k, v in (t.split("=", 1) for t in tokens if "=" in t)}


def fingers(tag=None):
    """(device, d, g, s, b, model, L, W) per drawn finger, from the generator
    (the row set of layout `tag`, ROWSET)."""
    import importlib
    from gfp_misc.cells import comparator_d as cmpd
    mod, attr = ROWSET.get(tag, ("comparator_d", "ROWS"))
    rows = getattr(importlib.import_module("gfp_misc.cells." + mod), attr)
    out, ndum = [], 0
    for row, dev, g, nl, nr, L, W in cmpd.fingers(rows):
        kind = rows[row]["kind"]
        model = "pfet_03v3" if kind == "p" else "nfet_03v3"
        b = "vdd" if kind == "p" else "vss"
        out.append((dev, nl, g, nr, b, model, L, W))
    return out


def reference_devices():
    """analog_top.spice's comparator_d: name -> dict (d g s b model L W nf)."""
    devs, inside = {}, False
    for s in logical_lines(ATOP):
        t = s.split()
        if t[0].lower() == ".subckt":
            inside = t[1] == "comparator_d"
            if inside and t[2:] != PORTS:
                raise SystemExit(f"comparator_d ports {t[2:]} != {PORTS}")
            continue
        if inside and t[0].lower() == ".ends":
            break
        if inside and t[0][0] in "Xx":
            p = params(t[6:])
            devs[t[0].upper()] = dict(d=t[1], g=t[2], s=t[3], b=t[4], model=t[5],
                                      l=si(p["l"]), w=si(p["w"]), nf=int(p["nf"]))
    return devs


def sig(model, l, g, b, d, s):
    return (model.lower(), round(l * 1e9), g, b, frozenset((d, s)))


def kpex_reference(path, cell, tag=None):
    """Every finger as an M device, the labelled nets as ports, NMOS bulk on
    the substrate net: what kpex's own (uncombined) LVS needs."""
    lines = [f".subckt {cell} {' '.join(PORTS + LABELLED + [SUB])}"]
    for i, (dev, d, g, s, b, model, L, W) in enumerate(fingers(tag)):
        b = SUB if model.startswith("nfet") else b
        lines.append(f"M{dev}_{i} {d} {g} {s} {b} {model} L={L:g}u W={W:g}u")
    lines.append(f".ends {cell}")
    with open(path, "w") as fo:
        fo.write("\n".join(lines) + "\n")


def run_kpex(tag, cell, gds, mode):
    """mode CC: kpex's 2.5D engine. mode RC: kpex's Magic engine (kpex
    0.3.12's 2.5D RC mode writes every resistor as 0 ohm, measured)."""
    out = os.path.join(BUILD, tag, mode)
    shutil.rmtree(out, ignore_errors=True)            # kpex caches by GDS path
    os.makedirs(os.path.join(out, "run"))
    ref = os.path.join(out, "kpex_ref.spice")
    kpex_reference(ref, cell, tag)
    engine = (["--2.5D", "--mode", "CC"] if mode == "CC" else
              ["--magic", "--magic_mode", "RC",
               "--magicrc", "/foss/pdks/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"])
    #- kpex's LVS writes into the parent of its cwd (analog_layout/pex.py, point 2)
    r = subprocess.run(["kpex", "--pdk", "gf180mcuD", "--gds", gds, "--cell", cell,
                        "--schematic", ref, "--out_dir", out] + engine,
                       cwd=os.path.join(out, "run"), text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    with open(os.path.join(out, "kpex-console.txt"), "w") as fo:
        fo.write(r.stdout)
    net = (os.path.join(out, f"{cell}__{cell}", f"{cell}_k25d_pex_netlist.spice") if mode == "CC"
           else os.path.join(out, f"{cell}__{cell}", "magic_RC", f"{cell}.pex.spice"))
    if r.returncode != 0 or not os.path.exists(net):
        errs = [ln.strip() for ln in r.stdout.splitlines()
                if re.search(r"error|exception|traceback", ln, re.I)]
        raise SystemExit(f"kpex {mode} failed on {cell} (rc {r.returncode}): "
                         f"{errs[-1][:300] if errs else 'no error line'}")
    lvs = ("mismatch" if "don't match" in r.stdout
           else "match" if "Netlists match" in r.stdout else "unknown")
    return net, lvs


def base(n):
    """Net name without kpex's sub-node suffix; the substrate is vss."""
    n = n.replace("\\", "")
    for sep in (".", "#", ":"):
        if sep in n and not n.startswith("$"):
            n = n.split(sep)[0]
    return "vss" if n.lower() in (SUB, "vsubs") else n


def read_kpex(path):
    fing, caps, res = [], defaultdict(float), []
    for s in logical_lines(path):
        t = s.split()
        h = t[0].upper()
        if h.startswith((".SUBCKT", ".ENDS", ".END")):
            continue
        if h.startswith("M"):
            p = params(t[6:])
            fing.append(dict(nodes=t[1:5], d=base(t[1]), g=base(t[2]), s=base(t[3]),
                             b=base(t[4]), model=t[5],
                             **{k: si(p.get(k, "0")) for k in ("l", "w", "as", "ad", "ps", "pd")}))
        elif h.startswith("C"):
            a, b = sorted((base(t[1]), base(t[2])))
            if a != b:
                caps[(a, b)] += si(t[3])
            else:
                caps[(a, "__self__")] += 0.0
        elif h.startswith("R"):
            res.append((t[1], t[2], si(t[3])))
        else:
            raise SystemExit(f"unexpected element in kpex netlist: {s[:60]}")
    return fing, caps, res


def build_dropin(tag, net_cc):
    ref = reference_devices()
    fing, caps, _ = read_kpex(net_cc)
    # signature -> output device name: the netlist's devices, then the dummies
    by_sig = {}
    for name, r in ref.items():
        by_sig[sig(r["model"], r["l"], r["g"], r["b"], r["d"], r["s"])] = name
    dum = 0
    for dev, d, g, s, b, model, L, W in fingers(tag):
        k = sig(model, L * 1e-6, g, b, d, s)
        if dev == "DUMMY" and k not in by_sig:
            by_sig[k] = f"XDUM{dum}"
            dum += 1
    acc = defaultdict(lambda: dict(w=0.0, nf=0, as_=0.0, ad=0.0, ps=0.0, pd=0.0, f=None))
    for f in fing:
        k = sig(f["model"], f["l"], f["g"], f["b"], f["d"], f["s"])
        name = by_sig.get(k)
        if name is None:
            raise SystemExit(f"{tag}: extracted finger fits no device: {f}")
        a = acc[name]
        a["f"] = f
        a["w"] += f["w"]
        a["nf"] += 1
        flip = name in ref and f["d"] != ref[name]["d"]
        a["ad"] += f["as"] if flip else f["ad"]
        a["as_"] += f["ad"] if flip else f["as"]
        a["pd"] += f["ps"] if flip else f["pd"]
        a["ps"] += f["pd"] if flip else f["ps"]
    wdev = max(abs(acc[n]["w"] - ref[n]["w"]) / ref[n]["w"] for n in ref)
    nfdev = sum(1 for n in ref if acc[n]["nf"] != ref[n]["nf"])

    fmt = lambda v, u, sc: f"{v / sc:.6g}{u}"  # noqa: E731
    out = os.path.join(BUILD, tag, "comparator_d_pex.spice")
    with open(out, "w") as fo:
        fo.write(f"* comparator_d extracted from the {tag} layout (kpex 2.5D CC, gf180mcuD).\n"
                 "* GENERATED by mixed_signal/comparator/pex/extract.py -- do not edit.\n"
                 "* Drop-in for Analog_top/analog_top.spice's comparator_d: same name, ports,\n"
                 "* device names; fingers merged per device (W, nf, drawn AS/AD/PS/PD summed).\n"
                 "* XDUM*: the layout's dummy fingers (off). Substrate = vss.\n"
                 f".subckt comparator_d {' '.join(PORTS)}\n")
        for name in list(ref) + sorted(n for n in acc if n not in ref):
            a = acc[name]
            if name in ref:
                r = ref[name]
                d, g, s_, b, model, L = r["d"], r["g"], r["s"], r["b"], r["model"], r["l"]
            else:
                f = a["f"]
                d, g, s_, b, model, L = f["d"], f["g"], f["s"], f["b"], f["model"], f["l"]
            fo.write(f"{name} {d} {g} {s_} {b} {model} L={fmt(L, 'u', 1e-6)} "
                     f"W={fmt(a['w'], 'u', 1e-6)} nf={a['nf']} "
                     f"as={fmt(a['as_'], 'p', 1e-12)} ad={fmt(a['ad'], 'p', 1e-12)} "
                     f"ps={fmt(a['ps'], 'u', 1e-6)} pd={fmt(a['pd'], 'u', 1e-6)} m=1\n")
        i = 0
        for (a, b), v in sorted(caps.items()):
            if b == "__self__" or v <= 0:
                continue
            i += 1
            fo.write(f"C{i} {a} {b} {fmt(v, 'f', 1e-15)}\n")
        fo.write(".ends comparator_d\n")

    nets = {n for pr in caps for n in pr if n != "__self__"}
    for f in fing:
        nets.update((f["d"], f["g"], f["s"], f["b"]))
    stray = sorted(n for n in nets if n not in set(PORTS + LABELLED))
    tot = lambda n: sum(v for pr, v in caps.items() if n in pr)  # noqa: E731
    p = f"pex_{tag}"
    print(f"{p}_fingers = {len(fing)}")
    print(f"{p}_devices = {len(ref)}")
    print(f"{p}_dummy_groups = {len(acc) - len(ref)}")
    print(f"{p}_w_max_rel_dev = {wdev:.3e}")
    print(f"{p}_nf_mismatches = {nfdev}")
    print(f"{p}_caps = {sum(1 for pr, v in caps.items() if pr[1] != '__self__' and v > 0)}")
    print(f"{p}_stray_nets = {','.join(stray) or 'none'}")
    for n in PORTS[:4] + LABELLED:
        print(f"{p}_c_{n}_ff = {tot(n) * 1e15:.3f}")
    print(f"{p}_c_inp_inn_ff = {caps.get(('inn', 'inp'), 0.0) * 1e15:.4f}")
    #- the plate is inp: its coupling to the OTA's high-swing output
    print(f"{p}_c_inp_outa_ff = {caps.get(('inp', 'outa'), 0.0) * 1e15:.4f}")
    #- where the nets that set the delay and the plate's alpha go
    for n in ("outa", "outb", "outc", "inp"):
        for m in PORTS + LABELLED:
            if m != n:
                print(f"{p}_c_{n}_to_{m}_ff = {caps.get(tuple(sorted((n, m))), 0.0) * 1e15:.3f}")
    return {n: tot(n) for n in PORTS + LABELLED}


def cap_kinds(tag, cell, nets=("outa", "outb", "outc", "inp")):
    """Where a net's extracted capacitance comes from, by kpex's own report
    (the 2.5D engine's .rdb): parallel-plate overlap, fringe / side overlap,
    and same-layer sidewall, the last also per metal. REPORTED: it says what
    a layout change can and cannot remove."""
    import klayout.rdb as rdb
    path = os.path.join(BUILD, tag, "CC", f"{cell}__{cell}", f"{cell}_k25d_pex_report.rdb.gz")
    if not os.path.exists(path):
        return
    db = rdb.ReportDatabase("kpex")
    db.load(path)
    tot = defaultdict(float)

    def walk(cat, path_):
        p = path_ + [cat.name()]
        m = re.search(r"([0-9.eE+-]+) fF", cat.name())
        if not m:
            for sub in cat.each_sub_category():
                walk(sub, p)
            return
        kv = dict(s.split("=", 1) for s in p[1:-1] if "=" in s)
        if p[0].endswith("Sidewall"):
            pair, kind = (kv.get("inside"), kv.get("outside")), "sidewall"
        elif "Fringe" in p[0]:
            pair, kind = (kv.get("inside_net"), kv.get("outside_net")), "fringe"
        else:
            pair, kind = tuple(s.strip() for s in re.split(r"\s[–-]\s", p[-2])), "overlap"
        for n in nets:
            if n in pair:
                tot[(n, kind)] += float(m.group(1))
                if kind == "sidewall":
                    tot[(n, "sidewall_" + kv.get("layer", "").lower())] += float(m.group(1))

    for cat in db.each_category():
        walk(cat, [])
    for (n, kind), v in sorted(tot.items()):
        print(f"pex_{tag}_k_{n}_{kind}_ff = {v:.3f}")


#- the capacitor pairs that set the cell's delay: across a gain stage
#- (outa-left, outa-outb, outb-outc, outc-dout), the inverter outputs to the
#- supplies, and every partner of the plate (inp, `nets` below)
PAIRS = (("outb", "outc"), ("outa", "left"), ("outa", "outb"), ("outc", "dout"),
         ("outb", "vss"), ("outb", "vdd"), ("outc", "vss"), ("outc", "vdd"),
         ("outa", "vss"), ("outa", "tail"))


def pair_detail(tag, cell, pairs=PAIRS, nets=("inp",)):
    """kpex's report split by kind and layer for a few net pairs, and every
    partner of `nets` (REPORTED: which wires a pair's capacitance comes
    from). Lines pex_<tag>_kp_<a>_<b>_<kind>_<layers>_ff."""
    import klayout.rdb as rdb
    path = os.path.join(BUILD, tag, "CC", f"{cell}__{cell}", f"{cell}_k25d_pex_report.rdb.gz")
    if not os.path.exists(path):
        return
    db = rdb.ReportDatabase("kpex")
    db.load(path)
    want = {frozenset(pr) for pr in pairs}
    tot = defaultdict(float)

    def walk(cat, path_):
        p = path_ + [cat.name()]
        m = re.search(r"([0-9.eE+-]+) fF", cat.name())
        if not m:
            for sub in cat.each_sub_category():
                walk(sub, p)
            return
        kv = dict(s.split("=", 1) for s in p[1:-1] if "=" in s)
        lay = "_".join(v.lower() for k, v in sorted(kv.items()) if "layer" in k) or "x"
        if p[0].endswith("Sidewall"):
            pair, kind = (kv.get("inside"), kv.get("outside")), "side"
        elif "Fringe" in p[0]:
            pair, kind = (kv.get("inside_net"), kv.get("outside_net")), "fringe"
        else:
            pair, kind = tuple(s.strip() for s in re.split(r"\s[–-]\s", p[-2])), "overlap"
            lay = re.sub(r"[^a-z0-9]+", "_", p[0].lower()).strip("_") if lay == "x" else lay
        pair = tuple(base(x) if x else "" for x in pair)
        key = frozenset(pair)
        hit = key in want or any(n in pair for n in nets)
        if hit and len(key) == 2:
            a, b = sorted(pair)
            tot[(a, b, kind, lay)] += float(m.group(1))

    for cat in db.each_category():
        walk(cat, [])
    for (a, b, kind, lay), v in sorted(tot.items()):
        if v >= 0.005:
            print(f"pex_{tag}_kp_{a}_{b}_{kind}_{lay}_ff = {v:.3f}")


#- wiring resistance of gf180mcuD, from the PDK's Magic tech file
#- (libs.tech/magic/gf180mcuD.tech, extract section) [P]: metal 1-4
#- 90 mohm/sq, poly 7.3 ohm/sq, contact / via 15 ohm (the larger of its two
#- extraction styles)
RS_METAL, RS_POLY, R_VIA = 0.090, 7.3, 15.0
W_MIN = 0.28            # narrowest routed metal (M2..M4 min width; M1 0.23 is never routed)
N_VIA = 20              # [A] contacts + vias in series on one path, generous
POLY_SQ = 4.0 / 0.28    # [A] a gate finger from its strap: <= 4 um at the shortest L


def rc_bound(tag, gds, cell, ctot):
    """Upper bound of an RC delay on any signal net, from geometry [D]:
    a path of twice the layout's half-perimeter at minimum width, N_VIA
    contacts in series and one gate finger's poly, times the largest
    signal-net capacitance of the CC extraction."""
    import klayout.db as kdb
    ly = kdb.Layout()
    ly.read(gds)
    b = ly.cell(cell).dbbox()
    path = 2.0 * (b.width() + b.height())
    r = RS_METAL * path / W_MIN + N_VIA * R_VIA + RS_POLY * POLY_SQ
    sig = {n: c for n, c in ctot.items() if n in PORTS[:4] + LABELLED}
    worst = max(sig, key=sig.get)
    p = f"pex_{tag}"
    print(f"{p}_rc_path_um = {path:.1f}")
    print(f"{p}_rc_r_bound_ohm = {r:.0f}")
    print(f"{p}_rc_tau_bound_ps = {r * sig[worst] * 1e12:.2f}")
    print(f"{p}_rc_tau_bound_net = {worst}")


def rc_report(tag, net_rc, ctot):
    """What Magic's RC extraction split, per net (reported only). At its
    default extresist tolerance Magic splits a net only where the wiring R
    is significant against the devices driving it; other tolerances fail
    in kpex 0.3.12 (measured), so the delay bound is rc_bound's."""
    rsum = defaultdict(float)
    nres = 0
    for s in logical_lines(net_rc):
        t = s.split()
        if t[0][0] in "Rr" and len(t) >= 4:
            nres += 1
            na, nb = t[1].split(".")[0], t[2].split(".")[0]
            rsum[na] += si(t[3])
            if nb != na:
                rsum[nb] += si(t[3])
    res = range(nres)
    p = f"pex_{tag}"
    for n in PORTS + LABELLED:
        print(f"{p}_rc_r_{n}_ohm = {rsum.get(n, 0.0):.1f}")
    print(f"{p}_rc_resistors = {len(res)}")
    print(f"{p}_rc_signal_nets_split = "
          f"{sum(1 for n in rsum if n in PORTS[:4] + LABELLED and rsum[n] > 0)}")


def main():
    os.makedirs(BUILD, exist_ok=True)
    for tag, (cell, gds) in LAYOUTS.items():
        if not os.path.exists(gds):
            raise SystemExit(f"no {gds}: run ./scripts/sim.sh comparator-layout first")
        import hashlib
        print(f"pex_{tag}_gds_sha256 = {hashlib.sha256(open(gds, 'rb').read()).hexdigest()[:16]}")
        net_cc, lvs = run_kpex(tag, cell, gds, "CC")
        print(f"pex_{tag}_kpex_lvs = {lvs}")
        ctot = build_dropin(tag, net_cc)
        cap_kinds(tag, cell)
        pair_detail(tag, cell)
        net_rc, lvs_rc = run_kpex(tag, cell, gds, "RC")
        print(f"pex_{tag}_kpex_rc_lvs = {lvs_rc}")
        rc_report(tag, net_rc, ctot)
        rc_bound(tag, gds, cell, ctot)


if __name__ == "__main__":
    main()
