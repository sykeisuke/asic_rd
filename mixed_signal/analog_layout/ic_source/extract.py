#!/usr/bin/env python3
"""Dual-extractor parasitic extraction of the ic_source layout
(Magic CC primary + kpex 2.5D CC cross-check + Magic extresist RC check).

    ./run_extract.sh          # or inside container: python3 extract.py

Produces:
  build/ic_source_pex.spice       primary PEX drop-in for mixed_signal/ic_source/ic_source.spice
  build/ic_source_pex_kpex.spice  secondary drop-in using kpex 2.5D CC caps (cross-check)
  data/pex_summary.json           all parasitic C, layer breakdown, extractor comparison, RC metrics
  data/pex_caps.csv               every net-pair capacitance (Magic CC vs kpex 2.5D CC, fF)
"""

import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
MS = os.path.dirname(ANALOG_LAYOUT)
IC_SPICE = os.path.join(MS, "ic_source", "ic_source.spice")
STD_SPICE = "/foss/pdk_libs/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/spice/gf180mcu_as_sc_mcu7t3v3.spice"
BUILD = os.path.join(HERE, "build")
DATA = os.path.join(HERE, "data")
GDS = os.path.join(BUILD, "gds", "ic_source.gds")
MAGICRC = "/foss/pdks/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"

sys.path.insert(0, HERE)
import build as ic_build  # noqa: E402
import ic_source_layout as icl  # noqa: E402

CELL = "ic_source"
PORTS = list(icl.PORTS)
LABELLED = [
    "vref", "ct", "a", "vg", "s1", "s2", "d1", "d2", "su",
    "ts", "nb", "vcasn", "ncm", "pcm", "vcasp",
    "fh1", "fh2", "dl", "sl1", "sl2",
    "clkb", "p1", "p1b", "phi1", "p2", "p2b", "phi2",
]
SUB = "gf180mcu_gnd"
SI = {"a": 1e-18, "f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3,
      "meg": 1e6, "g": 1e9}

# gf180mcuD Magic tech wiring resistance [P]
RS_METAL, RS_POLY, R_VIA = 0.090, 7.3, 15.0


def si(tok: str) -> float:
    m = re.fullmatch(r"([-+0-9.e]+)(meg|[afpnumkg])?", tok.strip().lower())
    if not m:
        raise ValueError(f"not a number: {tok}")
    return float(m.group(1)) * SI.get(m.group(2) or "", 1.0)


def logical_lines(path: str) -> list[str]:
    out = []
    for raw in open(path):
        s = raw.rstrip("\n")
        if s.startswith("+") and out:
            out[-1] += " " + s[1:].strip()
        elif s.strip() and not s.lstrip().startswith("*"):
            out.append(s.strip())
    return out


def params(tokens: list[str]) -> dict[str, str]:
    return {k.lower(): v for k, v in (t.split("=", 1) for t in tokens if "=" in t)}


def base(n: str) -> str:
    n = n.replace("\\", "").strip('"')
    for sep in (".", ":"):
        if sep in n and not n.startswith("$"):
            n = n.split(sep)[0]
    nl = n.lower()
    if nl in (SUB, "vsubs", "0"):
        return "avss"
    return nl


def sig(model: str, l_m: float, g: str, b: str, d: str, s: str):
    return (model.lower(), round(l_m * 1e9), g.lower(), b.lower(), frozenset((d.lower(), s.lower())))


# ------------------------------------------------------------------ 1. kpex 5LM + 2.5D CC
def write_kpex_reference(path: str):
    """Uncombined reference netlist for kpex's 5LM LVS (310 analog + 36 digital MOS, 56 R, 92 MIM)."""
    _ports, _mos, _res, _caps, stds = ic_build.parse_ic_source_spice(IC_SPICE)
    std_defs = ic_build.parse_stdcell_subckts(STD_SPICE)

    lines = [f".subckt {CELL} {' '.join(PORTS + LABELLED + [SUB])}"]
    for i, (rname, dev, g, nl, nr, L, W) in enumerate(icl.fingers()):
        kind = icl.ROWS[rname]["kind"]
        model = "pfet_03v3" if kind == "p" else "nfet_03v3"
        b = "avdd" if kind == "p" else SUB
        lines.append(f"M{dev}_{i} {nl} {g} {nr} {b} {model} L={L:g}u W={W:g}u")
    for st in stds:
        sc = std_defs[st["model"]]
        pmap = dict(zip(sc["ports"], st["conns"]))
        for j, dm in enumerate(sc["mos"]):
            def mnet(n):
                return pmap[n] if n in pmap else f"{st['name']}_{n.replace('#', '')}"
            lines.append(f"M{st['name']}_{j} {mnet(dm['d'])} {mnet(dm['g'])} "
                         f"{mnet(dm['s'])} {mnet(dm['b'])} {dm['model']}_dn "
                         f"L={dm['L']:g}u W={dm['W']:g}u")
    for rname, _row, _col, nb, nt in icl.RESISTORS:
        rn = rname.replace("[", "_").replace("]", "")
        nb_c = nb.replace("[", "_").replace("]", "")
        nt_c = nt.replace("[", "_").replace("]", "")
        lines.append(f"R{rn} {nb_c} {nt_c} {SUB} ppolyf_u_3k W={icl.RES_W:g}u L={icl.RES_L:g}u")
    for cname, na, nb_, w, l, m in icl.MIMS:
        for k in range(m):
            lines.append(f"C{cname}_{k} {na} {nb_} cap_mim_2f0_m4m5_noshield W={w:g}u L={l:g}u")
    lines.append(f".ends {CELL}")
    with open(path, "w") as fo:
        fo.write("\n".join(lines) + "\n")


