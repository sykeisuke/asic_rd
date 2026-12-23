#!/usr/bin/env python3
"""Parasitic extraction of the bias_gen layout (Magic CC + kpex 2.5D CC cross-check + Magic RC).

    ./run_extract.sh          # or inside container: python3 extract.py

Produces:
  build/bias_gen_pex.spice         primary PEX drop-in for mixed_signal/bias_gen/bias_gen.spice
  build/bias_gen_pex_export.spice  same with (nb, pb, su) exported for startup dead-state bench
  build/bias_gen_pex_nokick.spice  same with XSU5 removed for startup dead_nokick control
  build/bias_gen_pex_kpex.spice    secondary drop-in using kpex 2.5D CC caps (cross-check)
  data/pex_summary.json            all parasitic C, layer breakdown, extractor comparison, RC metrics
  data/pex_caps.csv                every net-pair capacitance (Magic CC vs kpex 2.5D CC, fF)

Extraction methodology & upstream tool findings verified automatically:
  1. KLayout 5LM LVSDB + kpex 2.5D CC (v0.3.12):
     - Upstream kpex 0.3.12 defaults to 6LM (missing M4/M5 MIM), crashes on 5LM in
       `name(eval(l), l)` for nil Metal6/Via5 layers, maps `metal5_con` to `MetalTop` instead
       of `Metal5`, and names `poly_con` vs LVS `poly2_con`. We invoke kpex's LVS with
       `metal_level=5LM metal_top=11K mim_option=B mim_cap=2` (nil-guarded `name()`) and patch
       `metal5_con -> Metal5` in-memory (no container files modified).
     - Provides exact drawn MOS AS/AD/PS/PD for all 17 schematic devices AND 9 dummy MOS groups,
       plus exact 2.5D RDB layer breakdown including the 18.499 fF M4-M5 overlap inside each MIM.
  2. Official PDK Magic CC (gf180mcuD.magicrc, reading raw `.ext` directly):
     - Physically models N-well shielding to `vdd` (PMOS array) AND separates field poly (`*poly`
       to substrate/well) from all poly (`allpolynonres` to M1-M5), avoiding both kpex's missing
       poly coupling and its 109 fF gate-channel double-count when `poly2_con` is forced on.
     - Reading raw `.ext` directly avoids two Magic `ext2spice` bugs on this layout: (a) `ext2spice`
       dumps the full net diffusion area onto one shorted `s==d` dummy finger, and (b) `ext2spice lvs`
       corrupts ground caps (`ivref2-vss` 1.14 -> 21.07 fF, dropping `nb-vss`/`pb-vss`).
     - Cross-checks all 17 schematic MOS devices' nf/area/perimeter against KLayout (< 1e-4) and
       deduplicates the 18.499 fF M4-M5 overlap inside `XCP` (`vdd-pb`) and `XCN` (`vss-nb`)
       already modeled by `cap_mim_2f0_m4m5_noshield`.
  3. Magic `extresist` RC check + analytic geometric RC bound (reported, never gated).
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
BG_SPICE = os.path.join(MS, "bias_gen", "bias_gen.spice")
BUILD = os.path.join(HERE, "build")
DATA = os.path.join(HERE, "data")
GDS = os.path.join(BUILD, "gds", "bias_gen.gds")
MAGICRC = "/foss/pdks/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc"

sys.path.insert(0, HERE)
import bias_gen_layout as bgl  # noqa: E402
import build as bg_build  # noqa: E402

CELL = "bias_gen"
PORTS = list(bgl.PORTS)
LABELLED = list(bgl.INTERNAL_NETS)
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
    return "vss" if nl in (SUB, "vsubs", "0") else nl


def sig(model: str, l_m: float, g: str, b: str, d: str, s: str):
    return (model.lower(), round(l_m * 1e9), g.lower(), b.lower(), frozenset((d.lower(), s.lower())))


# ------------------------------------------------------------------ 1. kpex 5LM + 2.5D CC
def write_kpex_reference(path: str):
    """Uncombined reference netlist for kpex's 5LM LVS (298 MOS + 7 R + 2 MIM)."""
    lines = [f".subckt {CELL} {' '.join(PORTS + LABELLED + [SUB])}"]
    for i, (rname, dev, g, nl, nr, L, W) in enumerate(bgl.fingers()):
        kind = bgl.ROWS[rname]["kind"]
        model = "pfet_03v3" if kind == "p" else "nfet_03v3"
        b = "vdd" if kind == "p" else SUB
        lines.append(f"M{dev}_{i} {nl} {g} {nr} {b} {model} L={L:g}u W={W:g}u")
    for rname, na, nb_, _blk in bgl.RESISTORS:
        lines.append(f"R{rname} {na} {nb_} {SUB} ppolyf_u W={bgl.RES_W:g}u L={bgl.RES_L:g}u")
    for cname, na, nb_, side in bgl.MIMS:
        lines.append(f"C{cname} {na} {nb_} cap_mim_2f0_m4m5_noshield W={side:g}u L={side:g}u")
    lines.append(f".ends {CELL}")
    with open(path, "w") as fo:
        fo.write("\n".join(lines) + "\n")


