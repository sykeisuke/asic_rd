#!/usr/bin/env python3
"""Full Pre-layout vs PEX verification suite for bias_gen (reproducing every SLIDES.md check).

    ./run_pex.sh                                   # runs all phases on pre + pex + sens
    PHASES="op opdev noise xtalk sens" ./run_pex.sh

Writes all outputs under mixed_signal/analog_layout/bias_gen/data/{pre,pex,sens}/
without modifying mixed_signal/bias_gen/data/ (preserving the Nov 19 SLIDES.md record).

Comparator baseline note:
  Uses the current repo comparator (mixed_signal/comparator/comparator.spice, Nov 29 ADR 0033
  11-device skewed-inverter cell, drawn S/D geometry) and data/bias_req.csv on BOTH Pre-layout
  and PEX bias_gen for an apples-to-apples Pre vs PEX comparison, using comparator/bench.py's
  tb_dc.spice, tb_tran.spice, and ADR 0025 ratiometric grid.
"""

import csv
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
MS = os.path.dirname(ANALOG_LAYOUT)
BG_DIR = os.path.join(MS, "bias_gen")
CMP_DIR = os.path.join(MS, "comparator")
MR_DIR = os.path.join(BG_DIR, "ref", "midref_prev")
OLD_BG_DIR = os.path.join(BG_DIR, "ref", "bias_gen_prev")

sys.path.insert(0, BG_DIR)
import bg  # noqa: E402
import verify_bg as V  # noqa: E402

sys.path.insert(0, CMP_DIR)
import bench as CB  # noqa: E402

sys.path.insert(0, MR_DIR)
import size_prev as S2  # noqa: E402

BUILD = os.path.join(HERE, "build")
DATA = os.path.join(HERE, "data")
WORK = os.path.join(BUILD, "sim")

JOBS = int(os.environ.get("JOBS", "16"))
N_MC = int(os.environ.get("N_MC", "200"))
PHASES = os.environ.get("PHASES", "op opdev startup mc noise cmp xtalk midref sens").split()
VARIANTS = os.environ.get("VARIANTS", "pre pex").split()

PRE_GEN = os.path.join(BG_DIR, "bias_gen.spice")
PEX_GEN = os.path.join(BUILD, "bias_gen_pex.spice")
PEX_EXP = os.path.join(BUILD, "bias_gen_pex_export.spice")
PEX_NK = os.path.join(BUILD, "bias_gen_pex_nokick.spice")
PEX_KPEX = os.path.join(BUILD, "bias_gen_pex_kpex.spice")

SIZ = dict(V.SIZ)
CELLS = list(V.CELLS)
TRAPZ = getattr(np, "trapezoid", None) or np.trapz


def pmap(fn, jobs):
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        return list(ex.map(fn, jobs))


def rundir(*parts):
    d = os.path.join(WORK, *parts)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, ".spiceinit"), "w") as h:
        h.write("set num_threads=1\n")
    return d


def tag(c, t, rc, v=None):
    return f"{c}/{t:g}C/{rc.replace('res_', 'r')}" + (f"/{v:g}V" if v is not None else "")


def variant_files(var: str):
    """Return (main_gen, export_gen, nokick_gen) paths for 'pre' or 'pex'."""
    if var == "pre":
        d = rundir("pre_net")
        p_exp = os.path.join(d, "gen_pre_export.spice")
        p_nk = os.path.join(d, "gen_pre_nokick.spice")
        open(p_exp, "w").write(bg.netlist(SIZ, "bias_gen_v2x", export=True, kick=True))
        open(p_nk, "w").write(bg.netlist(SIZ, "bias_gen_v2x", export=True, kick=False))
        return PRE_GEN, p_exp, p_nk
    if var == "pex":
        return PEX_GEN, PEX_EXP, PEX_NK
    raise ValueError(f"unknown variant {var}")


def outdir(var: str):
    d = os.path.join(DATA, var)
    os.makedirs(d, exist_ok=True)
    return d


def cmp_netlist(var="sw"):
    src = CB.SW_SRC if var == "sw" else CB.BASE_SRC
    t = CB.subckt_text(src)
    return "\n".join(CB.add_geom(ln) if ln.startswith("X") else ln for ln in t.splitlines()) + "\n"


def gen_lines_for(gen_path: str, rc: str, vdd_node: str, out0: str, mim=None):
    kind, L, wf, nf = bg.CMP_DIODE
    outs = [out0, "gc1", "gc2", "gc3"]
    lines = [f".lib /foss/pdks/gf180mcuD/libs.tech/ngspice/sm141064.ngspice mimcap_{mim}"] if mim else []
    lines += [f".lib /foss/pdks/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {rc}",
              f".include {gen_path}",
              f"XG {vdd_node} 0 {' '.join(outs)} glr glv glb bias_gen"]
    for n in outs:
        if n.startswith("gc"):
            lines.append(bg.mos(f"XGD{n}", n, n, vdd_node, vdd_node, kind, L, wf, nf))
    k2, L2, w2, n2 = bg.RAMP_DIODE
    lines.append(bg.mos("XGDR", "glr", "glr", vdd_node, vdd_node, k2, L2, w2, n2))
    k3, L3, w3, n3 = bg.MR_DIODE
    lines.append(bg.mos("XGDV", "glv", "glv", "0", "0", k3, L3, w3, n3))
    lines.append(bg.mos("XGDB", "glb", "glb", "0", "0", k3, L3, w3, n3))
    return "\n".join(lines)


