#!/usr/bin/env python3
"""Pre-layout vs Post-layout (PEX) + Full 3-block Co-PEX verification of ramp_simple.

    ./run_pex.sh                    # inside pinned container: python3 sim_pex.py
    PHASES="ramp pvt adc4 copex sens" python3 sim_pex.py

Phases:
  ramp   : 10 standalone ramp cases (nom, level, nokick, n16, n64, kick, islow, ifast, mimss, mimff)
           Pre vs PEX judged by unmodified mixed_signal/ramp_simple/check-ramp.awk + dummy leakage check
  pvt    : 135 PVT cells (5 corners x 3 T x 3 AVDD x 3 MIM) Pre vs PEX
  adc4   : 4-cell frozen v5 macro bench (show, showp, lowp, 32-level coarse, fine, low, 7-dist XT, S1 XC)
           Pre vs PEX against shared ideal-ramp reference
  copex  : Full Co-PEX chain (ic_source_pex + ramp_simple_pex + vrlo_ref_pex) vs Pre-all:
             (a) standalone ramp across MIM typ/ss/ff (proves MIM perimeter-fringe cancellation!)
             (b) 4-cell macro adc4 `src` phase (T0=60 us: showp_s, lowp_s, 32-level coarse, fine, xt24)
                 judged by unmodified check-ramp.awk
  sens   : 6-step progressive physical ablation (Pre -> +Drawn S/D -> +Dummies -> Magic CC -> kpex 2.5D -> Full Co-PEX)
"""

from __future__ import annotations

import concurrent.futures
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
MS = os.path.dirname(ANALOG_LAYOUT)
RS_DIR = os.path.join(MS, "ramp_simple")
WORK = os.path.join(HERE, "work", "sim")
DATA = os.path.join(HERE, "data")
BUILD = os.path.join(HERE, "build")

sys.path.insert(0, RS_DIR)
import rs_common as rs  # noqa: E402

NET_PRE = os.path.join(RS_DIR, "ramp_simple.spice")
NET_PEX = os.path.join(BUILD, "ramp_simple_pex.spice")
NET_KPEX = os.path.join(BUILD, "ramp_simple_pex_kpex.spice")
IC_PRE = os.path.join(MS, "ic_source", "ic_source.spice")
IC_PEX = os.path.join(ANALOG_LAYOUT, "ic_source", "build", "ic_source_pex.spice")
VRLO_PRE = os.path.join(MS, "vrlo_ref", "vrlo_ref.spice")
VRLO_PEX = os.path.join(ANALOG_LAYOUT, "vrlo_ref", "build", "vrlo_ref_pex.spice")
STD_LIB = "/foss/pdk_libs/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/spice/gf180mcu_as_sc_mcu7t3v3.spice"
AT_DIR = os.path.join(RS_DIR, "ref", "analog_top_prev")
CHECK_AWK = os.path.join(RS_DIR, "check-ramp.awk")
SIZING = json.load(open(os.path.join(RS_DIR, "data", "sizing.json")))
SLOPE_DESIGN = float(SIZING["predicted"]["slope_err_design_pct"])
I_BIAS_IC = 3.25e-6

JOBS = int(os.environ.get("JOBS", "16"))
JOBS_MACRO = int(os.environ.get("JOBS_MACRO", "10"))
JOBS_COPEX = int(os.environ.get("JOBS_COPEX", "6"))
PHASES = os.environ.get("PHASES", "ramp pvt adc4 copex sens").split()


# ------------------------------------------------------------------ helpers
def size_lines() -> list[str]:
    """Emit size_* lines from frozen sizing.json so check-ramp.awk has full context."""
    p = SIZING["predicted"]
    return [f"size_{k} = {v:.6g}" for k, v in p.items()]


def run_ng(d: str, deck: str, timeout: int = 1800) -> tuple[int, str]:
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "tb.spice"), "w").write(deck)
    open(os.path.join(d, ".spiceinit"), "w").write("set num_threads=1\n")
    env = dict(os.environ, OMP_NUM_THREADS="1")
    r = subprocess.run(
        ["ngspice", "-b", "tb.spice"], cwd=d, env=env,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=timeout,
    )
    open(os.path.join(d, "out.txt"), "w").write(r.stdout)
    return r.returncode, r.stdout


