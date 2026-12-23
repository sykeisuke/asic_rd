#!/usr/bin/env python3
"""Parasitic extraction of the vrlo_ref layout (Magic CC + kpex 2.5D CC cross-check + Magic RC).

    ./run_extract.sh          # or inside container: python3 extract.py

Produces:
  build/vrlo_ref_pex.spice       primary PEX drop-in for mixed_signal/vrlo_ref/vrlo_ref.spice
  build/vrlo_ref_pex_lb.spice    loop-broken Middlebrook variant (vrlo_ref_lb, XM1 gate -> fb)
  build/vrlo_ref_pex_kpex.spice  secondary drop-in using kpex 2.5D CC caps (cross-check)
  data/pex_summary.json          all parasitic C, layer breakdown, extractor comparison, RC metrics
  data/pex_caps.csv              every net-pair capacitance (Magic CC vs kpex 2.5D CC, fF)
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
VR_SPICE = os.path.join(MS, "vrlo_ref", "vrlo_ref.spice")
BUILD = os.path.join(HERE, "build")
DATA = os.path.join(HERE, "data")
GDS = os.path.join(BUILD, "gds", "vrlo_ref.gds")
MAGICRC = "/foss/pdks/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"

sys.path.insert(0, HERE)
import build as vr_build  # noqa: E402
import vrlo_ref_layout as vrl  # noqa: E402

CELL = "vrlo_ref"
PORTS = list(vrl.PORTS)
LABELLED = list(vrl.INTERNAL_NETS)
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
    return "avss" if nl in (SUB, "vsubs", "0") else nl


def sig(model: str, l_m: float, g: str, b: str, d: str, s: str):
    return (model.lower(), round(l_m * 1e9), g.lower(), b.lower(), frozenset((d.lower(), s.lower())))


# ------------------------------------------------------------------ 1. kpex 5LM + 2.5D CC
def write_kpex_reference(path: str):
    """Uncombined reference netlist for kpex's 5LM LVS (64 MOS + 60 R + 2 MIM)."""
    lines = [f".subckt {CELL} {' '.join(PORTS + LABELLED + [SUB])}"]
    for i, (rname, dev, g, nl, nr, L, W) in enumerate(vrl.fingers()):
        kind = vrl.ROWS[rname]["kind"]
        model = "pfet_03v3" if kind == "p" else "nfet_03v3"
        b = "avdd" if kind == "p" else SUB
        lines.append(f"M{dev}_{i} {nl} {g} {nr} {b} {model} L={L:g}u W={W:g}u")
    for rname, _row, _col, nb, nt in vrl.RESISTORS:
        lines.append(f"R{rname} {nb} {nt} {SUB} ppolyf_u_3k W={vrl.RES_W:g}u L={vrl.RES_L:g}u")
    for cname, na, nb_, w, l in vrl.MIMS:
        lines.append(f"C{cname} {na} {nb_} cap_mim_2f0_m4m5_noshield W={w:g}u L={l:g}u")
    lines.append(f".ends {CELL}")
    with open(path, "w") as fo:
        fo.write("\n".join(lines) + "\n")


def run_kpex_5lm():
    """Run KLayout 5LM LVSDB (poly_res=3k) + kpex 2.5D CC (standard and +Poly2 diagnostic)."""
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
        raise SystemExit(f"kpex 5LM LVS failed (rc={r.returncode}):\n{r.stdout[-1200:]}")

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
    for raw in open(path):
        t = raw.strip().split()
        if not t:
            continue
        if t[0] == "scale":
            scale_m = float(t[3]) * 1e-8
        elif t[0] == "node":
            n = base(t[1])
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
    return fings, res_devs, mim_devs, caps


def map_divider_chain(res_devs: list[dict]):
    """Walk the 55-unit divider (48 strips avdd->tap, 7 strips tap->avss),
    mapping internal unlabelled nodes to r1..r47 and r49..r54."""
    real = [r for r in res_devs if r["a"] != r["b"]]
    dums = [r for r in res_devs if r["a"] == r["b"]]
    if len(real) != 55:
        raise SystemExit(f"expected 55 active resistors, got {len(real)} (dums={len(dums)})")
    adj = defaultdict(list)
    for idx, r in enumerate(real):
        adj[r["a"]].append((r["b"], idx))
        adj[r["b"]].append((r["a"], idx))

    used = set()
    chain = []
    node_map = {}

    def walk_branch(start: str, end: str, count: int, first_idx: int):
        cur = start
        for step in range(count):
            cands = [(nb_, idx) for nb_, idx in adj[cur] if idx not in used]
            # At 'tap' (degree 2), we walk avdd->tap first so tap->avss has only 1 unused edge!
            if not cands:
                raise SystemExit(f"broken resistor branch at {cur} (step {step})")
            nxt, idx = cands[0]
            used.add(idx)
            chain.append((cur, nxt, real[idx]))
            if step < count - 1:
                node_map[nxt] = f"r{first_idx + step}"
            cur = nxt
        if cur != end:
            raise SystemExit(f"resistor branch ended at {cur}, expected {end}")

    walk_branch("avdd", "tap", 48, 1)
    walk_branch("tap", "avss", 7, 49)
    return chain, dums, node_map