def gen_diodes_midref(mr=True):
    kind, L, wf, nf = bg.CMP_DIODE
    out = [bg.mos(f"XGD{i}", f"gc{i}", f"gc{i}", "vdd", "vdd", kind, L, wf, nf) for i in range(4)]
    k2, L2, w2, n2 = bg.RAMP_DIODE
    out.append(bg.mos("XGDR", "glr", "glr", "vdd", "vdd", k2, L2, w2, n2))
    if mr:
        k3, L3, w3, n3 = bg.MR_DIODE
        out.append(bg.mos("XGDB", "glb", "glb", "0", "0", k3, L3, w3, n3))
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ 1. OP (135 PVT)
def run_op(var: str, gen_path: str, metrics: dict, checks: list):
    def one(j):
        c, t, rc = j
        txt = bg.run(rundir(var, "op", f"{c}_{t:g}_{rc}"), bg.op_deck(SIZ, (c, t), rc, gen_path))
        return bg.parse_op(txt, SIZ)

    rows = [r for rr in pmap(one, CELLS) for r in rr]
    ok_n = len(rows) == 135
    checks.append(("PASS" if ok_n else "FAIL", f"[{var}] op: {len(rows)} of 135 cells solved"))
    if not rows:
        return None
    req = bg.bias_req()
    typ = [r for r in rows if r["corner"] == "typical" and r["temp"] == 27
           and r["rcorner"] == "res_typical" and r["vdd"] == 3.3][0]
    own = typ["isup"] - 2 * typ["iv"]
    metrics["op_icmp_typ_ua"] = round(typ["ic"] * 1e6, 5)
    metrics["op_scale_cmp_typ"] = round(typ["ic"] / bg.I_CMP_NOM, 5)
    metrics["op_iramp_typ_ua"] = round(typ["ir"] * 1e6, 5)
    metrics["op_imr_typ_ua"] = round(typ["iv"] * 1e6, 5)
    metrics["op_scale_mr_typ"] = round(typ["iv"] / bg.I_MR_NOM, 5)
    metrics["op_icore_typ_ua"] = round(typ["icore"] * 1e6, 5)
    metrics["op_isup_typ_ua"] = round(typ["isup"] * 1e6, 4)
    metrics["op_own_power_typ_uw"] = round(own * 3.3e6, 3)

    for key, nom in (("ic", typ["ic"]), ("ir", bg.I_RAMP_NOM), ("iv", bg.I_MR_NOM)):
        m = np.array([r[key] / nom for r in rows])
        metrics[f"op_{key}_span_lo"] = round(float(m.min()), 5)
        metrics[f"op_{key}_span_hi"] = round(float(m.max()), 5)

    t3 = sorted([r for r in rows if r["corner"] == "typical" and r["temp"] == 27
                 and r["rcorner"] == "res_typical"], key=lambda r: r["vdd"])
    lr = (t3[-1]["ic"] - t3[0]["ic"]) / t3[1]["ic"] / 0.6
    metrics["op_line_reg_pct_per_v"] = round(100 * lr, 4)

    hr = min(rows, key=lambda r: r["hr_min"])
    su = max(rows, key=lambda r: r["vsu"])
    bl = max(rows, key=lambda r: r["ibl"])
    metrics["op_hr_min_mv"] = round(hr["hr_min"] * 1e3, 3)
    metrics["op_hr_min_dev"] = hr["hr_dev"]
    metrics["op_hr_min_cell"] = tag(hr["corner"], hr["temp"], hr["rcorner"], hr["vdd"])
    metrics["op_su_max_mv"] = round(su["vsu"] * 1e3, 3)
    metrics["op_bleed_max_na"] = round(bl["ibl"] * 1e9, 3)

    checks.append(("PASS" if hr["hr_min"] >= V.HR_MIN else "FAIL",
                   f"[{var}] op headroom >= 50 mV: worst {hr['hr_min'] * 1e3:+.1f} mV ({hr['hr_dev']} at {metrics['op_hr_min_cell']})"))
    checks.append(("PASS" if su["vsu"] <= V.SU_MAX else "FAIL",
                   f"[{var}] op startup node <= 300 mV: worst {su['vsu'] * 1e3:.2f} mV"))
    checks.append(("PASS" if bl["ibl"] <= V.BLEED_MAX else "FAIL",
                   f"[{var}] op bleeder <= 1000 nA: worst {bl['ibl'] * 1e9:.2f} nA"))

    marg = []
    for r in rows:
        q = req[(r["corner"], r["temp"], r["vdd"])]
        marg.append((r["ic"] / bg.I_CMP_NOM / q, r, q))
    marg.sort(key=lambda z: z[0])
    w, wr, wq = marg[0]
    metrics["op_cmp_req_cells"] = len(marg)
    metrics["op_cmp_margin_min"] = round(w, 5)
    metrics["op_cmp_margin_min_cell"] = tag(wr["corner"], wr["temp"], wr["rcorner"], wr["vdd"])
    metrics["op_cmp_req_max"] = round(max(req.values()), 4)
    checks.append(("PASS" if w >= 1.0 else "FAIL",
                   f"[{var}] op comparator margin >= 1.0 (ADR 0033 bias_req): worst {w:.3f} at {metrics['op_cmp_margin_min_cell']}"))

    with open(os.path.join(outdir(var), "verify_op.csv"), "w") as h:
        keys = ["corner", "temp", "rcorner", "vdd"] + list(bg.OP_COLS) + ["hr_min", "hr_dev"]
        h.write(",".join(keys) + "\n")
        for x in rows:
            h.write(",".join(str(x[k]) if isinstance(x[k], str) else "%.6g" % x[k] for k in keys) + "\n")
    print(f"[{var}] op DONE: I_cmp={typ['ic']*1e6:.4f} uA, I_core={typ['icore']*1e6:.4f} uA, "
          f"I_ramp={typ['ir']*1e6:.4f} uA, I_vref={typ['iv']*1e6:.4f} uA, hr_min={hr['hr_min']*1e3:.1f} mV, margin_min={w:.3f}")
    return dict(rows=rows, margin_min=w)


# ------------------------------------------------------------------ 2. OPDEV
def run_opdev(var: str, gen_path: str, metrics: dict, checks: list):
    devs, dums, res, caps = [], [], [], []
    for ln in open(gen_path):
        t = ln.split()
        if not t or not t[0].upper().startswith("X"):
            continue
        kv = dict(x.split("=", 1) for x in t if "=" in x)
        model = [x for x in t[1:] if "=" not in x][-1]
        if model.startswith(("nfet", "pfet")):
            if t[0].upper().startswith("XDUM"):
                dums.append((t[0].lower(), model, int(kv.get("m", 1))))
            else:
                devs.append((t[0].lower(), model, int(kv.get("m", 1))))
        elif model.startswith("ppolyf"):
            res.append((t[0], model, kv["r_width"], kv["r_length"]))
        elif model.startswith("cap_mim"):
            caps.append((t[0], model, kv["c_width"], kv["c_length"]))

    rep = []
    m0 = res[0]
    rep.append(f"VRS1 rs1 0 0.1\nXRS1 rs1 0 0 {m0[1]} r_width={m0[2]} r_length={m0[3]}")
    rep.append("VRSS rss0 0 0.1")
    for k, (nm, model, w, l) in enumerate(res):
        nxt = "0" if k == len(res) - 1 else f"rss{k + 1}"
        rep.append(f"XRS{nm} rss{k} {nxt} 0 {model} r_width={w} r_length={l}")
    for nm, model, w, l in caps:
        rep.append(f"VC{nm} c{nm} 0 dc 0 ac 1\nXC{nm}R c{nm} 0 {model} c_width={w} c_length={l}")

    lets, fields = [], []
    for name, _, _ in devs:
        for q in ("id", "gm", "vgs", "vds", "vdsat", "vth"):
            lets.append(f"let {name}_{q} = @m.xg.{name}.m0[{q}]")
            fields.append(f"$&{name}_{q}")
    dum_lets, dum_fields = [], []
    for name, _, _ in dums:
        dum_lets.append(f"let {name}_id = @m.xg.{name}.m0[id]")
        dum_fields.append(f"$&{name}_id")

    caplets = "\n".join(f"let c_{nm.lower()} = abs(imag(i(vc{nm.lower()}))) / (2 * pi * {V.OPDEV_FREQ:g})" for nm, _, _, _ in caps)
    capecho = " ".join(f"$&c_{nm.lower()}" for nm, _, _, _ in caps)
    deck = ("* bias_gen opdev\n"
            + bg.NGSPICE_HEAD.format(corner="typical", rcorner="res_typical", mim="typical")
            + f".temp 27\n.include {gen_path}\nVDD vdd 0 3.3\n"
            + "XG vdd 0 icmp0 icmp1 icmp2 icmp3 iramp ivref ivref2 bias_gen\n"
            + bg.consumer_loads() + "\n".join(rep) + "\n"
            + ".control\nset num_threads=1\nop\n" + "\n".join(lets + dum_lets) + "\n"
            + "let r_strip = 0.1 / abs(i(vrs1))\nlet r_string = 0.1 / abs(i(vrss))\n"
            + "let vns = v(xg.ns)\nlet vnb = v(xg.nb)\nlet vpb = v(xg.pb)\n"
            + "let ioc = abs(i(vmc0))\nlet ior = abs(i(vmr))\nlet iov = abs(i(vmv))\nlet isup = -i(vdd)\n"
            + "echo \"OPOUT $&ioc $&ior $&iov $&isup\"\n"
            + "echo \"OPDEV " + " ".join(fields) + "\"\n"
            + ("echo \"OPDUM " + " ".join(dum_fields) + "\"\n" if dum_fields else "")
            + "echo \"OPRES $&r_strip $&r_string $&vns $&vnb $&vpb\"\n"
            + f"ac lin 1 {V.OPDEV_FREQ:g} {V.OPDEV_FREQ:g}\n" + caplets + "\n"
            + f"echo \"OPCAP {capecho}\"\nquit\n.endc\n.end\n")
    txt = bg.run(rundir(var, "opdev"), deck, "opdev.spice")
    m1 = re.search(r"^OPDEV (.*)$", txt, re.M)
    m2 = re.search(r"^OPRES (.*)$", txt, re.M)
    m3 = re.search(r"^OPCAP (.*)$", txt, re.M)
    m4 = re.search(r"^OPOUT (.*)$", txt, re.M)
    if not (m1 and m2 and m3 and m4):
        checks.append(("FAIL", f"[{var}] opdev: ngspice failed ({bg.first_error(txt)})"))
        return
    v = [float(x) for x in m1.group(1).split()]
    rows = []
    for k, (name, model, m) in enumerate(devs):
        idv, gm, vgs, vds, vdsat, vth = v[6 * k:6 * k + 6]
        rows.append(dict(dev=name, model=model, m=m, id=abs(idv), gm=abs(gm),
                         gmid=abs(gm) / abs(idv) if idv else float("nan"),
                         vgs=abs(vgs), vds=abs(vds), vdsat=abs(vdsat), vth=abs(vth)))
    with open(os.path.join(outdir(var), "op_devices.csv"), "w") as h:
        h.write("dev,model,m,id,gm,gmid,vgs,vds,vdsat,vth\n")
        for r in rows:
            h.write(f"{r['dev']},{r['model']},{r['m']}," + ",".join("%.6g" % r[q] for q in
                    ("id", "gm", "gmid", "vgs", "vds", "vdsat", "vth")) + "\n")
    r_strip, r_string, vns, vnb, vpb = [float(x) for x in m2.group(1).split()]
    cv = [float(x) for x in m3.group(1).split()]
    ioc, ior, iov, isup = [float(x) for x in m4.group(1).split()]
    with open(os.path.join(outdir(var), "op_passives.csv"), "w") as h:
        h.write("name,model,value,unit,note\n")
        h.write(f"{res[0][0]},{res[0][1]},{r_strip:.6g},ohm,one strip\n")
        h.write(f"XR_string,{res[0][1]},{r_string:.6g},ohm,{len(res)} strips\n")
        for (nm, model, _, _), c in zip(caps, cv):
            h.write(f"{nm},{model},{c:.6g},F,AC {V.OPDEV_FREQ:g} Hz\n")
        h.write(f"v_ns,,{vns:.6g},V,node\nv_nb,,{vnb:.6g},V,node\nv_pb,,{vpb:.6g},V,node\n")
        h.write(f"i_icmp,,{ioc:.6g},A,icmp0\ni_iramp,,{ior:.6g},A,iramp\n"
                f"i_ivref,,{iov:.6g},A,ivref\ni_vdd,,{isup:.6g},A,isup\n")
    metrics["opdev_r_strip_kohm"] = round(r_strip / 1e3, 5)
    metrics["opdev_r_string_kohm"] = round(r_string / 1e3, 5)
    for (nm, _, _, _), c in zip(caps, cv):
        metrics[f"opdev_c_{nm.lower()}_ff"] = round(c * 1e15, 3)
    core = {r["dev"]: r for r in rows}
    for nm in ("xmn1", "xmn2", "xmp1", "xmp2"):
        metrics[f"opdev_{nm}_id_ua"] = round(core[nm]["id"] * 1e6, 5)
        metrics[f"opdev_{nm}_gmid"] = round(core[nm]["gmid"], 3)
    if dums:
        md = re.search(r"^OPDUM (.*)$", txt, re.M)
        dum_ids = [abs(float(x)) for x in md.group(1).split()] if md else [np.nan]
        max_dum_pa = max(dum_ids) * 1e12
        metrics["opdev_dummy_max_id_pa"] = round(max_dum_pa, 6)
        checks.append(("PASS" if max_dum_pa < 1.0 else "FAIL",
                       f"[{var}] opdev dummies off: max |Id| = {max_dum_pa:.4g} pA (< 1 pA)"))
    checks.append(("PASS", f"[{var}] opdev: {len(rows)} MOS, R={r_string/1e3:.4f} kohm, "
                           f"MIM={cv[0]*1e15:.2f}/{cv[1]*1e15:.2f} fF"))
    print(f"[{var}] opdev DONE: R={r_string/1e3:.4f} kohm, MIM={cv[0]*1e15:.2f} fF, XMN1={core['xmn1']['id']*1e6:.4f} uA")


