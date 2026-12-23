#!/usr/bin/env python3
"""Dual-extractor parasitic extraction of the ramp_simple layout
(Magic CC primary + kpex 2.5D CC cross-check + Magic extresist RC check).

    ./run_extract.sh          # or inside container: python3 extract.py

Produces:
  build/ramp_simple_pex.spice       primary PEX drop-in for mixed_signal/ramp_simple/ramp_simple.spice
  build/ramp_simple_pex_kpex.spice  secondary drop-in using kpex 2.5D CC caps (cross-check)
  data/pex_summary.json             all parasitic C, layer breakdown, extractor comparison, RC metrics
  data/pex_caps.csv                 every net-pair capacitance (Magic CC vs kpex 2.5D CC, fF)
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
RAMP_SPICE = os.path.join(MS, "ramp_simple", "ramp_simple.spice")
BUILD = os.path.join(HERE, "build")
DATA = os.path.join(HERE, "data")
GDS = os.path.join(BUILD, "gds", "ramp_simple.gds")
MAGICRC = "/foss/pdks/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"

sys.path.insert(0, HERE)
import build as rs_build  # noqa: E402
import ramp_simple_layout as rsl  # noqa: E402

CELL = "ramp_simple"
PORTS = list(rsl.PORTS)
SUB = "gf180mcu_gnd"
SI = {"a": 1e-18, "f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3,
      "meg": 1e6, "g": 1e9}

# gf180mcuD Magic tech wiring resistance [P]
RS_METAL, RS_M5, RS_POLY, R_VIA = 0.090, 0.045, 7.3, 15.0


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
    return "vss" if nl in (SUB, "vsubs", "0") else nl


def sig(model: str, l_m: float, g: str, b: str, d: str, s: str):
    return (model.lower(), round(l_m * 1e9), g.lower(), b.lower(), frozenset((d.lower(), s.lower())))


# ------------------------------------------------------------------ 1. kpex 5LM + 2.5D CC
def write_kpex_reference(path: str):
    """Uncombined reference netlist for kpex's 5LM LVS (3 MOS + 73 MIM units)."""
    lines = [f".subckt {CELL} {' '.join(PORTS + [SUB])}"]
    for i, (_rname, dev, g, nl, nr, L, W) in enumerate(rsl.fingers()):
        lines.append(f"M{dev}_{i} {nl} {g} {nr} {SUB} nfet_03v3 L={L:g}u W={W:g}u")
    for cname, na, nb_, w, l, m in rsl.MIMS:
        for k in range(m):
            lines.append(f"C{cname}_{k} {na} {nb_} cap_mim_2f0_m4m5_noshield W={w:g}u L={l:g}u")
    lines.append(f".ends {CELL}")
    with open(path, "w") as fo:
        fo.write("\n".join(lines) + "\n")


def run_kpex_5lm():
    """Run KLayout 5LM LVSDB (combine=false) + kpex 2.5D CC (standard & +Poly2 diagnostic)."""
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
    """Parse kpex 2.5D CC SPICE netlist into MOS fingers and Cext wiring caps."""
    fings = []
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
        elif h.startswith("CEXT"):
            a, b = sorted((base(t[1]), base(t[2])))
            val = si(t[3])
            if a != b:
                caps[(a, b)] += val
    return fings, caps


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


def m5_over_m4_area_split():
    """Exact geometric area (um^2) of vramp M5 overlapping vss M4:
    inside FuseTop (already modeled by cap_mim_2f0_m4m5_noshield) vs outside FuseTop (real bridge/tap overlap)."""
    import klayout.db as kdb
    ly = kdb.Layout()
    ly.read(GDS)
    top = ly.top_cell()
    dbu = ly.dbu

    def reg(l, d):
        li = ly.find_layer(l, d)
        return kdb.Region(top.begin_shapes_rec(li)) if li >= 0 else kdb.Region()

    m4 = reg(46, 0)
    m5 = reg(81, 0)
    ft = reg(75, 0)
    # vramp M5 is the M5 region interacting with FuseTop (excludes west/east vss M5 arms & straps)
    m5_vramp = m5.interacting(ft)
    ov_all = m5_vramp & m4
    ov_in_ft = ov_all & ft
    ov_out_ft = ov_all - ft
    return (
        ov_all.area() * dbu * dbu,
        ov_in_ft.area() * dbu * dbu,
        ov_out_ft.area() * dbu * dbu,
    )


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
    """Parse raw Magic .ext directly (scale, MOS devices, MIMs, node/coupling C)."""
    scale_m = 5e-9
    fings, mim_devs = [], []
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
            if n != "vss" and c_f > 0:
                caps[tuple(sorted((n, "vss")))] += c_f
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
        elif t[0] == "device" and t[1] == "csubckt":
            kv = dict(x.split("=", 1) for x in t[7:9] if "=" in x)
            mim_devs.append(dict(
                model=t[2].lower(), l=float(kv["l"]) * scale_m, w=float(kv["w"]) * scale_m,
                a=base(t[10]), b=base(t[13]),
            ))
    return fings, mim_devs, caps


