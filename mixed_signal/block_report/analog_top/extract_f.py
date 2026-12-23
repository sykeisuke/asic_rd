#!/usr/bin/env python3
"""extract_f.py -- compact data for the open-item slides fig_f*.py (writes ./data/f_*.json, f_*.npz only).

    python extract_f.py        (host venv; reads, never writes, other folders; runs no simulation)

Sources (all existing records):
  - ./data/  cases.json + wave_*.npz: the macro's functional bench, schematic and
    extracted layout, already reduced by that deck's extract.py from the post-layout runs' decimated
    waveforms (runs/analog-top-pex/20261217T181349Z, ...181502Z, ...181508Z) and checked against them.
  - mixed_signal/Analog_top/data/pvt_cells.csv: the 45-case table of runs/analog-top-pvt/20261130T083549Z.
  - mixed_signal/analog_layout/ic_source/data/{pre,pex,sens}: the current source before / after layout.
  - mixed_signal/comparator/data/pvt_offset_lin.csv: runs/comparator-pvt/20261130T191715Z.
  - runs/<target>/<stamp>/metrics.json of the runs named in RUNS.
"""
import csv
import json
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get("RECORDS", os.path.join(HERE, "..", "..", "..")))      # the tree that holds runs/
MS = os.path.join(ROOT, "mixed_signal")
DATA = os.path.join(HERE, "data")
OV = DATA
os.makedirs(DATA, exist_ok=True)

RUNS = {
    "pex_sch": "analog-top-pex/20261217T181349Z", "pex_tt": "analog-top-pex/20261217T181502Z",
    "pex_corners": "analog-top-pex/20261217T181508Z", "pvt": "analog-top-pvt/20261130T083549Z",
    "sch": "analog-top/20261217T014027Z", "cmp_pvt": "comparator-pvt/20261130T191715Z",
    "noise": "cell-trannoise/20261130T083549Z", "midref": "midrail-ref/20261217T013936Z",
    "bias_last": "bias-gen/20261119T004707Z", "bias_ok": "bias-gen/20261106T045549Z",
    "ramp": "ramp-simple/20261113T173433Z", "vrlo": "vrlo-ref/20261106T045742Z",
    "ic": "ic-source/20261106T052524Z", "floorplan": "chip-floorplan/20261119T004832Z",
    "lvs": "lvs/20261106T133311Z",
}


def metrics(key):
    return json.load(open(os.path.join(ROOT, "runs", RUNS[key], "metrics.json")))


def counts(m):
    ch = m.get("checks", [])
    return sum(c.startswith("PASS") for c in ch), sum(c.startswith("FAIL") for c in ch)


def dump(name, obj):
    json.dump(obj, open(os.path.join(DATA, name), "w"), indent=1)
    print("wrote", name)