def parse_meas(txt: str) -> dict[str, float]:
    out = {}
    for line in txt.splitlines():
        m = re.match(r"^\s*([a-z_][a-z_0-9]*)\s*=\s*\+?([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)", line)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def run_check_awk(lines: list[str], out_txt: str) -> tuple[int, int, str]:
    src = os.path.join(os.path.dirname(out_txt), os.path.basename(out_txt) + ".in")
    os.makedirs(os.path.dirname(out_txt), exist_ok=True)
    open(src, "w").write("\n".join(lines) + "\n")
    r = subprocess.run(["awk", "-f", CHECK_AWK, src], text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    open(out_txt, "w").write(r.stdout)
    n_pass = sum(1 for ln in r.stdout.splitlines() if ln.startswith("PASS:"))
    n_fail = sum(1 for ln in r.stdout.splitlines() if ln.startswith("FAIL:"))
    return n_pass, n_fail, r.stdout


# ------------------------------------------------------------------ 1. Standalone ramp runner
def build_ramp_deck(net_ramp: str, kv: dict, net_vrlo: str = VRLO_PRE,
                    net_ic: str | None = None) -> tuple[str, dict]:
    ncell = int(kv.get("NCELL", 4))
    vkick = float(kv.get("VKICK", 2.0))
    vddx = float(kv.get("VDDX", 1.0))
    ki = float(kv.get("I", 1.0))
    vrlo = kv.get("VRLO", "real")
    corner = kv.get("CORNER", "typical")
    rcorner = kv.get("RCORNER", "res_typical")
    mim = kv.get("MIM", "typical")
    temp = float(kv.get("TEMP", 27))
    kick3 = int(kv.get("KICK3", 0))
    vdd = rs.VDD * vddx
    i_ramp = ki * rs.design_current()
    vr_lo = rs.VR_LO_TAP if vrlo == "ideal" else rs.VR_LO_TAP * vddx
    T = rs.TCOUNT
    tpwr = 100e-9
    t0 = 60e-6 if net_ic else 3e-6
    tconn = t0 + 300e-9
    tr = tconn + 300e-9
    te = tr + rs.NCNT * T
    trst2 = te + 50e-9
    tstop = trst2 + 1.5e-6
    qkick = ncell * rs.C_EQ_S1 * max(0.0, vkick - vr_lo)

    L = [rs.head(corner, rcorner, mim, temp)]
    if net_ic:
        L.append(f".include {STD_LIB}")
    L += [
        ".options reltol=1e-5 abstol=1e-13 vntol=1e-7 gmin=1e-15" if not net_ic
        else ".options reltol=1e-4 abstol=1e-13 vntol=1e-7 gmin=1e-15",
        f".include {net_ramp}",
        f"VDD_SOURCE vdd 0 PWL(0 0 {tpwr:.4g} {vdd:.6g} {tstop:.6g} {vdd:.6g})",
        f"VRST rst 0 PWL(0 0 {tpwr:.4g} {vdd:.6g} {tr:.9g} {vdd:.6g} {tr + 100e-12:.9g} 0 "
        f"{trst2:.9g} 0 {trst2 + 100e-12:.9g} {vdd:.6g})",
    ]
    if net_ic:
        L += [
            f".include {net_ic}",
            f"VDVDD dvdd 0 PWL(0 0 {tpwr:.4g} {vdd:.6g} {tstop:.6g} {vdd:.6g})",
            f"VCLK clk 0 PULSE(0 {vdd:.6g} 150n 0.5n 0.5n 24.5n 50n)",
            f"IB_IC ib_ic 0 {I_BIAS_IC:.6g}",
            "XIC vramp_i ib_ic clk vdd 0 dvdd 0 ic_source",
            "VMR vramp_i vramp 0",
        ]
    else:
        L += [
            f"IRAMP vdd vramp_i PWL(0 0 {tpwr:.4g} {i_ramp:.6g})",
            "VMR vramp_i vramp 0",
        ]
    if vrlo == "real":
        L += [
            f".include {net_vrlo}",
            f"IBVRLO vdd ibvrlo PWL(0 0 {tpwr:.4g} {rs.I_VRLO:.6g})",
            "XVRLO vrlo ibvrlo vdd 0 vrlo_ref",
        ]
    else:
        L.append(f"VRLO vrlo 0 {vr_lo:.6f}")
    L += [
        "XRG vramp rst vrlo 0 ramp_simple",
        f"CL vramp 0 {ncell * rs.C_CELL + 1e-15:.6g}",
        f"IKICK 0 vramp PULSE(0 {qkick / 1e-9:.6g} {tconn:.9g} 100p 100p 0.9n 1)",
    ]
    if kick3:
        for j, k in enumerate((100, 150, 200)):
            L.append(f"IK{j} vramp 0 PULSE(0 {rs.Q_KICK / 1e-9:.6g} {tr + k * T:.9g} 100p 100p 0.9n 1)")
    tstep = "1n" if net_ic else "0.2n"
    tmax = "5n" if net_ic else "2n"
    L += [
        f".tran {tstep} {tstop:.9g} 0 {tmax}",
        ".save v(vramp) v(vrlo) v(rst) i(vmr) i(vdd_source)",
        f".measure tran i_src_avg AVG i(vmr) FROM={tr:.9g} TO={te:.9g}",
        f".measure tran i_total AVG i(vdd_source) FROM={tr:.9g} TO={te:.9g}",
        f".measure tran vrlo_tr FIND v(vrlo) AT={tr:.9g}",
        f".measure tran vrlo_pk MAX v(vrlo) FROM={trst2:.9g} TO={tstop:.9g}",
        ".control",
        "set num_threads=1",
        "set wr_singlescale",
        "set wr_vecnames",
        "run",
        "wrdata ramp.csv v(vramp) v(vrlo) v(rst) i(vmr)",
        "quit",
        ".endc",
        ".end",
        "",
    ]
    meta = dict(ncell=ncell, vkick=vkick, vddx=vddx, i_factor=ki, i_ramp=i_ramp, vrlo=vrlo,
                corner=corner, rcorner=rcorner, mim=mim, temp=temp, kick3=kick3,
                vr_lo=vr_lo, vdd=vdd, tconn=tconn, tr=tr, te=te, trst2=trst2,
                tstop=tstop, qkick=qkick, k_lo=rs.K_LO)
    return "\n".join(L), meta


def reduce_ramp_csv(csv_path: str, C: dict, save_res: str | None = None,
                    save_wave: str | None = None) -> dict[str, float]:
    d = np.loadtxt(csv_path, skiprows=1)
    t, vr, vrlo, rst = d[:, 0], d[:, 1], d[:, 2], d[:, 3]
    ir = d[:, 4] if d.shape[1] > 4 else np.zeros_like(t)
    LSB, T = rs.LSB, rs.TCOUNT
    TR, TRST2, TCONN = C["tr"], C["trst2"], C["tconn"]
    K_LO = int(C["k_lo"])

    def at(x, tt):
        return np.interp(tt, t, x)

    k = np.arange(0, rs.NCNT + 1)
    vk = at(vr, TR + k * T)
    lo, hi = K_LO + (0 if K_LO else 4), rs.NVALID
    fit = (k >= lo) & (k <= hi)
    p = np.polyfit(k[fit], vk[fit], 1)
    res = (vk - np.polyval(p, k)) / LSB
    level = float(at(vrlo, TR - 0.5e-9))
    pe = np.polyfit([lo, hi], [vk[lo], vk[hi]], 1)
    ks = (k >= K_LO + 4) & (k <= K_LO + 44)
    ps = np.polyfit(k[ks], vk[ks], 1)
    res_s = (vk - np.polyval(ps, k)) / LSB
    bad = np.where(np.abs(res_s[:K_LO + 45]) > 0.05)[0]

    vref = float(at(vr, TCONN - 2e-9))
    w = (t >= TCONN) & (t <= TR)
    dev = vr[w] - vref
    outside = np.where(np.abs(dev) > 0.05 * LSB)[0]

    vend = float(vr[-1])
    w2 = t >= TRST2
    o2 = np.where(np.abs(vr[w2] - vend) > 0.05 * LSB)[0]

    out = dict(
        slope_err_pct=float((p[0] / T / rs.SLOPE - 1.0) * 100.0),
        slope_dev_pct=float((p[0] / T / rs.SLOPE - 1.0) * 100.0 - SLOPE_DESIGN),
        offset_lsb=float((p[1] - level) / LSB),
        inl_lsb=float(np.max(np.abs(res[fit]))),
        inl_end_lsb=float(np.max(np.abs((vk[fit] - np.polyval(pe, k[fit])) / LSB))),
        inl_ovr_lsb=float(np.max(np.abs(res[hi:rs.NCNT + 1]))),
        start_dev_lsb_0=float(res_s[0]),
        start_dev_lsb_1=float(res_s[1]),
        start_dev_lsb_2=float(res_s[2]),
        start_dev_lsb_4=float(res_s[4]),
        start_settle_k=int(bad.max() + 1) if bad.size else 0,
        ideal_dev_te_lsb=float((vk[hi] - (level + hi * LSB)) / LSB),
        drop_tr_lsb=float((at(vr, TR - 0.5e-9) - level) / LSB),
        vr_te_v=float(vk[hi]),
        vr_255_v=float(vk[rs.NVALID]),
        vr_top_v=float(vk[rs.NCNT]),
        kick_peak_mv=float(dev[np.argmax(np.abs(dev))] * 1e3) if dev.size else 0.0,
        kick_res_tr_mv=float((at(vr, TR - 0.5e-9) - vref) * 1e3),
        kick_settle_ns=float((t[w][outside[-1]] - TCONN) * 1e9) if outside.size else 0.0,
        rec_ns=float((t[w2][o2[-1]] - TRST2) * 1e9) if o2.size else 0.0,
        rec_level_mv=float((vend - at(vrlo, t[-1])) * 1e3),
        vrlo_pk_mv=float((np.max(vrlo[w2]) - level) * 1e3),
    )
    if C.get("kick3"):
        out["kick3_lsb"] = float(np.mean(res[210:220]) - np.mean(res[90:100]))
    if save_res:
        os.makedirs(os.path.dirname(save_res), exist_ok=True)
        np.savetxt(save_res, np.column_stack([k, vk, res]),
                   delimiter=",", header="k,vramp,res_lsb", comments="")
    if save_wave:
        os.makedirs(os.path.dirname(save_wave), exist_ok=True)
        # Keep dense around TCONN..TR+200n and TRST2-50n..TRST2+800n, coarse across ramp
        t_rel = t - TR
        keep = (
            ((t >= TCONN - 50e-9) & (t <= TR + 200e-9))
            | ((t >= TRST2 - 50e-9) & (t <= TRST2 + 800e-9))
        )
        idx = np.where(keep)[0]
        idx_coarse = np.arange(0, len(t), max(1, len(t) // 1200))
        sel = np.unique(np.concatenate([idx[::2], idx_coarse]))
        np.savetxt(save_wave, np.column_stack([t_rel[sel] * 1e6, vr[sel], vrlo[sel], rst[sel], ir[sel] * 1e6]),
                   delimiter=",", header="t_rel_us,vramp_v,vrlo_v,rst_v,iramp_ua", comments="")
    return out


def run_one_ramp(args):
    tag, d, net_ramp, kv, net_vrlo, net_ic, save_res, save_wave = args
    deck, meta = build_ramp_deck(net_ramp, kv, net_vrlo=net_vrlo, net_ic=net_ic)
    rc, stdout = run_ng(d, deck)
    csv_p = os.path.join(d, "ramp.csv")
    if rc != 0 or not os.path.exists(csv_p):
        return tag, None, f"ngspice rc={rc}"
    m = parse_meas(stdout)
    r = reduce_ramp_csv(csv_p, meta, save_res=save_res, save_wave=save_wave)
    r.update({k: v for k, v in m.items() if k not in r})
    # Remove large ramp.csv to save disk
    try:
        os.remove(csv_p)
    except OSError:
        pass
    return tag, r, None


# ------------------------------------------------------------------ 2. Phase RAMP + Dummy Leakage
RAMP_CASES = [
    ("nom", {}),
    ("level", {"VRLO": "ideal"}),
    ("nokick", {"VKICK": "0"}),
    ("n16", {"NCELL": "16"}),
    ("n64", {"NCELL": "64"}),
    ("kick", {"KICK3": "1", "VRLO": "ideal"}),
    ("islow", {"I": "0.98", "VRLO": "ideal"}),
    ("ifast", {"I": "1.10", "VRLO": "ideal"}),
    ("mimss", {"MIM": "ss", "VRLO": "ideal"}),
    ("mimff", {"MIM": "ff", "VRLO": "ideal"}),
]


def run_dummy_leakage() -> dict:
    """Measure hard-off dummy leakage I(XDUM0) & I(XDUM1) at 27 C typ and 85 C ff across vramp=0.42..2.16 V."""
    res = {}
    for label, corner, temp in (("typ_27c", "typical", 27.0), ("ff_85c", "ff", 85.0)):
        d = os.path.join(WORK, "dum_leak", label)
        deck = "\n".join([
            rs.head(corner, "res_typical", "typical", temp),
            ".options gmin=1e-15",
            f".include {NET_PEX}",
            "VVR vramp 0 2.16",
            "VRST rst 0 0",
            "VVRLO vrlo 0 0.42",
            "XRG vramp rst vrlo 0 ramp_simple",
            ".op",
            ".control",
            "set num_threads=1",
            "op",
            "let id0 = abs(@m.xrg.xdum0.m0[id])",
            "let id1 = abs(@m.xrg.xdum1.m0[id])",
            "let idrst = abs(@m.xrg.xrst.m0[id])",
            "print id0 id1 idrst",
            "quit",
            ".endc",
            ".end",
            "",
        ])
        _rc, txt = run_ng(d, deck)
        m = parse_meas(txt)
        res[label] = {
            "xdum0_pa": round(m.get("id0", 0.0) * 1e12, 6),
            "xdum1_pa": round(m.get("id1", 0.0) * 1e12, 6),
            "xrst_off_pa": round(m.get("idrst", 0.0) * 1e12, 6),
        }
    return res


def phase_ramp():
    t0 = time.time()
    out = {}
    for mode, net_ramp, net_vrlo in (("pre", NET_PRE, VRLO_PRE), ("pex", NET_PEX, VRLO_PRE)):
        tasks = []
        for tag, kv in RAMP_CASES:
            d = os.path.join(WORK, f"ramp_{mode}", tag)
            s_res = os.path.join(DATA, mode, "ramp", f"{tag}_residual.csv") if tag in ("nom", "level") else None
            s_wav = os.path.join(DATA, mode, "ramp", f"{tag}_wave.csv") if tag in ("nom", "level") else None
            tasks.append((tag, d, net_ramp, kv, net_vrlo, None, s_res, s_wav))
        results = {}
        with concurrent.futures.ProcessPoolExecutor(max_workers=JOBS) as ex:
            for tag, r, err in ex.map(run_one_ramp, tasks):
                if err:
                    raise SystemExit(f"ramp {mode}/{tag} failed: {err}")
                results[tag] = r

        lines = size_lines()
        for tag, _ in RAMP_CASES:
            for k, v in results[tag].items():
                lines.append(f"{tag}_{k} = {v:.6g}")
        chk_path = os.path.join(DATA, mode, "ramp_check.txt")
        n_pass, n_fail, chk_txt = run_check_awk(lines, chk_path)
        os.makedirs(os.path.join(DATA, mode), exist_ok=True)
        json.dump(results, open(os.path.join(DATA, mode, "ramp_results.json"), "w"), indent=2)
        out[mode] = dict(results=results, n_pass=n_pass, n_fail=n_fail)
        print(f"[ramp/{mode}] {n_pass} PASS, {n_fail} FAIL ({time.time() - t0:.1f}s) | "
              f"level slope={results['level']['slope_err_pct']:+.3f}% (dev={results['level']['slope_dev_pct']:+.3f}%), "
              f"INL={results['level']['inl_end_lsb']:.4f} LSB, drop_TR={results['nom']['drop_tr_lsb']:.4f} LSB, "
              f"vr255={results['level']['vr_255_v']:.4f} V, islow_vr255={results['islow']['vr_255_v']:.4f} V")
        for ln in chk_txt.splitlines():
            if ln.startswith("FAIL:"):
                print(f"   {ln}")

    dum = run_dummy_leakage()
    json.dump(dum, open(os.path.join(DATA, "dummy_leakage.json"), "w"), indent=2)
    print(f"[dummy_leakage] typ_27C={dum['typ_27c']} | ff_85C={dum['ff_85c']}")
    return out


# ------------------------------------------------------------------ 3. Phase PVT (135 cells)
PVT_GATES = {
    "slope_dev_pct": ("abs", 0.5),
    "inl_end_lsb": ("le", 0.2),
    "drop_tr_lsb": ("abs", 0.5),
    "start_settle_k": ("le", rs.K_LO),
    "vr_255_v": ("ge", rs.V_NEED),
}


def phase_pvt():
    t0 = time.time()
    out = {}
    for mode, net_ramp in (("pre", NET_PRE), ("pex", NET_PEX)):
        tasks = []
        for c in rs.CORNERS:
            for t in rs.TEMPS:
                for v in rs.VDDS:
                    for m in rs.MIMS:
                        tag = f"pvt_{c}_{t:g}c_{str(v).replace('.', 'p')}v_{m}"
                        kv = dict(CORNER=c, TEMP=f"{t:g}", VDDX=f"{v / 3.3:.6f}", MIM=m, VRLO="ideal")
                        d = os.path.join(WORK, f"pvt_{mode}", tag)
                        tasks.append((tag, d, net_ramp, kv, VRLO_PRE, None, None, None))
        results = {}
        with concurrent.futures.ProcessPoolExecutor(max_workers=JOBS) as ex:
            for tag, r, err in ex.map(run_one_ramp, tasks):
                if err:
                    raise SystemExit(f"pvt {mode}/{tag} failed: {err}")
                results[tag] = r

        rows = []
        worst = {}
        npass_all, npass_nonslope, ntyp = 0, 0, 0
        mimslope = {"ss": [], "ff": []}
        typ_slopes = []
        for tag, r in sorted(results.items()):
            mim = tag.split("_")[-1]
            if mim in mimslope:
                mimslope[mim].append(r["slope_err_pct"])
                rows.append([tag, r["slope_err_pct"], r["slope_dev_pct"], r["inl_end_lsb"],
                             r["drop_tr_lsb"], r["start_settle_k"], r["vr_255_v"], f"mim_{mim}"])
                continue
            ntyp += 1
            typ_slopes.append(r["slope_err_pct"])
            ok_all = True
            ok_ns = True
            for key, (kind, lim) in PVT_GATES.items():
                x = r[key]
                good = {"abs": abs(x) <= lim, "le": x <= lim, "ge": x >= lim}[kind]
                ok_all = ok_all and good
                if key != "slope_dev_pct":
                    ok_ns = ok_ns and good
                w = worst.setdefault(key, (x, tag))
                if {"abs": abs(x) > abs(w[0]), "le": x > w[0], "ge": x < w[0]}[kind]:
                    worst[key] = (x, tag)
            npass_all += int(ok_all)
            npass_nonslope += int(ok_ns)
            rows.append([tag, r["slope_err_pct"], r["slope_dev_pct"], r["inl_end_lsb"],
                         r["drop_tr_lsb"], r["start_settle_k"], r["vr_255_v"], int(ok_all)])

        os.makedirs(os.path.join(DATA, mode), exist_ok=True)
        with open(os.path.join(DATA, mode, "pvt.csv"), "w", newline="") as fo:
            w = csv.writer(fo)
            w.writerow(["cell", "slope_err_pct", "slope_dev_pct", "inl_end_lsb",
                        "drop_tr_lsb", "start_settle_k", "vr_255_v", "pass"])
            w.writerows(rows)
        summary = dict(
            cells_typ=ntyp,
            pass_all=npass_all,
            pass_non_slope=npass_nonslope,
            typ_slope_min_pct=round(min(typ_slopes), 4),
            typ_slope_max_pct=round(max(typ_slopes), 4),
            worst={k: dict(val=round(v[0], 5), cell=v[1]) for k, v in worst.items()},
            mim_ss_slope_range=[round(min(mimslope["ss"]), 4), round(max(mimslope["ss"]), 4)],
            mim_ff_slope_range=[round(min(mimslope["ff"]), 4), round(max(mimslope["ff"]), 4)],
        )
        json.dump(summary, open(os.path.join(DATA, mode, "pvt_summary.json"), "w"), indent=2)
        out[mode] = summary
        print(f"[pvt/{mode}] {npass_all}/{ntyp} all-gates ({npass_nonslope}/{ntyp} non-slope) "
              f"({time.time() - t0:.1f}s) | slope={summary['typ_slope_min_pct']:+.3f}..{summary['typ_slope_max_pct']:+.3f}%, "
              f"worst INL={worst['inl_end_lsb'][0]:.4f} LSB, worst drop={worst['drop_tr_lsb'][0]:.4f} LSB, "
              f"worst vr255={worst['vr_255_v'][0]:.4f} V")
    return out


# ------------------------------------------------------------------ 4. 4-Cell Macro Bench (adc4 & copex src)
XRAMP_LINE = "XRAMP vramp ramp_rst vrlo pbias_r avdd_ramp avss ramp_simple_d"
XVRLO_LINE = "XVRLO vrlo ivrlo avdd_vrlo avss vrlo_ref"


def gen_adc4_case(d: str, kv: dict, net_ramp: str, net_ic: str | None = None):
    real = int(kv.get("REAL", 1))
    level = kv.get("LEVEL", "real")
    ki = float(kv.get("I", 1.0))
    src = kv.get("SRC", "ideal")
    net = open(os.path.join(AT_DIR, "analog_top.spice")).read()
    diode = "XRDI pbias_r pbias_r avdd_ramp avdd_ramp pfet_03v3 L=1u W=20u nf=10 m=1"
    if real and src == "ic":
        new = "XRAMP vramp ramp_rst vrlo avss ramp_simple\nXIC vramp pbias_r cnt_clk avdd_ramp avss dvdd dvss ic_source"
    elif real:
        new = (f"XRAMP vramp ramp_rst vrlo avss ramp_simple\n"
               f"IRAMP avdd_ramp vramp PWL(0 0 {{TPWR}} {ki * rs.design_current():.6g})\n{diode}")
    else:
        new = "VRAMPI vramp avss PWL(0 {VR_LO} {TR} {VR_LO} {TSTOP} {VR_LO+SLOPE*(TSTOP-TR)})\n" + diode
    net = net.replace(XRAMP_LINE, new)
    if level == "ideal":
        net = net.replace(
            XVRLO_LINE,
            "VVRLO vrlo avss {VR_LO}\n"
            "XRDV ivrlo lvr avdd_vrlo avdd_vrlo pfet_03v3 L=0.5u W=4u nf=1 m=1\n"
            "XLVR lvr lvr avss avss nfet_03v3 L=0.34u W=0.5u nf=1 m=1",
        )
    os.makedirs(d, exist_ok=True)
    inc = f".include {net_ramp}\n" + (f".include {net_ic}\n" if (src == "ic" and net_ic) else "")
    open(os.path.join(d, "analog_top_case.spice"), "w").write(inc + net)

    par = open(os.path.join(AT_DIR, "tb_params.inc")).read()
    for k in range(4):
        par, n = re.subn(rf"^\.param POS{k}=.*$", f".param POS{k}={kv[f'POS{k}']}", par, flags=re.M)
        assert n == 1
    if level == "ideal":
        par, n = re.subn(r"^\.param VR_LO=.*$", f".param VR_LO={rs.VR_LO_TAP:.6f}", par, flags=re.M)
        assert n == 1
    par, n = re.subn(r"^\.param VR_HI=.*$", f".param VR_HI='VR_LO+{256 * rs.LSB:.9g}'", par, flags=re.M)
    assert n == 1
    par, n = re.subn(r"^\.param TOVR=.*$", f".param TOVR='{rs.NCNT - 256}*TCOUNT'", par, flags=re.M)
    assert n == 1
    if src == "ic" or kv.get("T0"):
        par, n = re.subn(r"^\.param T0=.*$", f".param T0={kv.get('T0', '60u')}", par, flags=re.M)
        assert n == 1
    open(os.path.join(d, "tb_params_case.inc"), "w").write(par)

    tb = open(os.path.join(AT_DIR, "tb_analog_top.spice")).read()
    tb = tb.replace(f".include {AT_DIR}/analog_top.spice", ".include analog_top_case.spice")
    tb = tb.replace(f".include {AT_DIR}/tb_params.inc", ".include tb_params_case.inc")
    open(os.path.join(d, "tb.spice"), "w").write(tb)
    open(os.path.join(d, ".spiceinit"), "w").write("set num_threads=1\n")


def ramp_from_wave(d: str, m: dict) -> dict:
    p = os.path.join(d, "wave.csv")
    if not os.path.exists(p):
        return {}
    with open(p) as f:
        hdr = f.readline().split()
    col = [i for i, h in enumerate(hdr) if h.lower() in ("v(xdut.vramp)", "xdut.vramp")]
    if not col:
        return {}
    w = np.loadtxt(p, skiprows=1, usecols=(0, col[0]))
    TR, T, LSB, VRL = m["p_tr"], m["p_tcount"], m["p_lsb"], m["p_vr_lo"]
    k = np.arange(0, rs.NCNT + 1)
    vk = np.interp(TR + k * T, w[:, 0], w[:, 1])
    klo = 0 if abs(VRL - 0.5) < 1e-3 else rs.K_LO
    fit = (k >= klo + (4 if klo == 0 else 0)) & (k <= rs.NVALID)
    pl = np.polyfit(k[fit], vk[fit], 1)
    res = (vk - np.polyval(pl, k)) / LSB
    pe = np.polyfit([k[fit][0], k[fit][-1]], [vk[fit][0], vk[fit][-1]], 1)
    return {
        "ramp_slope_err_pct": float((pl[0] / T / rs.SLOPE - 1) * 100),
        "ramp_inl_bf_lsb": float(np.max(np.abs(res[fit]))),
        "ramp_inl_ep_lsb": float(np.max(np.abs((vk[fit] - np.polyval(pe, k[fit])) / LSB))),
        "ramp_start_lsb": float((vk[0] - VRL) / LSB),
    }


def run_one_adc4(args):
    tag, d, kv, net_ramp, net_ic, keep_wave = args
    gen_adc4_case(d, kv, net_ramp, net_ic=net_ic)
    env = dict(os.environ, OMP_NUM_THREADS="1")
    r = subprocess.run(
        ["ngspice", "-b", "tb.spice"], cwd=d, env=env,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=1800,
    )
    open(os.path.join(d, "out.txt"), "w").write(r.stdout)
    m = parse_meas(r.stdout)
    if keep_wave:
        m.update(ramp_from_wave(d, m))
    else:
        wp = os.path.join(d, "wave.csv")
        if os.path.exists(wp):
            try:
                os.remove(wp)
            except OSError:
                pass
    ok = all(f"code{k}" in m and f"err_d{k}" in m for k in range(4))
    return tag, m if ok else None


def build_adc4_case_list(include_ideal: bool = True) -> list[tuple[str, str, dict]]:
    cases = []
    p_showp = {f"POS{i}": f"{(v - rs.VR_LO_TAP) / rs.LSB:.4f}"
               for i, v in enumerate((0.5 + 0.5 * rs.LSB, 1.0, 1.5, 2.0 - 0.5 * rs.LSB))}
    cases.append(("show", "show_r", dict(REAL="1", LEVEL="real", POS0="16.5", POS1="80.5", POS2="160.5", POS3="240.5")))
    cases.append(("showp", "showp_r", dict(REAL="1", LEVEL="ideal", **p_showp)))
    cases.append(("lowp", "lowp_r", dict(REAL="1", LEVEL="ideal", POS0="0.5", POS1="1.5", POS2="2.5", POS3="4.5")))
    if include_ideal:
        cases.append(("show", "show_i", dict(REAL="0", LEVEL="real", POS0="16.5", POS1="80.5", POS2="160.5", POS3="240.5")))
        cases.append(("showp", "showp_i", dict(REAL="0", LEVEL="ideal", **p_showp)))
        cases.append(("lowp", "lowp_i", dict(REAL="0", LEVEL="ideal", POS0="0.5", POS1="1.5", POS2="2.5", POS3="4.5")))
    for r in range(8):
        p = dict(POS0=f"{4 + 8 * r}.5", POS1=f"{68 + 8 * r}.5", POS2=f"{132 + 8 * r}.5", POS3=f"{196 + 8 * r}.5")
        cases.append(("coarse", f"c{r}_r", dict(REAL="1", LEVEL="real", **p)))
        if include_ideal:
            cases.append(("coarse", f"c{r}_i", dict(REAL="0", LEVEL="real", **p)))
    cases.append(("fine", "fine_r", dict(REAL="1", LEVEL="real", POS0="127.125", POS1="127.375", POS2="127.625", POS3="127.875")))
    cases.append(("low", "low_r", dict(REAL="1", LEVEL="real", POS0="1.5", POS1="2.5", POS2="3.5", POS3="5.5")))
    if include_ideal:
        cases.append(("fine", "fine_i", dict(REAL="0", LEVEL="real", POS0="127.125", POS1="127.375", POS2="127.625", POS3="127.875")))
        cases.append(("low", "low_i", dict(REAL="0", LEVEL="real", POS0="1.5", POS1="2.5", POS2="3.5", POS3="5.5")))
    for dd in (0.25, 1, 4, 16, 24, 32, 64):
        dn = f"{128.5 - dd:g}"
        up = f"{128.5 + dd:g}"
        t = str(dd).replace(".", "p")
        cases.append(("xt", f"xtm{t}_r", dict(REAL="1", LEVEL="real", POS0="128.5", POS1=dn, POS2=dn, POS3=dn)))
        cases.append(("xt", f"xtp{t}_r", dict(REAL="1", LEVEL="real", POS0="128.5", POS1=up, POS2=up, POS3=up)))
        if include_ideal:
            cases.append(("xt", f"xtm{t}_i", dict(REAL="0", LEVEL="real", POS0="128.5", POS1=dn, POS2=dn, POS3=dn)))
            cases.append(("xt", f"xtp{t}_i", dict(REAL="0", LEVEL="real", POS0="128.5", POS1=up, POS2=up, POS3=up)))
    cases.append(("xc", "x0_r", dict(REAL="1", LEVEL="real", POS0="5.5", POS1="20.5", POS2="0.5", POS3="0.5")))
    cases.append(("xc", "x1_r", dict(REAL="1", LEVEL="real", POS0="5.5", POS1="20.5", POS2="254.5", POS3="254.5")))
    return cases


def reduce_adc4_results(cases: list, R: dict, mode_dir: str, is_src: bool = False) -> tuple[dict, list[str]]:
    kv_by_tag = {tag: kv for _, tag, kv in cases}
    lines = size_lines()
    missing = sum(1 for _, tag, _ in cases if tag not in R or R[tag] is None)
    if is_src:
        lines += [f"src_cases = {len(cases)}", f"src_missing = {missing}"]
    else:
        lines += [f"adc4_cases = {len(cases)}", f"adc4_missing = {missing}"]

    def pos(tag):
        return [float(kv_by_tag[tag][f"POS{k}"]) for k in range(4)]

    def err(tag):
        return [R[tag][f"err_d{k}"] for k in range(4)]

    def codes(tag):
        return [int(R[tag][f"code{k}"]) for k in range(4)]

    summary = dict(cases=len(cases), missing=missing)
    for tag in ("show_r", "show_i", "showp_r", "showp_i", "lowp_r", "lowp_i", "showp_s", "lowp_s"):
        if tag in R and R[tag]:
            c4 = codes(tag)
            lines.append(f"adc4_{tag}_codes = {c4[0]} {c4[1]} {c4[2]} {c4[3]}")
            for k in range(4):
                lines.append(f"adc4_{tag}_code{k} = {c4[k]}")
                lines.append(f"adc4_{tag}_err_d{k}_lsb = {err(tag)[k]:.4f}")
            for key in ("ramp_slope_err_pct", "ramp_inl_bf_lsb", "ramp_inl_ep_lsb", "ramp_start_lsb", "vramp_vrlo_tr"):
                if key in R[tag]:
                    lines.append(f"adc4_{tag}_{key} = {R[tag][key]:.6g}")
            summary[tag] = dict(codes=c4, err_lsb=[round(x, 4) for x in err(tag)],
                                **{k: round(R[tag][k], 5) for k in ("ramp_slope_err_pct", "ramp_inl_ep_lsb") if k in R[tag]})

    os.makedirs(mode_dir, exist_ok=True)
    if not is_src:
        lv = []
        for r in range(8):
            tr, ti = f"c{r}_r", f"c{r}_i"
            if tr in R and ti in R and R[tr] and R[ti]:
                for k in range(4):
                    lv.append((pos(tr)[k], err(tr)[k], err(ti)[k], codes(tr)[k], codes(ti)[k]))
        lv.sort()
        P = np.array([x[0] for x in lv])
        er = np.array([x[1] for x in lv])
        ei = np.array([x[2] for x in lv])
        cr = np.array([x[3] for x in lv])
        dlt = er - ei
        pl = np.polyfit(P, dlt, 1)
        resid = dlt - np.polyval(pl, P)
        mono = int(np.all(np.diff(cr) >= 0))
        lines += [
            f"adc4_coarse_levels = {len(lv)}",
            f"adc4_coarse_real_err_spread_lsb = {er.max() - er.min():.4f}",
            f"adc4_coarse_ideal_err_spread_lsb = {ei.max() - ei.min():.4f}",
            f"adc4_coarse_real_monotonic = {mono}",
            f"adc4_ramp_gain_err_pct = {pl[0] * 100:.4f}",
            f"adc4_ramp_offset_lsb = {pl[1]:.4f}",
            f"adc4_ramp_inl_lsb = {np.max(np.abs(resid)):.4f}",
        ]
        summary.update(
            coarse_monotonic=mono,
            ramp_gain_err_pct=round(float(pl[0] * 100), 4),
            ramp_offset_lsb=round(float(pl[1]), 4),
            ramp_inl_lsb=round(float(np.max(np.abs(resid))), 4),
            coarse_real_spread_lsb=round(float(er.max() - er.min()), 4),
            coarse_ideal_spread_lsb=round(float(ei.max() - ei.min()), 4),
        )
        with open(os.path.join(mode_dir, "adc4_levels.csv"), "w", newline="") as fo:
            w = csv.writer(fo)
            w.writerow(["pos", "err_real_lsb", "err_ideal_lsb", "code_real", "code_ideal",
                        "ramp_delta_lsb", "ramp_resid_lsb"])
            for x, dd, rr in zip(lv, dlt, resid):
                w.writerow([f"{x[0]:.4f}", f"{x[1]:.6f}", f"{x[2]:.6f}", x[3], x[4], f"{dd:.6f}", f"{rr:.6f}"])

        xt_rows = []
        for dd in (0.25, 1, 4, 16, 24, 32, 64):
            dtag = str(dd).replace(".", "p")
            xtr = (err(f"xtm{dtag}_r")[0] - err(f"xtp{dtag}_r")[0]) - (err(f"xtm{dtag}_i")[0] - err(f"xtp{dtag}_i")[0])
            xti = err(f"xtm{dtag}_i")[0] - err(f"xtp{dtag}_i")[0]
            lines.append(f"adc4_xtr_d{dtag}_lsb = {xtr:.4f}")
            lines.append(f"adc4_xti_d{dtag}_lsb = {xti:.4f}")
            xt_rows.append((dd, dtag, xtr, xti))
        with open(os.path.join(mode_dir, "adc4_xt.csv"), "w", newline="") as fo:
            w = csv.writer(fo)
            w.writerow(["dist_lsb", "xtr_ramp_share_lsb", "xti_ideal_ramp_lsb"])
            for dd, _dt, xtr, xti in xt_rows:
                w.writerow([f"{dd:g}", f"{xtr:.6f}", f"{xti:.6f}"])
        summary["xt_ramp_share_lsb"] = {dt: round(xtr, 4) for _, dt, xtr, _ in xt_rows}
        summary["xt_ideal_lsb"] = {dt: round(xti, 4) for _, dt, _, xti in xt_rows}

        xc20 = err("x1_r")[1] - err("x0_r")[1]
        xc5 = err("x1_r")[0] - err("x0_r")[0]
        lines += [f"adc4_xc_v20_lsb = {xc20:.4f}", f"adc4_xc_v5_lsb = {xc5:.4f}"]
        summary["xc_v20_lsb"] = round(xc20, 4)
        summary["xc_v5_lsb"] = round(xc5, 4)
    else:
        ls = []
        for r in range(8):
            ts, ti = f"c{r}_s", f"c{r}_pi"
            if ts in R and ti in R and R[ts] and R[ti]:
                for k in range(4):
                    ls.append((pos(ts)[k], err(ts)[k], err(ti)[k], codes(ts)[k], codes(ti)[k]))
        ls.sort()
        P = np.array([x[0] for x in ls])
        er = np.array([x[1] for x in ls])
        ei = np.array([x[2] for x in ls])
        cs = np.array([x[3] for x in ls])
        dlt = er - ei
        pl = np.polyfit(P, dlt, 1)
        resid = dlt - np.polyval(pl, P)
        mono = int(np.all(np.diff(cs) >= 0))
        lines += [
            f"adc4_src_levels = {len(ls)}",
            f"adc4_src_monotonic = {mono}",
            f"adc4_src_gain_err_pct = {pl[0] * 100:.4f}",
            f"adc4_src_offset_lsb = {pl[1]:.4f}",
            f"adc4_src_inl_lsb = {np.max(np.abs(resid)):.4f}",
        ]
        summary.update(
            src_monotonic=mono,
            src_gain_err_pct=round(float(pl[0] * 100), 4),
            src_offset_lsb=round(float(pl[1]), 4),
            src_inl_lsb=round(float(np.max(np.abs(resid))), 4),
        )
        with open(os.path.join(mode_dir, "src_levels.csv"), "w", newline="") as fo:
            w = csv.writer(fo)
            w.writerow(["pos", "err_src_lsb", "err_ideal_lsb", "code_src", "code_ideal",
                        "src_delta_lsb", "src_resid_lsb"])
            for x, dd, rr in zip(ls, dlt, resid):
                w.writerow([f"{x[0]:.4f}", f"{x[1]:.6f}", f"{x[2]:.6f}", x[3], x[4], f"{dd:.6f}", f"{rr:.6f}"])
        if "fine_s" in R and R["fine_s"]:
            c4 = codes("fine_s")
            sp = max(err("fine_s")) - min(err("fine_s"))
            lines.append(f"adc4_fine_s_codes = {c4[0]} {c4[1]} {c4[2]} {c4[3]}")
            lines.append(f"adc4_fine_s_err_spread_lsb = {sp:.4f}")
            for k in range(4):
                lines.append(f"adc4_fine_s_code{k} = {c4[k]}")
            summary["fine_s"] = dict(codes=c4, err_spread_lsb=round(sp, 4))
        xts24 = (err("xtm24_s")[0] - err("xtp24_s")[0]) - (err("xtm24_pi")[0] - err("xtp24_pi")[0])
        lines.append(f"adc4_xts_d24_lsb = {xts24:.4f}")
        summary["xts_d24_lsb"] = round(xts24, 4)

    return summary, lines


def phase_adc4():
    t0 = time.time()
    all_cases = build_adc4_case_list(include_ideal=True)
    ideal_cases = [c for c in all_cases if c[2]["REAL"] == "0"]
    real_cases = [c for c in all_cases if c[2]["REAL"] == "1"]

    # 1. Shared ideal-ramp baseline (once)
    ideal_tasks = [(tag, os.path.join(WORK, "adc4_ideal", tag), kv, NET_PRE, None, tag.startswith("show"))
                   for _, tag, kv in ideal_cases]
    R_ideal = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=JOBS_MACRO) as ex:
        for tag, m in ex.map(run_one_adc4, ideal_tasks):
            R_ideal[tag] = m
    print(f"[adc4/ideal] {sum(v is not None for v in R_ideal.values())}/{len(ideal_cases)} ok ({time.time() - t0:.1f}s)")

    out = {}
    for mode, net_ramp in (("pre", NET_PRE), ("pex", NET_PEX)):
        t1 = time.time()
        tasks = [(tag, os.path.join(WORK, f"adc4_{mode}", tag), kv, net_ramp, None, tag.startswith("show"))
                 for _, tag, kv in real_cases]
        R = dict(R_ideal)
        with concurrent.futures.ProcessPoolExecutor(max_workers=JOBS_MACRO) as ex:
            for tag, m in ex.map(run_one_adc4, tasks):
                R[tag] = m
        mode_dir = os.path.join(DATA, mode)
        summary, lines = reduce_adc4_results(all_cases, R, mode_dir, is_src=False)
        n_pass, n_fail, chk_txt = run_check_awk(lines, os.path.join(mode_dir, "adc4_check.txt"))
        summary["n_pass"] = n_pass
        summary["n_fail"] = n_fail
        json.dump(summary, open(os.path.join(mode_dir, "adc4_summary.json"), "w"), indent=2)
        out[mode] = summary
        print(f"[adc4/{mode}] {n_pass} PASS, {n_fail} FAIL ({time.time() - t1:.1f}s) | "
              f"gain={summary['ramp_gain_err_pct']:+.4f}%, INL={summary['ramp_inl_lsb']:.4f} LSB, "
              f"XT_d24={summary['xt_ramp_share_lsb']['24']:+.4f} LSB, XC_v20={summary['xc_v20_lsb']:+.4f} LSB, "
              f"showp_code3={summary['showp_r']['codes'][3]}")
        for ln in chk_txt.splitlines():
            if ln.startswith("FAIL:"):
                print(f"   {ln}")
    return out


# ------------------------------------------------------------------ 5. Full Co-PEX Chain (ic_source_pex + ramp_simple_pex + vrlo_ref_pex)
def build_src_case_list(include_ideal: bool = True) -> list[tuple[str, str, dict]]:
    cases = []
    p_showp = {f"POS{i}": f"{(v - rs.VR_LO_TAP) / rs.LSB:.4f}"
               for i, v in enumerate((0.5 + 0.5 * rs.LSB, 1.0, 1.5, 2.0 - 0.5 * rs.LSB))}
    cases.append(("showp", "showp_s", dict(REAL="1", SRC="ic", LEVEL="ideal", **p_showp)))
    cases.append(("lowp", "lowp_s", dict(REAL="1", SRC="ic", LEVEL="ideal", POS0="0.5", POS1="1.5", POS2="2.5", POS3="4.5")))
    for r in range(8):
        q = dict(POS0=f"{4 + 8 * r}.5", POS1=f"{68 + 8 * r}.5", POS2=f"{132 + 8 * r}.5", POS3=f"{196 + 8 * r}.5")
        cases.append(("coarse", f"c{r}_s", dict(REAL="1", SRC="ic", LEVEL="ideal", **q)))
        if include_ideal:
            cases.append(("coarse", f"c{r}_pi", dict(REAL="0", LEVEL="ideal", T0="60u", **q)))
    cases.append(("fine", "fine_s", dict(REAL="1", SRC="ic", LEVEL="ideal", POS0="127.125", POS1="127.375", POS2="127.625", POS3="127.875")))
    for pol, a in (("m", "104.5"), ("p", "152.5")):
        cases.append(("xt", f"xt{pol}24_s", dict(REAL="1", SRC="ic", LEVEL="ideal", POS0="128.5", POS1=a, POS2=a, POS3=a)))
        if include_ideal:
            cases.append(("xt", f"xt{pol}24_pi", dict(REAL="0", LEVEL="ideal", T0="60u", POS0="128.5", POS1=a, POS2=a, POS3=a)))
    return cases


def phase_copex():
    t0 = time.time()
    os.makedirs(os.path.join(DATA, "copex"), exist_ok=True)

    # 5a. Standalone 3-block chain (ic_source + ramp_simple + vrlo_ref) across MIM typ / ss / ff
    chain_specs = [
        ("pre_chain", NET_PRE, VRLO_PRE, IC_PRE),
        ("pex_chain_magic", NET_PEX, VRLO_PEX, IC_PEX),
        ("pex_chain_kpex", NET_KPEX, VRLO_PEX, IC_PEX),
    ]
    tasks = []
    for cname, n_ramp, n_vrlo, n_ic in chain_specs:
        for mim in ("typical", "ss", "ff"):
            tag = f"{cname}_{mim}"
            d = os.path.join(WORK, "copex_ramp", tag)
            s_res = os.path.join(DATA, "copex", f"{tag}_residual.csv") if mim == "typical" else None
            s_wav = os.path.join(DATA, "copex", f"{tag}_wave.csv") if (mim == "typical" and cname != "pex_chain_kpex") else None
            tasks.append((tag, d, n_ramp, {"MIM": mim, "VRLO": "real"}, n_vrlo, n_ic, s_res, s_wav))
    ramp_chain = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=JOBS_COPEX) as ex:
        for tag, r, err in ex.map(run_one_ramp, tasks):
            if err:
                raise SystemExit(f"copex_ramp {tag} failed: {err}")
            ramp_chain[tag] = r
    json.dump(ramp_chain, open(os.path.join(DATA, "copex", "standalone_chain.json"), "w"), indent=2)
    for cname, _, _, _ in chain_specs:
        rt = ramp_chain[f"{cname}_typical"]
        rs_ = ramp_chain[f"{cname}_ss"]
        rf = ramp_chain[f"{cname}_ff"]
        print(f"[copex/ramp/{cname}] typ: slope={rt['slope_err_pct']:+.3f}% (dev={rt['slope_dev_pct']:+.3f}%), "
              f"I={rt['i_src_avg']*1e6:.4f} uA, INL={rt['inl_end_lsb']:.4f} LSB, vr255={rt['vr_255_v']:.4f} V | "
              f"mim_ss={rs_['slope_err_pct']:+.3f}%, mim_ff={rf['slope_err_pct']:+.3f}%")

    # 5b. 4-cell macro `src` phase (T0=60 us): Pre-all vs Full Co-PEX (ic_source_pex + ramp_simple_pex)
    t1 = time.time()
    all_src = build_src_case_list(include_ideal=True)
    pi_cases = [c for c in all_src if c[2]["REAL"] == "0"]
    s_cases = [c for c in all_src if c[2]["REAL"] == "1"]

    pi_tasks = [(tag, os.path.join(WORK, "src_pi", tag), kv, NET_PRE, None, False) for _, tag, kv in pi_cases]
    R_pi = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=JOBS_COPEX) as ex:
        for tag, m in ex.map(run_one_adc4, pi_tasks):
            R_pi[tag] = m
    print(f"[copex/src_pi] {sum(v is not None for v in R_pi.values())}/{len(pi_cases)} ok ({time.time() - t1:.1f}s)")

    src_out = {}
    for mode, n_ramp, n_ic in (("pre_src", NET_PRE, IC_PRE), ("pex_src", NET_PEX, IC_PEX)):
        t2 = time.time()
        tasks = [(tag, os.path.join(WORK, f"src_{mode}", tag), kv, n_ramp, n_ic, tag.startswith("show"))
                 for _, tag, kv in s_cases]
        R = dict(R_pi)
        with concurrent.futures.ProcessPoolExecutor(max_workers=JOBS_COPEX) as ex:
            for tag, m in ex.map(run_one_adc4, tasks):
                R[tag] = m
        mdir = os.path.join(DATA, "copex", mode)
        summary, lines = reduce_adc4_results(all_src, R, mdir, is_src=True)
        n_pass, n_fail, chk_txt = run_check_awk(lines, os.path.join(mdir, "src_check.txt"))
        summary["n_pass"] = n_pass
        summary["n_fail"] = n_fail
        json.dump(summary, open(os.path.join(mdir, "src_summary.json"), "w"), indent=2)
        src_out[mode] = summary
        print(f"[copex/{mode}] {n_pass} PASS, {n_fail} FAIL ({time.time() - t2:.1f}s) | "
              f"gain={summary['src_gain_err_pct']:+.4f}%, INL={summary['src_inl_lsb']:.4f} LSB, "
              f"xts_d24={summary['xts_d24_lsb']:+.4f} LSB, showp_code3={summary['showp_s']['codes'][3]}, "
              f"ramp_slope={summary['showp_s'].get('ramp_slope_err_pct', float('nan')):+.3f}%")
        for ln in chk_txt.splitlines():
            if ln.startswith("FAIL:"):
                print(f"   {ln}")
    print(f"[copex] total elapsed {time.time() - t0:.1f}s")
    return dict(standalone_chain=ramp_chain, macro_src=src_out)


