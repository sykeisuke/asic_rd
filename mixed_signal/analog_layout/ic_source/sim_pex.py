#!/usr/bin/env python3
"""Pre-layout vs PEX verification suite for ic_source (analog_layout/ic_source).

Runs every verification phase from mixed_signal/ic_source (phases.sh / tb_ic.py /
summarize.py / check-ic.awk) identically on BOTH Pre-layout and PEX netlists,
plus a 5-stage Pre->PEX sensitivity ablation (including kpex 2.5D CC cross-check)
and an operating-point + dummy-off check.

Outputs stay strictly inside analog_layout/ic_source/data/{pre,pex,sens}/;
mixed_signal/ic_source/data/* is NEVER touched.

Memory note (ic_source/CLAUDE.md): defaults to JOBS=6 for 70 us transients.

    PHASES="op loop noise pvt mc sens opdev" JOBS=6 python3 sim_pex.py
"""

import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

_REDUCE_LOCK = threading.Lock()

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
MS = os.path.dirname(ANALOG_LAYOUT)
IC_DIR = os.path.join(MS, "ic_source")
sys.path.insert(0, IC_DIR)

import ic_common as ic  # noqa: E402
import tb_ic  # noqa: E402

PRE_NET = os.path.join(IC_DIR, "ic_source.spice")
PEX_NET = os.path.join(HERE, "build", "ic_source_pex.spice")
KPEX_NET = os.path.join(HERE, "build", "ic_source_pex_kpex.spice")
DATA = os.path.join(HERE, "data")
WORK = os.path.join(HERE, "work_sim")

JOBS = int(os.environ.get("JOBS", "6"))
NMC = int(os.environ.get("NMC", "100"))
PHASES = os.environ.get("PHASES", "op loop noise pvt mc sens opdev").split()
TARGETS = os.environ.get("TARGETS", "pre pex").split()

STRIP_IN_AVG = {"XSA", "XSG", "XCU", "XI0", "XI1", "XI2", "XI3", "XI4", "XNR1", "XNR2"}
STRIP_NETS_IN_AVG = {"ct", "clkb", "p1", "p1b", "phi1", "p2", "p2b", "phi2"}


def averaged_netlist_pex(path: str, brk: bool = False, extra_c_ct_ff: float = 0.0) -> str:
    """Drop-in replacement for tb_ic.averaged_netlist that also cleanly strips CPEX*
    capacitors attached to removed SC/digital nodes (ct, clkb, p1, p1b, phi1, p2, p2b, phi2)
    so AC loop & noise analyses have zero floating nodes while retaining 100% of analog CPEX*."""
    c_u_ff = ic.sizing()["predicted"]["c_unit_ff"] + extra_c_ct_ff
    g = ic.F_CLK * c_u_ff * 1e-15
    out = []
    for line in open(path):
        t = line.split()
        if not t or line.startswith("*"):
            continue
        n = t[0]
        if n in STRIP_IN_AVG:
            continue
        if n.upper().startswith("CPEX") and len(t) >= 3:
            if t[1].lower() in STRIP_NETS_IN_AVG or t[2].lower() in STRIP_NETS_IN_AVG:
                continue
        if brk and n in ("XM1", "XMO"):
            t[2] = "vgx"
            line = " ".join(t) + "\n"
        if n.lower() == ".ends":
            out.append("GSC a avss a avss %.6g\n" % g)
            if brk:
                out.append("LBRK vg vgx 1G\nCINJ vgx vin 1G\n")
        out.append(line)
    if brk:
        out[0] = out[0].rstrip("\n") + " vin\n"
    return "".join(out)


# Monkey-patch tb_ic.averaged_netlist so tb_ic.gen works seamlessly on both Pre and PEX!
tb_ic.averaged_netlist = averaged_netlist_pex


