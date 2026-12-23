#!/usr/bin/env python3
"""Full Pre-layout vs PEX verification suite for vrlo_ref (reproducing every SLIDES.md check
plus cold-start/kick/dump waveform, per-device OP + dummy-off check, and Pre->PEX ablation).

    ./run_pex.sh
    PHASES="op tran loop ramp noise mc macro wave sens" ./run_pex.sh

Writes all outputs under mixed_signal/analog_layout/vrlo_ref/data/{pre,pex,sens}/
and work decks under mixed_signal/analog_layout/vrlo_ref/build/sim/ without modifying
mixed_signal/vrlo_ref/data/ or block_report/vrlo_ref/SLIDES.md.
"""

import csv
import json
import os
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
MS = os.path.dirname(ANALOG_LAYOUT)
VR_DIR = os.path.join(MS, "vrlo_ref")
MACRO_DIR = os.path.join(VR_DIR, "macro")
RS_DIR = os.path.join(MS, "ramp_simple")

sys.path.insert(0, VR_DIR)
import vr  # noqa: E402

sys.path.insert(0, RS_DIR)
import rs_common as rs  # noqa: E402

BUILD = os.path.join(HERE, "build")
DATA = os.path.join(HERE, "data")
WORK = os.path.join(BUILD, "sim")

# Redirect vr.WORK so all temporary decks stay strictly inside analog_layout/vrlo_ref/build/sim
vr.WORK = WORK

JOBS = int(os.environ.get("JOBS", "16"))
vr.JOBS = JOBS
N_MC = int(os.environ.get("N_MC", "200"))
SEED_BASE = 20261009
PHASES = os.environ.get("PHASES", "op opdev tran loop ramp noise mc macro wave sens").split()
VARIANTS = os.environ.get("VARIANTS", "pre pex").split()

PRE_NET = os.path.join(VR_DIR, "vrlo_ref.spice")
PEX_NET = os.path.join(BUILD, "vrlo_ref_pex.spice")
PEX_KPEX_NET = os.path.join(BUILD, "vrlo_ref_pex_kpex.spice")

SIZ = json.load(open(os.path.join(VR_DIR, "data", "sizing.json")))
IB = SIZ["design"]["IB"] * 1e-6

CELLS = [(c, t, v) for c in vr.CORNERS for t in vr.TEMPS for v in vr.VDD_SET]
SPANS = [
    (("typical", 27, vr.VDD), vr.IBS_SPAN[0], 1.0),
    (("typical", 27, vr.VDD), vr.IBS_SPAN[1], 1.0),
    (("typical", 27, vr.VDD), 1.0, vr.IRS_SPAN[0]),
    (("typical", 27, vr.VDD), 1.0, vr.IRS_SPAN[1]),
]
JOBS_ALL = [(c, 1.0, 1.0) for c in CELLS] + SPANS

TRAPZ = getattr(np, "trapezoid", None) or np.trapz


def pmap(fn, jobs):
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        return list(ex.map(fn, jobs))


def outdir(var: str):
    d = os.path.join(DATA, var)
    os.makedirs(d, exist_ok=True)
    return d


def jtag(j):
    (c, t, v), bs, rs_ = j
    return f"{c}/{t:g} C/{v:g} V" + ("" if (bs, rs_) == (1.0, 1.0) else f"/bias {bs:g}x/iramp {rs_:g}x")


def net_text(var: str) -> str:
    p = PRE_NET if var == "pre" else PEX_NET
    return open(p).read()