# ------------------------------------------------------------------ 3. STARTUP (180 + 3 + waves)
WAVE_VECS = "v(vdd) v(nb) v(pb) v(su) @m.xg.xmn1.m0[id] i(vmc0) i(vmr) i(vmv)"


def run_startup(var: str, dut_exp: str, dut_nk: str, op_rows: list, metrics: dict, checks: list):
    opref = {(r["corner"], r["temp"], r["rcorner"]): r for r in op_rows if r["vdd"] == 3.3}
    cases = ("ramp100n", "ramp10u", "ramp1m", "dead")
    jobs = [(c, t, rc, k) for c, t, rc in CELLS for k in cases]
    jobs += [(c, t, rc, "dead_nokick") for c, t, rc in CELLS if c == "typical" and rc == "res_typical"]
    wave_cases = {"ramp100n", "ramp10u", "dead", "dead_nokick"}

    def one(j):
        c, t, rc, k = j
        d = rundir(var, "startup", f"{c}_{t:g}_{rc}_{k}")
        deck = V.startup_deck(c, t, rc, k, dut_nk if k == "dead_nokick" else dut_exp)
        save_wave = (c == "typical" and t == 27.0 and rc == "res_typical" and k in wave_cases)
        wpath = os.path.join(d, f"wave_{k}.txt")
        if save_wave:
            deck = deck.replace("quit\n.endc",
                                f"set wr_singlescale\nset wr_vecnames\nwrdata {wpath} {WAVE_VECS}\nquit\n.endc")
        txt = bg.run(d, deck, timeout=900)
        m = re.search(r"^START (\S+) (\S+) (\S+)", txt, re.M)
        vals = [float(x) for x in m.groups()] if m else [np.nan] * 3
        m2 = re.search(r"^T90 (\S+)", txt, re.M)
        vals.append(float(m2.group(1)) if m2 else np.nan)
        if save_wave and os.path.exists(wpath):
            a = np.loadtxt(wpath, skiprows=1)
            a[1:, 6:9] = 0.5 * (a[1:, 6:9] + a[:-1, 6:9])
            keep = np.unique(np.linspace(0, len(a) - 1, 1500).astype(int))
            np.savetxt(os.path.join(outdir(var), f"wave_{k}.csv"), a[keep], delimiter=",", fmt="%.6g",
                       header="t,vdd,nb,pb,su,icore,icmp0,iramp,ivref", comments="")
            os.remove(wpath)
        return (c, t, rc, k, *vals)

    res = pmap(one, jobs)
    bad, worst_t, worst_cell = [], -1e9, ""
    typ_t90 = {}
    for c, t, rc, k, icf, icmpf, suf, tup in res:
        if k == "dead_nokick":
            continue
        if c == "typical" and t == 27.0 and rc == "res_typical":
            typ_t90[k] = round(tup * 1e6, 5)
        ref = opref.get((c, t, rc))
        ok = ref is not None and np.isfinite(icf) and abs(icf / ref["icore"] - 1) <= 0.01 and suf <= V.SU_MAX
        if not ok:
            bad.append(f"{tag(c, t, rc)} {k}")
        elif np.isfinite(tup) and tup > worst_t:
            worst_t = tup
            worst_cell = f"{tag(c, t, rc)} {k}"
    n = sum(1 for r in res if r[3] != "dead_nokick")
    nk = [r for r in res if r[3] == "dead_nokick"]
    dead_ok = len(nk) == 3 and all(np.isfinite(r[4]) and r[4] < 1e-9 for r in nk)
    metrics["startup_pass"] = n - len(bad)
    metrics["startup_total"] = n
    metrics["startup_worst_t90_us"] = round(worst_t * 1e6, 5)
    metrics["startup_worst_cell"] = worst_cell
    metrics["startup_typ_t90_us"] = typ_t90
    metrics["startup_nokick_max_na"] = round(max(r[4] for r in nk) * 1e9, 6) if nk else float("nan")

    checks.append(("PASS" if not bad else "FAIL",
                   f"[{var}] startup: {n - len(bad)} of {n} runs reach OP within 1 %; worst t90 {worst_t*1e6:.3f} us ({worst_cell})"))
    checks.append(("PASS" if dead_ok else "FAIL",
                   f"[{var}] startup control (dead_nokick): stays dead, max core {metrics['startup_nokick_max_na']:.3g} nA"))

    with open(os.path.join(outdir(var), "verify_startup.csv"), "w") as h:
        h.write("corner,temp,rcorner,case,icore,icmp,su,t90\n")
        for r in res:
            h.write(",".join(str(x) if isinstance(x, str) else "%.6g" % x for x in r) + "\n")
    print(f"[{var}] startup DONE: {n - len(bad)}/{n} PASS, worst t90={worst_t*1e6:.3f} us ({worst_cell}), typ={typ_t90}")