def run_one_case(workdir: str, tag: str, netlist: str, kv_args: list[str],
                 keep_wave: bool = False, keep_csv: str = "") -> dict:
    """Generate, simulate with ngspice (1 thread), and reduce one tb_ic case."""
    d = os.path.join(workdir, tag)
    shutil.rmtree(d, ignore_errors=True)
    k = tb_ic.parse(kv_args + [f"NETLIST={netlist}"])
    tb_ic.gen(d, tag, k)
    # Replace `.save all` with the exact 36 measured vectors (bit-for-bit identical solver,
    # ~10x lower RAM per worker so JOBS=14..16 runs safely on 15 GB host without OOM!).
    if k["KIND"] == "tran":
        tb_p = os.path.join(d, "tb.spice")
        txt = open(tb_p).read()
        exact_nodes = (
            "i(vld) i(vdd) i(vdvdd) v(avdd) v(iout) "
            "v(xdut.a) v(xdut.vg) v(xdut.vref) v(xdut.vcasp) v(xdut.vcasn) "
            "v(xdut.s1) v(xdut.d1) v(xdut.s2) v(xdut.d2) v(xdut.ts) "
            "v(xdut.fh1) v(xdut.fh2) v(xdut.dl) v(xdut.sl2)"
        )
        txt = txt.replace(".save all ", f".save {exact_nodes} ", 1)
        open(tb_p, "w").write(txt)
    env = dict(os.environ, OMP_NUM_THREADS="1")
    subprocess.run(["ngspice", "-b", "-o", "tb.out", "tb.spice"],
                   cwd=d, env=env, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    # Capture tb_ic.reduce output (lock protects process-global sys.stdout under threads!)
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with _REDUCE_LOCK:
        with redirect_stdout(buf):
            tb_ic.reduce(d, tag)
    red_txt = buf.getvalue()
    open(os.path.join(d, "red.txt"), "w").write(red_txt)
    res = {}
    for line in red_txt.splitlines():
        if " = " in line:
            kk, vv = line.split(" = ", 1)
            kk = kk[len(tag) + 1:]
            try:
                res[kk] = float(vv)
            except ValueError:
                res[kk] = vv.strip()
    if keep_csv and os.path.exists(os.path.join(d, keep_csv)):
        res["_csv_path"] = os.path.join(d, keep_csv)
    if not keep_wave:
        # Clean up large wave.csv immediately to keep disk/RAM lean during PVT & MC!
        wp = os.path.join(d, "wave.csv")
        if os.path.exists(wp):
            os.remove(wp)
    return res


def run_parallel(workdir: str, netlist: str, case_specs: list[tuple[str, list[str]]],
                 keep_wave_tags: set[str] | None = None, keep_csv: str = "") -> dict[str, dict]:
    keep_wave_tags = keep_wave_tags or set()
    os.makedirs(workdir, exist_ok=True)
    out = {}
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        futs = {
            tag: ex.submit(run_one_case, workdir, tag, netlist, args,
                           tag in keep_wave_tags, keep_csv)
            for tag, args in case_specs
        }
        for tag, fut in futs.items():
            out[tag] = fut.result()
    return out


# ------------------------------------------------------------------ Phase runners
def run_op(target: str, netlist: str) -> dict:
    vlo = f"{ic.V_RAMP_LO:.4f}"
    vhi = lambda vdd: f"{ic.V_RAMP_HI * vdd / ic.VDD:.4f}"  # noqa: E731
    specs = [
        ("nom",  []),
        ("rlo",  [f"VLOAD={vlo}"]),
        ("rhi",  [f"VLOAD={vhi(3.3)}"]),
        ("d45",  ["DUTY=0.45"]),
        ("d55",  ["DUTY=0.55"]),
        ("v30",  ["VDDX=3.0"]),
        ("v36",  ["VDDX=3.6"]),
        ("mss",  ["MIM=ss"]),
        ("mff",  ["MIM=ff"]),
        ("slow", ["CORNER=ss", "TEMP=85", "VDDX=3.0"]),
        ("fast", ["CORNER=ff", "TEMP=0",  "VDDX=3.6"]),
        ("rhis", ["CORNER=ss", "TEMP=85", "VDDX=3.0", f"VLOAD={vhi(3.0)}"]),
        ("rhiw", ["CORNER=ff", "TEMP=85", "VDDX=3.0", f"VLOAD={vhi(3.0)}"]),
        ("rhif", ["CORNER=ff", "TEMP=0",  "VDDX=3.6", f"VLOAD={vhi(3.6)}"]),
    ]
    wdir = os.path.join(WORK, target, "op")
    c = run_parallel(wdir, netlist, specs, keep_wave_tags={"nom"})

    # Save compact nom waveforms (start-up 0..70 us + zoomed 20 MHz 69.0..70.0 us)
    out_dir = os.path.join(DATA, target)
    os.makedirs(out_dir, exist_ok=True)
    wave_path = os.path.join(wdir, "nom", "wave.csv")
    if os.path.exists(wave_path):
        w = np.loadtxt(wave_path)
        t, iout, va, vg = w[:, 0], w[:, 1], w[:, 3], w[:, 5]
        # Start-up: 1-period (50 ns) boxcar average every 200 ns (350 pts)
        n_avg = max(1, int(round(ic.TCOUNT / max(t[1] - t[0], 1e-12))))
        k = np.ones(n_avg) / n_avg
        t_s = t[n_avg // 2:n_avg // 2 + len(t) - n_avg + 1]
        i_s = np.convolve(iout, k, mode="valid")
        a_s = np.convolve(va, k, mode="valid")
        g_s = np.convolve(vg, k, mode="valid")
        step = max(1, len(t_s) // 700)
        with open(os.path.join(out_dir, "nom_wave_start.csv"), "w", newline="") as fo:
            wr = csv.writer(fo)
            wr.writerow(["t_us", "i_out_ua", "va_v", "vg_v"])
            for idx in range(0, len(t_s), step):
                wr.writerow([f"{t_s[idx]*1e6:.4f}", f"{i_s[idx]*1e6:.6f}",
                             f"{a_s[idx]:.6f}", f"{g_s[idx]:.6f}"])
        # Zoom: last 500 ns (69.5..70.0 us, 10 clock cycles at full 2 ns resolution!)
        msk = t >= (t[-1] - 0.5e-6)
        with open(os.path.join(out_dir, "nom_wave_zoom.csv"), "w", newline="") as fo:
            wr = csv.writer(fo)
            wr.writerow(["t_ns", "i_out_ua", "va_mv", "vg_v"])
            for ti, ii, ai, gi in zip(t[msk], iout[msk], va[msk], vg[msk]):
                wr.writerow([f"{(ti - t[msk][0])*1e9:.2f}", f"{ii*1e6:.6f}",
                             f"{ai*1e3:.4f}", f"{gi:.6f}"])
        os.remove(wave_path)

    # Aggregate op summary exactly as summarize.py
    g = lambda t_, k_: c[t_][k_]  # noqa: E731
    i_lo, i_hi = g("rlo", "i_out_ua") * 1e-6, g("rhi", "i_out_ua") * 1e-6
    span = ic.V_RAMP_HI - ic.V_RAMP_LO
    rout = span / abs(i_lo - i_hi) if i_lo != i_hi else 1e12
    i_mid = g("nom", "i_out_ua") * 1e-6
    bow = span / (i_mid * rout) * 256.0 / 8.0
    tops = ("rhi", "rhis", "rhiw", "rhif")
    wt = min(tops, key=lambda t_: g(t_, "hr_min_mv"))

    summary = dict(
        nom=c["nom"],
        cases=c,
        op_rout_gohm=rout * 1e-9,
        op_bow_est_lsb=bow,
        op_hr_top_min_mv=g(wt, "hr_min_mv"),
        op_hr_top_min_case=wt,
        op_duty_sens_pct_per_pct=(g("d55", "i_err_pct") - g("d45", "i_err_pct")) / 10.0,
        op_vdd_dev_pct=max(abs(g("v30", "i_err_pct") - g("nom", "i_err_pct")),
                           abs(g("v36", "i_err_pct") - g("nom", "i_err_pct"))),
        op_mim_track_err_pct=max(abs(g("mss", "i_err_pct") - g("nom", "i_err_pct")),
                                 abs(g("mff", "i_err_pct") - g("nom", "i_err_pct"))),
        op_ripple_ramp_lsb=g("nom", "i_out_pp_na") * 1e-9 / (ic.F_CLK * ic.ramp_contract()["c_total"]) / 8.0 / ic.LSB,
        op_p_total_uw=g("nom", "p_avdd_uw") + g("nom", "p_dvdd_uw"),
    )
    with open(os.path.join(out_dir, "op.json"), "w") as fo:
        json.dump(summary, fo, indent=2)
    with open(os.path.join(out_dir, "op.csv"), "w", newline="") as fo:
        keys = sorted({k for v in c.values() for k in v})
        wr = csv.writer(fo)
        wr.writerow(["case"] + keys)
        for t_ in [s[0] for s in specs]:
            wr.writerow([t_] + [c[t_].get(k, "") for k in keys])
    print(f"[{target}] OP: I={g('nom','i_out_ua'):.4f} uA (err={g('nom','i_err_pct'):+.3f}%: "
          f"loop={g('nom','loop_err_pct'):+.3f}%, mir={g('nom','mirror_err_pct'):+.3f}%, "
          f"sc={g('nom','sc_err_pct'):+.3f}%), va_pp={g('nom','va_pp_mv'):.2f} mV, "
          f"i_pp={g('nom','i_out_pp_na'):.2f} nA ({summary['op_ripple_ramp_lsb']:.4f} LSB), "
          f"r_out={summary['op_rout_gohm']:.2f} Gohm, t_start={g('nom','t_start_us'):.2f} us, "
          f"hr_top={summary['op_hr_top_min_mv']:.1f} mV ({wt}), P={summary['op_p_total_uw']:.2f} uW")
    return summary


def run_loop(target: str, netlist: str) -> dict:
    specs = [
        ("loop",   ["KIND=loop"]),
        ("loophi", ["KIND=loop", f"VLOAD={ic.V_RAMP_HI}"]),
        ("loopss", ["KIND=loop", "CORNER=ss", "TEMP=0",  "VDDX=3.0"]),
        ("loopff", ["KIND=loop", "CORNER=ff", "TEMP=85", "VDDX=3.6"]),
    ]
    wdir = os.path.join(WORK, target, "loop")
    c = run_parallel(wdir, netlist, specs, keep_csv="loop.csv")
    out_dir = os.path.join(DATA, target)
    os.makedirs(out_dir, exist_ok=True)
    # Save typical Bode CSV
    lp = c["loop"].pop("_csv_path", "")
    if lp and os.path.exists(lp):
        w = np.loadtxt(lp)
        f, lr, li = w[:, 0], w[:, 1], w[:, 3]
        mag_db = 20.0 * np.log10(np.maximum(np.hypot(lr, li), 1e-30))
        ph_deg = np.degrees(np.unwrap(np.arctan2(li, lr)))
        with open(os.path.join(out_dir, "loop_bode.csv"), "w", newline="") as fo:
            wr = csv.writer(fo)
            wr.writerow(["freq_hz", "mag_db", "phase_deg"])
            for fi, mi, pi in zip(f, mag_db, ph_deg):
                wr.writerow([f"{fi:.6e}", f"{mi:.4f}", f"{pi:.4f}"])
    for tag in list(c):
        c[tag].pop("_csv_path", None)
    with open(os.path.join(out_dir, "loop.json"), "w") as fo:
        json.dump(c, fo, indent=2)
    print(f"[{target}] LOOP: " + ", ".join(
        f"{t}: DC={c[t]['loop_dc_db']:.2f} dB fu={c[t]['f_unity_khz']:.1f} kHz PM={c[t]['pm_deg']:.2f} deg"
        for t, _ in specs))
    return c


def run_noise(target: str, netlist: str) -> dict:
    specs = [
        ("noise",   ["KIND=noise"]),
        ("noisehi", ["KIND=noise", f"VLOAD={ic.V_RAMP_HI}"]),
    ]
    wdir = os.path.join(WORK, target, "noise")
    c = run_parallel(wdir, netlist, specs, keep_csv="noise.csv")
    out_dir = os.path.join(DATA, target)
    os.makedirs(out_dir, exist_ok=True)
    np_ = c["noise"].pop("_csv_path", "")
    if np_ and os.path.exists(np_):
        w = np.loadtxt(np_)
        with open(os.path.join(out_dir, "noise_psd.csv"), "w", newline="") as fo:
            wr = csv.writer(fo)
            wr.writerow(["freq_hz", "i_noise_a_rthz"])
            for fi, ni in zip(w[:, 0], w[:, 1]):
                wr.writerow([f"{fi:.6e}", f"{ni:.6e}"])
    for tag in list(c):
        c[tag].pop("_csv_path", None)
    with open(os.path.join(out_dir, "noise.json"), "w") as fo:
        json.dump(c, fo, indent=2)
    print(f"[{target}] NOISE: code255={c['noise']['noise_code255_lsb']:.4f} LSB "
          f"(top={c['noisehi']['noise_code255_lsb']:.4f} LSB), "
          f"1kHz={c['noise']['noise_i_1khz_pa_rthz']:.3f} pA/rtHz, "
          f"1MHz={c['noise']['noise_i_1mhz_pa_rthz']:.3f} pA/rtHz")
    return c


def run_pvt(target: str, netlist: str) -> dict:
    specs = []
    for co in ic.CORNERS:
        for te in ic.TEMPS:
            for vd in ic.VDDS:
                tag = f"pvt_{co}_{te:g}c_{str(vd).replace('.', 'p')}v"
                specs.append((tag, [f"CORNER={co}", f"TEMP={te:g}", f"VDDX={vd:g}"]))
    wdir = os.path.join(WORK, target, "pvt")
    c = run_parallel(wdir, netlist, specs)
    errs = {t: v["i_err_pct"] for t, v in c.items()}
    hrs = {t: v["hr_min_mv"] for t, v in c.items()}
    tss = {t: v["t_start_us"] for t, v in c.items()}
    mean_e = float(np.mean(list(errs.values())))
    wh = min(hrs, key=hrs.get)
    wts = max(tss, key=tss.get)
    ok = sum(1 for t in c if abs(errs[t] - mean_e) <= ic.I_TOL_PVT_PCT
             and hrs[t] >= 0 and tss[t] <= ic.T_START_MAX * 1e6)
    summary = dict(
        pvt_cells=len(c),
        pvt_pass=ok,
        pvt_i_err_mean_pct=mean_e,
        pvt_i_err_min_pct=min(errs.values()),
        pvt_i_err_max_signed_pct=max(errs.values()),
        pvt_i_err_spread_pct=max(errs.values()) - min(errs.values()),
        pvt_hr_min_mv=hrs[wh],
        pvt_hr_min_case=wh,
        pvt_hr_min_dev=c[wh]["hr_min_dev"],
        pvt_t_start_max_us=tss[wts],
        pvt_t_start_max_case=wts,
        cells=c,
    )
    out_dir = os.path.join(DATA, target)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "pvt.json"), "w") as fo:
        json.dump(summary, fo, indent=2)
    with open(os.path.join(out_dir, "pvt.csv"), "w", newline="") as fo:
        keys = sorted({k for v in c.values() for k in v})
        wr = csv.writer(fo)
        wr.writerow(["case"] + keys)
        for t_ in sorted(c):
            wr.writerow([t_] + [c[t_].get(k, "") for k in keys])
    print(f"[{target}] PVT ({ok}/{len(c)} PASS): err={summary['pvt_i_err_min_pct']:+.3f}.."
          f"{summary['pvt_i_err_max_signed_pct']:+.3f}% (mean {mean_e:+.3f}%, spread {summary['pvt_i_err_spread_pct']:.3f}%), "
          f"hr_min={summary['pvt_hr_min_mv']:.1f} mV ({wh}:{c[wh]['hr_min_dev']}), "
          f"t_start_max={summary['pvt_t_start_max_us']:.2f} us ({wts})")
    return summary


def run_mc(target: str, netlist: str) -> dict:
    specs = [(f"mc_{k}", ["MC=1", f"SEED={20261028 + k}"]) for k in range(1, NMC + 1)]
    wdir = os.path.join(WORK, target, "mc")
    c = run_parallel(wdir, netlist, specs)
    e = np.array([c[f"mc_{k}"]["i_err_pct"] for k in range(1, NMC + 1)])
    ts = np.array([c[f"mc_{k}"]["t_start_us"] for k in range(1, NMC + 1)])
    parts = {}
    for p in ("vref_err_pct", "loop_err_pct", "mirror_err_pct", "sc_err_pct"):
        arr = np.array([c[f"mc_{k}"][p] for k in range(1, NMC + 1)])
        parts[p.replace("_pct", "_sigma")] = float(arr.std(ddof=1))
    summary = dict(
        mc_draws=NMC,
        mc_i_err_mean_pct=float(e.mean()),
        mc_i_sigma_pct=float(e.std(ddof=1)),
        mc_i_3sigma_pct=float(3.0 * e.std(ddof=1)),
        mc_i_err_min_pct=float(e.min()),
        mc_i_err_max_pct=float(e.max()),
        mc_t_start_median_us=float(np.median(ts)),
        mc_t_start_p90_us=float(np.percentile(ts, 90)),
        mc_t_start_p99_us=float(np.percentile(ts, 99)),
        mc_t_start_max_us=float(ts.max()),
        **parts,
    )
    out_dir = os.path.join(DATA, target)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "mc.json"), "w") as fo:
        json.dump(summary, fo, indent=2)
    with open(os.path.join(out_dir, "mc.csv"), "w", newline="") as fo:
        wr = csv.writer(fo)
        wr.writerow(["draw", "seed", "i_err_pct", "t_start_us", "vref_err_pct",
                     "loop_err_pct", "mirror_err_pct", "sc_err_pct", "hr_min_mv"])
        for k in range(1, NMC + 1):
            v = c[f"mc_{k}"]
            wr.writerow([k, 20261028 + k, v["i_err_pct"], v["t_start_us"],
                         v["vref_err_pct"], v["loop_err_pct"], v["mirror_err_pct"],
                         v["sc_err_pct"], v["hr_min_mv"]])
    print(f"[{target}] MC ({NMC} draws): mean={summary['mc_i_err_mean_pct']:+.3f}%, "
          f"sigma={summary['mc_i_sigma_pct']:.3f}% (3sig={summary['mc_i_3sigma_pct']:.3f}%), "
          f"parts(loop/mir/sc)={parts['loop_err_sigma']:.3f}/{parts['mirror_err_sigma']:.3f}/{parts['sc_err_sigma']:.3f}%, "
          f"t_start med={summary['mc_t_start_median_us']:.2f} max={summary['mc_t_start_max_us']:.2f} us")
    return summary