def remap_caps(raw_caps: dict, node_map: dict):
    out = defaultdict(float)
    for (a, b), v in raw_caps.items():
        ma, mb = node_map.get(a, a), node_map.get(b, b)
        if ma != mb and not ma.startswith("a_") and not mb.startswith("a_") and not ma.startswith("$") and not mb.startswith("$"):
            out[tuple(sorted((ma, mb)))] += v
    return out


# ------------------------------------------------------------------ 3. RC Bound & Magic RC Report
def rc_bound(ctot_ff: dict):
    """Conservative upper bound on wiring R, dump IR drop, and RC time constants."""
    import klayout.db as kdb
    ly = kdb.Layout()
    ly.read(GDS)
    b = ly.cell(CELL).dbbox()
    w_um, h_um = b.width(), b.height()
    # vrlo dump path: XCD M5 -> 2x3 Via4/Via3 -> 1.0 um M3 (4 um) -> 2x1 Via2 -> 0.48 um M2 (18 um) -> XMS drains
    r_vrlo_dump = (RS_METAL * 4.0 / vrl.M3_VRLO_W + R_VIA / 6.0 + R_VIA / 6.0
                   + R_VIA / 4.0 + RS_METAL * 18.0 / vrl.TRK_WIDE + R_VIA / 24.0)   # 12 columns x 2-cut Via1
    ir_dump_1ma_mv = r_vrlo_dump * 1e-3 * 1e3
    # tap path: resistor tap -> M2 (22 um) -> Via2 -> M3 (7 um) -> XM2 gate
    r_tap = RS_METAL * 29.0 / vrl.TRK_W + 2 * R_VIA / 2.0             # 2 cuts per via connection
    # OTA internal nodes g / d1: M2+M3 (~20 um) + 4 vias + poly gate
    r_ota = RS_METAL * 20.0 / vrl.TRK_W + 4 * R_VIA / 2.0 + RS_POLY * (2.0 / 0.5)
    tau_g_ps = r_ota * ctot_ff["g"] * 1e-15 * 1e12
    tau_d1_ps = r_ota * ctot_ff["d1"] * 1e-15 * 1e12
    r_sup = RS_METAL * h_um / vrl.STRAP_W + 2 * R_VIA / 4.0
    ir_sup_15ua_uv = r_sup * 15e-6 * 1e6
    print(f"pex_rc_r_vrlo_dump_est_ohm = {r_vrlo_dump:.2f} (1 mA dump IR = {ir_dump_1ma_mv:.2f} mV)")
    print(f"pex_rc_r_tap_est_ohm = {r_tap:.1f} ({100 * r_tap / 386000:.4f} % of 386 kohm R_tap)")
    print(f"pex_rc_r_ota_bound_ohm = {r_ota:.1f} (tau_g={tau_g_ps:.2f} ps, tau_d1={tau_d1_ps:.2f} ps)")
    print(f"pex_rc_r_sup_bound_ohm = {r_sup:.2f} (15 uA DC IR = {ir_sup_15ua_uv:.1f} uV)")
    return dict(r_vrlo_dump_ohm=round(r_vrlo_dump, 2), ir_dump_1ma_mv=round(ir_dump_1ma_mv, 3),
                r_tap_ohm=round(r_tap, 2), r_tap_pct=round(100 * r_tap / 386000.0, 5),
                r_ota_ohm=round(r_ota, 2), tau_g_ps=round(tau_g_ps, 3), tau_d1_ps=round(tau_d1_ps, 3),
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
    sig_nets = sorted(n for n in rsum if n not in ("avdd", "avss"))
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

    # 1. Run KLayout 5LM (poly_res=3k) LVSDB + kpex 2.5D CC
    net_k_std, rdb_std, net_k_poly, lvs_kpex = run_kpex_5lm()
    print(f"pex_kpex_5lm_lvs = {lvs_kpex}")
    fings_k, res_k, raw_caps_k_std = parse_kpex_net(net_k_std)
    _, _, raw_caps_k_poly = parse_kpex_net(net_k_poly)
    chain_k, dum_res_k, map_k = map_divider_chain(res_k)
    caps_k_std = remap_caps(raw_caps_k_std, map_k)
    caps_k_poly = remap_caps(raw_caps_k_poly, map_k)

    # Extract exact M4-M5 overlap inside XCD (avss, vrlo) and XCT (avss, tap) from kpex 2.5D RDB
    by_net_kind, by_pair_layer = inspect_rdb(rdb_std)
    mim_m4m5_ff = {}
    for (a, b, kind, lay), v_ff in by_pair_layer.items():
        if (a, b) in (("avss", "vrlo"), ("avss", "tap")) and kind == "overlap" and "metal4" in lay and "metal5" in lay:
            mim_m4m5_ff[(a, b)] = mim_m4m5_ff.get((a, b), 0.0) + v_ff
    for pair, v_ff in sorted(mim_m4m5_ff.items()):
        print(f"pex_mim_m4m5_overlap_{pair[0]}_{pair[1]}_ff = {v_ff:.4f}")

    # 2. Run official PDK Magic CC (.ext) + extresist RC
    ext_path, rc_path = run_magic_cc_and_rc()
    fings_m, res_m, mims_m, raw_caps_m = parse_magic_ext(ext_path)
    chain_m, dum_res_m, map_m = map_divider_chain(res_m)
    caps_m = remap_caps(raw_caps_m, map_m)

    # Deduplicate fake M4-M5 ILD overlap inside XCD and XCT from kpex 2.5D CC ONLY:
    #   - KLayout LVS keeps metal4_con (avss) continuous under FuseTop (vrlo/tap), so kpex
    #     adds 65.58 fF (XCD) + 18.58 fF (XCT) on top of cap_mim_2f0_m4m5_noshield.
    #   - Magic paints *mimcap (top-plate net) on the metal4 plane (`paint mimcap m4 mimcap`),
    #     so M5 over *mimcap is same-net and Magic raw .ext ALREADY excludes the MIM overlap!
    caps_m_dedup = dict(caps_m)
    caps_k_dedup = dict(caps_k_std)
    for pair, v_ff in mim_m4m5_ff.items():
        caps_k_dedup[pair] = max(0.0, caps_k_dedup.get(pair, 0.0) - v_ff * 1e-15)

    # 3. Cross-check all 11 schematic MOS devices between KLayout and Magic .ext
    ports_ref, mos_ref, res_ref, cap_ref = vr_build.parse_vrlo_ref_spice(VR_SPICE)
    ref_by_name = {d["name"].upper(): d for d in mos_ref}
    by_sig = {}
    for name, r in ref_by_name.items():
        by_sig[sig(r["model"], r["L"] * 1e-6, r["g"], r["b"], r["d"], r["s"])] = name

    dum_idx = 0
    for rname, dev, g, nl, nr, L, W in vrl.fingers():
        if dev != vrl.DUM:
            continue
        kind = vrl.ROWS[rname]["kind"]
        model = "pfet_03v3" if kind == "p" else "nfet_03v3"
        b = "avdd" if kind == "p" else "avss"
        k = sig(model, L * 1e-6, g, b, nl, nr)
        if k not in by_sig:
            by_sig[k] = f"XDUM{dum_idx}"
            dum_idx += 1

    def accumulate_mos(fings, is_magic=False):
        acc = defaultdict(lambda: dict(w=0.0, nf=0, as_=0.0, ad=0.0, ps=0.0, pd=0.0, f=None))
        for f in fings:
            k = sig(f["model"], f["l"], f["g"], f["b"], f["d"], f["s"])
            name = by_sig.get(k)
            if name is None:
                raise SystemExit(f"extracted finger fits no device: {f}")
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
        return acc

    acc_k = accumulate_mos(fings_k, is_magic=False)
    acc_m = accumulate_mos(fings_m, is_magic=True)

    # Assert 0.000% mismatch on all 11 schematic MOS devices between KLayout & Magic & schematic
    wdev = max(
        abs(acc_k[n]["w"] - ref_by_name[n]["W"] * ref_by_name[n]["m"] * 1e-6)
        / (ref_by_name[n]["W"] * ref_by_name[n]["m"] * 1e-6)
        for n in ref_by_name
    )
    nfdev = sum(1 for n in ref_by_name if acc_k[n]["nf"] != ref_by_name[n]["nf"] * ref_by_name[n]["m"])
    km_area_dev = max(
        abs((acc_k[n]["ad"] + acc_k[n]["as_"]) - (acc_m[n]["ad"] + acc_m[n]["as_"]))
        / (acc_k[n]["ad"] + acc_k[n]["as_"])
        for n in ref_by_name
    )
    if wdev > 1e-4 or nfdev > 0 or km_area_dev > 1e-4:
        raise SystemExit(f"MOS cross-check failed: wdev={wdev} nfdev={nfdev} km_area_dev={km_area_dev}")

    # 4. Total wiring capacitance per active signal net & distributed divider sum
    sig_nets = ["vrlo", "tap", "g", "d1", "ts", "pb", "ib"]
    r_nodes = [f"r{k}" for k in range(1, 48)] + [f"r{k}" for k in range(49, 55)]
    ctot_m = {n: sum(v for pr, v in caps_m_dedup.items() if n in pr) for n in sig_nets}
    ctot_k = {n: sum(v for pr, v in caps_k_dedup.items() if n in pr) for n in sig_nets}
    ctot_kp = {n: sum(v for pr, v in caps_k_poly.items() if n in pr) for n in sig_nets}
    rdiv_c_m = sum(v for pr, v in caps_m_dedup.items() if any(n.startswith("r") and n[1:].isdigit() for n in pr))
    rdiv_c_k = sum(v for pr, v in caps_k_dedup.items() if any(n.startswith("r") and n[1:].isdigit() for n in pr))

    # 5. Emit SPICE drop-ins (exact schematic device order preserved for ngspice MC seeds!)
    fmt = lambda v, u, sc: f"{v / sc:.6g}{u}"  # noqa: E731

    def emit_subckt(out_path: str, subckt_name: str, cap_dict: dict, tag_str: str,
                    loop_break: bool = False):
        hdr_ports = "vrlo fb ib avdd avss" if loop_break else " ".join(PORTS)
        with open(out_path, "w") as fo:
            fo.write(f"* {subckt_name} extracted from analog_layout/vrlo_ref ({tag_str}, gf180mcuD).\n"
                     "* GENERATED by analog_layout/vrlo_ref/extract.py -- do not edit.\n"
                     "* Exact schematic device names & order preserved (for MC seed reproducibility),\n"
                     "* KLayout-exact drawn AS/AD/PS/PD (0.00% vs Magic on all 11 schematic MOS),\n"
                     "* exact 5 nm grid passives (55x 1x20 um ppolyf_u_3k, XCT 22.4x22.4, XCD 41.5x41.5),\n"
                     "* hard-off dummy MOS fingers (XDUM*) and distributed divider-node wiring C.\n"
                     f".subckt {subckt_name} {hdr_ports}\n")
            # 55 series ppolyf_u_3k resistors in exact XR1..XR55 order
            for idx, (na, nb_, rdev) in enumerate(chain_k):
                na_n = map_k.get(na, na)
                nb_n = map_k.get(nb_, nb_)
                fo.write(f"XR{idx + 1} {na_n} {nb_n} avss ppolyf_u_3k "
                         f"r_width={fmt(rdev['w'], 'u', 1e-6)} r_length={fmt(rdev['l'], 'u', 1e-6)}\n")
            # XCT tap filter MIM
            fo.write(f"XCT tap avss cap_mim_2f0_m4m5_noshield "
                     f"c_width={vrl.XCT_SIDE:g}u c_length={vrl.XCT_SIDE:g}u\n")
            # 11 real MOS devices in exact vrlo_ref.spice order
            for d_ref in mos_ref:
                name = d_ref["name"].upper()
                a = acc_k[name]
                w_inst = a["w"]
                nf_inst = a["nf"]
                as_inst, ad_inst = a["as_"], a["ad"]
                ps_inst, pd_inst = a["ps"], a["pd"]
                nrd = (ad_inst / w_inst) / w_inst
                nrs = (as_inst / w_inst) / w_inst
                g_node = "fb" if (loop_break and name == "XM1") else d_ref["g"]
                fo.write(
                    f"{name} {d_ref['d']} {g_node} {d_ref['s']} {d_ref['b']} {d_ref['model']} "
                    f"L={fmt(d_ref['L'] * 1e-6, 'u', 1e-6)} W={fmt(w_inst, 'u', 1e-6)} "
                    f"nf={nf_inst} m=1 "
                    f"ad={fmt(ad_inst, 'p', 1e-12)} pd={fmt(pd_inst, 'u', 1e-6)} "
                    f"as={fmt(as_inst, 'p', 1e-12)} ps={fmt(ps_inst, 'u', 1e-6)} "
                    f"nrd={nrd:.4g} nrs={nrs:.4g}\n"
                )
            # XCD output decoupling MIM
            fo.write(f"XCD vrlo avss cap_mim_2f0_m4m5_noshield "
                     f"c_width={vrl.XCD_SIDE:g}u c_length={vrl.XCD_SIDE:g}u\n")
            # Hard-off dummy MOS groups (exact drawn S/D area/perimeter from KLayout)
            for name in sorted(n for n in acc_k if n not in ref_by_name):
                a = acc_k[name]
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
            fo.write(f".ends {subckt_name}\n")

    emit_subckt(os.path.join(BUILD, "vrlo_ref_pex.spice"), "vrlo_ref", caps_m_dedup,
                "Magic CC .ext + KLayout drawn devices", loop_break=False)
    emit_subckt(os.path.join(BUILD, "vrlo_ref_pex_lb.spice"), "vrlo_ref_lb", caps_m_dedup,
                "Magic CC .ext + KLayout drawn devices (Middlebrook loop-broken)", loop_break=True)
    emit_subckt(os.path.join(BUILD, "vrlo_ref_pex_kpex.spice"), "vrlo_ref", caps_k_dedup,
                "kpex 2.5D CC cross-check", loop_break=False)

    # Check stray nets
    known = set(PORTS + LABELLED + r_nodes)
    all_nets = {n for pr in caps_m_dedup for n in pr}
    for f in fings_k:
        all_nets.update((f["d"], f["g"], f["s"], f["b"]))
    stray = sorted(n for n in all_nets if n not in known)

    # Write CSV with Magic CC vs kpex 2.5D CC
    all_pairs = sorted(set(caps_m_dedup) | set(caps_k_dedup) | set(caps_k_poly),
                       key=lambda pr: -max(caps_m_dedup.get(pr, 0.0), caps_k_dedup.get(pr, 0.0)))
    with open(os.path.join(DATA, "pex_caps.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["net_a", "net_b", "magic_cc_dedup_ff", "magic_cc_raw_ff",
                    "kpex_25d_dedup_ff", "kpex_25d_raw_ff", "kpex_poly2_raw_ff"])
        for pr in all_pairs:
            w.writerow([pr[0], pr[1],
                        f"{caps_m_dedup.get(pr, 0.0) * 1e15:.4f}",
                        f"{caps_m.get(pr, 0.0) * 1e15:.4f}",
                        f"{caps_k_dedup.get(pr, 0.0) * 1e15:.4f}",
                        f"{caps_k_std.get(pr, 0.0) * 1e15:.4f}",
                        f"{caps_k_poly.get(pr, 0.0) * 1e15:.4f}"])

    # Print key extraction metrics
    print(f"pex_mos_real = {len(ref_by_name)}")
    print(f"pex_mos_dummies = {len(acc_k) - len(ref_by_name)}")
    print(f"pex_mos_fingers_total = {len(fings_k)}")
    print(f"pex_res_real = {len(chain_k)}")
    print(f"pex_res_dummies = {len(dum_res_k)}")
    print(f"pex_mims_magic = {len(mims_m)}")
    print(f"pex_mos_w_max_dev = {wdev:.6f}")
    print(f"pex_mos_nf_mismatches = {nfdev}")
    print(f"pex_klayout_vs_magic_sd_area_max_dev = {km_area_dev:.6f}")
    print(f"pex_stray_nets = {len(stray)} ({','.join(stray) or 'none'})")
    print(f"pex_magic_cc_caps_count = {sum(1 for v in caps_m_dedup.values() if v > 1e-19)}")
    print(f"pex_magic_cc_total_ff = {sum(caps_m_dedup.values()) * 1e15:.3f}")
    print(f"pex_kpex_25d_total_ff = {sum(caps_k_dedup.values()) * 1e15:.3f}")
    print(f"pex_rdiv_nodes_c_magic_ff = {rdiv_c_m * 1e15:.3f}")
    print(f"pex_rdiv_nodes_c_kpex_ff = {rdiv_c_k * 1e15:.3f}")
    for n in sig_nets:
        print(f"pex_c_{n}_magic_ff = {ctot_m[n] * 1e15:.3f}   (kpex: {ctot_k[n] * 1e15:.3f}, kpex+poly: {ctot_kp[n] * 1e15:.3f})")

    # Report key cross-couplings (especially g-vrlo Miller, tap-vrlo, d1-g, tap-avdd!)
    key_pairs = [("avss", "vrlo"), ("avss", "tap"), ("avss", "g"), ("avss", "d1"),
                 ("avdd", "ts"), ("avdd", "pb"), ("avdd", "tap"), ("avdd", "vrlo"),
                 ("g", "vrlo"), ("tap", "vrlo"), ("d1", "g"), ("d1", "ts"), ("g", "ts"),
                 ("avss", "ib"), ("avss", "pb")]
    pair_report = {}
    for a, b in key_pairs:
        pr = tuple(sorted((a, b)))
        vm = caps_m_dedup.get(pr, 0.0) * 1e15
        vk = caps_k_dedup.get(pr, 0.0) * 1e15
        pair_report[f"{pr[0]}_{pr[1]}"] = dict(magic_ff=round(vm, 4), kpex_ff=round(vk, 4))
        if vm > 0.05 or vk > 0.05 or pr in (("g", "vrlo"), ("tap", "vrlo"), ("avdd", "tap")):
            print(f"pex_pair_{pr[0]}_{pr[1]}_ff = magic:{vm:.4f} kpex:{vk:.4f}")

    # RC checks
    ctot_ff = {n: ctot_m[n] * 1e15 for n in sig_nets}
    rc_geo = rc_bound(ctot_ff)
    rc_mag = rc_magic_report(rc_path)

    # Save structured JSON summary
    mos_table = {}
    for d_ref in mos_ref:
        n = d_ref["name"].upper()
        ak, am = acc_k[n], acc_m[n]
        mos_table[n] = dict(
            model=d_ref["model"], L_um=d_ref["L"], W_um=d_ref["W"], nf=d_ref["nf"],
            ad_p=round(ak["ad"] * 1e12, 4), as_p=round(ak["as_"] * 1e12, 4),
            pd_u=round(ak["pd"] * 1e6, 3), ps_u=round(ak["ps"] * 1e6, 3),
            magic_sd_diff_pct=round(100 * abs((ak["ad"] + ak["as_"]) - (am["ad"] + am["as_"]))
                                    / (ak["ad"] + ak["as_"]), 5),
        )
    summary = dict(
        gds_sha256=sha,
        kpex_5lm_lvs=lvs_kpex,
        mim_m4m5_dedup_ff={f"{a}_{b}": round(v, 4) for (a, b), v in mim_m4m5_ff.items()},
        mos_real=len(ref_by_name),
        mos_dummies=len(acc_k) - len(ref_by_name),
        mos_fingers_total=len(fings_k),
        res_real=len(chain_k),
        res_dummies=len(dum_res_k),
        klayout_vs_magic_sd_max_dev=round(km_area_dev, 6),
        stray_nets=stray,
        total_wiring_c_magic_ff=round(sum(caps_m_dedup.values()) * 1e15, 3),
        total_wiring_c_kpex_ff=round(sum(caps_k_dedup.values()) * 1e15, 3),
        rdiv_distributed_c_magic_ff=round(rdiv_c_m * 1e15, 3),
        rdiv_distributed_c_kpex_ff=round(rdiv_c_k * 1e15, 3),
        by_net_magic_ff={n: round(ctot_m[n] * 1e15, 4) for n in sig_nets},
        by_net_kpex_ff={n: round(ctot_k[n] * 1e15, 4) for n in sig_nets},
        by_net_kpex_poly_ff={n: round(ctot_kp[n] * 1e15, 4) for n in sig_nets},
        key_pairs=pair_report,
        kpex_rdb_kind_ff={
            n: {k: round(by_net_kind.get((n, k), 0.0), 3) for k in ("overlap", "fringe", "sidewall")}
            for n in sig_nets
        },
        mos_geometry=mos_table,
        rc_geometric_bound=rc_geo,
        rc_magic_extresist=rc_mag,
    )
    with open(os.path.join(DATA, "pex_summary.json"), "w") as fo:
        json.dump(summary, fo, indent=2)
    print(f"Wrote {os.path.relpath(os.path.join(BUILD, 'vrlo_ref_pex.spice'), HERE)} and data/pex_summary.json")


if __name__ == "__main__":
    main()