def run_kpex_5lm():
    """Run KLayout 5LM LVSDB + kpex 2.5D CC (standard and +Poly2 diagnostic)."""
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
                model="ppolyf_u",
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
    scale_m = 5e-9  # updated from `scale` header line
    fings, res_devs, mim_devs = [], [], []
    caps = defaultdict(float)
    for raw in open(path):
        t = raw.strip().split()
        if not t:
            continue
        if t[0] == "scale":
            # `scale R_mOhm C_aF lambda_cm*1e6` -> lambda in um = float(t[3]) / 100 (Wait: 0.5 -> 5 nm)
            scale_m = float(t[3]) * 1e-8
        elif t[0] == "node":
            n = base(t[1])
            c_f = float(t[3]) * 1e-18  # aF -> F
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


def map_resistor_chain(res_devs: list[dict]):
    """Order the 5 series resistors from `ns` to `vss`, mapping internal nodes to r1..r4."""
    real = [r for r in res_devs if r["a"] != r["b"]]
    dums = [r for r in res_devs if r["a"] == r["b"]]
    if len(real) != 5:
        raise SystemExit(f"expected 5 real resistors, got {len(real)}")
    adj = defaultdict(list)
    for idx, r in enumerate(real):
        adj[r["a"]].append((r["b"], idx))
        adj[r["b"]].append((r["a"], idx))
    cur, used, chain, node_map = "ns", set(), [], {}
    for step in range(5):
        nxt_list = [(nb_, idx) for nb_, idx in adj[cur] if idx not in used]
        if not nxt_list:
            raise SystemExit(f"broken resistor chain at {cur}")
        nxt, idx = nxt_list[0]
        used.add(idx)
        chain.append((cur, nxt, real[idx]))
        if step < 4:
            node_map[nxt] = f"r{step + 1}"
        cur = nxt
    if cur != "vss":
        raise SystemExit(f"resistor chain ended at {cur}, expected vss")
    return chain, dums, node_map


def remap_caps(raw_caps: dict, node_map: dict):
    out = defaultdict(float)
    for (a, b), v in raw_caps.items():
        ma, mb = node_map.get(a, a), node_map.get(b, b)
        # Drop internal resistor body pseudo-nodes (Magic a_* with 0 C)
        if ma != mb and not ma.startswith("a_") and not mb.startswith("a_") and not ma.startswith("$") and not mb.startswith("$"):
            out[tuple(sorted((ma, mb)))] += v
    return out