# ------------------------------------------------------------------ 6. Progressive Physical Ablation
def make_ablation_netlists(adir: str) -> dict[str, str]:
    os.makedirs(adir, exist_ok=True)
    pex_lines = open(NET_PEX).readlines()
    # 2_sd: schematic XCR + XRST with exact drawn ad/pd/as/ps/nrd/nrs (no dummies, no CPEX)
    sd_lines = [ln for ln in pex_lines if not ln.startswith(("XDUM", "CPEX"))]
    p_sd = os.path.join(adir, "ramp_sd.spice")
    open(p_sd, "w").writelines(sd_lines)
    # 3_dum: + hard-off dummies (no CPEX)
    dum_lines = [ln for ln in pex_lines if not ln.startswith("CPEX")]
    p_dum = os.path.join(adir, "ramp_dum.spice")
    open(p_dum, "w").writelines(dum_lines)
    return {
        "1_pre": NET_PRE,
        "2_sd": p_sd,
        "3_dum": p_dum,
        "4_magic": NET_PEX,
        "5_kpex": NET_KPEX,
    }


def phase_sens():
    t0 = time.time()
    sdir = os.path.join(DATA, "sens")
    os.makedirs(sdir, exist_ok=True)
    nets = make_ablation_netlists(os.path.join(WORK, "sens_nets"))
    tasks = []
    for step, net_p in nets.items():
        for cname, kv in (("level", {"VRLO": "ideal"}), ("nom", {})):
            d = os.path.join(WORK, "sens", f"{step}_{cname}")
            tasks.append((f"{step}_{cname}", d, net_p, kv, VRLO_PRE, None, None, None))
    res = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=JOBS) as ex:
        for tag, r, err in ex.map(run_one_ramp, tasks):
            if err:
                raise SystemExit(f"sens {tag} failed: {err}")
            res[tag] = r

    # Append step 6 (Full Co-PEX) from copex standalone_chain if available
    copex_p = os.path.join(DATA, "copex", "standalone_chain.json")
    copex_data = json.load(open(copex_p)) if os.path.exists(copex_p) else {}

    rows = []
    order = [
        ("1_pre", "1. Schematic (Pre)"),
        ("2_sd", "2. + Drawn XRST S/D"),
        ("3_dum", "3. + Hard-off Dummies"),
        ("4_magic", "4. + Magic CC PEX (ideal I)"),
        ("5_kpex", "5. + kpex 2.5D CC (ideal I)"),
    ]
    for key, label in order:
        rl = res[f"{key}_level"]
        rn = res[f"{key}_nom"]
        rows.append(dict(
            step=key, label=label,
            slope_err_pct=round(rl["slope_err_pct"], 4),
            slope_dev_pct=round(rl["slope_dev_pct"], 4),
            inl_end_lsb=round(rl["inl_end_lsb"], 4),
            drop_tr_lsb=round(rn["drop_tr_lsb"], 4),
            start_settle_k=int(rl["start_settle_k"]),
            vr_255_v=round(rl["vr_255_v"], 4),
            rec_ns=round(rn["rec_ns"], 2),
        ))
    if "pex_chain_magic_typical" in copex_data:
        rc = copex_data["pex_chain_magic_typical"]
        rows.append(dict(
            step="6_copex", label="6. Full Co-PEX (IC+Ramp+VRLO)",
            slope_err_pct=round(rc["slope_err_pct"], 4),
            slope_dev_pct=round(rc["slope_dev_pct"], 4),
            inl_end_lsb=round(rc["inl_end_lsb"], 4),
            drop_tr_lsb=round(rc["drop_tr_lsb"], 4),
            start_settle_k=int(rc["start_settle_k"]),
            vr_255_v=round(rc["vr_255_v"], 4),
            rec_ns=round(rc["rec_ns"], 2),
        ))
    json.dump(rows, open(os.path.join(sdir, "ablation.json"), "w"), indent=2)
    with open(os.path.join(sdir, "ablation.csv"), "w", newline="") as fo:
        w = csv.DictWriter(fo, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"[sens] ablation ({time.time() - t0:.1f}s):")
    for row in rows:
        print(f"   {row['label']:32s} | slope={row['slope_err_pct']:+7.3f}% (dev={row['slope_dev_pct']:+7.3f}%) | "
              f"INL={row['inl_end_lsb']:.4f} | drop={row['drop_tr_lsb']:.4f} | vr255={row['vr_255_v']:.4f} V")
    return rows


def main():
    t_all = time.time()
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    print(f"=== ramp_simple Pre vs PEX + Co-PEX Verification (PHASES={' '.join(PHASES)}) ===")
    if "ramp" in PHASES:
        phase_ramp()
    if "pvt" in PHASES:
        phase_pvt()
    if "adc4" in PHASES:
        phase_adc4()
    if "copex" in PHASES:
        phase_copex()
    if "sens" in PHASES:
        phase_sens()
    print(f"=== DONE in {time.time() - t_all:.1f}s ===")


if __name__ == "__main__":
    main()