# ------------------------------------------------------------------ A. the reference between samples
C = json.load(open(os.path.join(OV, "cases.json")))
ref = {}
waves = {}
for key in ("sch", "lay_tt", "lay_ss", "lay_ff"):
    c = C[key]
    w = np.load(os.path.join(OV, "wave_%s.npz" % key))
    t = w["t"]
    p = c["p"]
    ts = [p["p_ts%d" % k] for k in range(4)]
    vin = [p["p_vin%d" % k] for k in range(4)]
    fin = c["vref_bot"][0]
    lsb = p["p_lsb"]
    low = [(c["vref_bot"][k] - c["vref_ts"][k]) * 1e3 for k in range(4)]        # mV below the level at the decisions
    pred = [(low[k] - low[0]) * 1e-3 / (c["alpha"][k] * lsb) for k in range(4)]
    meas = [c["bps_err"][k] - c["bps_err"][0] for k in range(4)]
    dip, swing, t_swing = [], [], []
    for k in range(4):
        m = (t >= ts[k]) & (t <= ts[k] + 8e-9)
        dip.append(float((w["vref"][m] - fin).min() * 1e3))
        m = (t >= ts[k] + 10e-9) & (t <= ts[k] + 45e-9)
        v = (w["vref"][m] - fin) * 1e3
        swing.append(float(v.max()))
        t_swing.append(float((t[m][int(v.argmax())] - ts[k]) * 1e9))
    # the bench steps the input TSTEP after each sample; cells k+1..3 still track then
    step = [vin[k + 1] - vin[k] for k in range(3)] + [0.0]
    tracking = [3 - k for k in range(4)]
    # the input edge in the waveform itself (vin crossing the middle of its step)
    t_step = []
    for k in range(3):
        m = (t >= ts[k] + 1e-9) & (t <= ts[k] + 45e-9)
        x = w["vin"][m].astype(float)
        mid = 0.5 * (vin[k] + vin[k + 1])
        i = np.where((x[:-1] < mid) & (x[1:] >= mid))[0][0]
        t_step.append(float((t[m][i] - ts[k]) * 1e9))
    ref[key] = {
        "case": c["case"], "vdd": p["p_vdd"], "lsb_mv": lsb * 1e3, "alpha": c["alpha"], "codes": c["codes"],
        "vin": vin, "bps_err": c["bps_err"], "spread": c["bps_spread"], "low_mv": low, "pred": pred, "meas": meas,
        "dip_mv": dip, "swing_mv": swing, "t_swing_ns": t_swing, "t_step_ns": t_step, "step_v": step,
        "tracking": tracking, "drive_v": [tracking[k] * step[k] for k in range(4)],
        "res_max_lsb": c["reduce"]["xfer_d_res_max_lsb"], "ramp_gain_err_pct": c["reduce"]["ramp_gain_err_pct"],
        "vbot_max": c["vbot_max"], "vref_kick_pk_mv": c["reduce"]["vref_kick_pk_mv"],
        "tr_minus_ts3_ns": (p["p_tr"] - ts[3]) * 1e9, "tstep_ns": p["p_tstep"] * 1e9,
    }
    if key != "lay_ff":
        m = (t >= ts[0] - 70e-9) & (t <= ts[3] + 230e-9)
        waves["%s_t" % key] = ((t[m] - ts[0]) * 1e9).astype(np.float32)
        waves["%s_vref" % key] = ((w["vref"][m] - fin) * 1e3).astype(np.float32)
        waves["%s_vin" % key] = w["vin"][m].astype(np.float32)
        for n in ("bot0", "bot1", "top1", "s2_0", "s1_0"):
            waves["%s_%s" % (key, n)] = w[n][m].astype(np.float32)
    # the whole ramp, thinned, for the plate-voltage slide
    if key in ("sch", "lay_ff"):
        m = (t >= ts[0] - 0.3e-6) & (t <= p["p_tstop"])
        idx = np.where(m)[0]
        keep = idx[::max(1, len(idx) // 4000)]
        waves["%s_rt" % key] = ((t[keep] - p["p_tr"]) * 1e6).astype(np.float32)
        for n in ("vramp", "bot0", "bot1", "bot2", "bot3", "q0"):
            waves["%s_r_%s" % (key, n)] = w[n][keep].astype(np.float32)
        ref[key]["te_minus_tr_us"] = (p["p_te"] - p["p_tr"]) * 1e6
        ref[key]["bot_max_each"] = [float(w["bot%d" % k][m].max()) for k in range(4)]

# the records' own numbers must agree with what is recomputed here
M = metrics("pex_corners")
assert any("spread 0.4505" in c for c in M["checks"] if c.startswith("FAIL"))
assert abs(ref["lay_ss"]["spread"] - 0.4505) < 1e-3 and abs(ref["lay_tt"]["spread"] - 0.157) < 1e-3
assert abs(float(M["metrics"]["vref_kick_pk_mv__ss_85_3p0"]) - ref["lay_ss"]["swing_mv"][0]) < 0.1
ref["gate_spread"] = 0.25
ref["counts"] = {k: counts(metrics(k)) for k in ("pex_sch", "pex_tt", "pex_corners")}
mr = metrics("midref")
ref["midref_kick_line"] = [c for c in mr["checks"] if c.startswith("PASS: kick:")][0]
dump("f_ref.json", ref)
np.savez_compressed(os.path.join(DATA, "f_wave.npz"), **waves)
print("wrote f_wave.npz", {k: v.shape for k, v in waves.items() if k.endswith("_t") or k.endswith("_rt")})

# ------------------------------------------------------------------ 45 cases of the schematic macro
rows = list(csv.DictReader(open(os.path.join(MS, "Analog_top", "data", "pvt_cells.csv"))))
assert len(rows) == 45
pv = [{"cell": r["cell"], "corner": r["corner"], "temp": int(float(r["temp"])), "vdd": float(r["vdd"]),
       "bot_max_v": float(r["bot_max_v"]), "spread": float(r["plate_spread_lsb"]),
       "codes": [int(float(r["code%d" % k])) for k in range(4)]} for r in rows]
mp = metrics("pvt")
assert abs(max(r["bot_max_v"] for r in pv) - 3.335) < 6e-4
assert abs(max(r["spread"] for r in pv) - 0.1393) < 1e-3
dump("f_pvt45.json", {"cells": pv, "counts": counts(mp), "fails": [c[:400] for c in mp["checks"] if c.startswith("FAIL")]})

# ------------------------------------------------------------------ B. the ramp current source
IC = os.path.join(MS, "analog_layout", "ic_source", "data")


def checks(path):
    out = {}
    for line in open(path):
        m = re.match(r"\s*(PASS|FAIL): (.*?): \|?(\w+)\|? = ([-+0-9.e]+) (<=|>=) ([-+0-9.e]+)", line)
        if m:
            out[m.group(3)] = {"verdict": m.group(1), "value": float(m.group(4)), "op": m.group(5), "limit": float(m.group(6))}
    return out


ic = {"pre": checks(os.path.join(IC, "pre", "check.txt")), "pex": checks(os.path.join(IC, "pex", "check.txt"))}
assert ic["pex"]["nom_i_err_pct"]["verdict"] == "FAIL" and abs(ic["pex"]["nom_i_err_pct"]["value"] - 4.827) < 1e-3
assert ic["pex"]["loopff_pm_deg"]["verdict"] == "FAIL" and ic["pex"]["slow_total_pct"]["verdict"] == "FAIL"
ic["n_fail"] = {k: sum(v["verdict"] == "FAIL" for v in ic[k].values()) for k in ("pre", "pex")}
ic["n_all"] = {k: len(ic[k]) for k in ("pre", "pex")}
for k in ("pre", "pex"):
    L = json.load(open(os.path.join(IC, k, "loop.json")))
    ic[k + "_loop"] = {c: {"pm": L[c]["pm_deg"], "fu_khz": L[c]["f_unity_khz"], "dc_db": L[c]["loop_dc_db"]} for c in L}
    pr = list(csv.DictReader(open(os.path.join(IC, k, "pvt.csv"))))
    ic[k + "_pvt"] = [{"case": r["case"], "i_err_pct": float(r["i_err_pct"])} for r in pr]
    b = np.loadtxt(os.path.join(IC, k, "loop_bode.csv"), delimiter=",", skiprows=1)
    ic[k + "_bode"] = {"f": b[:, 0].tolist(), "mag": b[:, 1].tolist(), "ph": b[:, 2].tolist()}
    mc = json.load(open(os.path.join(IC, k, "mc.json")))
    ic[k + "_mc"] = mc
ab = json.load(open(os.path.join(IC, "sens", "ablation.json")))
ic["ablation"] = {k: {"i_err_pct": v["i_err_pct"], "pm_ff_deg": v["pm_ff_deg"], "pm_deg": v["pm_deg"]} for k, v in ab.items()}
ps = json.load(open(os.path.join(IC, "pex_summary.json")))
ic["c_ff"] = {n: ps["ctot_magic_ff"][n] for n in ("ct", "a", "vg", "fh1", "fh2", "dl")}
ic["c_unit_ff"] = 54.52
ic["macro_ramp_gain_err_pct"] = {k: ref[k]["ramp_gain_err_pct"] for k in ("sch", "lay_tt", "lay_ss", "lay_ff")}
dump("f_ic.json", ic)

# ------------------------------------------------------------------ C. comparator offset check
rr = [r for r in csv.DictReader(open(os.path.join(MS, "comparator", "data", "pvt_offset_lin.csv"))) if r["variant"] == "sw"]
cm = metrics("cmp_pvt")
cells = []
for cell in dict.fromkeys(r["cell"] for r in rr):
    d = [r for r in rr if r["cell"] == cell and r["sample"] != "nom" and r["level_lsb"] == "40.5"]
    off = {r["sample"]: float(r["code_offset_lsb"]) for r in d if r["sample"] not in ("0",)}
    und = [r["sample"] for r in rr if r["cell"] == cell and r["code_offset_lsb"] == "nan"]
    key = "lin_%s_undecided" % cell.replace(".", "p")
    cells.append({"cell": cell, "offsets": list(off.values()), "undecided_samples": und,
                  "undecided": int(cm["metrics"].get(key, -1)),
                  "off_of_undecided": [off[s] for s in und if s in off]})
cmp_ = {"cells": cells, "counts": counts(cm), "fails": [c for c in cm["checks"] if c.startswith("FAIL")],
        "worst_level_spread_lsb": cm["metrics"]["lin_worst_level_spread_lsb"],
        "levels_lsb": sorted({float(r["level_lsb"]) for r in rr})}
assert sum(c["undecided"] for c in cells) == 2
dump("f_cmp.json", cmp_)

# ------------------------------------------------------------------ D. one-cell noise
nm = metrics("noise")
mm = nm["metrics"]
noise = {"counts": counts(nm), "fails": [c for c in nm["checks"] if c.startswith("FAIL")], "share": mm["ct_noise_share_lsb"],
         "c16": {"sigma": mm["ct_c16_sigma_lsb"], "ci": mm["ct_c16_sigma_ci95_lsb"], "conv": mm["ct_c16_conversions"],
                 "groups": {g: mm.get("ct_c16_g_%s_sigma_lsb" % g) for g in ("sw", "cmp", "ramp", "ff")}},
         "c240": {"sigma": mm["ct_c240_sigma_lsb"], "ci": mm["ct_c240_sigma_ci95_lsb"], "conv": mm["ct_c240_conversions"],
                  "groups": {g: mm.get("ct_c240_g_%s_sigma_lsb" % g) for g in ("sw", "cmp", "ramp", "ff")}},
         "tol_ratio": mm["ct_tol_sigma_ratio"], "tol_tol": mm["ct_tol_ratio_tol"], "tol_conv": mm["ct_tol_conversions"],
         "tol_dmean": mm["ct_tol_dmean_lsb"], "band_ratio": mm["ct_band_sigma_ratio"], "wall_h": mm["ct_sim_wall_s"] / 3600.0,
         "pex_run_has_metrics": os.path.exists(os.path.join(ROOT, "runs", "cell-trannoise-pex", "20261130T191714Z", "metrics.json"))}
dump("f_noise.json", noise)

# ------------------------------------------------------------------ F. stale / by design / thin margins
bl, bo = metrics("bias_last"), metrics("bias_ok")
other = {
    "bias_last": {"counts": counts(bl), "fails": [c[:500] for c in bl["checks"] if c.startswith("FAIL")]},
    "bias_ok": {"counts": counts(bo)},
    "floorplan": {"counts": counts(metrics("floorplan")), "fails": [c for c in metrics("floorplan")["checks"] if c.startswith("FAIL")]},
    "lvs": {"counts": counts(metrics("lvs")), "fails": [c for c in metrics("lvs")["checks"] if c.startswith("FAIL")]},
    "ramp_xtalk": metrics("ramp")["metrics"].get("adc4_xts_d24_lsb"),
    "ramp_slow_margin": metrics("ramp")["metrics"].get("size_slow_margin_cell_pct"),
    "ic_slow_total_pre": metrics("ic")["metrics"].get("slow_total_pct"),
    "ic_pm_ff_pre": metrics("ic")["metrics"].get("loopff_pm_deg"),
}
dump("f_other.json", other)
print("counts", ref["counts"], ic["n_fail"], cmp_["counts"], noise["counts"], other["bias_last"]["counts"])