# ------------------------------------------------------------------ 3. RC Bound & Magic RC Report
def rc_bound(ctot_ff: dict):
    """Conservative upper bound on wiring R and RC time constants for ramp_simple."""
    # vramp path: M5 mesh from col 6 row 0 -> 2x2 Via4/Via3 at y=5.00 -> 0.80 um M3 (5.6 um)
    # -> 2x2 Via2 -> 0.38 um M2 (4.9 um) -> 2-cut Via1 -> M1 -> XRST drain (cut-redundancy revision)
    r_vramp_mesh = RS_M5 * (8 * rsl.MIM_PITCH / 2.0) / 4.30 + RS_M5 * (8 * 1.70 / rsl.MIM_BRIDGE_W) / 4.0
    r_vramp_tap = (RS_M5 * 3.0 / 1.20 + R_VIA / 4.0 + R_VIA / 4.0
                   + RS_METAL * 5.6 / rsl.M3_VRAMP_W + R_VIA / 4.0 + RS_METAL * 4.9 / rsl.TRK_W + R_VIA / 2.0)
    r_vramp_tot = r_vramp_mesh + r_vramp_tap
    # Worst-case corner-to-switch RC (against 4.06 pF total C and ~5 kohm XRST Ron):
    tau_vramp_ns = r_vramp_tot * 4.06e-12 * 1e9
    # Reset current during ramp release (~0.55 uA) -> IR drop across vramp & vrlo
    r_vrlo = RS_METAL * 3.0 / rsl.M3_W + R_VIA / 4.0 + RS_METAL * 4.9 / rsl.TRK_W + R_VIA / 2.0
    ir_0p55ua_uv = (r_vramp_tot + r_vrlo) * 0.55e-6 * 1e6
    # rst gate drive: M3 (2.2 um) + Via2 + Via1 + poly head (0.7 um)
    r_rst = RS_METAL * 2.2 / rsl.M3_W + 2 * R_VIA / 2.0 + RS_POLY * (0.7 / 0.28)
    tau_rst_ps = r_rst * ctot_ff["rst"] * 1e-15 * 1e12
    # vss ground plate + dual straps + dual Via4 rails (36 cuts/side) + 3x2 M5 bridges
    r_vss = RS_METAL * (45.0 / 30.2) / 2.0 + R_VIA / 72.0 + RS_METAL * (37.6 / rsl.STRAP_W) / 2.0
    print(f"pex_rc_r_vramp_est_ohm = {r_vramp_tot:.2f} (mesh={r_vramp_mesh:.2f}, tap={r_vramp_tap:.2f}; "
          f"{100 * r_vramp_tot / 5000.0:.3f} % of ~5 kohm XRST Ron; tau={tau_vramp_ns:.4f} ns)")
    print(f"pex_rc_r_vrlo_est_ohm = {r_vrlo:.2f} (0.55 uA DC IR vramp+vrlo = {ir_0p55ua_uv:.2f} uV)")
    print(f"pex_rc_r_rst_est_ohm = {r_rst:.2f} (tau_rst={tau_rst_ps:.3f} ps << 100 ps edge)")
    print(f"pex_rc_r_vss_est_ohm = {r_vss:.2f}")
    return dict(
        r_vramp_mesh_ohm=round(r_vramp_mesh, 2),
        r_vramp_tap_ohm=round(r_vramp_tap, 2),
        r_vramp_tot_ohm=round(r_vramp_tot, 2),
        r_vramp_pct_xrst=round(100.0 * r_vramp_tot / 5000.0, 4),
        tau_vramp_ns=round(tau_vramp_ns, 5),
        r_vrlo_ohm=round(r_vrlo, 2),
        ir_0p55ua_uv=round(ir_0p55ua_uv, 2),
        r_rst_ohm=round(r_rst, 2),
        tau_rst_ps=round(tau_rst_ps, 4),
        r_vss_ohm=round(r_vss, 2),
    )