# ------------------------------------------------------------------ 4. MC (200 x 2)
def run_mc(var: str, gen_path: str, op_info: dict, metrics: dict, checks: list):
    def mc_deck(k, mm):
        return ("* bias_gen MC draw\n"
                + bg.NGSPICE_HEAD.format(corner="typical", rcorner="res_typical", mim="typical")
                + f".include {gen_path}\n.param sw_stat_mismatch={mm}\n.temp 27\n.options seed={V.SEED_BASE + k}\n"
                + "VDD vdd 0 3.3\nXG vdd 0 icmp0 icmp1 icmp2 icmp3 iramp ivref ivref2 bias_gen\n" + bg.consumer_loads()
                + ".control\nset num_threads=1\nop\n"
                + "let a0 = i(vmc0)\nlet a1 = i(vmc1)\nlet a2 = i(vmc2)\nlet a3 = i(vmc3)\nlet a4 = i(vmr)\n"
                + "let a5 = i(vmv)\nlet a6 = i(vmb)\nlet a7 = @m.xg.xmn1.m0[id]\n"
                + f"echo \"MC {k} $&a0 $&a1 $&a2 $&a3 $&a4 $&a5 $&a6 $&a7\"\nquit\n.endc\n.end\n")

    def mc_batch(tagname):
        def one(k):
            txt = bg.run(rundir(var, "mc", tagname, f"d{k:03d}"), mc_deck(k, 0 if k == 0 else 1))
            m = re.search(r"^MC\s+%d\s+(.*)$" % k, txt, re.M)
            return [abs(float(x)) for x in m.group(1).split()] if m else None
        return pmap(one, range(N_MC + 1))

    a = mc_batch("a")
    b = mc_batch("b")
    ok = [x for x in a if x is not None]
    same = all(x is not None and y is not None and np.allclose(x, y, rtol=1e-9) for x, y in zip(a, b))
    checks.append(("PASS" if len(ok) == N_MC + 1 else "FAIL", f"[{var}] mc solved: {len(ok)} of {N_MC + 1} draws solved"))
    checks.append(("PASS" if same else "FAIL", f"[{var}] mc repro: exact seed reproducibility across 2 runs"))

    A = np.array([x for x in a[1:] if x is not None])
    nom = np.array(a[0])
    rel = A / nom - 1.0
    s_cmp = float(np.std(rel[:, 0:4]))
    s_core = float(np.std(rel[:, 7]))
    s_pair = float(np.std(rel[:, 0] - rel[:, 1]) / np.sqrt(2))
    s_ramp = float(np.std(rel[:, 4]))
    s_mr = float(np.std(rel[:, 5:7]))
    metrics["mc_sigma_cmp_pct"] = round(100 * s_cmp, 4)
    metrics["mc_sigma_core_pct"] = round(100 * s_core, 4)
    metrics["mc_sigma_cmp_local_pct"] = round(100 * s_pair, 4)
    metrics["mc_sigma_ramp_pct"] = round(100 * s_ramp, 4)
    metrics["mc_sigma_midref_pct"] = round(100 * s_mr, 4)

    if op_info:
        need = 1.0 + V.N_SIGMA * s_cmp
        w = op_info["margin_min"]
        metrics["mc_need_3sigma"] = round(need, 5)
        checks.append(("PASS" if w >= need else "FAIL",
                       f"[{var}] mc + op: worst margin {w:.3f} >= 1 + 3 sigma ({need:.3f})"))

    with open(os.path.join(outdir(var), "verify_mc.csv"), "w") as h:
        h.write("k,icmp0,icmp1,icmp2,icmp3,iramp,ivref,ivref2,icore\n")
        for k, x in enumerate(a):
            if x is not None:
                h.write(f"{k}," + ",".join("%.6g" % v for v in x) + "\n")
    print(f"[{var}] mc DONE: sigma_cmp={100*s_cmp:.3f}%, core={100*s_core:.3f}%, pair={100*s_pair:.3f}%, "
          f"ramp={100*s_ramp:.3f}%, mr={100*s_mr:.3f}%, repro={same}")


# ------------------------------------------------------------------ 5. NOISE
def run_noise(var: str, gen_path: str, metrics: dict, checks: list):
    d = rundir(var, "noise")
    new = ("* ramp mirror-line noise\n"
           + bg.NGSPICE_HEAD.format(corner="typical", rcorner="res_typical", mim="typical")
           + f".include {gen_path}\n.temp 27\nVDD vdd 0 3.3 ac 1\n"
           + "XG vdd 0 icmp0 icmp1 icmp2 icmp3 iramp ivref ivref2 bias_gen\n" + bg.consumer_loads()
           + ".control\nset num_threads=1\nnoise v(lr) VDD dec 20 1 100meg\nsetplot noise1\n"
           + "wrdata nz_new.txt onoise_spectrum\nquit\n.endc\n.end\n")
    old = ("* old bias_gen_prev pbias line noise\n"
           + bg.NGSPICE_HEAD.format(corner="typical", rcorner="res_typical", mim="typical")
           + f".include {OLD_BG_DIR}/data/bias_gen_params.spice\n.include {OLD_BG_DIR}/bias_gen.spice\n.temp 27\n"
           + "VDD vdd 0 3.3 ac 1\nXB vdd 0 pbias nbias bias_gen_prev\n"
           + ".control\nset num_threads=1\nnoise v(pbias) VDD dec 20 1 100meg\nsetplot noise1\n"
           + "wrdata nz_old.txt onoise_spectrum\nquit\n.endc\n.end\n")
    bg.run(d, new, "new.spice")
    bg.run(d, old, "old.spice")
    fn = np.loadtxt(os.path.join(d, "nz_new.txt"))
    fo = np.loadtxt(os.path.join(d, "nz_old.txt"))
    f = fn[:, 0]
    sn, so = fn[:, 1], np.interp(f, fo[:, 0], fo[:, 1])
    band = f <= bg.NOISE_F_HI
    vn = float(np.sqrt(TRAPZ(sn[band] ** 2, f[band])))
    vo = float(np.sqrt(TRAPZ(so[band] ** 2, f[band])))

    old_lsb = 0.0
    p = os.path.join(MS, "ramp_gen", "data", "noise_breakdown.csv")
    if os.path.exists(p):
        with open(p) as h:
            keys = h.readline().strip().split(",")
            for line in h:
                r = dict(zip(keys, line.strip().split(",")))
                if r["group"] == "bias_gen" and r["code"] == "255":
                    old_lsb += float(r["rms_lsb"]) ** 2
        old_lsb = float(np.sqrt(old_lsb))
    est = old_lsb * vn / vo if vo > 0 else float("nan")
    lim = 0.9 * bg.RAMP_BIAS_NOISE_ALLOC_LSB
    metrics["noise_line_new_uv"] = round(vn * 1e6, 4)
    metrics["noise_line_old_uv"] = round(vo * 1e6, 4)
    metrics["noise_ratio_int"] = round(vn / vo, 4)
    metrics["noise_ramp_bias_old_lsb"] = round(old_lsb, 5)
    metrics["noise_ramp_bias_est_lsb"] = round(est, 5)
    for fx in (10, 1000, 100000, 1000000):
        k = int(np.argmin(np.abs(f - fx)))
        metrics[f"noise_ratio_{fx}hz"] = round(float(sn[k] / so[k]), 4)
    checks.append(("PASS" if est <= lim else "FAIL",
                   f"[{var}] noise: ramp-bias share {est:.4f} LSB <= {lim:.3f} LSB ({vn*1e6:.2f} vs {vo*1e6:.2f} uV)"))
    np.savetxt(os.path.join(outdir(var), "verify_noise.csv"), np.column_stack([f, sn, so]), delimiter=",",
               header="f_hz,new_v_rthz,old_v_rthz", comments="")
    print(f"[{var}] noise DONE: vn={vn*1e6:.3f} uV (old {vo*1e6:.3f} uV, x{vn/vo:.3f}), est={est:.4f} LSB")