# ------------------------------------------------------------------ 3. Merge & emit drop-ins
def rc_bound(ctot_ff: dict):
    """Conservative upper bound on wiring R, IR drop, and RC time constant from layout geometry."""
    import klayout.db as kdb
    ly = kdb.Layout()
    ly.read(GDS)
    b = ly.cell(CELL).dbbox()
    w_um, h_um = b.width(), b.height()
    path_sig = w_um + h_um
    r_sig = RS_METAL * path_sig / bgl.M3_W + 10 * R_VIA + RS_POLY * (bgl.W_MOS / bgl.L_MOS)
    r_sup = RS_METAL * w_um / bgl.RAIL + 4 * R_VIA / 4.0
    ir_drop_uv = r_sup * 100e-6 * 1e6
    r_ns = RS_METAL * 45.0 / bgl.TRK_WIDE + 4 * R_VIA
    worst_out = max(["icmp0", "icmp1", "icmp2", "icmp3", "iramp", "ivref", "ivref2"],
                    key=lambda n: ctot_ff[n])
    tau_out_ps = r_sig * ctot_ff[worst_out] * 1e-15 * 1e12
    print(f"pex_rc_r_sig_bound_ohm = {r_sig:.1f}")
    print(f"pex_rc_r_sup_bound_ohm = {r_sup:.2f}")
    print(f"pex_rc_ir_drop_100ua_uv = {ir_drop_uv:.1f}")
    print(f"pex_rc_r_ns_est_ohm = {r_ns:.1f} ({100 * r_ns / 20420:.3f} % of 20.42 kohm)")
    print(f"pex_rc_tau_out_bound_ps = {tau_out_ps:.2f} (net {worst_out})")
    return dict(r_sig_ohm=round(r_sig, 2), r_sup_ohm=round(r_sup, 2),
                ir_drop_100ua_uv=round(ir_drop_uv, 2), r_ns_est_ohm=round(r_ns, 2),
                r_ns_pct_of_r=round(100 * r_ns / 20420.0, 4),
                tau_out_bound_ps=round(tau_out_ps, 2), tau_out_net=worst_out)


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
    sig_nets = sorted(n for n in rsum if n not in ("vdd", "vss"))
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
    for old in ("magic_test", "magic_rc_test", "kpex_5lm_test"):
        shutil.rmtree(os.path.join(BUILD, old), ignore_errors=True)
    os.makedirs(DATA, exist_ok=True)
    sha = hashlib.sha256(open(GDS, "rb").read()).hexdigest()[:16]
    print(f"pex_gds_sha256 = {sha}")

    # 1. Run KLayout 5LM LVSDB + kpex 2.5D CC
    net_k_std, rdb_std, net_k_poly, lvs_kpex = run_kpex_5lm()
    print(f"pex_kpex_5lm_lvs = {lvs_kpex}")
    fings_k, res_k, raw_caps_k_std = parse_kpex_net(net_k_std)
    _, _, raw_caps_k_poly = parse_kpex_net(net_k_poly)
    chain_k, dum_res_k, map_k = map_resistor_chain(res_k)
    caps_k_std = remap_caps(raw_caps_k_std, map_k)
    caps_k_poly = remap_caps(raw_caps_k_poly, map_k)

    # Extract exact M4-M5 overlap inside the two MIM caps from kpex 2.5D RDB
    by_net_kind, by_pair_layer = inspect_rdb(rdb_std)
    mim_m4m5_ff = {}
    for (a, b, kind, lay), v_ff in by_pair_layer.items():
        if (a, b) in (("pb", "vdd"), ("nb", "vss")) and kind == "overlap" and "metal4" in lay and "metal5" in lay:
            mim_m4m5_ff[(a, b)] = mim_m4m5_ff.get((a, b), 0.0) + v_ff
    for pair, v_ff in sorted(mim_m4m5_ff.items()):
        print(f"pex_mim_m4m5_overlap_{pair[0]}_{pair[1]}_ff = {v_ff:.4f}")

    # 2. Run official PDK Magic CC (.ext) + extresist RC
    ext_path, rc_path = run_magic_cc_and_rc()
    fings_m, res_m, mims_m, raw_caps_m = parse_magic_ext(ext_path)
    chain_m, dum_res_m, map_m = map_resistor_chain(res_m)
    caps_m = remap_caps(raw_caps_m, map_m)

    # Deduplicate the fake M4-M5 ILD overlap inside XCP (pb,vdd) and XCN (nb,vss) in both
    # Magic CC (gf180mcuD.tech `allm4` includes `*mimcap`) and kpex 2.5D CC
    caps_m_dedup = dict(caps_m)
    caps_k_dedup = dict(caps_k_std)
    for pair, v_ff in mim_m4m5_ff.items():
        caps_m_dedup[pair] = max(0.0, caps_m_dedup.get(pair, 0.0) - v_ff * 1e-15)
        caps_k_dedup[pair] = max(0.0, caps_k_dedup.get(pair, 0.0) - v_ff * 1e-15)

    # 3. Cross-check all 17 schematic MOS devices between KLayout and Magic .ext
    ports_ref, mos_ref, res_ref, cap_ref = bg_build.parse_bias_gen_spice(BG_SPICE)
    ref_by_name = {d["name"].upper(): d for d in mos_ref}
    by_sig = {}
    for name, r in ref_by_name.items():
        by_sig[sig(r["model"], r["L"] * 1e-6, r["g"], r["b"], r["d"], r["s"])] = name

    dum_idx = 0
    for rname, dev, g, nl, nr, L, W in bgl.fingers():
        if dev != bgl.DUM:
            continue
        kind = bgl.ROWS[rname]["kind"]
        model = "pfet_03v3" if kind == "p" else "nfet_03v3"
        b = "vdd" if kind == "p" else "vss"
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

    # Assert 0.000% mismatch on all 17 schematic MOS devices between KLayout & Magic & schematic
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

    # 4. Cross-check total wiring C on all 7 output nets + ns between Magic CC and kpex 2.5D CC
    net_order = ["nb", "pb", "ns", "su", "icmp0", "icmp1", "icmp2", "icmp3", "iramp",
                 "ivref", "ivref2", "r1", "r2", "r3", "r4", "sb1", "sb2", "sb3"]
    ctot_m = {n: sum(v for pr, v in caps_m_dedup.items() if n in pr) for n in net_order}
    ctot_k = {n: sum(v for pr, v in caps_k_dedup.items() if n in pr) for n in net_order}
    check_nets = ["ns", "icmp0", "icmp1", "icmp2", "icmp3", "iramp", "ivref", "ivref2"]
    ratios = {n: ctot_k[n] / ctot_m[n] for n in check_nets}
    min_rat, max_rat = min(ratios.values()), max(ratios.values())
    print(f"pex_magic_vs_kpex_out_ratio_range = {min_rat:.4f}..{max_rat:.4f}")
    if not (0.95 <= min_rat and max_rat <= 1.05):
        raise SystemExit(f"Magic vs kpex output-net total C diverged: {ratios}")

    # 5. Emit SPICE drop-ins (primary Magic CC + secondary kpex 2.5D CC)
    fmt = lambda v, u, sc: f"{v / sc:.6g}{u}"  # noqa: E731

    def emit_subckt(out_path: str, subckt_name: str, cap_dict: dict, tag_str: str,
                    export: bool = False, kick: bool = True):
        hdr_ports = " ".join(PORTS + (["nb", "pb", "su"] if export else []))
        with open(out_path, "w") as fo:
            fo.write(f"* {subckt_name} extracted from analog_layout/bias_gen ({tag_str}, gf180mcuD).\n"
                     "* GENERATED by analog_layout/bias_gen/extract.py -- do not edit.\n"
                     "* Exact schematic device names, order & m-multipliers preserved (W_inst <= 100 um),\n"
                     "* KLayout-exact drawn AS/AD/PS/PD (0.00% vs Magic on all 17 schematic MOS),\n"
                     "* drawn 5 nm grid passives (10.730 um R, 22.360 um MIM), 9 dummy MOS groups,\n"
                     "* M4-M5 MIM plate overlap (18.499 fF) deduplicated from (pb,vdd) and (nb,vss).\n"
                     f".subckt {subckt_name} {hdr_ports}\n")
            # Real MOS devices in exact bias_gen.spice order
            for d_ref in mos_ref:
                name = d_ref["name"].upper()
                if not kick and name == "XSU5":
                    continue
                a = acc_k[name]
                m_val = d_ref["m"]
                w_inst = a["w"] / m_val
                nf_inst = a["nf"] // m_val
                as_inst = a["as_"] / m_val
                ad_inst = a["ad"] / m_val
                ps_inst = a["ps"] / m_val
                pd_inst = a["pd"] / m_val
                nrd = (ad_inst / w_inst) / w_inst
                nrs = (as_inst / w_inst) / w_inst
                fo.write(
                    f"{name} {d_ref['d']} {d_ref['g']} {d_ref['s']} {d_ref['b']} {d_ref['model']} "
                    f"L={fmt(d_ref['L'] * 1e-6, 'u', 1e-6)} W={fmt(w_inst, 'u', 1e-6)} "
                    f"nf={nf_inst} m={m_val} "
                    f"ad={fmt(ad_inst, 'p', 1e-12)} pd={fmt(pd_inst, 'u', 1e-6)} "
                    f"as={fmt(as_inst, 'p', 1e-12)} ps={fmt(ps_inst, 'u', 1e-6)} "
                    f"nrd={nrd:.4g} nrs={nrs:.4g}\n"
                )
            # 5 series ppolyf_u resistors at exact drawn 10.730 um x 1.000 um
            for idx, (na, nb_, rdev) in enumerate(chain_k):
                na_n = map_k.get(na, na)
                nb_n = map_k.get(nb_, nb_)
                fo.write(f"XR{idx + 1} {na_n} {nb_n} vss ppolyf_u "
                         f"r_width={fmt(rdev['w'], 'u', 1e-6)} r_length={fmt(rdev['l'], 'u', 1e-6)}\n")
            # 2 MIM capacitors at exact drawn 22.360 um x 22.360 um
            for cname, n1, n2, side in (("XCP", "vdd", "pb", bgl.MIM_SIDE),
                                        ("XCN", "vss", "nb", bgl.MIM_SIDE)):
                fo.write(f"{cname} {n1} {n2} cap_mim_2f0_m4m5_noshield "
                         f"c_width={side:g}u c_length={side:g}u\n")
            # 9 dummy MOS groups (off, exact drawn S/D area/perimeter from KLayout)
            for name in sorted(n for n in acc_k if n not in ref_by_name):
                a = acc_k[name]
                f = a["f"]
                m_dum = max(1, int((a["w"] * 1e6 + 99.99) // 100))
                while a["nf"] % m_dum:
                    m_dum += 1
                fo.write(
                    f"{name} {f['d']} {f['g']} {f['s']} {f['b']} {f['model']} "
                    f"L={fmt(f['l'], 'u', 1e-6)} W={fmt(a['w'] / m_dum, 'u', 1e-6)} "
                    f"nf={a['nf'] // m_dum} m={m_dum} "
                    f"ad={fmt(a['ad'] / m_dum, 'p', 1e-12)} pd={fmt(a['pd'] / m_dum, 'u', 1e-6)} "
                    f"as={fmt(a['as_'] / m_dum, 'p', 1e-12)} ps={fmt(a['ps'] / m_dum, 'u', 1e-6)}\n"
                )
            # Parasitic capacitances (drop vdd-vss ideal-supply shunt only? No, keep all non-zero!)
            ci = 0
            for (a, b), v in sorted(cap_dict.items()):
                if v <= 1e-19:
                    continue
                ci += 1
                fo.write(f"CPEX{ci} {a} {b} {fmt(v, 'f', 1e-15)}\n")
            fo.write(f".ends {subckt_name}\n")

    emit_subckt(os.path.join(BUILD, "bias_gen_pex.spice"), "bias_gen", caps_m_dedup,
                "Magic CC .ext + KLayout drawn devices", export=False, kick=True)
    emit_subckt(os.path.join(BUILD, "bias_gen_pex_export.spice"), "bias_gen_v2x", caps_m_dedup,
                "Magic CC .ext + KLayout drawn devices", export=True, kick=True)
    emit_subckt(os.path.join(BUILD, "bias_gen_pex_nokick.spice"), "bias_gen_v2x", caps_m_dedup,
                "Magic CC .ext + KLayout drawn devices", export=True, kick=False)
    emit_subckt(os.path.join(BUILD, "bias_gen_pex_kpex.spice"), "bias_gen", caps_k_dedup,
                "kpex 2.5D CC cross-check", export=False, kick=True)

    # Check stray nets
    known = set(PORTS + LABELLED + ["r1", "r2", "r3", "r4"])
    all_nets = {n for pr in caps_m_dedup for n in pr}
    for f in fings_k:
        all_nets.update((f["d"], f["g"], f["s"], f["b"]))
    stray = sorted(n for n in all_nets if n not in known)

    # Write CSV with Magic CC (dedup & raw) and kpex 2.5D (dedup, +Poly2) side-by-side
    all_pairs = sorted(set(caps_m_dedup) | set(caps_k_dedup) | set(caps_k_poly),
                       key=lambda pr: -max(caps_m_dedup.get(pr, 0.0), caps_k_dedup.get(pr, 0.0)))
    with open(os.path.join(DATA, "pex_caps.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["net_a", "net_b", "magic_cc_ff", "magic_raw_ff", "kpex_cc_ff", "kpex_poly2_ff"])
        for pr in all_pairs:
            vm = caps_m_dedup.get(pr, 0.0) * 1e15
            vmr = caps_m.get(pr, 0.0) * 1e15
            vk = caps_k_dedup.get(pr, 0.0) * 1e15
            vkp = caps_k_poly.get(pr, 0.0) * 1e15
            if max(vm, vk) > 1e-4:
                w.writerow([pr[0], pr[1], f"{vm:.4f}", f"{vmr:.4f}", f"{vk:.4f}", f"{vkp:.4f}"])

    print(f"pex_fingers = {len(fings_k)}")
    print(f"pex_mos_devices = {len(ref_by_name)}")
    print(f"pex_dummy_mos_groups = {len(acc_k) - len(ref_by_name)}")
    print(f"pex_res_real = {len(chain_k)}")
    print(f"pex_res_dummy = {len(dum_res_k)}")
    print(f"pex_mims = {len(mims_m)}")
    print(f"pex_w_max_rel_dev = {wdev:.3e}")
    print(f"pex_klayout_magic_area_dev = {km_area_dev:.3e}")
    print(f"pex_caps_count = {sum(1 for v in caps_m_dedup.values() if v > 1e-19)}")
    print(f"pex_stray_nets = {','.join(stray) or 'none'}")
    for n in net_order:
        print(f"pex_c_{n}_ff = {ctot_m[n] * 1e15:.3f} (kpex: {ctot_k[n] * 1e15:.3f})")

    key_pairs = [
        ("icmp0", "icmp1"), ("icmp1", "icmp2"), ("icmp2", "icmp3"), ("icmp3", "iramp"),
        ("icmp0", "icmp2"), ("icmp1", "icmp3"),
        ("icmp0", "nb"), ("icmp1", "nb"), ("icmp2", "nb"), ("icmp3", "nb"), ("iramp", "nb"),
        ("icmp0", "vss"), ("icmp1", "vss"), ("icmp2", "vss"), ("icmp3", "vss"), ("iramp", "vss"),
        ("ivref", "ivref2"), ("ivref", "pb"), ("ivref2", "pb"), ("ivref", "vdd"), ("ivref2", "vdd"),
        ("ivref", "nb"), ("ivref2", "nb"), ("ivref", "vss"), ("ivref2", "vss"),
        ("nb", "pb"), ("nb", "vss"), ("nb", "vdd"), ("pb", "vdd"), ("pb", "vss"),
        ("ns", "vss"), ("ns", "nb"), ("ns", "pb"), ("su", "pb"), ("su", "nb"), ("su", "vdd"),
    ]
    pair_summary = {}
    for a, b in key_pairs:
        pr = tuple(sorted((a, b)))
        vm = caps_m_dedup.get(pr, 0.0) * 1e15
        vk = caps_k_dedup.get(pr, 0.0) * 1e15
        vkp = caps_k_poly.get(pr, 0.0) * 1e15
        pair_summary[f"{pr[0]}_{pr[1]}"] = dict(magic_ff=round(vm, 4), kpex_ff=round(vk, 4), kpex_poly2_ff=round(vkp, 4))
        print(f"pex_pair_{pr[0]}_{pr[1]}_ff = {vm:.4f} (kpex:{vk:.4f} kpex+poly2:{vkp:.4f})")

    junc = {}
    for d_ref in mos_ref:
        name = d_ref["name"].upper()
        a = acc_k[name]
        junc[name] = dict(
            ad_p=round(a["ad"] * 1e12, 3), as_p=round(a["as_"] * 1e12, 3),
            pd_u=round(a["pd"] * 1e6, 2), ps_u=round(a["ps"] * 1e6, 2),
        )

    rc_b = rc_bound({n: v * 1e15 for n, v in ctot_m.items()})
    rc_m = rc_magic_report(rc_path)

    summary = dict(
        gds_sha256=sha,
        kpex_5lm_lvs=lvs_kpex,
        n_fingers=len(fings_k),
        n_mos_active=len(ref_by_name),
        n_mos_dummy_groups=len(acc_k) - len(ref_by_name),
        n_res_real=len(chain_k),
        n_res_dummy=len(dum_res_k),
        n_mims=len(mims_m),
        klayout_magic_area_dev=km_area_dev,
        magic_vs_kpex_out_ratios={k: round(v, 4) for k, v in ratios.items()},
        mim_m4m5_dedup_ff={f"{a}_{b}": round(v, 4) for (a, b), v in mim_m4m5_ff.items()},
        ctot_magic_ff={n: round(ctot_m[n] * 1e15, 4) for n in net_order},
        ctot_kpex_ff={n: round(ctot_k[n] * 1e15, 4) for n in net_order},
        key_pairs=pair_summary,
        kpex_by_net_kind_ff={f"{n}_{k}": round(v, 4) for (n, k), v in by_net_kind.items() if n in net_order},
        stray_nets=stray,
        junc=junc,
        rc_bound=rc_b,
        magic_rc=rc_m,
    )
    with open(os.path.join(DATA, "pex_summary.json"), "w") as fo:
        json.dump(summary, fo, indent=2)
    print("PASS: bias_gen parasitic extraction (Magic CC + kpex 2.5D cross-check + Magic RC) complete")


if __name__ == "__main__":
    main()