def rc_magic_report(rc_path: str):
    """Report which nets Magic extresist split into resistors."""
    rsum = defaultdict(list)
    for s in logical_lines(rc_path):
        t = s.split()
        if t[0][0] in "Rr" and len(t) >= 4:
            try:
                rv = si(t[3])
            except ValueError:
                continue
            na = t[1].split(".")[0].lower()
            rsum[na].append(rv)
    sig_nets = sorted(n for n in rsum if n != "vss")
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

    # 1. Run KLayout 5LM LVSDB + kpex 2.5D CC
    net_k_std, rdb_std, net_k_poly, lvs_kpex = run_kpex_5lm()
    print(f"pex_kpex_5lm_lvs = {lvs_kpex}")
    fings_k, caps_k_std = parse_kpex_net(net_k_std)
    _, caps_k_poly = parse_kpex_net(net_k_poly)

    # Exact M5-over-M4 overlap decomposition (inside FuseTop vs real bridge/tap outside FuseTop)
    by_net_kind, by_pair_layer = inspect_rdb(rdb_std)
    a_all, a_in_ft, a_out_ft = m5_over_m4_area_split()
    kpex_m4m5_ov_all_ff = 0.0
    vramp_vss_breakdown = defaultdict(float)
    for (a, b, kind, lay), v_ff in by_pair_layer.items():
        if (a, b) == ("vramp", "vss"):
            vramp_vss_breakdown[f"{kind}:{lay}"] += v_ff
            if kind == "overlap" and "metal4" in lay and "metal5" in lay:
                kpex_m4m5_ov_all_ff += v_ff
    # Prorate fake MIM parallel-plate overlap to the exact region inside FuseTop
    # (matching Magic's *mimcap plane boundary so real outside-FuseTop bridge overlap is preserved!)
    mim_frac = (a_in_ft / a_all) if a_all > 0 else 1.0
    kpex_m4m5_dedup_ff = kpex_m4m5_ov_all_ff * mim_frac
    kpex_bridge_ov_ff = kpex_m4m5_ov_all_ff * (1.0 - mim_frac)
    print(f"pex_m5_over_m4_area_um2 = total:{a_all:.2f} in_fusetop:{a_in_ft:.2f} outside_fusetop:{a_out_ft:.2f}")
    print(f"pex_mim_m4m5_overlap_raw_ff = {kpex_m4m5_ov_all_ff:.4f} (dedup_in_fusetop:{kpex_m4m5_dedup_ff:.4f}, "
          f"real_bridge_tap_ov:{kpex_bridge_ov_ff:.4f})")

    # 2. Run official PDK Magic CC (.ext) + extresist RC
    ext_path, rc_path = run_magic_cc_and_rc()
    fings_m, mims_m, caps_m = parse_magic_ext(ext_path)

    # Deduplicate fake M4-M5 overlap inside FuseTop from kpex 2.5D CC ONLY
    # (Magic raw .ext already excludes MIM overlap via *mimcap on the metal4 plane)
    caps_m_dedup = dict(caps_m)
    caps_k_dedup = dict(caps_k_std)
    caps_k_dedup[("vramp", "vss")] = max(0.0, caps_k_dedup.get(("vramp", "vss"), 0.0) - kpex_m4m5_dedup_ff * 1e-15)
    caps_k_poly_dedup = dict(caps_k_poly)
    caps_k_poly_dedup[("vramp", "vss")] = max(0.0, caps_k_poly_dedup.get(("vramp", "vss"), 0.0) - kpex_m4m5_dedup_ff * 1e-15)

    # 3. Cross-check XRST and dummies between KLayout and Magic .ext
    ports_ref, mos_ref, cap_ref = rs_build.parse_ramp_simple_spice(RAMP_SPICE)
    ref_by_name = {d["name"].upper(): d for d in mos_ref}
    by_sig = {}
    for name, r in ref_by_name.items():
        by_sig[sig(r["model"], r["L"] * 1e-6, r["g"], r["b"], r["d"], r["s"])] = name

    dum_idx = 0
    for _rname, dev, g, nl, nr, L, W in rsl.fingers():
        if dev != rsl.DUM:
            continue
        k = sig("nfet_03v3", L * 1e-6, g, "vss", nl, nr)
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
    if wdev > 1e-4 or nfdev > 0 or km_area_dev > 1e-4 or len(mims_m) != rsl.N_MIM_UNITS:
        raise SystemExit(f"cross-check failed: wdev={wdev} nfdev={nfdev} km_area_dev={km_area_dev} mims={len(mims_m)}")

    # 4. Per-net capacitance summary
    sig_nets = ["vramp", "rst", "vrlo"]
    ctot_m = {n: sum(v for pr, v in caps_m_dedup.items() if n in pr) for n in sig_nets}
    ctot_k = {n: sum(v for pr, v in caps_k_dedup.items() if n in pr) for n in sig_nets}
    ctot_kp = {n: sum(v for pr, v in caps_k_poly_dedup.items() if n in pr) for n in sig_nets}

    # 5. Emit SPICE drop-ins
    fmt = lambda v, u, sc: f"{v / sc:.6g}{u}"  # noqa: E731

    def emit_dropin(out_path: str, cap_dict: dict, tag_str: str):
        with open(out_path, "w") as fo:
            fo.write(f"* ramp_simple extracted from analog_layout/ramp_simple ({tag_str}, gf180mcuD).\n"
                     "* GENERATED by analog_layout/ramp_simple/extract.py -- do not edit.\n"
                     "* Exact schematic devices (XCR 73x 5.00x5.00 um MIM + XRST with KLayout/Magic-verified\n"
                     "* drawn AS/AD/PS/PD, 0.00% deviation), hard-off end dummies XDUM0/1, & deduplicated C_PEX.\n"
                     f".subckt ramp_simple {' '.join(PORTS)}\n")
            for cap in cap_ref:
                fo.write(f"{cap['name']} {cap['a']} {cap['b']} {cap['model']} "
                         f"c_width={cap['W']:.3f}u c_length={cap['L']:.3f}u m={cap['m']}\n")
            for d_ref in mos_ref:
                name = d_ref["name"].upper()
                a = acc_k[name]
                w_inst = a["w"]
                nf_inst = a["nf"]
                as_inst, ad_inst = a["as_"], a["ad"]
                ps_inst, pd_inst = a["ps"], a["pd"]
                nrd = (ad_inst / w_inst) / w_inst
                nrs = (as_inst / w_inst) / w_inst
                fo.write(
                    f"{name} {d_ref['d']} {d_ref['g']} {d_ref['s']} {d_ref['b']} {d_ref['model']} "
                    f"L={fmt(d_ref['L'] * 1e-6, 'u', 1e-6)} W={fmt(w_inst, 'u', 1e-6)} "
                    f"nf={nf_inst} m=1 "
                    f"ad={fmt(ad_inst, 'p', 1e-12)} pd={fmt(pd_inst, 'u', 1e-6)} "
                    f"as={fmt(as_inst, 'p', 1e-12)} ps={fmt(ps_inst, 'u', 1e-6)} "
                    f"nrd={nrd:.4g} nrs={nrs:.4g}\n"
                )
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
            ci = 0
            for (a, b), v in sorted(cap_dict.items()):
                if v <= 1e-19:
                    continue
                ci += 1
                fo.write(f"CPEX{ci} {a} {b} {fmt(v, 'f', 1e-15)}\n")
            fo.write(".ends ramp_simple\n")

    emit_dropin(os.path.join(BUILD, "ramp_simple_pex.spice"), caps_m_dedup,
                "Magic CC .ext + KLayout drawn devices")
    emit_dropin(os.path.join(BUILD, "ramp_simple_pex_kpex.spice"), caps_k_dedup,
                "kpex 2.5D CC cross-check")

    # Stray net check
    known = set(PORTS)
    all_nets = {n for pr in caps_m_dedup for n in pr}
    for f in fings_k:
        all_nets.update((f["d"], f["g"], f["s"], f["b"]))
    stray = sorted(n for n in all_nets if n not in known)

    # Write CSV
    all_pairs = sorted(set(caps_m_dedup) | set(caps_k_dedup) | set(caps_k_poly_dedup),
                       key=lambda pr: -max(caps_m_dedup.get(pr, 0.0), caps_k_dedup.get(pr, 0.0)))
    with open(os.path.join(DATA, "pex_caps.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["net_a", "net_b", "magic_cc_dedup_ff", "kpex_25d_dedup_ff",
                    "kpex_25d_raw_ff", "kpex_poly2_dedup_ff"])
        for pr in all_pairs:
            w.writerow([pr[0], pr[1],
                        f"{caps_m_dedup.get(pr, 0.0) * 1e15:.4f}",
                        f"{caps_k_dedup.get(pr, 0.0) * 1e15:.4f}",
                        f"{caps_k_std.get(pr, 0.0) * 1e15:.4f}",
                        f"{caps_k_poly_dedup.get(pr, 0.0) * 1e15:.4f}"])

    # Print key extraction metrics
    c_vramp_m_ff = ctot_m["vramp"] * 1e15
    c_vramp_k_ff = ctot_k["vramp"] * 1e15
    print(f"pex_mos_real = {len(ref_by_name)}")
    print(f"pex_mos_dummies = {len(acc_k) - len(ref_by_name)}")
    print(f"pex_mos_fingers_total = {len(fings_k)}")
    print(f"pex_mims_magic = {len(mims_m)}")
    print(f"pex_mos_w_max_dev = {wdev:.6f}")
    print(f"pex_mos_nf_mismatches = {nfdev}")
    print(f"pex_klayout_vs_magic_sd_area_max_dev = {km_area_dev:.6f}")
    print(f"pex_stray_nets = {len(stray)} ({','.join(stray) or 'none'})")
    print(f"pex_magic_cc_caps_count = {sum(1 for v in caps_m_dedup.values() if v > 1e-19)}")
    print(f"pex_magic_cc_total_ff = {sum(caps_m_dedup.values()) * 1e15:.3f}")
    print(f"pex_kpex_25d_total_ff = {sum(caps_k_dedup.values()) * 1e15:.3f}")
    print(f"pex_c_vramp_per_unit_magic_ff = {c_vramp_m_ff / rsl.N_MIM_UNITS:.4f} (73 units, {100 * c_vramp_m_ff / 4056.0:.3f} % of 4056 fF)")
    print(f"pex_c_vramp_per_unit_kpex_ff = {c_vramp_k_ff / rsl.N_MIM_UNITS:.4f} (73 units, {100 * c_vramp_k_ff / 4056.0:.3f} % of 4056 fF)")
    for n in sig_nets:
        print(f"pex_c_{n}_magic_ff = {ctot_m[n] * 1e15:.4f}   (kpex: {ctot_k[n] * 1e15:.4f}, kpex+poly: {ctot_kp[n] * 1e15:.4f})")

    pair_report = {}
    for a, b in [("vramp", "vss"), ("vramp", "rst"), ("vramp", "vrlo"),
                 ("rst", "vss"), ("rst", "vrlo"), ("vrlo", "vss")]:
        pr = tuple(sorted((a, b)))
        vm = caps_m_dedup.get(pr, 0.0) * 1e15
        vk = caps_k_dedup.get(pr, 0.0) * 1e15
        pair_report[f"{pr[0]}_{pr[1]}"] = dict(magic_ff=round(vm, 4), kpex_ff=round(vk, 4))
        print(f"pex_pair_{pr[0]}_{pr[1]}_ff = magic:{vm:.4f} kpex:{vk:.4f}")

    # RC checks
    ctot_ff = {n: ctot_m[n] * 1e15 for n in sig_nets}
    rc_geo = rc_bound(ctot_ff)
    rc_mag = rc_magic_report(rc_path)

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
        m5_over_m4_area_um2=dict(total=round(a_all, 2), in_fusetop=round(a_in_ft, 2), outside_fusetop=round(a_out_ft, 2)),
        mim_m4m5_overlap_raw_ff=round(kpex_m4m5_ov_all_ff, 4),
        mim_m4m5_dedup_in_fusetop_ff=round(kpex_m4m5_dedup_ff, 4),
        mim_bridge_tap_overlap_ff=round(kpex_bridge_ov_ff, 4),
        vramp_vss_rdb_breakdown_ff={k: round(v, 4) for k, v in sorted(vramp_vss_breakdown.items())},
        mos_real=len(ref_by_name),
        mos_dummies=len(acc_k) - len(ref_by_name),
        mos_fingers_total=len(fings_k),
        mims_magic=len(mims_m),
        klayout_vs_magic_sd_max_dev=round(km_area_dev, 6),
        stray_nets=stray,
        total_wiring_c_magic_ff=round(sum(caps_m_dedup.values()) * 1e15, 3),
        total_wiring_c_kpex_ff=round(sum(caps_k_dedup.values()) * 1e15, 3),
        c_vramp_per_unit_magic_ff=round(c_vramp_m_ff / rsl.N_MIM_UNITS, 4),
        c_vramp_per_unit_kpex_ff=round(c_vramp_k_ff / rsl.N_MIM_UNITS, 4),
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
    print(f"Wrote {os.path.relpath(os.path.join(BUILD, 'ramp_simple_pex.spice'), HERE)} and data/pex_summary.json")


if __name__ == "__main__":
    main()