# ------------------------------------------------------------------ 1. OP (49 cells)
def run_op(var: str, txt: str, metrics: dict, checks: list):
    temps = sorted({(c, t) for c, t, _ in CELLS})
    jobs = [(c, t, 1.0, 1.0) for c, t in temps] + [("typical", 27, b, r) for (_, b, r) in SPANS]

    def one(j):
        c, t, bs, rs_ = j
        d = vr.rundir(var, f"op_{c}_{t}_{bs:g}_{rs_:g}", dut=txt)
        open(os.path.join(d, "op.spice"), "w").write(vr.fill("tb_op.spice", dict(
            CORNER=c, MIMCORNER=vr.mimc(c), RESCORNER=vr.resc(c), TEMP=t, IB="%.6g" % (IB * bs),
            IRD="%.6g" % (vr.IRAMP_DIODE * rs_), TAG=f"{c} {t} {bs:g} {rs_:g}", RATIO="%.10f" % vr.RATIO)))
        out = vr.ngspice(d, "op.spice")
        return [(m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)),
                 [float(x) for x in m.group(6).split()])
                for m in re.finditer(r"^OP (\S+) (\S+) (\S+) (\S+) (\S+) (.*)$", out, re.M)]

    rows = [r for rr in pmap(one, jobs) for r in rr]
    nom = [r for r in rows if r[2] == 1.0 and r[3] == 1.0]
    span = [r for r in rows if not (r[2] == 1.0 and r[3] == 1.0) and r[4] == vr.VDD]
    use = nom + span
    checks.append(("PASS" if (len(nom) == 45 and len(span) == 4) else "FAIL",
                   f"[{var}] op: {len(nom)} of 45 PVT cells and {len(span)} of 4 span points solved"))
    if not use:
        return

    A = np.array([r[5] for r in use])

    def where(k):
        r = use[k]
        return f"{r[0]}/{r[1]:g} C/{r[4]:g} V" + ("" if (r[2], r[3]) == (1.0, 1.0) else f"/bias {r[2]:g}x/iramp {r[3]:g}x")

    for i, nm in enumerate(("XMT", "XMK", "XM1", "XM2")):
        k = int(np.argmin(A[:, i]))
        metrics[f"op_hr_{nm.lower()}_min_v"] = round(float(A[k, i]), 4)
        checks.append(("PASS" if A[k, i] >= 0 else "FAIL",
                       f"[{var}] op headroom {nm}: worst {A[k, i]:+.3f} V at {where(k)}"))
    k5 = int(np.argmin(A[:, 5]))
    metrics["op_hr_xm5_min_v"] = round(float(A[k5, 5]), 4)
    checks.append(("PASS" if A[k5, 5] >= 0 else "FAIL",
                   f"[{var}] op headroom XM5: worst {A[k5, 5]:+.3f} V at {where(k5)}"))
    ks = int(np.argmin(A[:, 4]))
    metrics["op_hr_xms_min_v"] = round(float(A[ks, 4]), 4)

    ke = int(np.argmax(np.abs(A[:, 6])))
    checks.append(("PASS" if abs(A[ke, 6]) <= vr.VERR_MAX else "FAIL",
                   f"[{var}] op |vrlo - 7/55 AVDD| worst {A[ke, 6]*1e3:+.3f} mV at {where(ke)} (bound {vr.VERR_MAX*1e3:.2f} mV)"))

    typ = [r for r in nom if r[0] == "typical" and r[1] == 27 and r[4] == vr.VDD][0]
    metrics["op_err_typ_mv"] = round(typ[5][6] * 1e3, 4)
    metrics["op_err_min_mv"] = round(float(np.min(A[:, 6])) * 1e3, 4)
    metrics["op_err_max_mv"] = round(float(np.max(A[:, 6])) * 1e3, 4)
    metrics["op_err_worst_mv"] = round(float(abs(A[ke, 6])) * 1e3, 4)
    metrics["op_err_worst_cell"] = where(ke)
    metrics["op_ireg_typ_ua"] = round(typ[5][7] * 1e6, 4)
    metrics["op_power_typ_uw"] = round(typ[5][7] * vr.VDD * 1e6, 3)
    metrics["op_ireg_max_ua"] = round(float(np.max(A[:, 7])) * 1e6, 4)
    metrics["op_vg_typ_v"] = round(typ[5][8], 4)

    op_rows = [dict(corner=r[0], temp=r[1], ibs=r[2], irs=r[3], vdd=r[4],
                    hrt=r[5][0], hrk=r[5][1], hr1=r[5][2], hr2=r[5][3], hrs=r[5][4], hr5=r[5][5],
                    err_mv=r[5][6] * 1e3, ireg_ua=r[5][7] * 1e6, vg_v=r[5][8]) for r in use]
    json.dump(op_rows, open(os.path.join(outdir(var), "verify_op.json"), "w"), indent=1)
    print(f"[{var}] op DONE: typ err={metrics['op_err_typ_mv']:+.3f} mV, worst={metrics['op_err_worst_mv']:.3f} mV, "
          f"P={metrics['op_power_typ_uw']:.2f} uW, hr_XM5={metrics['op_hr_xm5_min_v']:+.3f} V")