# ------------------------------------------------------------------ 6. CMP (135 PVT, ADR 0033 comparator)
def run_cmp(var: str, gen_path: str, metrics: dict, checks: list):
    cnet = cmp_netlist()
    levels = (("c4", 4.5), ("plat", 40.5))

    def one(j):
        c, t, rc, v = j
        cell = (c, t, v)
        d = rundir(var, "cmp", f"{c}_{t:g}_{rc}_{v:g}")
        dut_dc = os.path.join(d, "dut_dc.spice")
        dut_tr = os.path.join(d, "dut_tr.spice")
        open(dut_dc, "w").write(cnet + "\n" + gen_lines_for(gen_path, rc, "vddb", "pbias", mim=bg.mimcorner(c)) + "\n")
        open(dut_tr, "w").write(cnet + "\n" + gen_lines_for(gen_path, rc, "vddb", "pbias", mim=None) + "\n")

        subs = CB.cell_subs(cell)
        subs.update(DUT=dut_dc, IREF="0", EDGE="fall",
                    XDC="XDC vdc vref doutdc clk vdd 0 nbias pbias comparator")
        vtrip = CB.grab(CB.run_deck(d, "tb_dc.spice", subs, 300), "vtrip")

        lsb, vrlo = CB.grid(cell, "new")
        out = {}
        for lt, k in levels:
            if not np.isfinite(vtrip):
                out[lt] = dict(delay_dyn=np.nan, edge=np.nan, p_avg=np.nan, armed=np.nan)
                continue
            dd = rundir(var, "cmp", f"{c}_{t:g}_{rc}_{v:g}", lt)
            sub2 = CB.cell_subs(cell)
            vin = vrlo + k * lsb
            tstop = 400e-9 + k * CB.TCOUNT + 400e-9
            sub2.update(
                DUT=dut_tr, IREF="0", VIN="%.9g" % vin, VRLO="%.9g" % vrlo, LSB="%.9g" % lsb,
                TSTOP="%.6g" % tstop, VTRIP="%.6f" % vtrip, EDGE="fall",
                LVLA="hi90", LVLB="lo10",
                XDUT="XDUT plate vref dout clk vdd 0 nbias pbias comparator",
                MISMATCH="", WRDATA="",
            )
            blk = CB.run_deck(dd, "tb_tran.spice", sub2, 900)
            out[lt] = {key: CB.grab(blk, key) for key in ("delay_dyn", "edge", "p_avg", "armed")}
        return j, out

    jobs = [(c, t, rc, v) for c, t, rc in CELLS for v in bg.VDDS]
    res = pmap(one, jobs)
    worst, bad, rows = (0.0, None), [], []
    for j, out in res:
        dl = max(out["c4"]["delay_dyn"], out["plat"]["delay_dyn"])
        rows.append((*j, out["c4"]["delay_dyn"], out["plat"]["delay_dyn"], out["plat"]["edge"], out["plat"]["p_avg"]))
        if not (np.isfinite(dl) and dl <= CB.DELAY_MAX):
            bad.append(tag(*j) + (f" {dl*1e9:.2f} ns" if np.isfinite(dl) else " nan"))
        if np.isfinite(dl) and dl > worst[0]:
            worst = (dl, j)

    P = np.array([r[7] for r in rows])
    F = np.array([r[6] for r in rows])
    typ = [r for r in rows if r[0] == "typical" and r[1] == 27 and r[2] == "res_typical" and r[3] == 3.3][0]
    metrics["cmp_delay_worst_ns"] = round(worst[0] * 1e9, 4)
    metrics["cmp_delay_worst_cell"] = tag(*worst[1]) if worst[1] else ""
    metrics["cmp_delay_typ_ns"] = round(max(typ[4], typ[5]) * 1e9, 4)
    metrics["cmp_power_typ_uw"] = round(typ[7] * 1e6, 3)
    metrics["cmp_power_max_uw"] = round(float(np.nanmax(P)) * 1e6, 3)
    metrics["cmp_fall_max_ns"] = round(float(np.nanmax(F)) * 1e9, 4)
    metrics["cmp_pass"] = len(res) - len(bad)
    metrics["cmp_total"] = len(res)

    checks.append(("PASS" if not bad else "FAIL",
                   f"[{var}] cmp (ADR 0033): {len(res)-len(bad)}/{len(res)} cells <= 12.5 ns; "
                   f"typ {metrics['cmp_delay_typ_ns']:.3f} ns, worst {worst[0]*1e9:.3f} ns ({metrics['cmp_delay_worst_cell']})"))
    with open(os.path.join(outdir(var), "verify_cmp.csv"), "w") as h:
        h.write("corner,temp,rcorner,vdd,delay_c4,delay_plat,fall,p_avg\n")
        for r in rows:
            h.write(",".join(str(x) if isinstance(x, str) else "%.6g" % x for x in r) + "\n")
    print(f"[{var}] cmp DONE: {len(res)-len(bad)}/{len(res)} PASS, typ={metrics['cmp_delay_typ_ns']:.3f} ns, "
          f"worst={worst[0]*1e9:.3f} ns ({metrics['cmp_delay_worst_cell']}), P_typ={typ[7]*1e6:.2f} uW, P_max={np.nanmax(P)*1e6:.2f} uW")


# ------------------------------------------------------------------ 7. XTALK (4 ADR 0033 comparators, 3 corners)
XT_DECK = """* four ADR 0033 comparators on bias_gen (ADR 0025 grid): victim 0 at K, aggressors 1..3
* at K-1 (active) or 300 (quiet).
{head}.temp {temp:g}
.include {dut}
.include {gen}
.param VDD={vdd:g}
.param LSB={lsb:.9g}
.param VRLO={vrlo:.9g}
.param SLOPE='LSB/50n'
.options savecurrents reltol=1e-4 gmin=1e-15
VDD_SOURCE vdd 0 {{VDD}}
VVREF vref 0 {{VDD/2}}
VS2 s2 0 PWL(0 1 300n 1 300.1n 0)
.model swideal sw vt=0.5 vh=0.1 ron=100 roff=1e16
VCLK clk 0 0
XG vdd 0 pb0 pb1 pb2 pb3 glr glv glb bias_gen
{diodes}
{cells}
.control
set num_threads=1
tran 0.25n {tstop:g} 0 0.5n
let half = {vdd:g} / 2
meas tran t0 when v(dout0)=$&half fall=1 td=400n
meas tran pbx max v(pb0) from=400n to={tstop:g}
meas tran pbn min v(pb0) from=400n to={tstop:g}
meas tran nbx max v(xg.nb) from=400n to={tstop:g}
meas tran nbn min v(xg.nb) from=400n to={tstop:g}
echo "XT $&t0 $&pbx $&pbn $&nbx $&nbn"
quit
.endc
.end
"""