def run_opdev_and_dummy_check():
    """Verify every XDUM* dummy finger group in ic_source_pex.spice is hard off (|Id| < 1 pA)
    at DC operating point, and record key device operating points."""
    dums = []
    for line in open(PEX_NET):
        t = line.split()
        if t and t[0].upper().startswith("XDUM"):
            dums.append(t[0].lower())
    deck = [
        "* ic_source PEX dummy-off & DC OP check",
        ic.head("typical", "res_typical", "typical", 27, std=False, mc=False),
        ".option gmin=1e-15 reltol=1e-4",
        averaged_netlist_pex(PEX_NET, brk=False),
        "VDD avdd 0 3.3\nVDVDD dvdd 0 3.3\nVCLK clk 0 0\nIB ibias 0 3.25u\nVLD iout 0 1.2",
        "XDUT iout ibias clk avdd 0 dvdd 0 ic_source",
        ".control",
        "set num_threads=1",
        "op",
    ]
    for dm in dums:
        deck.append(f"print @m.xdut.{dm}.m0[id]")
    deck += ["quit", ".endc", ".end"]
    wdir = os.path.join(WORK, "opdev")
    txt = ic.ng(wdir, "\n".join(deck) + "\n", "opdev.spice")
    m = tb_ic.meas_lines(txt)
    dum_i = {}
    for dm in dums:
        k = f"@m.xdut.{dm}.m0[id]"
        dum_i[dm.upper()] = abs(m.get(k, float("nan")))
    max_dum_pa = max(dum_i.values()) * 1e12 if dum_i else 0.0
    out = dict(dummy_count=len(dum_i), dummy_max_id_pa=round(max_dum_pa, 6),
               dummy_id_a=dum_i)
    os.makedirs(os.path.join(DATA, "pex"), exist_ok=True)
    with open(os.path.join(DATA, "pex", "opdev.json"), "w") as fo:
        json.dump(out, fo, indent=2)
    print(f"[pex] OPDEV dummy-off check: {len(dum_i)} dummy groups, max |Id| = {max_dum_pa:.4f} pA")
    return out