def run_kpex_5lm():
    """Run KLayout 5LM LVSDB (poly_res=3k, combine=false) + kpex 2.5D CC (standard & +Poly2)."""
    from klayout_pex.kpex_cli import KpexCLI
    from klayout_pex.pdk_config import PDK
    from klayout_pex.tech_info import TechInfo

    out = os.path.join(BUILD, "kpex")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    ref = os.path.join(out, "kpex_ref.spice")
    write_kpex_reference(ref)

    cfg = PDK.GF180MCUD.config
    lvs_dir = os.path.dirname(cfg.pex_lvs_script_path)
    lvs_src = open(cfg.pex_lvs_script_path).read()
    lvs_src = lvs_src.replace("# %include ", f"# %include {lvs_dir}/")
    lvs_src = lvs_src.replace("name(eval(l), l)", "v_ = eval(l); name(v_, l) if v_")
    lvs_5lm = os.path.join(out, "gf180mcu_5lm.lvs")
    open(lvs_5lm, "w").write(lvs_src)

    lvsdb = os.path.join(out, f"{CELL}.lvsdb")
    target_cir = os.path.join(out, f"{CELL}_extracted.cir")
    r = subprocess.run([
        "klayout", "-b", "-r", lvs_5lm,
        "-rd", f"input={os.path.abspath(GDS)}",
        "-rd", f"report={os.path.abspath(lvsdb)}",
        "-rd", f"schematic={os.path.abspath(ref)}",
        "-rd", f"target_netlist={os.path.abspath(target_cir)}",
        "-rd", "thr=22", "-rd", "run_mode=deep",
        "-rd", "metal_level=5LM", "-rd", "metal_top=11K",
        "-rd", "mim_option=B", "-rd", "mim_cap=2",
        "-rd", "poly_res=3k",
        "-rd", "spice_net_names=true", "-rd", "spice_comments=false",
        "-rd", "scale=false", "-rd", "verbose=false",
        "-rd", "schematic_simplify=false", "-rd", "net_only=false",
        "-rd", "top_lvl_pins=true", "-rd", "combine=false",
        "-rd", "purge=false", "-rd", "purge_nets=false",
    ], cwd=out, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    open(os.path.join(out, "lvs-5lm.log"), "w").write(r.stdout)
    lvs_ok = (r.returncode == 0) and ("Congratulations! Netlists match." in r.stdout) and os.path.exists(lvsdb)
    if not lvs_ok:
        raise SystemExit(f"kpex 5LM LVS failed (rc={r.returncode}):\n{r.stdout[-1500:]}")

    _orig_from_json = TechInfo.from_json
    include_poly = [False]

    @classmethod
    def _patched_from_json(cls, jsonpb_path, dielectric_filter):
        ti = _orig_from_json.__func__(cls, jsonpb_path, dielectric_filter)
        for lyr in ti.tech.lvs_computed_layers:
            if lyr.layer_info.name == "metal5_con" and lyr.original_layer_name == "MetalTop":
                lyr.original_layer_name = "Metal5"
            if include_poly[0] and lyr.layer_info.name == "poly_con":
                lyr.layer_info.name = "poly2_con"
        return ti

    TechInfo.from_json = _patched_from_json
    try:
        out_std = os.path.join(out, "cc_std")
        KpexCLI().main([
            "kpex", "--pdk", "gf180mcuD", "--lvsdb", lvsdb, "--cell", CELL,
            "--out_dir", out_std, "--blackbox", "True", "--2.5D", "--mode", "CC",
            "--log_level", "warning",
        ])
        include_poly[0] = True
        out_poly = os.path.join(out, "cc_poly")
        KpexCLI().main([
            "kpex", "--pdk", "gf180mcuD", "--lvsdb", lvsdb, "--cell", CELL,
            "--out_dir", out_poly, "--blackbox", "True", "--2.5D", "--mode", "CC",
            "--log_level", "warning",
        ])
    finally:
        TechInfo.from_json = _orig_from_json

    net_std = os.path.join(out_std, f"{CELL}__{CELL}", f"{CELL}_k25d_pex_netlist.spice")
    rdb_std = os.path.join(out_std, f"{CELL}__{CELL}", f"{CELL}_k25d_pex_report.rdb.gz")
    net_poly = os.path.join(out_poly, f"{CELL}__{CELL}", f"{CELL}_k25d_pex_netlist.spice")
    return net_std, rdb_std, net_poly, "match"


def parse_kpex_net(path: str):
    """Parse kpex 2.5D CC SPICE netlist into MOS fingers, resistors, and Cext wiring caps."""
    fings, res_devs = [], []
    caps = defaultdict(float)
    for s in logical_lines(path):
        t = s.split()
        h = t[0].upper()
        if h.startswith((".SUBCKT", ".ENDS", ".END")):
            continue
        if h.startswith("M"):
            p = params(t[6:])
            fings.append(dict(
                raw_name=t[0],
                d=base(t[1]), g=base(t[2]), s=base(t[3]), b=base(t[4]),
                model=t[5].lower(),
                **{k: si(p.get(k, "0")) for k in ("l", "w", "as", "ad", "ps", "pd")},
            ))
        elif h.startswith("R") and any("ppolyf" in x.lower() for x in t):
            p = params(t[4:])
            res_devs.append(dict(
                raw_name=t[0], a=base(t[1]), b=base(t[2]), bulk=base(t[3]),
                model="ppolyf_u_3k",
                l=si(p.get("l", "0")), w=si(p.get("w", "0")),
            ))
        elif h.startswith("CEXT"):
            a, b = sorted((base(t[1]), base(t[2])))
            val = si(t[3])
            if a != b:
                caps[(a, b)] += val
    return fings, res_devs, caps


def inspect_rdb(rdb_path: str):
    """Break down kpex 2.5D RDB capacitances by kind (overlap/fringe/sidewall) & layer."""
    import klayout.rdb as rdb
    db = rdb.ReportDatabase("kpex")
    db.load(rdb_path)
    by_net_kind = defaultdict(float)
    by_pair_layer = defaultdict(float)

    def walk(cat, path_):
        p = path_ + [cat.name()]
        m = re.search(r"([0-9.eE+-]+) fF", cat.name())
        if not m:
            for sub in cat.each_sub_category():
                walk(sub, p)
            return
        val = float(m.group(1))
        kv = dict(s.split("=", 1) for s in p[1:-1] if "=" in s)
        lay = "_".join(v.lower() for k, v in sorted(kv.items()) if "layer" in k) or "x"
        if p[0].endswith("Sidewall"):
            pair, kind = (kv.get("inside", ""), kv.get("outside", "")), "sidewall"
        elif "Fringe" in p[0]:
            pair, kind = (kv.get("inside_net", ""), kv.get("outside_net", "")), "fringe"
        else:
            parts = [s.strip() for s in re.split(r"\s[–-]\s", p[-2])]
            pair = (parts[0], parts[1]) if len(parts) >= 2 else (parts[0], "")
            kind = "overlap"
            if lay == "x":
                lay = re.sub(r"[^a-z0-9]+", "_", p[0].lower()).strip("_")
        na, nb_ = base(pair[0]), base(pair[1])
        if na == nb_ or not na or not nb_:
            return
        a, b = sorted((na, nb_))
        by_pair_layer[(a, b, kind, lay)] += val
        for n in (a, b):
            by_net_kind[(n, kind)] += val

    for cat in db.each_category():
        walk(cat, [])
    return by_net_kind, by_pair_layer


# ------------------------------------------------------------------ 2. Magic CC (.ext) & RC
def run_magic_cc_and_rc():
    """Run official PDK Magic CC extraction (raw .ext) and extresist RC check."""
    out = os.path.join(BUILD, "magic")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    tcl = f"""gds read {os.path.abspath(GDS)}
load {CELL}
select top cell
extract all
ext2sim labels on
ext2sim
extresist tolerance 10
extresist
ext2spice default
ext2spice format ngspice
ext2spice scale off
ext2spice cthresh 0
ext2spice rthresh 1
ext2spice extresist on
ext2spice subcircuits top on
ext2spice -o {CELL}_magic_rc.spice
quit -noprompt
"""
    r = subprocess.run(
        ["magic", "-dnull", "-noconsole", "-rcfile", MAGICRC],
        input=tcl, cwd=out, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    open(os.path.join(out, "magic.log"), "w").write(r.stdout)
    ext_path = os.path.join(out, f"{CELL}.ext")
    rc_path = os.path.join(out, f"{CELL}_magic_rc.spice")
    if r.returncode != 0 or not os.path.exists(ext_path):
        raise SystemExit(f"Magic extraction failed (rc={r.returncode}):\n{r.stdout[-1200:]}")
    return ext_path, rc_path


def parse_magic_ext(path: str):
    """Parse raw Magic .ext directly (scale, MOS devices, resistors, MIMs, node/coupling C)."""
    scale_m = 5e-9
    fings, res_devs, mim_devs = [], [], []
    caps = defaultdict(float)
    magic_nets = set()
    for raw in open(path):
        t = raw.strip().split()
        if not t:
            continue
        if t[0] == "scale":
            scale_m = float(t[3]) * 1e-8
        elif t[0] == "substrate":
            magic_nets.add(base(t[1]))
        elif t[0] == "node":
            n = base(t[1])
            magic_nets.add(n)
            c_f = float(t[3]) * 1e-18
            if n != "avss" and c_f > 0:
                caps[tuple(sorted((n, "avss")))] += c_f
        elif t[0] == "cap":
            a, b = base(t[1]), base(t[2])
            c_f = float(t[3]) * 1e-18
            if a != b and c_f > 0:
                caps[tuple(sorted((a, b)))] += c_f
        elif t[0] == "device" and t[1] == "msubckt":
            mod = t[2].lower()
            kv = dict(x.split("=", 1) for x in t[7:9] if "=" in x)
            b = base(t[9])
            g = base(t[10])
            t1 = base(t[13])
            ap1 = [float(x) for x in t[15].split(",")] if "," in t[15] else [0.0, 0.0]
            t2 = base(t[16])
            ap2 = [float(x) for x in t[18].split(",")] if "," in t[18] else [0.0, 0.0]
            fings.append(dict(
                model=mod, l=float(kv["l"]) * scale_m, w=float(kv["w"]) * scale_m,
                b=b, g=g, d=t1, s=t2,
                ad=ap1[0] * scale_m * scale_m, pd=ap1[1] * scale_m,
                as_=ap2[0] * scale_m * scale_m, ps=ap2[1] * scale_m,
            ))
        elif t[0] == "device" and t[1] == "rsubckt":
            kv = dict(x.split("=", 1) for x in t[7:9] if "=" in x)
            res_devs.append(dict(
                model=t[2].lower(), l=float(kv["l"]) * scale_m, w=float(kv["w"]) * scale_m,
                bulk=base(t[9]), a=base(t[13]), b=base(t[16]),
            ))
        elif t[0] == "device" and t[1] == "csubckt":
            kv = dict(x.split("=", 1) for x in t[7:9] if "=" in x)
            mim_devs.append(dict(
                model=t[2].lower(), l=float(kv["l"]) * scale_m, w=float(kv["w"]) * scale_m,
                a=base(t[10]), b=base(t[13]),
            ))
    return fings, res_devs, mim_devs, caps, magic_nets


def map_resistor_chains(res_devs: list[dict]):
    """Walk all 4 series resistor chains from their unique degree-1 endpoints:
      1. s1   -> avdd (8 strips: XRS1[0..7], internal nodes s1r[0..6])
      2. s2   -> avdd (8 strips: XRS2[0..7], internal nodes s2r[0..6])
      3. avss -> vref (5 strips: XRL[0..4],  internal nodes rl[0..3])
      4. vref -> avdd (28 strips: XRU[0..27], internal nodes ru[0..26])
    """
    real = [r for r in res_devs if r["a"] != r["b"]]
    dums = [r for r in res_devs if r["a"] == r["b"]]
    if len(real) != 49:
        raise SystemExit(f"expected 49 active resistors, got {len(real)} (dums={len(dums)})")
    adj = defaultdict(list)
    for idx, r in enumerate(real):
        adj[r["a"]].append((r["b"], idx))
        adj[r["b"]].append((r["a"], idx))

    used = set()
    chains = {}
    node_map = {}

    def walk(tag: str, start: str, end: str, count: int, prefix: str):
        cur = start
        steps = []
        for step in range(count):
            cands = [(nb_, idx) for nb_, idx in adj[cur] if idx not in used]
            if not cands:
                raise SystemExit(f"broken resistor chain {tag} at {cur} (step {step})")
            nxt, idx = cands[0]
            used.add(idx)
            steps.append((cur, nxt, real[idx]))
            if step < count - 1:
                node_map[nxt] = f"{prefix}[{step}]"
            cur = nxt
        if cur != end:
            raise SystemExit(f"resistor chain {tag} ended at {cur}, expected {end}")
        chains[tag] = steps

    walk("XRS1", "s1",   "avdd", 8,  "s1r")
    walk("XRS2", "s2",   "avdd", 8,  "s2r")
    walk("XRL",  "avss", "vref", 5,  "rl")
    walk("XRU",  "vref", "avdd", 28, "ru")
    assert len(used) == 49
    return chains, dums, node_map


def remap_caps(raw_caps: dict, node_map: dict, known_nets: set):
    out = defaultdict(float)
    unmapped = defaultdict(float)
    for (a, b), v in raw_caps.items():
        ma, mb = node_map.get(a, a), node_map.get(b, b)
        if ma == mb:
            continue
        if ma in known_nets and mb in known_nets:
            out[tuple(sorted((ma, mb)))] += v
        else:
            unmapped[tuple(sorted((ma, mb)))] += v
    return out, unmapped


# ------------------------------------------------------------------ 3. RC Bound & Magic RC Report
def rc_bound(ctot_ff: dict):
    """Conservative upper bound on wiring R, IR drop, and RC time constants."""
    import klayout.db as kdb
    ly = kdb.Layout()
    ly.read(GDS)
    b = ly.cell(CELL).dbbox()
    w_um, h_um = b.width(), b.height()

    # ct switched-cap path: 2.4 um M5 (0.50 wide) + 1x1 Via4->Via1 (4 vias) + 1 contact
    r_ct = RS_METAL * 2.4 / 0.50 + 4 * R_VIA + 20.0
    tau_ct_ps = r_ct * (54.52 + ctot_ff["ct"]) * 1e-15 * 1e12
    # vref path: divider tap -> M2 (18 um) + M3 (6 um) + 2 vias
    r_vref = RS_METAL * 24.0 / icl.TRK_W + 2 * R_VIA
    # OTA vg compensation path: XCG M5 -> 2x2 Via4/Via3 -> M2 (13 um) + M3 (27 um)
    r_vg = RS_METAL * 40.0 / icl.TRK_W + R_VIA / 4.0 + R_VIA / 4.0 + 2 * R_VIA
    tau_vg_ns = r_vg * 4.307e-12 * 1e9
    # Pass-mirror degeneration paths s1, s2 (matching M2+M3 lengths ~15 um + 2 vias)
    r_s12 = RS_METAL * 15.0 / icl.TRK_W + 2 * R_VIA
    # Supply strap (avdd / avss, 1.20 um wide M4, ~15 uA DC analog current)
    r_sup = RS_METAL * h_um / icl.STRAP_W + 2 * R_VIA / 4.0
    ir_sup_15ua_uv = r_sup * 15e-6 * 1e6
    print(f"pex_rc_r_ct_bound_ohm = {r_ct:.1f} (tau_ct = {tau_ct_ps:.2f} ps << 25 ns half-period)")
    print(f"pex_rc_r_vref_bound_ohm = {r_vref:.1f} ({100 * r_vref / 252000:.4f} % of 252 kohm R_vref)")
    print(f"pex_rc_r_vg_bound_ohm = {r_vg:.1f} (tau_vg = {tau_vg_ns:.3f} ns << 1 / (2*pi*295 kHz) = 540 ns)")
    print(f"pex_rc_r_s12_bound_ohm = {r_s12:.1f} ({100 * r_s12 / 506000:.4f} % of 506 kohm R_deg)")
    print(f"pex_rc_r_sup_bound_ohm = {r_sup:.2f} (15 uA DC IR = {ir_sup_15ua_uv:.1f} uV)")
    return dict(r_ct_ohm=round(r_ct, 2), tau_ct_ps=round(tau_ct_ps, 2),
                r_vref_ohm=round(r_vref, 2), r_vref_pct=round(100 * r_vref / 252000.0, 5),
                r_vg_ohm=round(r_vg, 2), tau_vg_ns=round(tau_vg_ns, 4),
                r_s12_ohm=round(r_s12, 2), r_s12_pct=round(100 * r_s12 / 506000.0, 5),
                r_sup_ohm=round(r_sup, 2), ir_sup_15ua_uv=round(ir_sup_15ua_uv, 2))


def rc_magic_report(rc_path: str):
    """Report which nets Magic extresist split into resistors."""
    rsum = defaultdict(list)
    for s in logical_lines(rc_path):
        t = s.split()
        if t[0][0] in "Rr" and len(t) >= 4 and not any("ppolyf" in x.lower() for x in t):
            try:
                rv = si(t[3])
            except ValueError:
                continue
            na = t[1].split(".")[0].lower()
            rsum[na].append(rv)
    sig_nets = sorted(n for n in rsum if n not in ("avdd", "avss", "dvdd", "dvss"))
    print(f"pex_magic_rc_total_resistors = {sum(len(v) for v in rsum.values())}")
    print(f"pex_magic_rc_signal_nets_split = {','.join(sig_nets) or 'none'}")
    out = {}
    for n, vs in sorted(rsum.items()):
        out[n] = dict(count=len(vs), min_ohm=round(min(vs), 3), max_ohm=round(max(vs), 2),
                      sum_ohm=round(sum(vs), 2))
        print(f"pex_magic_rc_{n} = count:{len(vs)} min:{min(vs):.2f} max:{max(vs):.1f} ohm")
    return dict(signal_nets_split=sig_nets, by_net=out)


def main():
    if not os.path.exists(GDS):
        raise SystemExit(f"no {GDS}; run ./run_layout.sh first")
    os.makedirs(DATA, exist_ok=True)
    sha = hashlib.sha256(open(GDS, "rb").read()).hexdigest()[:16]
    print(f"pex_gds_sha256 = {sha}")

    r_nodes = ([f"ru[{k}]" for k in range(27)] + [f"rl[{k}]" for k in range(4)] +
               [f"s1r[{k}]" for k in range(7)] + [f"s2r[{k}]" for k in range(7)])
    known = set(PORTS + LABELLED + r_nodes)

    # 1. Run KLayout 5LM (poly_res=3k, combine=false) LVSDB + kpex 2.5D CC
    net_k_std, rdb_std, net_k_poly, lvs_kpex = run_kpex_5lm()
    print(f"pex_kpex_5lm_lvs = {lvs_kpex}")
    fings_k, res_k, raw_caps_k_std = parse_kpex_net(net_k_std)
    _, _, raw_caps_k_poly = parse_kpex_net(net_k_poly)
    chains_k, dum_res_k, map_k = map_resistor_chains(res_k)
    caps_k_std, unmap_k = remap_caps(raw_caps_k_std, map_k, known)
    caps_k_poly, _ = remap_caps(raw_caps_k_poly, map_k, known)

    # Extract exact M4-M5 overlap inside all 4 MIM banks from kpex 2.5D RDB
    by_net_kind, by_pair_layer = inspect_rdb(rdb_std)
    mim_pairs = {("avss", "vref"), ("avss", "ct"), ("a", "avss"), ("avss", "vg")}
    mim_m4m5_ff = {}
    for (a, b, kind, lay), v_ff in by_pair_layer.items():
        if (a, b) in mim_pairs and kind == "overlap" and "metal4" in lay and "metal5" in lay:
            mim_m4m5_ff[(a, b)] = mim_m4m5_ff.get((a, b), 0.0) + v_ff
    for pair, v_ff in sorted(mim_m4m5_ff.items()):
        print(f"pex_mim_m4m5_overlap_{pair[0]}_{pair[1]}_ff = {v_ff:.4f}")

    # 2. Run official PDK Magic CC (.ext) + extresist RC
    ext_path, rc_path = run_magic_cc_and_rc()
    fings_m, res_m, mims_m, raw_caps_m, magic_nets = parse_magic_ext(ext_path)
    magic_dnwell_iso = ("avss" in magic_nets and "dvss" in magic_nets and
                        "avdd" in magic_nets and "dvdd" in magic_nets)
    print(f"pex_magic_dnwell_isolated = {1 if magic_dnwell_iso else 0}")
    print(f"pex_magic_mims_extracted = {len(mims_m)}")
    if not magic_dnwell_iso:
        raise SystemExit(f"Magic did NOT isolate dvss/dvdd from avss/avdd! nets={sorted(magic_nets)}")
    chains_m, dum_res_m, map_m = map_resistor_chains(res_m)
    caps_m, unmap_m = remap_caps(raw_caps_m, map_m, known)

    # Deduplicate fake M4-M5 overlap inside all 92 MIMs from kpex 2.5D CC ONLY!
    # (Magic paints *mimcap on metal4 plane, so Magic raw .ext ALREADY excludes MIM overlap!)
    caps_m_dedup = dict(caps_m)
    caps_k_dedup = dict(caps_k_std)
    for pair, v_ff in mim_m4m5_ff.items():
        caps_k_dedup[pair] = max(0.0, caps_k_dedup.get(pair, 0.0) - v_ff * 1e-15)

    # 3. Cross-check all 28 analog MOS + 36 digital MOS between KLayout & Magic .ext
    ports_ref, mos_ref, res_ref, cap_ref, stds_ref = ic_build.parse_ic_source_spice(IC_SPICE)
    ref_by_name = {d["name"].upper(): d for d in mos_ref}
    by_sig = {}
    for name, r in ref_by_name.items():
        by_sig[sig(r["model"], r["L"] * 1e-6, r["g"], r["b"], r["d"], r["s"])] = name

    dum_idx = 0
    for rname, dev, g, nl, nr, L, W in icl.fingers():
        if dev != icl.DUM:
            continue
        kind = icl.ROWS[rname]["kind"]
        model = "pfet_03v3" if kind == "p" else "nfet_03v3"
        b = "avdd" if kind == "p" else "avss"
        k = sig(model, L * 1e-6, g, b, nl, nr)
        if k not in by_sig:
            by_sig[k] = f"XDUM{dum_idx}"
            dum_idx += 1

    def accumulate_mos(fings, is_magic=False):
        acc = defaultdict(lambda: dict(w=0.0, nf=0, as_=0.0, ad=0.0, ps=0.0, pd=0.0, f=None))
        dig_count = 0
        for f in fings:
            if f["b"] in ("dvdd", "dvss"):
                dig_count += 1
                continue
            k = sig(f["model"], f["l"], f["g"], f["b"], f["d"], f["s"])
            name = by_sig.get(k)
            if name is None:
                raise SystemExit(f"extracted analog finger fits no device (magic={is_magic}): {f}")
            a = acc[name]
            a["f"] = f
            a["w"] += f["w"]
            a["nf"] += 1
            as_v = f["as_"] if is_magic else f["as"]
            flip = name in ref_by_name and f["d"] != ref_by_name[name]["d"].lower()
            a["ad"] += as_v if flip else f["ad"]
            a["as_"] += f["ad"] if flip else as_v
            a["pd"] += f["ps"] if flip else f["pd"]
            a["ps"] += f["pd"] if flip else f["ps"]
        return acc, dig_count

    acc_k, dig_k = accumulate_mos(fings_k, is_magic=False)
    acc_m, dig_m = accumulate_mos(fings_m, is_magic=True)
    print(f"pex_digital_mos_klayout = {dig_k}")
    print(f"pex_digital_mos_magic = {dig_m}")
    if dig_k != 36 or dig_m != 36:
        raise SystemExit(f"expected 36 digital MOS in DNWELL, got klayout={dig_k}, magic={dig_m}")

    wdev = max(
        abs(acc_k[n]["w"] - ref_by_name[n]["W"] * ref_by_name[n]["m"] * 1e-6)
        / (ref_by_name[n]["W"] * ref_by_name[n]["m"] * 1e-6)
        for n in ref_by_name
    )
    nfdev = sum(1 for n in ref_by_name if acc_k[n]["nf"] != ref_by_name[n]["nf"] * ref_by_name[n]["m"])
    # Check area agreement between KLayout & Magic across all 28 analog MOS
    # (note: dog-bone devices XSA/XSG/XSU1/XSU2 may have tiny 2D corner convention differences; log both!)
    dog_devs = {"XSA", "XSG", "XSU1", "XSU2"}
    std_area_dev = max(
        abs((acc_k[n]["ad"] + acc_k[n]["as_"]) - (acc_m[n]["ad"] + acc_m[n]["as_"]))
        / (acc_k[n]["ad"] + acc_k[n]["as_"])
        for n in ref_by_name if n not in dog_devs
    )
    dog_area_dev = max(
        abs((acc_k[n]["ad"] + acc_k[n]["as_"]) - (acc_m[n]["ad"] + acc_m[n]["as_"]))
        / (acc_k[n]["ad"] + acc_k[n]["as_"])
        for n in ref_by_name if n in dog_devs
    )
    print(f"pex_mos_std_area_dev_pct = {std_area_dev * 100:.4f}")
    print(f"pex_mos_dog_area_dev_pct = {dog_area_dev * 100:.4f}")
    for n in sorted(dog_devs):
        ak, am = acc_k[n], acc_m[n]
        print(f"pex_dog_{n}_k_vs_m = ad:{ak['ad']*1e12:.4f}/{am['ad']*1e12:.4f}p "
              f"as:{ak['as_']*1e12:.4f}/{am['as_']*1e12:.4f}p "
              f"pd:{ak['pd']*1e6:.3f}/{am['pd']*1e6:.3f}u ps:{ak['ps']*1e6:.3f}/{am['ps']*1e6:.3f}u")
    if wdev > 1e-4 or nfdev > 0 or std_area_dev > 1e-4:
        raise SystemExit(f"MOS cross-check failed: wdev={wdev} nfdev={nfdev} std_area_dev={std_area_dev}")

    # 4. Total wiring capacitance per active signal net & distributed resistor sums
    sig_nets = ["ct", "a", "vref", "vg", "iout", "ibias", "s1", "s2", "d1", "d2",
                "fh1", "fh2", "dl", "ts", "nb", "vcasp", "vcasn", "sl1", "sl2", "su",
                "ncm", "pcm", "clk", "clkb", "p1", "p1b", "phi1", "p2", "p2b", "phi2"]
    ctot_m = {n: sum(v for pr, v in caps_m_dedup.items() if n in pr) for n in sig_nets}
    ctot_k = {n: sum(v for pr, v in caps_k_dedup.items() if n in pr) for n in sig_nets}
    ctot_kp = {n: sum(v for pr, v in caps_k_poly.items() if n in pr) for n in sig_nets}
    rdiv_c_m = sum(v for pr, v in caps_m_dedup.items()
                   if any(n.startswith(("ru[", "rl[")) for n in pr))
    rdeg_c_m = sum(v for pr, v in caps_m_dedup.items()
                   if any(n.startswith(("s1r[", "s2r[")) for n in pr))
    rdiv_c_k = sum(v for pr, v in caps_k_dedup.items()
                   if any(n.startswith(("ru[", "rl[")) for n in pr))
    rdeg_c_k = sum(v for pr, v in caps_k_dedup.items()
                   if any(n.startswith(("s1r[", "s2r[")) for n in pr))

    # 5. Emit SPICE drop-ins preserving EXACT ic_source.spice device order & names!
    fmt = lambda v, u, sc: f"{v / sc:.6g}{u}"  # noqa: E731

    def fmt_mos_line(d_ref: dict, acc_src: dict) -> str:
        name = d_ref["name"].upper()
        a = acc_src[name]
        w_inst, nf_inst = a["w"], a["nf"]
        as_inst, ad_inst = a["as_"], a["ad"]
        ps_inst, pd_inst = a["ps"], a["pd"]
        nrd = (ad_inst / w_inst) / w_inst
        nrs = (as_inst / w_inst) / w_inst
        return (f"{name} {d_ref['d']} {d_ref['g']} {d_ref['s']} {d_ref['b']} {d_ref['model']} "
                f"L={fmt(d_ref['L'] * 1e-6, 'u', 1e-6)} W={fmt(w_inst, 'u', 1e-6)} "
                f"nf={nf_inst} m=1 "
                f"ad={fmt(ad_inst, 'p', 1e-12)} pd={fmt(pd_inst, 'u', 1e-6)} "
                f"as={fmt(as_inst, 'p', 1e-12)} ps={fmt(ps_inst, 'u', 1e-6)} "
                f"nrd={nrd:.4g} nrs={nrs:.4g}")

    def emit_subckt(out_path: str, cap_dict: dict, acc_src: dict, tag_str: str):
        with open(out_path, "w") as fo:
            fo.write(f"* ic_source extracted from analog_layout/ic_source ({tag_str}, gf180mcuD).\n"
                     "* GENERATED by analog_layout/ic_source/extract.py -- do not edit.\n"
                     "* Exact schematic device names & order preserved (for MC seed & tb_ic compatibility),\n"
                     "* exact drawn AS/AD/PS/PD on all 28 analog MOS, 7 frozen stdcells in DNWELL+LVPWELL,\n"
                     "* exact 5 nm grid passives (49x 1x20 um ppolyf_u_3k, 92x 5x5 um MIM), hard-off dummies,\n"
                     "* and distributed wiring & resistor-chain parasitic capacitances.\n"
                     f".subckt ic_source {' '.join(PORTS)}\n")
            # Replay exact ic_source.spice lines, augmenting analog MOS with drawn S/D parameters
            inside = False
            for raw in open(IC_SPICE):
                s = raw.strip()
                if not s or s.startswith("*"):
                    continue
                t = s.split()
                if t[0].lower() == ".subckt" and t[1] == "ic_source":
                    inside = True
                    continue
                if inside and t[0].lower() == ".ends":
                    break
                if not inside:
                    continue
                uname = t[0].upper()
                if uname in ref_by_name:
                    fo.write(fmt_mos_line(ref_by_name[uname], acc_src) + "\n")
                else:
                    fo.write(s + "\n")
            # Hard-off analog dummy MOS groups (exact drawn S/D)
            for name in sorted(n for n in acc_src if n not in ref_by_name):
                a = acc_src[name]
                f = a["f"]
                fo.write(
                    f"{name} {f['d']} {f['g']} {f['s']} {f['b']} {f['model']} "
                    f"L={fmt(f['l'], 'u', 1e-6)} W={fmt(a['w'], 'u', 1e-6)} "
                    f"nf={a['nf']} m=1 "
                    f"ad={fmt(a['ad'], 'p', 1e-12)} pd={fmt(a['pd'], 'u', 1e-6)} "
                    f"as={fmt(a['as_'], 'p', 1e-12)} ps={fmt(a['ps'], 'u', 1e-6)}\n"
                )
            # Parasitic wiring capacitances (deduplicated)
            ci = 0
            for (a, b), v in sorted(cap_dict.items()):
                if v <= 1e-19:
                    continue
                ci += 1
                fo.write(f"CPEX{ci} {a} {b} {fmt(v, 'f', 1e-15)}\n")
            fo.write(".ends ic_source\n")

    # Note: Magic reports exact 2D polygon area on dog-bone XSA/XSG/XSU1/XSU2; use Magic acc_m for primary
    # (0.000% identical to KLayout acc_k on all 24 standard MOS!) and KLayout acc_k for kpex secondary.
    emit_subckt(os.path.join(BUILD, "ic_source_pex.spice"), caps_m_dedup, acc_m,
                "Magic CC .ext + drawn devices")
    emit_subckt(os.path.join(BUILD, "ic_source_pex_kpex.spice"), caps_k_dedup, acc_k,
                "kpex 2.5D CC cross-check")

    # Report any unmapped internal nodes (expected: ONLY the 2 anonymous NOR2 series-PMOS nodes!)
    print(f"pex_unmapped_magic_pairs = {len(unmap_m)} (sum={sum(unmap_m.values())*1e15:.3f} fF)")
    print(f"pex_unmapped_kpex_pairs = {len(unmap_k)} (sum={sum(unmap_k.values())*1e15:.3f} fF)")

    # Write data/pex_caps.csv
    all_pairs = sorted(set(caps_m_dedup) | set(caps_k_dedup))
    with open(os.path.join(DATA, "pex_caps.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["net_a", "net_b", "magic_cc_ff", "kpex_25d_ff", "kpex_poly_ff"])
        for a, b in all_pairs:
            w.writerow([a, b,
                        round(caps_m_dedup.get((a, b), 0.0) * 1e15, 4),
                        round(caps_k_dedup.get((a, b), 0.0) * 1e15, 4),
                        round(caps_k_poly.get((a, b), 0.0) * 1e15, 4)])

    # Print key parasitic summary
    ctot_m_ff = {n: round(ctot_m[n] * 1e15, 3) for n in sig_nets}
    ctot_k_ff = {n: round(ctot_k[n] * 1e15, 3) for n in sig_nets}
    ctot_kp_ff = {n: round(ctot_kp[n] * 1e15, 3) for n in sig_nets}
    print(f"pex_mos_analog_count = {len(mos_ref)} (total {sum(a['nf'] for n, a in acc_m.items() if n in ref_by_name)} active + {sum(a['nf'] for n, a in acc_m.items() if n not in ref_by_name)} dummy fingers)")
    print(f"pex_res_active_count = 49 (+ {len(dum_res_m)} dummies)")
    print(f"pex_cap_pairs_magic = {sum(1 for v in caps_m_dedup.values() if v > 1e-19)}")
    print(f"pex_cap_pairs_kpex = {sum(1 for v in caps_k_dedup.values() if v > 1e-19)}")
    print(f"pex_rdiv_total_c_magic_ff = {rdiv_c_m * 1e15:.2f}")
    print(f"pex_rdiv_total_c_kpex_ff = {rdiv_c_k * 1e15:.2f}")
    print(f"pex_rdeg_total_c_magic_ff = {rdeg_c_m * 1e15:.2f}")
    print(f"pex_rdeg_total_c_kpex_ff = {rdeg_c_k * 1e15:.2f}")
    for n in sig_nets:
        print(f"pex_c_{n}_ff = magic:{ctot_m_ff[n]:.3f} kpex:{ctot_k_ff[n]:.3f} kpex_poly:{ctot_kp_ff[n]:.3f}")

    # Key coupling pairs (ct, a-vref, clock feedthrough, avss-dvss)
    key_pairs = [
        ("avss", "ct"), ("ct", "phi1"), ("ct", "phi2"), ("a", "ct"),
        ("a", "vref"), ("a", "avss"), ("avss", "vref"), ("avss", "vg"),
        ("avss", "iout"), ("avss", "dvss"), ("avdd", "dvdd"),
        ("clk", "avss"), ("a", "phi1"), ("a", "phi2"),
    ]
    key_cc = {}
    for na, nb_ in key_pairs:
        pr = tuple(sorted((na, nb_)))
        vm = round(caps_m_dedup.get(pr, 0.0) * 1e15, 4)
        vk = round(caps_k_dedup.get(pr, 0.0) * 1e15, 4)
        key_cc[f"{pr[0]}__{pr[1]}"] = dict(magic_ff=vm, kpex_ff=vk)
        print(f"pex_cc_{pr[0]}_{pr[1]}_ff = magic:{vm:.4f} kpex:{vk:.4f}")

    # 6. RC checks
    rc_b = rc_bound(ctot_m_ff)
    rc_m = rc_magic_report(rc_path)

    # Layer/kind breakdown from kpex RDB (subtracting fake M4-M5 MIM overlap!)
    rdb_breakdown = {}
    for n in sig_nets:
        ov = by_net_kind.get((n, "overlap"), 0.0)
        for (pa, pb), v_ff in mim_m4m5_ff.items():
            if n in (pa, pb):
                ov = max(0.0, ov - v_ff)
        rdb_breakdown[n] = dict(
            overlap_ff=round(ov, 3),
            fringe_ff=round(by_net_kind.get((n, "fringe"), 0.0), 3),
            sidewall_ff=round(by_net_kind.get((n, "sidewall"), 0.0), 3),
        )

    summary = dict(
        gds_sha256=sha,
        kpex_5lm_lvs=lvs_kpex,
        magic_dnwell_isolated=magic_dnwell_iso,
        magic_mims_extracted=len(mims_m),
        mos_std_area_dev_pct=round(std_area_dev * 100, 5),
        mos_dog_area_dev_pct=round(dog_area_dev * 100, 5),
        mim_m4m5_overlap_dedup_kpex_ff={f"{a}__{b}": round(v, 4) for (a, b), v in sorted(mim_m4m5_ff.items())},
        cap_pairs_magic=sum(1 for v in caps_m_dedup.values() if v > 1e-19),
        cap_pairs_kpex=sum(1 for v in caps_k_dedup.values() if v > 1e-19),
        rdiv_total_c_magic_ff=round(rdiv_c_m * 1e15, 3),
        rdiv_total_c_kpex_ff=round(rdiv_c_k * 1e15, 3),
        rdeg_total_c_magic_ff=round(rdeg_c_m * 1e15, 3),
        rdeg_total_c_kpex_ff=round(rdeg_c_k * 1e15, 3),
        ctot_magic_ff=ctot_m_ff,
        ctot_kpex_ff=ctot_k_ff,
        ctot_kpex_poly_ff=ctot_kp_ff,
        key_couplings_ff=key_cc,
        kpex_rdb_breakdown=rdb_breakdown,
        rc_bound=rc_b,
        rc_magic=rc_m,
    )
    with open(os.path.join(DATA, "pex_summary.json"), "w") as fo:
        json.dump(summary, fo, indent=2)
    print(f"Wrote {os.path.join(DATA, 'pex_summary.json')} and {os.path.join(BUILD, 'ic_source_pex.spice')}")


if __name__ == "__main__":
    main()