# ------------------------------------------------------------------ 2. OPDEV (all 11 MOS + dummies)
def run_opdev(var: str, txt: str, metrics: dict, checks: list):
    devs, dums = [], []
    for ln in txt.splitlines():
        t = ln.split()
        if not t or not t[0].upper().startswith("X"):
            continue
        model = [x for x in t[1:] if "=" not in x][-1]
        if model in ("nfet_03v3", "pfet_03v3"):
            if t[0].upper().startswith("XDUM"):
                dums.append((t[0].lower(), model))
            else:
                devs.append((t[0].lower(), model))

    lets, fields = [], []
    for nm, _ in devs:
        for q in ("id", "gm", "vgs", "vds", "vdsat", "vth"):
            lets.append(f"let {nm}_{q} = @m.xreg.{nm}.m0[{q}]")
            fields.append(f"$&{nm}_{q}")
    d_lets, d_fields = [], []
    for nm, _ in dums:
        d_lets.append(f"let {nm}_id = @m.xreg.{nm}.m0[id]")
        d_fields.append(f"$&{nm}_id")

    d = vr.rundir(var, "opdev", dut=txt)
    deck = f"""* vrlo_ref opdev
.include /foss/pdks/gf180mcuD/libs.tech/ngspice/design.ngspice
.lib /foss/pdks/gf180mcuD/libs.tech/ngspice/sm141064.ngspice typical
.lib /foss/pdks/gf180mcuD/libs.tech/ngspice/sm141064.ngspice res_typical
.lib /foss/pdks/gf180mcuD/libs.tech/ngspice/sm141064.ngspice mimcap_typical
.include /foss/designs/mixed_signal/ramp_gen/data/ramp_simple_params.spice
.include /foss/designs/mixed_signal/ramp_gen/ramp_simple.spice
.include dut.spice
.temp 27
VAVDD avdd 0 3.3
IB avdd ib {IB:.6g}
XREG vrlo ib avdd 0 vrlo_ref
IRD pbias_r 0 {vr.IRAMP_DIODE:.6g}
XRD pbias_r pbias_r avdd avdd pfet_03v3 L=1u W=20u nf=10
XRAMP vramp avdd vrlo pbias_r avdd 0 ramp_simple
.options gmin=1e-15
.control
set num_threads=1
op
{chr(10).join(lets + d_lets)}
let v_vrlo = v(vrlo)
let v_tap = v(xreg.tap)
let v_g = v(xreg.g)
let v_d1 = v(xreg.d1)
let v_ts = v(xreg.ts)
let v_pb = v(xreg.pb)
let v_ib = v(ib)
echo "OPDEV {' '.join(fields)}"
{"echo \"OPDUM " + " ".join(d_fields) + "\"" if d_fields else ""}
echo "OPNOD $&v_vrlo $&v_tap $&v_g $&v_d1 $&v_ts $&v_pb $&v_ib"
quit
.endc
.end
"""
    open(os.path.join(d, "opdev.spice"), "w").write(deck)
    out = vr.ngspice(d, "opdev.spice")
    m1 = re.search(r"^OPDEV (.*)$", out, re.M)
    m2 = re.search(r"^OPNOD (.*)$", out, re.M)
    if not (m1 and m2):
        checks.append(("FAIL", f"[{var}] opdev failed"))
        return
    vals = [float(x) for x in m1.group(1).split()]
    with open(os.path.join(outdir(var), "op_devices.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["dev", "model", "id_ua", "gm_us", "gmid", "vgs_v", "vds_v", "vdsat_v", "vth_v"])
        for k, (nm, mod) in enumerate(devs):
            idv, gm, vgs, vds, vdsat, vth = vals[6 * k:6 * k + 6]
            w.writerow([nm, mod, f"{abs(idv)*1e6:.5f}", f"{abs(gm)*1e6:.4f}",
                        f"{abs(gm)/abs(idv) if idv else 0:.3f}",
                        f"{abs(vgs):.4f}", f"{abs(vds):.4f}", f"{abs(vdsat):.4f}", f"{abs(vth):.4f}"])
    nv = [float(x) for x in m2.group(1).split()]
    for nm, val in zip(("vrlo", "tap", "g", "d1", "ts", "pb", "ib"), nv):
        metrics[f"opdev_v_{nm}_v"] = round(val, 5)
    if dums:
        md = re.search(r"^OPDUM (.*)$", out, re.M)
        dids = [abs(float(x)) for x in md.group(1).split()] if md else [np.nan]
        max_pa = max(dids) * 1e12
        metrics["opdev_dummy_max_id_pa"] = round(max_pa, 6)
        checks.append(("PASS" if max_pa < 1.0 else "FAIL",
                       f"[{var}] opdev dummies off: max |Id| = {max_pa:.4g} pA (< 1 pA)"))
    print(f"[{var}] opdev DONE: v(vrlo)={nv[0]:.5f} V, v(tap)={nv[1]:.5f} V, v(g)={nv[2]:.4f} V"
          + (f", max dummy |Id|={metrics['opdev_dummy_max_id_pa']:.4g} pA" if dums else ""))


# ------------------------------------------------------------------ 3 & 5. TRAN (49) & RAMP (3)
def run_tran(var: str, txt: str, metrics: dict, checks: list, real: bool = False):
    jobs = JOBS_ALL if not real else [
        (("typical", 27, 3.3), 1.0, 1.0),
        (("ss", 0, 3.0), 1.0, 1.0),
        (("ff", 85, 3.6), 1.0, 1.0),
    ]
    name = "ramp" if real else "tran"

    def one(j):
        cell, bs, rs_ = j
        d0 = os.path.join(var, name, "%s_%g_%g_%g_%g" % (cell + (bs, rs_)))
        r = vr.tran_pair(d0, txt, cell, bs, rs_, IB, real_ramp=real)
        return j, r, vr.tran_gates(r, cell[2])

    res = pmap(one, jobs)
    lim = dict(start=vr.EPS, kick=vr.EPS, rec=vr.EPS, rep=vr.EPS, err=vr.VERR_MAX)
    for g in ("start", "kick", "rec", "rep", "err"):
        vals = [(x[2][g][1], x[0]) for x in res]
        nok = sum(1 for x in res if x[2][g][0])
        w = max(vals, key=lambda p: np.nan_to_num(p[0], nan=1e9))
        checks.append(("PASS" if nok == len(res) else "FAIL",
                       f"[{var}] {name} {g}: {nok}/{len(res)} <= {lim[g]*1e3:.3f} mV; "
                       f"worst {w[0]*1e3:.4f} mV ({w[0]/vr.LSB:.4f} LSB) at {jtag(w[1])}"))
        metrics[f"{name}_{g}_worst_mv"] = round(float(w[0]) * 1e3, 5)
        metrics[f"{name}_{g}_worst_cell"] = jtag(w[1])

    kt = max(res, key=lambda x: abs(x[1].get("kick", 0)))
    ki = max(res, key=lambda x: abs(x[1].get("kick_ideal", 0)))
    pk = max(res, key=lambda x: x[1].get("vr_pk", 0))
    metrics[f"{name}_kick_total_worst_lsb"] = round(abs(kt[1].get("kick", np.nan)) / vr.LSB, 5)
    metrics[f"{name}_kick_switch_worst_lsb"] = round(abs(ki[1].get("kick_ideal", np.nan)) / vr.LSB, 5)
    metrics[f"{name}_vr_pk_max_v"] = round(float(pk[1].get("vr_pk", np.nan)), 4)
    metrics[f"{name}_vr_pk_max_cell"] = jtag(pk[0])
    p = [x[1].get("ireg_q", np.nan) * x[0][0][2] * 1e6 for x in res]
    metrics[f"{name}_power_max_uw"] = round(float(np.nanmax(p)), 3)

    typ = [x for x in res if x[0] == (("typical", 27, 3.3), 1.0, 1.0)][0]
    for g in ("start", "kick", "rec", "rep", "err"):
        metrics[f"{name}_typ_{g}_mv"] = round(float(typ[2][g][1]) * 1e3, 5)
    metrics[f"{name}_typ_vp_q_v"] = round(float(typ[1].get("vp_q", np.nan)), 6)
    metrics[f"{name}_typ_vr_pk_v"] = round(float(typ[1].get("vr_pk", np.nan)), 4)
    if real:
        metrics["ramp_typ_vp_td_v"] = round(float(typ[1].get("vp_td", np.nan)), 4)

    rows = [dict(cell=jtag(j), **{k: v[1] for k, v in g.items()},
                 vr_pk=r.get("vr_pk"), vp_q=r.get("vp_q"), vp_td=r.get("vp_td"),
                 ireg_q=r.get("ireg_q"), ireg_r=r.get("ireg_r")) for j, r, g in res]
    json.dump(rows, open(os.path.join(outdir(var), f"verify_{name}.json"), "w"), indent=1, default=float)
    print(f"[{var}] {name} DONE: err={metrics[f'{name}_err_worst_mv']:.3f} mV, "
          f"kick={metrics[f'{name}_kick_worst_mv']:.4f} mV, rec={metrics[f'{name}_rec_worst_mv']:.4f} mV, "
          f"vr_pk={metrics[f'{name}_vr_pk_max_v']:.4f} V")
    return {jtag(j): r for j, r, _ in res}


def run_ramp(var: str, txt: str, forced: dict, metrics: dict, checks: list):
    real = run_tran(var, txt, metrics, checks, real=True)
    for k, r in real.items():
        f = forced.get(k) if forced else None
        if f is None:
            continue
        for g in ("rec", "rep"):
            a = r.get("vp_q2" if g == "rec" else "vp_tr2", np.nan) - r.get("vp_q" if g == "rec" else "vp_tr", np.nan)
            b = f.get("vp_q2" if g == "rec" else "vp_tr2", np.nan) - f.get("vp_q" if g == "rec" else "vp_tr", np.nan)
            checks.append(("PASS" if abs(a - b) <= vr.EPS else "FAIL",
                           f"[{var}] ramp vs forced {g} at {k}: diff {abs(a - b)*1e3:.4f} mV (<= {vr.EPS*1e3:.3f} mV)"))


# ------------------------------------------------------------------ 4. LOOP (49 x 2 states)
def run_loop(var: str, txt: str, metrics: dict, checks: list):
    jobs = [(j, rst) for j in JOBS_ALL for rst in (1, 0)]

    def one(x):
        (cell, bs, rs_), rst = x
        d0 = os.path.join(var, "loop", "%s_%g_%g_%g_%g" % (cell + (bs, rs_)))
        return x, vr.loop(d0, txt, cell, bs, rs_, IB, rst)

    res = pmap(one, jobs)
    rows = []
    for rst, st in ((1, "reset"), (0, "ramp")):
        rr = [(x[0], r) for x, r in res if x[1] == rst]
        pms = [(r.get("pm_deg", np.nan), j) for j, r in rr]
        ugb = [r.get("ugb_hz", np.nan) for _, r in rr]
        w = min(pms, key=lambda p: np.nan_to_num(p[0], nan=-1e9))
        nok = sum(1 for p, _ in pms if np.isfinite(p) and p >= vr.PM_MIN)
        checks.append(("PASS" if nok == len(pms) else "FAIL",
                       f"[{var}] loop {st}: PM >= {vr.PM_MIN:g} deg at {nok}/{len(pms)} cells; "
                       f"worst {w[0]:.2f} deg at {jtag(w[1])}"))
        metrics[f"loop_{st}_pm_min_deg"] = round(float(w[0]), 2)
        metrics[f"loop_{st}_pm_min_cell"] = jtag(w[1])
        metrics[f"loop_{st}_ugb_min_mhz"] = round(float(np.nanmin(ugb)) / 1e6, 3)
        metrics[f"loop_{st}_ugb_max_mhz"] = round(float(np.nanmax(ugb)) / 1e6, 3)
        t = [r for j, r in rr if j == (("typical", 27, 3.3), 1.0, 1.0)][0]
        metrics[f"loop_{st}_typ_pm_deg"] = round(float(t.get("pm_deg", np.nan)), 2)
        metrics[f"loop_{st}_typ_ugb_mhz"] = round(float(t.get("ugb_hz", np.nan)) / 1e6, 3)
        metrics[f"loop_{st}_typ_t0_db"] = round(float(t.get("t0_db", np.nan)), 2)
        rows += [dict(cell=jtag(j), state=st, pm=r.get("pm_deg"), ugb=r.get("ugb_hz"), t0=r.get("t0_db"))
                 for j, r in rr]
    json.dump(rows, open(os.path.join(outdir(var), "verify_loop.json"), "w"), indent=1, default=float)
    print(f"[{var}] loop DONE: reset PM min={metrics['loop_reset_pm_min_deg']:.2f} deg (typ {metrics['loop_reset_typ_pm_deg']:.2f}), "
          f"ramp PM min={metrics['loop_ramp_pm_min_deg']:.2f} deg (typ {metrics['loop_ramp_typ_pm_deg']:.2f})")


# ------------------------------------------------------------------ 6. NOISE & PSR (3 corners)
def read_xy(p):
    try:
        a = np.loadtxt(p)
    except (OSError, ValueError):
        return None
    return a if a.ndim == 2 and a.shape[0] > 3 else None


def integ(f, s2, f1, f2):
    m = (f >= f1) & (f <= f2)
    return float(np.sqrt(TRAPZ(s2[m], f[m])))


def run_noise(var: str, txt: str, metrics: dict, checks: list):
    corners = (("typical", 27, 3.3), ("ss", 85, 3.0), ("ff", 0, 3.6))

    def one(cell):
        c, t, v = cell
        d = vr.rundir(var, f"noise_{c}_{t}_{v:g}", dut=txt)
        open(os.path.join(d, "noise.spice"), "w").write(vr.fill("tb_noise.spice", dict(
            CORNER=c, MIMCORNER=vr.mimc(c), RESCORNER=vr.resc(c), TEMP=t, VDD="%g" % v, IB="%.6g" % IB,
            IRD="%.6g" % vr.IRAMP_DIODE, CEQ="%.4g" % vr.C_EQ)))
        vr.ngspice(d, "noise.spice")
        return cell, d, tuple(read_xy(os.path.join(d, n)) for n in ("nz_vrlo.txt", "nz_vramp.txt", "psr.txt"))

    for (c, t, v), d, (a, b, p) in pmap(one, corners):
        tag_ = f"{c}_{t}_{v:g}".replace(".", "p")
        if a is None or b is None:
            checks.append(("FAIL", f"[{var}] noise {c}/{t}C/{v:g}V: missing spectra"))
            continue
        tot = integ(a[:, 0], a[:, 1] ** 2, 1, 1e9)
        low = integ(a[:, 0], a[:, 1] ** 2, 1, 1e3)
        ramp = integ(b[:, 0], b[:, 1] ** 2, 1, 1e9)
        checks.append(("PASS" if tot / vr.LSB <= vr.NOISE_MAX_LSB else "FAIL",
                       f"[{var}] noise {c}/{t}C/{v:g}V: {tot*1e6:.2f} uV rms = {tot/vr.LSB:.4f} LSB (<= {vr.NOISE_MAX_LSB})"))
        metrics[f"noise_{tag_}_lsb"] = round(tot / vr.LSB, 5)
        metrics[f"noise_{tag_}_uv"] = round(tot * 1e6, 3)
        metrics[f"noise_{tag_}_low1k_uv"] = round(low * 1e6, 3)
        metrics[f"noise_{tag_}_vramp_uv"] = round(ramp * 1e6, 3)
        if p is not None and c == "typical":
            for fq in (10, 1e3, 1e5, 1e6, 1e7):
                metrics[f"psr_typ_{int(fq)}hz"] = round(float(np.interp(fq, p[:, 0], p[:, 1])), 5)
            np.savetxt(os.path.join(outdir(var), "nz_vrlo_typ.csv"), a, delimiter=",", header="freq_hz,v_rthz", comments="")
            np.savetxt(os.path.join(outdir(var), "psr_typ.csv"), p, delimiter=",", header="freq_hz,mag_vv", comments="")
    print(f"[{var}] noise DONE: tt={metrics.get('noise_typical_27_3p3_uv', 0):.2f} uV, "
          f"ss85={metrics.get('noise_ss_85_3_uv', 0):.2f} uV, ff0={metrics.get('noise_ff_0_3p6_uv', 0):.2f} uV, "
          f"PSR(1MHz)={metrics.get('psr_typ_1000000hz', 0):.4f}")


# ------------------------------------------------------------------ 7. MC (200 draws + 0..10 repro)
def run_mc(var: str, txt: str, metrics: dict, checks: list):
    def draws(tag_, ks):
        def one(k):
            d = vr.rundir(var, f"{tag_}_{k}", dut=txt)
            open(os.path.join(d, "mc.spice"), "w").write(vr.fill("tb_mc.spice", dict(
                CORNER="typical", MIMCORNER="typical", RESCORNER="res_typical", TEMP=27, VDD="3.3",
                IB="%.6g" % IB, IRD="%.6g" % vr.IRAMP_DIODE, MM=0 if k == 0 else 1,
                SEED=SEED_BASE + k, K=k, RATIO="%.10f" % vr.RATIO)))
            m = re.search(r"^MC (\S+) (\S+) (\S+)$", vr.ngspice(d, "mc.spice"), re.M)
            return [float(x) for x in m.groups()] if m else None
        return np.array([r for r in pmap(one, ks) if r is not None])

    a = draws("mc1", range(N_MC + 1))
    b = draws("mc2", range(11))
    checks.append(("PASS" if a.shape[0] == N_MC + 1 else "FAIL", f"[{var}] mc: {a.shape[0]-1} of {N_MC} draws solved"))
    same = b.shape[0] == 11 and np.allclose(a[:11], b, atol=1e-9)
    checks.append(("PASS" if same else "FAIL", f"[{var}] mc: draws 0-10 seed reproducibility"))
    if a.shape[0] < 3:
        return
    sig_v = float(np.std(a[1:, 1], ddof=1))
    checks.append(("PASS" if sig_v > 0 else "FAIL", f"[{var}] mc: nonzero mismatch spread"))
    checks.append(("PASS" if sig_v / vr.LSB <= vr.SIGMA_MAX_LSB else "FAIL",
                   f"[{var}] mc: sigma(vrlo) = {sig_v*1e3:.3f} mV = {sig_v/vr.LSB:.4f} LSB (<= {vr.SIGMA_MAX_LSB} LSB)"))
    metrics["mc_n"] = int(a.shape[0] - 1)
    metrics["mc_sigma_mv"] = round(sig_v * 1e3, 4)
    metrics["mc_sigma_lsb"] = round(sig_v / vr.LSB, 4)
    metrics["mc_mean_mv"] = round(float(np.mean(a[1:, 1])) * 1e3, 4)
    metrics["mc_nom_mv"] = round(float(a[0, 1]) * 1e3, 4)
    metrics["mc_vramp_sigma_mv"] = round(float(np.std(a[1:, 2], ddof=1)) * 1e3, 4)
    np.savetxt(os.path.join(outdir(var), "mc_typ.csv"), a, delimiter=",",
               header="k,vrlo_err_v,vramp_err_v", comments="")
    print(f"[{var}] mc DONE: sigma={metrics['mc_sigma_mv']:.3f} mV ({metrics['mc_sigma_lsb']:.4f} LSB), "
          f"mean={metrics['mc_mean_mv']:+.3f} mV, nom={metrics['mc_nom_mv']:+.3f} mV")


# ------------------------------------------------------------------ 8. MACRO (frozen ref_analog_top)
_MACRO_IDEAL_CACHE = {}


def run_macro_one_job(bench: str, kind: str, dut_path: str, tag_dir: str):
    at = os.path.join(MACRO_DIR, "ref_analog_top")
    params_path = os.path.join(at, "tb_params.inc")
    inc = f".include {dut_path}"
    ideal_line = "VVRLO vrlo 0 {VR_LO}"
    real_src = f"IBVRLO avdd ibvrlo PWL(0 0 {{TPWR}} {IB:.6g})\nXVRLO vrlo ibvrlo avdd 0 vrlo_ref"
    kick_meas = "".join(
        f".measure tran ivr_pre{k} AVG i(VVRLO) FROM={{TS{k}+2*TNOV-3n}} TO={{TS{k}+2*TNOV-0.5n}}\n"
        f".measure tran qvr{k} INTEG i(VVRLO) FROM={{TS{k}+2*TNOV}} TO={{TS{k}+2*TNOV+48n}}\n"
        f".measure tran qs1_{k} PARAM='qvr{k}-ivr_pre{k}*48n'\n"
        f".measure tran ceq{k} PARAM='qs1_{k}/(VIN{k}-VR_LO)'\n" for k in range(4))

    if bench == "one":
        t = open(os.path.join(at, "tb_analog_top.spice")).read()
        if kind.endswith("0"):
            t, _ = re.subn(r"^VVIN vin 0 .*$", "VVIN vin 0 {VR_LO+4.5*LSB}", t, flags=re.M)
        if kind.startswith("ideal"):
            t = re.sub(r"^\.end\s*$", kick_meas + ".end", t, flags=re.M)
        else:
            t = t.replace(ideal_line, real_src)
            t = t.replace(f".include {at}/analog_top.spice",
                          f".include {at}/analog_top.spice\n{inc}")
    else:
        t = open(os.path.join(MACRO_DIR, "tb_macro2.spice")).read()
        t = t.replace("@INCLUDE@", inc if kind == "real" else "").replace(
            "@VRLO@", real_src if kind == "real" else ideal_line)

    d = vr.rundir("macro", tag_dir, f"{bench}_{kind}")
    prm = open(params_path).read()
    prm = prm.replace(".param VR_LO=0.5\n", ".param VR_LO=%.6f\n" % (vr.RATIO * vr.VDD))
    prm = prm.replace(".param VR_HI=2.0\n", ".param VR_HI='VR_LO+1.5'\n")
    prm = prm.replace(".param TR='TS3+100n'", ".param TR='TS3+300n'")
    open(os.path.join(d, "tb_params_gap.inc"), "w").write(prm)
    open(os.path.join(d, "tb.spice"), "w").write(t.replace(params_path, "tb_params_gap.inc"))
    log = vr.ngspice(d, "tb.spice", timeout=3600)
    return vr.grab(log)


def ensure_macro_ideal():
    if _MACRO_IDEAL_CACHE:
        return
    jobs = [("one", "ideal"), ("one", "ideal0"), ("two", "ideal")]
    res = pmap(lambda j: (j, run_macro_one_job(j[0], j[1], PRE_NET, "ideal")), jobs)
    _MACRO_IDEAL_CACHE.update(dict(res))


def run_macro(var: str, dut_path: str, metrics: dict, checks: list):
    ensure_macro_ideal()
    jobs = [("one", "real"), ("one", "real0"), ("two", "real")]
    R = dict(pmap(lambda j: (j, run_macro_one_job(j[0], j[1], dut_path, var)), jobs))
    oi, oi0, ti = _MACRO_IDEAL_CACHE[("one", "ideal")], _MACRO_IDEAL_CACHE[("one", "ideal0")], _MACRO_IDEAL_CACHE[("two", "ideal")]
    orl, orl0, tr = R[("one", "real")], R[("one", "real0")], R[("two", "real")]

    # One-record checks
    need = [f"err_d{k}" for k in range(4)] + [f"code{k}" for k in range(4)]
    if all(n in oi and n in orl for n in need):
        de = np.array([orl[f"err_d{k}"] - oi[f"err_d{k}"] for k in range(4)])
        spread = float(de.max() - de.min())
        dc = [int(orl[f"code{k}"] - oi[f"code{k}"]) for k in range(4)]
        checks.append(("PASS" if spread <= 0.05 else "FAIL",
                       f"[{var}] macro pedestal spread {spread:.4f} LSB (<= 0.05), shift {de.mean():+.4f} LSB"))
        checks.append(("PASS" if max(abs(x) for x in dc) <= 1 else "FAIL",
                       f"[{var}] macro codes: ideal {[int(oi[f'code{k}']) for k in range(4)]}, "
                       f"real {[int(orl[f'code{k}']) for k in range(4)]}"))
        metrics["macro_shift_lsb"] = round(float(de.mean()), 5)
        metrics["macro_spread_lsb"] = round(spread, 5)
        for k in range(4):
            metrics[f"macro_code{k}_ideal"] = int(oi[f"code{k}"])
            metrics[f"macro_code{k}_real"] = int(orl[f"code{k}"])
        a = [d_.get("vramp_at_tr", np.nan) for d_ in (orl, orl0, oi, oi0)]
        kick = (a[0] - a[1]) - (a[2] - a[3])
        checks.append(("PASS" if (np.isfinite(kick) and abs(kick) <= vr.EPS) else "FAIL",
                       f"[{var}] macro kick residual {kick*1e3:+.4f} mV = {kick/vr.LSB:+.4f} LSB (<= 0.05 LSB)"))
        metrics["macro_kick_lsb"] = round(float(kick / vr.LSB), 5)
        rb = vr.tran_pair(os.path.join("macro", var, "block_typ"), open(dut_path).read(),
                          ("typical", 27, vr.VDD), ib=IB)
        kb = abs(rb.get("kick", np.nan) - rb.get("kick_ideal", np.nan))
        checks.append(("PASS" if (np.isfinite(kb) and kb >= abs(kick)) else "FAIL",
                       f"[{var}] macro S1 model conservative: block {kb*1e3:.4f} mV >= macro {abs(kick)*1e3:.4f} mV"))
        metrics["macro_block_kick_ratio"] = round(float(kb / max(abs(kick), 1e-12)), 3)
    else:
        checks.append(("FAIL", f"[{var}] macro one-record missing measures"))

    # Two-record check
    need2 = [f"d{r}{k}" for r in "ab" for k in range(4)]
    if all(n in ti and n in tr for n in need2):
        ri = np.array([ti[f"db{k}"] - ti[f"da{k}"] for k in range(4)])
        rr = np.array([tr[f"db{k}"] - tr[f"da{k}"] for k in range(4)])
        diff_max = float(np.max(np.abs(rr - ri)))
        checks.append(("PASS" if diff_max <= 0.05 else "FAIL",
                       f"[{var}] macro two-record repeat diff max {diff_max:.4f} LSB (<= 0.05)"))
        metrics["macro_rep_real_max_lsb"] = round(float(np.max(np.abs(rr))), 5)
        metrics["macro_rep_ideal_max_lsb"] = round(float(np.max(np.abs(ri))), 5)
        metrics["macro_rep_diff_max_lsb"] = round(diff_max, 5)
        metrics["macro_vrlo_pk_v"] = round(float(tr.get("vrlo_pk", np.nan)), 4)
    else:
        checks.append(("FAIL", f"[{var}] macro two-record missing measures"))

    json.dump(dict(one_ideal=oi, one_real=orl, one_ideal0=oi0, one_real0=orl0,
                   two_ideal=ti, two_real=tr),
              open(os.path.join(outdir(var), "macro.json"), "w"), indent=1)
    print(f"[{var}] macro DONE: shift={metrics.get('macro_shift_lsb', 0):+.4f} LSB, "
          f"spread={metrics.get('macro_spread_lsb', 0):.4f} LSB, kick={metrics.get('macro_kick_lsb', 0):+.4f} LSB, "
          f"rep={metrics.get('macro_rep_diff_max_lsb', 0):.4f} LSB")


# ------------------------------------------------------------------ 9. WAVEFORM (ramp_simple nom)
def run_wave(var: str, dut_path: str, metrics: dict, checks: list):
    """Reproduce SLIDES.md Fig. 2 cold-supply + S1 kick + 259-count ramp + dump waveform."""
    tpwr, t0 = 100e-9, 3e-6
    tconn = t0 + 300e-9
    tr = tconn + 300e-9
    te = tr + rs.NCNT * rs.TCOUNT
    trst2 = te + 50e-9
    tstop = trst2 + 1.5e-6
    vdd = rs.VDD
    i_ramp = rs.design_current()
    vr_lo = rs.VR_LO_TAP
    qkick = rs.NCELL * rs.C_EQ_S1 * max(0.0, 2.0 - vr_lo)

    d = vr.rundir(var, "wave_nom")
    L = [
        rs.head("typical", "res_typical", "typical", 27),
        ".options reltol=1e-5 abstol=1e-13 vntol=1e-7 gmin=1e-15",
        ".include " + rs.NETLIST,
        ".include " + dut_path,
        "VDD_SOURCE vdd 0 PWL(0 0 %.4g %.6g %.6g %.6g)" % (tpwr, vdd, tstop, vdd),
        "VRST rst 0 PWL(0 0 %.4g %.6g %.9g %.6g %.9g 0 %.9g 0 %.9g %.6g)"
        % (tpwr, vdd, tr, vdd, tr + 100e-12, trst2, trst2 + 100e-12, vdd),
        "IRAMP vdd vramp_i PWL(0 0 %.4g %.6g)" % (tpwr, i_ramp),
        "VMR vramp_i vramp 0",
        "IBVRLO vdd ibvrlo PWL(0 0 %.4g %.6g)" % (tpwr, rs.I_VRLO),
        "XVRLO vrlo ibvrlo vdd 0 vrlo_ref",
        "XRG vramp rst vrlo 0 ramp_simple",
        "CL vramp 0 %.6g" % (rs.NCELL * rs.C_CELL + 1e-15),
        "IKICK 0 vramp PULSE(0 %.6g %.9g 100p 100p 0.9n 1)" % (qkick / 1e-9, tconn),
        ".tran 0.2n %.9g 0 2n" % tstop,
        ".save v(vramp) v(vrlo) v(rst) i(vmr) i(vdd_source)",
        ".measure tran vrlo_tr FIND v(vrlo) AT=%.9g" % tr,
        ".measure tran vrlo_pk MAX v(vrlo) FROM=%.9g TO=%.9g" % (trst2, tstop),
        ".control", "set num_threads=1", "set wr_singlescale", "set wr_vecnames", "run",
        "wrdata ramp.csv v(vramp) v(vrlo) v(rst) i(vmr)", "quit", ".endc", ".end", "",
    ]
    open(os.path.join(d, "tb.spice"), "w").write("\n".join(L))
    log = vr.ngspice(d, "tb.spice", timeout=600)
    g = vr.grab(log)
    csv_in = os.path.join(d, "ramp.csv")
    if os.path.exists(csv_in):
        shutil.copy2(csv_in, os.path.join(outdir(var), "wave_ramp.csv"))
        json.dump(dict(tconn=tconn, tr=tr, te=te, trst2=trst2, tstop=tstop, vr_lo=vr_lo, vdd=vdd,
                       vrlo_tr=g.get("vrlo_tr"), vrlo_pk=g.get("vrlo_pk")),
                  open(os.path.join(outdir(var), "wave_case.json"), "w"), indent=1)
        metrics["wave_vrlo_tr_v"] = round(float(g.get("vrlo_tr", np.nan)), 6)
        metrics["wave_vrlo_pk_v"] = round(float(g.get("vrlo_pk", np.nan)), 4)
        checks.append(("PASS", f"[{var}] wave_nom: vrlo(TR)={metrics['wave_vrlo_tr_v']:.5f} V, pk={metrics['wave_vrlo_pk_v']:.4f} V"))
        print(f"[{var}] wave DONE: vrlo(TR)={metrics['wave_vrlo_tr_v']:.5f} V, dump peak={metrics['wave_vrlo_pk_v']:.4f} V")
    else:
        checks.append(("FAIL", f"[{var}] wave_nom: no ramp.csv"))


# ------------------------------------------------------------------ 10. SENSITIVITY ABLATION
def build_ablation_netlists():
    """Return 5 netlists isolating each physical step from schematic to PEX + kpex cross-check."""
    pre_txt = open(PRE_NET).read()
    pex_lines = open(PEX_NET).read().splitlines()
    kpex_txt = open(PEX_KPEX_NET).read()

    # drawn_sd: keep PEX header + resistors + XCT + real MOS (drawn S/D) + XCD, strip XDUM* and CPEX*
    sd_lines = [ln for ln in pex_lines if not re.match(r"^(XDUM|CPEX)", ln.strip())]
    # plus_dummies: strip only CPEX*
    dum_lines = [ln for ln in pex_lines if not re.match(r"^CPEX", ln.strip())]

    return [
        ("pre",          pre_txt),
        ("drawn_sd",     "\n".join(sd_lines) + "\n"),
        ("plus_dummies", "\n".join(dum_lines) + "\n"),
        ("pex_magic",    open(PEX_NET).read()),
        ("pex_kpex",     kpex_txt),
    ]


def run_sens():
    """Evaluate 5 ablation stages across typical + key extreme corners."""
    os.makedirs(os.path.join(DATA, "sens"), exist_ok=True)
    stages = build_ablation_netlists()
    test_cells = [
        ("typical", 27, 3.3),
        ("ss", 0, 3.0),
        ("ss", 85, 3.0),
        ("ff", 0, 3.6),
        ("ff", 85, 3.6),
    ]

    def eval_stage(item):
        sname, txt = item
        out = {}
        for cell in test_cells:
            c, t, v = cell
            ctag = f"{c}_{t}_{v:g}".replace(".", "p")
            r_tr = vr.tran_pair(os.path.join("sens", sname, f"tr_{ctag}"), txt, cell, 1.0, 1.0, IB)
            gt = vr.tran_gates(r_tr, v)
            lp_rst = vr.loop(os.path.join("sens", sname, f"lp_{ctag}"), txt, cell, 1.0, 1.0, IB, rst=1)
            lp_rmp = vr.loop(os.path.join("sens", sname, f"lp_{ctag}"), txt, cell, 1.0, 1.0, IB, rst=0)
            row = dict(
                err_mv=round(gt["err"][1] * 1e3, 4),
                kick_mv=round(gt["kick"][1] * 1e3, 5),
                rec_mv=round(gt["rec"][1] * 1e3, 5),
                start_mv=round(gt["start"][1] * 1e3, 5),
                vr_pk_v=round(float(r_tr.get("vr_pk", np.nan)), 4),
                pm_reset_deg=round(float(lp_rst.get("pm_deg", np.nan)), 2),
                ugb_reset_mhz=round(float(lp_rst.get("ugb_hz", np.nan)) / 1e6, 3),
                t0_reset_db=round(float(lp_rst.get("t0_db", np.nan)), 2),
                pm_ramp_deg=round(float(lp_rmp.get("pm_deg", np.nan)), 2),
                ugb_ramp_mhz=round(float(lp_rmp.get("ugb_hz", np.nan)) / 1e6, 3),
            )
            if cell == ("typical", 27, 3.3):
                dn = vr.rundir("sens", sname, "noise_typ", dut=txt)
                open(os.path.join(dn, "noise.spice"), "w").write(vr.fill("tb_noise.spice", dict(
                    CORNER=c, MIMCORNER=vr.mimc(c), RESCORNER=vr.resc(c), TEMP=t, VDD="%g" % v,
                    IB="%.6g" % IB, IRD="%.6g" % vr.IRAMP_DIODE, CEQ="%.4g" % vr.C_EQ)))
                vr.ngspice(dn, "noise.spice")
                a = read_xy(os.path.join(dn, "nz_vrlo.txt"))
                row["noise_uv"] = round(integ(a[:, 0], a[:, 1] ** 2, 1, 1e9) * 1e6, 3) if a is not None else None
            out[ctag] = row
        return sname, out

    results = dict(pmap(eval_stage, stages))
    json.dump(results, open(os.path.join(DATA, "sens", "ablation.json"), "w"), indent=2)
    print("\n=== Sensitivity Ablation (typical 27C 3.3V / worst ss0 3.0V) ===")
    for sname, _ in stages:
        tt = results[sname]["typical_27_3p3"]
        ss0 = results[sname]["ss_0_3"]
        ff85 = results[sname]["ff_85_3p6"]
        print(f"  {sname:13s}: typ err={tt['err_mv']:.3f} mV, PM_rst={tt['pm_reset_deg']:.2f} deg, "
              f"PM_rmp={tt['pm_ramp_deg']:.2f} deg, UGB={tt['ugb_reset_mhz']:.2f} MHz, "
              f"noise={tt['noise_uv']:.2f} uV | ss0 PM_rmp={ss0['pm_ramp_deg']:.2f}, kick={ss0['kick_mv']:.4f} mV "
              f"| ff85 PM_rmp={ff85['pm_ramp_deg']:.2f}")


def main():
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    all_summaries = {}

    for var in VARIANTS:
        print(f"\n==================== VARIANT: {var.upper()} ====================")
        txt = net_text(var)
        dut_path = PRE_NET if var == "pre" else PEX_NET
        metrics, checks = {}, []
        forced = {}
        if "op" in PHASES:
            run_op(var, txt, metrics, checks)
        if "opdev" in PHASES:
            run_opdev(var, txt, metrics, checks)
        if "tran" in PHASES:
            forced = run_tran(var, txt, metrics, checks, real=False)
        if "loop" in PHASES:
            run_loop(var, txt, metrics, checks)
        if "ramp" in PHASES:
            run_ramp(var, txt, forced, metrics, checks)
        if "noise" in PHASES:
            run_noise(var, txt, metrics, checks)
        if "mc" in PHASES:
            run_mc(var, txt, metrics, checks)
        if "macro" in PHASES:
            run_macro(var, dut_path, metrics, checks)
        if "wave" in PHASES:
            run_wave(var, dut_path, metrics, checks)

        n_pass = sum(1 for st, _ in checks if st == "PASS")
        n_fail = sum(1 for st, _ in checks if st == "FAIL")
        summary = dict(variant=var, n_checks=len(checks), n_pass=n_pass, n_fail=n_fail,
                       metrics=metrics, checks=checks)
        json.dump(summary, open(os.path.join(outdir(var), "summary.json"), "w"), indent=2)
        all_summaries[var] = summary
        print(f"==> [{var.upper()}] {n_pass}/{len(checks)} PASS ({n_fail} FAIL)")
        for st, msg in checks:
            print(f"  {st}: {msg}")

    if "sens" in PHASES:
        run_sens()

    total_fail = sum(s["n_fail"] for s in all_summaries.values())
    print(f"\nTOTAL_FAIL = {total_fail}")
    return 1 if total_fail else 0


if __name__ == "__main__":
    sys.exit(main())