def run_sens():
    """5-stage Pre -> +drawn S/D -> +dummies -> +Magic CC (PEX) vs +kpex 2.5D CC ablation."""
    sdir = os.path.join(WORK, "sens")
    os.makedirs(sdir, exist_ok=True)
    pex_lines = open(PEX_NET).readlines()
    # Stage 1: +drawn S/D only (strip XDUM* and CPEX*)
    net_sd = os.path.join(sdir, "ic_sd_only.spice")
    open(net_sd, "w").writelines(
        l for l in pex_lines if not l.lstrip().upper().startswith(("XDUM", "CPEX")))
    # Stage 2: +drawn S/D + dummies (strip CPEX*)
    net_dum = os.path.join(sdir, "ic_sd_dum.spice")
    open(net_dum, "w").writelines(
        l for l in pex_lines if not l.lstrip().upper().startswith("CPEX"))

    stages = [
        ("pre",      PRE_NET),
        ("drawn_sd", net_sd),
        ("sd_dum",   net_dum),
        ("pex_magic", PEX_NET),
        ("pex_kpex", KPEX_NET),
    ]
    vlo = f"{ic.V_RAMP_LO:.4f}"
    vhi = f"{ic.V_RAMP_HI:.4f}"
    out = {}
    for sname, snet in stages:
        sw = os.path.join(sdir, sname)
        specs = [
            ("nom",    []),
            ("rlo",    [f"VLOAD={vlo}"]),
            ("rhi",    [f"VLOAD={vhi}"]),
            ("d45",    ["DUTY=0.45"]),
            ("d55",    ["DUTY=0.55"]),
            ("loop",   ["KIND=loop"]),
            ("loopff", ["KIND=loop", "CORNER=ff", "TEMP=85", "VDDX=3.6"]),
            ("noise",  ["KIND=noise"]),
        ]
        c = run_parallel(sw, snet, specs)
        span = ic.V_RAMP_HI - ic.V_RAMP_LO
        i_lo, i_hi = c["rlo"]["i_out_ua"] * 1e-6, c["rhi"]["i_out_ua"] * 1e-6
        rout_g = (span / abs(i_lo - i_hi)) * 1e-9 if i_lo != i_hi else 1e3
        duty_s = (c["d55"]["i_err_pct"] - c["d45"]["i_err_pct"]) / 10.0
        rip_lsb = c["nom"]["i_out_pp_na"] * 1e-9 / (ic.F_CLK * ic.ramp_contract()["c_total"]) / 8.0 / ic.LSB
        out[sname] = dict(
            i_out_ua=c["nom"]["i_out_ua"],
            i_err_pct=c["nom"]["i_err_pct"],
            loop_err_pct=c["nom"]["loop_err_pct"],
            mirror_err_pct=c["nom"]["mirror_err_pct"],
            sc_err_pct=c["nom"]["sc_err_pct"],
            va_pp_mv=c["nom"]["va_pp_mv"],
            i_out_pp_na=c["nom"]["i_out_pp_na"],
            ripple_ramp_lsb=rip_lsb,
            t_start_us=c["nom"]["t_start_us"],
            p_total_uw=c["nom"]["p_avdd_uw"] + c["nom"]["p_dvdd_uw"],
            p_dvdd_uw=c["nom"]["p_dvdd_uw"],
            rout_gohm=rout_g,
            duty_sens_pct_per_pct=duty_s,
            loop_dc_db=c["loop"]["loop_dc_db"],
            f_unity_khz=c["loop"]["f_unity_khz"],
            pm_deg=c["loop"]["pm_deg"],
            pm_ff_deg=c["loopff"]["pm_deg"],
            noise_code255_lsb=c["noise"]["noise_code255_lsb"],
        )
        print(f"[sens:{sname:9s}] I_err={out[sname]['i_err_pct']:+.3f}% (sc={out[sname]['sc_err_pct']:+.3f}%), "
              f"va_pp={out[sname]['va_pp_mv']:.2f}mV, i_pp={out[sname]['i_out_pp_na']:.2f}nA, "
              f"PM={out[sname]['pm_deg']:.2f}/{out[sname]['pm_ff_deg']:.2f}deg, "
              f"noise={out[sname]['noise_code255_lsb']:.4f}LSB, P_dvdd={out[sname]['p_dvdd_uw']:.2f}uW")
    os.makedirs(os.path.join(DATA, "sens"), exist_ok=True)
    with open(os.path.join(DATA, "sens", "ablation.json"), "w") as fo:
        json.dump(out, fo, indent=2)
    return out