def run_xtalk_gen(run_tag: str, gen_path: str, corners=None, cmp_var="sw"):
    d0 = rundir(run_tag, f"xtalk_{cmp_var}")
    dut = os.path.join(d0, "cmp_dut.spice")
    open(dut, "w").write(cmp_netlist(cmp_var))
    sub_name = CB.VARIANTS[cmp_var]["sub"]
    kind, L, wf, nf = bg.CMP_DIODE
    k2, L2, w2, n2 = bg.RAMP_DIODE
    k3, L3, w3, n3 = bg.MR_DIODE
    diodes = "\n".join([bg.mos(f"XRP{i}", f"pb{i}", f"pb{i}", "vdd", "vdd", kind, L, wf, nf) for i in range(4)]
                       + [bg.mos("XGDR", "glr", "glr", "vdd", "vdd", k2, L2, w2, n2),
                          bg.mos("XGDV", "glv", "glv", "0", "0", k3, L3, w3, n3),
                          bg.mos("XGDB", "glb", "glb", "0", "0", k3, L3, w3, n3)])
    lvl = 40.5
    if corners is None:
        corners = [("typical", 27.0, 3.3, "res_typical"),
                   ("ss", 85.0, 3.0, "res_ss"),
                   ("ff", 0.0, 3.6, "res_ff")]

    def build_cells(vdd, case):
        lsb, vrlo = CB.grid(("typical", 27.0, vdd), "new") if cmp_var == "sw" else (1.5 / 256.0, 0.5)
        out = []
        for i in range(4):
            k = lvl if i == 0 else (lvl - 1 if case == "a" else 300)
            vin = vrlo + k * lsb
            vend = vrlo + 14e-6 * lsb / 50e-9
            out += [f"S2_{i} vref top{i} s2 0 swideal",
                    f"XCS{i} top{i} bot{i} cap_mim_2f0_m4m5_noshield c_width=5u c_length=5u",
                    f"RLK{i} top{i} 0 1e15",
                    f"VBOT{i} bot{i} 0 PWL(0 {vin:.8f} 310n {vin:.8f} 310.1n {vrlo:.8f} 400n {vrlo:.8f} 14.4u {vend:.8f})",
                    f"XDUT{i} top{i} vref dout{i} clk vdd 0 0 pb{i} {sub_name}",
                    f"CL{i} dout{i} 0 10f"]
        return "\n".join(out), lsb, vrlo

    jobs = [(c, t, v, rc, case) for c, t, v, rc in corners for case in ("a", "q")]

    def one(j):
        c, t, v, rc, case = j
        cells_txt, lsb, vrlo = build_cells(v, case)
        txt = XT_DECK.format(
            head=bg.NGSPICE_HEAD.format(corner=c, rcorner=rc, mim=bg.mimcorner(c)),
            temp=t, dut=dut, gen=gen_path, vdd=v, lsb=lsb, vrlo=vrlo,
            diodes=diodes, cells=cells_txt, tstop=400e-9 + (lvl + 4) * 50e-9,
        )
        out = bg.run(rundir(run_tag, f"xtalk_{cmp_var}", f"{c}_{t:g}_{v:g}_{case}"), txt, timeout=1800)
        m = re.search(r"^XT (\S+) (\S+) (\S+) (\S+) (\S+)", out, re.M)
        return j, [float(x) for x in m.groups()] if m else [np.nan] * 5

    res = {j: r for j, r in pmap(one, jobs)}
    rows = []
    for c, t, v, rc in corners:
        ra, rq = res[(c, t, v, rc, "a")], res[(c, t, v, rc, "q")]
        sh = (ra[0] - rq[0]) / V.LSB_T
        pb_pp_a = (ra[1] - ra[2]) * 1e3
        pb_pp_q = (rq[1] - rq[2]) * 1e3
        nb_pp_a = (ra[3] - ra[4]) * 1e3
        rows.append(dict(
            corner=c, temp=t, vdd=v, rcorner=rc,
            t_active_ns=round(ra[0] * 1e9, 5), t_quiet_ns=round(rq[0] * 1e9, 5),
            shift_lsb=round(sh, 5),
            pb0_delta_max_mv=round((ra[1] - rq[1]) * 1e3, 4),
            pb0_pp_active_mv=round(pb_pp_a, 4), pb0_pp_quiet_mv=round(pb_pp_q, 4),
            nb_pp_active_mv=round(nb_pp_a, 4),
        ))
    return rows


def run_xtalk(var: str, gen_path: str, metrics: dict, checks: list):
    rows = run_xtalk_gen(var, gen_path)
    worst = max(abs(r["shift_lsb"]) for r in rows) if all(np.isfinite(r["shift_lsb"]) for r in rows) else float("inf")
    ok = worst <= V.XTALK_MAX_LSB
    metrics["xtalk_worst_lsb"] = round(worst, 5)
    metrics["xtalk_rows"] = rows
    xt_str = ", ".join(f"{r['corner']}:{r['shift_lsb']:+.4f}" for r in rows)
    checks.append(("PASS" if ok else "FAIL",
                   f"[{var}] xtalk: worst victim shift {worst:.4f} LSB <= {V.XTALK_MAX_LSB} LSB ({xt_str})"))
    with open(os.path.join(outdir(var), "verify_xtalk.csv"), "w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"[{var}] xtalk DONE: worst={worst:.4f} LSB | "
          + " | ".join(f"{r['corner']}:{r['shift_lsb']:+.4f} LSB (dVpb0={r['pb0_delta_max_mv']:+.3f} mV, Vnb_pp={r['nb_pp_active_mv']:.3f} mV)" for r in rows))