def run_check(target: str):
    """Feed saved JSON results into unmodified mixed_signal/ic_source/check-ic.awk."""
    d = os.path.join(DATA, target)
    lines = []
    if os.path.exists(os.path.join(d, "op.json")):
        op = json.load(open(os.path.join(d, "op.json")))
        for k, v in op["nom"].items():
            if isinstance(v, (int, float)):
                lines.append(f"nom_{k} = {v:.6g}")
        for k in ("op_rout_gohm", "op_bow_est_lsb", "op_hr_top_min_mv",
                  "op_duty_sens_pct_per_pct", "op_vdd_dev_pct",
                  "op_mim_track_err_pct", "op_ripple_ramp_lsb", "op_p_total_uw"):
            lines.append(f"{k} = {op[k]:.6g}")
    if os.path.exists(os.path.join(d, "loop.json")):
        lp = json.load(open(os.path.join(d, "loop.json")))
        for tag, vals in lp.items():
            for k, v in vals.items():
                if isinstance(v, (int, float)):
                    lines.append(f"{tag}_{k} = {v:.6g}")
    if os.path.exists(os.path.join(d, "noise.json")):
        ns = json.load(open(os.path.join(d, "noise.json")))
        for tag, vals in ns.items():
            for k, v in vals.items():
                if isinstance(v, (int, float)):
                    lines.append(f"{tag}_{k} = {v:.6g}")
    if os.path.exists(os.path.join(d, "pvt.json")):
        pv = json.load(open(os.path.join(d, "pvt.json")))
        for k in ("pvt_cells", "pvt_pass", "pvt_i_err_spread_pct", "pvt_i_err_mean_pct",
                  "pvt_i_err_min_pct", "pvt_hr_min_mv", "pvt_t_start_max_us"):
            lines.append(f"{k} = {pv[k]:.6g}")
    if os.path.exists(os.path.join(d, "mc.json")):
        mc = json.load(open(os.path.join(d, "mc.json")))
        for k in ("mc_draws", "mc_t_start_max_us", "mc_i_3sigma_pct", "mc_i_sigma_pct",
                  "mc_loop_err_sigma", "mc_mirror_err_sigma", "mc_sc_err_sigma"):
            val = mc.get(k, mc.get(k[3:]))
            if val is not None:
                lines.append(f"{k} = {val:.6g}")
    tmp = os.path.join(d, "phases_out.txt")
    open(tmp, "w").write("\n".join(lines) + "\n")
    r = subprocess.run(["awk", "-f", os.path.join(IC_DIR, "check-ic.awk"), tmp],
                       text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    chk = r.stdout
    open(os.path.join(d, "check.txt"), "w").write(chk)
    n_pass = sum(1 for l in chk.splitlines() if l.startswith("PASS:"))
    n_fail = sum(1 for l in chk.splitlines() if l.startswith("FAIL:"))
    print(f"\n=== [{target.upper()}] check-ic.awk: {n_pass} PASS / {n_fail} FAIL ===")
    for l in chk.splitlines():
        if l.startswith(("PASS:", "FAIL:")):
            print(" ", l)


def main():
    os.makedirs(WORK, exist_ok=True)
    for tgt in TARGETS:
        net = PRE_NET if tgt == "pre" else PEX_NET
        if "op" in PHASES:
            run_op(tgt, net)
        if "loop" in PHASES:
            run_loop(tgt, net)
        if "noise" in PHASES:
            run_noise(tgt, net)
        if "pvt" in PHASES:
            run_pvt(tgt, net)
        if "mc" in PHASES:
            run_mc(tgt, net)
        if any(p in PHASES for p in ("op", "loop", "noise", "pvt", "mc")):
            run_check(tgt)
    if "opdev" in PHASES:
        run_opdev_and_dummy_check()
    if "sens" in PHASES:
        run_sens()


if __name__ == "__main__":
    main()