# ------------------------------------------------------------------ 8. MIDREF (135 OP + 5 S2 kick)
def run_midref(var: str, gen_path: str, metrics: dict, checks: list):
    des = json.load(open(os.path.join(MR_DIR, "data", "sizing.json")))["design"]
    share = des["share"] > 0.5
    net = open(os.path.join(MR_DIR, "midref_prev.spice")).read()

    def one(j):
        c, t, rc = j
        d = rundir(var, "mr_op", f"{c}_{t:g}_{rc}")
        open(os.path.join(d, "dut.spice"), "w").write(net)
        txt = S2.fill("tb_op.spice", dict(CORNER=c, MIMCORNER=bg.mimcorner(c), TEMP=t, IF="0", TAG=f"{c} {t:g} {rc}"))
        txt = txt.replace("res_typical", rc).replace(
            "IREF vdd ib 0", f".include {gen_path}\nXG vdd 0 gc0 gc1 gc2 gc3 glr ib glb bias_gen\n" + gen_diodes_midref())
        open(os.path.join(d, "op.spice"), "w").write(txt)
        out = S2.ngspice(d, "op.spice")
        return [(m.group(1), float(m.group(2)), m.group(3), float(m.group(4)), [float(x) for x in m.group(5).split()])
                for m in re.finditer(r"^OP (\S+) (\S+) (\S+) (\S+) (.*)$", out, re.M)]

    rows = [r for rr in pmap(one, CELLS) for r in rr]
    checks.append(("PASS" if len(rows) == 135 else "FAIL", f"[{var}] midref op: {len(rows)} of 135 cells solved"))
    if rows:
        A = np.array([r[4] for r in rows])
        hr_f = float(np.min(A[:, [0, 1]]))
        hr_ib = float(np.min(A[:, [2, 3]]))
        hr_d = float(np.min(A[:, [4, 5]]))
        k_err = int(np.argmax(np.abs(A[:, 8])))
        verr = float(A[k_err, 8])
        metrics["midref_hr_f_min_v"] = round(hr_f, 5)
        metrics["midref_hr_ib_min_v"] = round(hr_ib, 5)
        metrics["midref_hr_diode_min_v"] = round(hr_d, 5)
        metrics["midref_verr_worst_mv"] = round(verr * 1e3, 4)
        checks.append(("PASS" if hr_f >= 0 else "FAIL", f"[{var}] midref follower headroom: {hr_f:+.3f} V"))
        checks.append(("PASS" if hr_ib >= 0 else "FAIL", f"[{var}] midref IB source headroom: {hr_ib:+.3f} V"))
        checks.append(("PASS" if hr_d >= 0 else "FAIL", f"[{var}] midref output diode headroom: {hr_d:+.3f} V"))
        checks.append(("PASS" if abs(verr) <= S2.VERR_MAX else "FAIL",
                       f"[{var}] midref VDD/2 error: worst {verr*1e3:+.3f} mV (limit {S2.VERR_MAX*1e3:.0f} mV)"))

    kcells = [("ss", 0, 3.0, "res_ss"), ("typical", 27, 3.3, "res_typical"), ("ff", 85, 3.6, "res_ff"),
              ("ff", 85, 3.0, "res_ff"), ("ss", 0, 3.6, "res_ss")]

    def kick(j):
        c, t, v, rc = j
        d = rundir(var, "mr_kick", f"{c}_{t:g}_{v:g}_{rc}")
        open(os.path.join(d, "dut.spice"), "w").write(net)
        subs = S2.kick_subs(0.0, share, "k", (c, t, v))
        subs["IF"] = "0"
        subs["BUFS"] = (S2.bufs(share) + f"\n.include {gen_path}\nXG vdd 0 gc0 gc1 gc2 gc3 glr ibr ibb bias_gen\n"
                        + gen_diodes_midref(mr=False))
        txt = S2.fill("tb_kick.spice", subs).replace("res_typical", rc)
        txt = txt.replace("IREFR vdd ibr 0\n", "").replace("IREFB vdd ibb 0\n", "")
        open(os.path.join(d, "kick.spice"), "w").write(txt)
        return j, S2.grab(S2.ngspice(d, "kick.spice"))

    res = pmap(kick, kcells)
    nok, wts, wxt = 0, 0.0, 0.0
    krows = []
    for j, r in res:
        good = True
        for cc in (1, 2):
            pk = r.get(f"k_c{cc}_pkr_mv", np.nan)
            ts = r.get(f"k_c{cc}_tsr_ns", 0.0 if pk == pk and pk < S2.EPS * 1e3 else np.nan)
            rr = max(r.get(f"k_c{cc}_rr250_mv", np.nan), r.get(f"k_c{cc}_rr300_mv", np.nan))
            xt = r.get(f"k_c{cc}_rb250_uv", np.nan)
            q = abs(r.get(f"k_c{cc}_qk_fc", 0.0))
            good &= ts <= S2.TS_MAX * 1e9 and rr <= S2.EPS * 1e3 and xt <= S2.LSB / 4 * 1e6 and q >= 50
            wts = max(wts, float(np.nan_to_num(ts, nan=1e9)))
            wxt = max(wxt, float(np.nan_to_num(xt, nan=1e9)))
            krows.append(dict(corner=j[0], temp=j[1], vdd=j[2], rcorner=j[3], case=cc,
                              pkr_mv=round(float(pk), 3), tsr_ns=round(float(ts), 2),
                              rr_mv=round(float(rr), 4), xt_uv=round(float(xt), 3), q_fc=round(float(q), 2)))
        nok += good
    metrics["midref_kick_pass"] = nok
    metrics["midref_kick_total"] = len(kcells)
    metrics["midref_kick_ts_worst_ns"] = round(wts, 2)
    metrics["midref_kick_xt_worst_uv"] = round(wxt, 2)
    checks.append(("PASS" if nok == len(kcells) else "FAIL",
                   f"[{var}] midref kick: {nok}/{len(kcells)} cells PASS, worst return {wts:.1f} ns, worst xtalk {wxt:.1f} uV"))
    with open(os.path.join(outdir(var), "verify_midref_kick.csv"), "w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(krows[0].keys()))
        w.writeheader()
        w.writerows(krows)
    print(f"[{var}] midref DONE: op={len(rows)}/135, hr_f={metrics['midref_hr_f_min_v']:+.3f} V, "
          f"verr={metrics['midref_verr_worst_mv']:+.3f} mV, kick={nok}/5, ts={wts:.1f} ns, xt={wxt:.1f} uV")


# ------------------------------------------------------------------ 9. SENSITIVITY & ATTRIBUTION
def run_sensitivity():
    """Decompose Pre -> PEX deltas step by step (grid snap, drawn S/D, dummies, wiring C, kpex 2.5D)."""
    d = rundir("sens")
    pre_txt = open(PRE_GEN).read()
    pex_txt = open(PEX_GEN).read()
    pex_exp_txt = open(PEX_EXP).read()

    # Build ablation netlists
    # (a) snap_only: pre with 10.730u R and 22.360u MIM
    snap_txt = pre_txt.replace("r_length=10.7324u", "r_length=10.73u").replace("22.3607u", "22.36u")
    # (b) junc_only: PEX MOS + passives only (no XDUM*, no CPEX*)
    junc_lines = [ln for ln in pex_txt.splitlines() if not ln.startswith(("XDUM", "CPEX"))]
    # (c) no_cpex: PEX MOS + passives + XDUM*, no CPEX*
    nocpex_lines = [ln for ln in pex_txt.splitlines() if not ln.startswith("CPEX")]
    # Export versions for startup t90
    snap_exp = bg.netlist(SIZ, "bias_gen_v2x", export=True).replace("10.7324u", "10.73u").replace("22.3607u", "22.36u")
    junc_exp = "\n".join(ln for ln in pex_exp_txt.splitlines() if not ln.startswith(("XDUM", "CPEX"))) + "\n"
    nocpex_exp = "\n".join(ln for ln in pex_exp_txt.splitlines() if not ln.startswith("CPEX")) + "\n"
    # kpex 2.5D export version
    kpex_txt = open(PEX_KPEX).read()
    kpex_exp = kpex_txt.replace(
        ".subckt bias_gen vdd vss icmp0 icmp1 icmp2 icmp3 iramp ivref ivref2",
        ".subckt bias_gen_v2x vdd vss icmp0 icmp1 icmp2 icmp3 iramp ivref ivref2 nb pb su",
    ).replace(".ends bias_gen", ".ends bias_gen_v2x")

    cases = [
        ("pre", PRE_GEN, variant_files("pre")[1]),
        ("snap_only", os.path.join(d, "snap.spice"), os.path.join(d, "snap_exp.spice")),
        ("junc_only", os.path.join(d, "junc.spice"), os.path.join(d, "junc_exp.spice")),
        ("no_cpex", os.path.join(d, "nocpex.spice"), os.path.join(d, "nocpex_exp.spice")),
        ("pex_magic", PEX_GEN, PEX_EXP),
        ("pex_kpex", PEX_KPEX, os.path.join(d, "kpex_exp.spice")),
    ]
    open(cases[1][1], "w").write(snap_txt)
    open(cases[1][2], "w").write(snap_exp)
    open(cases[2][1], "w").write("\n".join(junc_lines) + "\n")
    open(cases[2][2], "w").write(junc_exp)
    open(cases[3][1], "w").write("\n".join(nocpex_lines) + "\n")
    open(cases[3][2], "w").write(nocpex_exp)
    open(cases[5][2], "w").write(kpex_exp)

    cnet = cmp_netlist()
    out_rows = []
    for cname, g_main, g_exp in cases:
        # OP typical
        op_txt = bg.run(rundir("sens", cname, "op"), bg.op_deck(SIZ, ("typical", 27.0), "res_typical", g_main))
        op_r = [r for r in bg.parse_op(op_txt, SIZ) if r["vdd"] == 3.3][0]
        # Startup ramp100n & dead at typical
        su_t = {}
        for sk in ("ramp100n", "dead"):
            st = bg.run(rundir("sens", cname, f"su_{sk}"),
                        V.startup_deck("typical", 27.0, "res_typical", sk, g_exp), timeout=600)
            m = re.search(r"^T90 (\S+)", st, re.M)
            su_t[sk] = float(m.group(1)) * 1e6 if m else float("nan")
        # Noise integrated
        vn = bg.noise_new(rundir("sens", cname, "nz"), g_main) * 1e6
        # Comparator delay typical (4.5 & 40.5 LSB)
        cd = rundir("sens", cname, "cmp")
        open(os.path.join(cd, "dut_dc.spice"), "w").write(
            cnet + "\n" + gen_lines_for(g_main, "res_typical", "vddb", "pbias", mim="typical") + "\n")
        open(os.path.join(cd, "dut_tr.spice"), "w").write(
            cnet + "\n" + gen_lines_for(g_main, "res_typical", "vddb", "pbias", mim=None) + "\n")
        cell = ("typical", 27.0, 3.3)
        subs = CB.cell_subs(cell)
        subs.update(DUT=os.path.join(cd, "dut_dc.spice"), IREF="0", EDGE="fall",
                    XDC="XDC vdc vref doutdc clk vdd 0 nbias pbias comparator")
        vtrip = CB.grab(CB.run_deck(cd, "tb_dc.spice", subs, 300), "vtrip")
        lsb, vrlo = CB.grid(cell, "new")
        dls = []
        for lt, k in (("c4", 4.5), ("plat", 40.5)):
            dd = rundir("sens", cname, "cmp", lt)
            sub2 = CB.cell_subs(cell)
            sub2.update(DUT=os.path.join(cd, "dut_tr.spice"), IREF="0",
                        VIN="%.9g" % (vrlo + k * lsb), VRLO="%.9g" % vrlo, LSB="%.9g" % lsb,
                        TSTOP="%.6g" % (400e-9 + k * CB.TCOUNT + 400e-9), VTRIP="%.6f" % vtrip,
                        EDGE="fall", LVLA="hi90", LVLB="lo10",
                        XDUT="XDUT plate vref dout clk vdd 0 nbias pbias comparator", MISMATCH="", WRDATA="")
            dls.append(CB.grab(CB.run_deck(dd, "tb_tran.spice", sub2, 600), "delay_dyn") * 1e9)
        # Xtalk typical + ss
        xt = run_xtalk_gen(f"sens_{cname}", g_main,
                           corners=[("typical", 27.0, 3.3, "res_typical"), ("ss", 85.0, 3.0, "res_ss")])
        row = dict(
            case=cname,
            icore_ua=round(op_r["icore"] * 1e6, 5),
            icmp_ua=round(op_r["ic"] * 1e6, 5),
            iramp_ua=round(op_r["ir"] * 1e6, 5),
            ivref_ua=round(op_r["iv"] * 1e6, 5),
            t90_100n_us=round(su_t["ramp100n"], 4),
            t90_dead_us=round(su_t["dead"], 4),
            noise_uv=round(vn, 4),
            cmp_delay_ns=round(max(dls), 4),
            xtalk_typ_lsb=xt[0]["shift_lsb"],
            xtalk_ss_lsb=xt[1]["shift_lsb"],
        )
        out_rows.append(row)
        print(f"[sens:{cname:9s}] I_cmp={row['icmp_ua']:.4f} uA, t90(100n)={row['t90_100n_us']:.3f} us, "
              f"t90(dead)={row['t90_dead_us']:.3f} us, nz={row['noise_uv']:.3f} uV, "
              f"cmp={row['cmp_delay_ns']:.3f} ns, xt_typ={row['xtalk_typ_lsb']:+.4f}, xt_ss={row['xtalk_ss_lsb']:+.4f} LSB")

    sdir = os.path.join(DATA, "sens")
    os.makedirs(sdir, exist_ok=True)
    with open(os.path.join(sdir, "sensitivity.csv"), "w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    json.dump(out_rows, open(os.path.join(sdir, "sensitivity.json"), "w"), indent=2)


def main():
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    summary_all = {}
    for var in VARIANTS:
        g_main, g_exp, g_nk = variant_files(var)
        s_path = os.path.join(outdir(var), "summary.json")
        if os.path.exists(s_path):
            prev = json.load(open(s_path))
            metrics = prev.get("metrics", {})
            checks = prev.get("checks", [])
        else:
            metrics, checks = {}, []
        op_info = None
        if "op" in PHASES:
            op_info = run_op(var, g_main, metrics, checks)
        if "opdev" in PHASES:
            run_opdev(var, g_main, metrics, checks)
        if "startup" in PHASES:
            if op_info is None:
                # Reload verify_op.csv if op was run earlier
                op_csv = os.path.join(outdir(var), "verify_op.csv")
                op_rows = []
                for r in csv.DictReader(open(op_csv)):
                    op_rows.append(dict(
                        corner=r["corner"], temp=float(r["temp"]), rcorner=r["rcorner"],
                        vdd=float(r["vdd"]), icore=float(r["icore"]),
                    ))
                op_info = dict(rows=op_rows, margin_min=metrics.get("op_cmp_margin_min", float("nan")))
            run_startup(var, g_exp, g_nk, op_info["rows"], metrics, checks)
        if "mc" in PHASES:
            if op_info is None and "op_cmp_margin_min" in metrics:
                op_info = dict(margin_min=metrics["op_cmp_margin_min"])
            run_mc(var, g_main, op_info, metrics, checks)
        if "noise" in PHASES:
            run_noise(var, g_main, metrics, checks)
        if "cmp" in PHASES:
            run_cmp(var, g_main, metrics, checks)
        if "xtalk" in PHASES:
            run_xtalk(var, g_main, metrics, checks)
        if "xtalk12" in PHASES:
            rows12 = run_xtalk_gen(var, g_main, cmp_var="base")
            w12 = max(abs(r["shift_lsb"]) for r in rows12) if all(np.isfinite(r["shift_lsb"]) for r in rows12) else float("inf")
            metrics["xtalk12_worst_lsb"] = round(w12, 5)
            metrics["xtalk12_rows"] = rows12
            xt12_s = ", ".join(f"{r['corner']}:{r['shift_lsb']:+.4f}" for r in rows12)
            checks.append(("PASS" if w12 <= V.XTALK_MAX_LSB else "FAIL",
                           f"[{var}] xtalk12 (12-dev stress): worst {w12:.4f} LSB <= {V.XTALK_MAX_LSB} LSB ({xt12_s})"))
            with open(os.path.join(outdir(var), "verify_xtalk12.csv"), "w", newline="") as h:
                w = csv.DictWriter(h, fieldnames=list(rows12[0].keys()))
                w.writeheader()
                w.writerows(rows12)
            print(f"[{var}] xtalk12 (12-dev stress) DONE: worst={w12:.4f} LSB | "
                  + " | ".join(f"{r['corner']}:{r['shift_lsb']:+.4f} LSB (dVpb0={r['pb0_delta_max_mv']:+.3f} mV, Vnb_pp={r['nb_pp_active_mv']:.3f} mV)" for r in rows12))
        if "midref" in PHASES:
            run_midref(var, g_main, metrics, checks)

        # Deduplicate check lines if re-running phases
        seen = {}
        for st, msg in checks:
            key = msg.split(":")[0]
            seen[key] = [st, msg]
        checks_dedup = list(seen.values())
        rec = dict(variant=var, metrics=metrics, checks=checks_dedup)
        json.dump(rec, open(s_path, "w"), indent=2)
        summary_all[var] = rec

    if "sens" in PHASES:
        run_sensitivity()

    print("\n=== CHECK SUMMARY ===")
    for var, rec in summary_all.items():
        n_pass = sum(1 for st, _ in rec["checks"] if st == "PASS")
        n_tot = len(rec["checks"])
        print(f"Variant {var}: {n_pass}/{n_tot} PASS")
        for st, msg in rec["checks"]:
            print(f"  {st}: {msg}")


if __name__ == "__main__":
    main()
