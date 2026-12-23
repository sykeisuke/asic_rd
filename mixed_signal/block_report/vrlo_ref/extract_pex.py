#!/usr/bin/env python3
"""Extract verified Pre-layout vs PEX data for block_report/vrlo_ref/SLIDES_PEX.md.

Reads exclusively from:
  - mixed_signal/analog_layout/vrlo_ref/data/{pre,pex,sens}/*
  - mixed_signal/analog_layout/vrlo_ref/data/pex_summary.json
  - mixed_signal/analog_layout/vrlo_ref/data/rev1_before_fix.json
  - mixed_signal/analog_layout/vrlo_ref/build/layout-signoff.txt
and writes structured files into block_report/vrlo_ref/data/ with strict
assertions against the simulation summaries. Never modifies data/ or SLIDES.md.
"""
import csv
import json
import os
import re
import shutil

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MS = os.path.abspath(os.path.join(HERE, "..", ".."))
AL = os.path.join(MS, "analog_layout", "vrlo_ref")
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)

LSB = 1.5 / 256.0  # 5.859375 mV allocation unit


def parse_kv(path: str) -> dict:
    d = {}
    for ln in open(path):
        m = re.match(r"^([a-zA-Z0-9_]+)\s*=\s*(.+)$", ln.strip())
        if m:
            d[m.group(1)] = m.group(2).strip()
    return d


def build_pvt_csv(var: str):
    tr = json.load(open(os.path.join(AL, "data", var, "verify_tran.json")))
    lp = json.load(open(os.path.join(AL, "data", var, "verify_loop.json")))
    pm_map = {(r["cell"], r["state"]): r for r in lp}
    rows = []
    for r in tr:
        cell = r["cell"]
        parts = cell.split("/")
        corner = parts[0]
        temp = float(parts[1].replace(" C", ""))
        vdd = float(parts[2].replace(" V", ""))
        span = "/".join(parts[3:]) if len(parts) > 3 else ""
        lr = pm_map[(cell, "reset")]
        lm = pm_map[(cell, "ramp")]
        rows.append(dict(
            cell=cell, corner=corner, temp=temp, vdd=vdd, span=span,
            err_mv=r["err"] * 1e3,
            start_mv=r["start"] * 1e3,
            kick_mv=r["kick"] * 1e3,
            rec_mv=r["rec"] * 1e3,
            rep_mv=r["rep"] * 1e3,
            vr_pk_v=r["vr_pk"],
            pm_reset_deg=lr["pm"],
            ugb_reset_mhz=lr["ugb"] / 1e6,
            pm_ramp_deg=lm["pm"],
            ugb_ramp_mhz=lm["ugb"] / 1e6,
        ))
    assert len(rows) == 49, len(rows)
    out_p = os.path.join(OUT, f"pvt_{var}.csv")
    with open(out_p, "w", newline="") as fo:
        w = csv.DictWriter(fo, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


def extract_wave(var: str):
    """Subsample wave_ramp.csv cleanly and compute start-up / S1-kick / dump events."""
    raw = np.loadtxt(os.path.join(AL, "data", var, "wave_ramp.csv"), skiprows=1)
    case = json.load(open(os.path.join(AL, "data", var, "wave_case.json")))
    t, vr, vl = raw[:, 0], raw[:, 1], raw[:, 2]
    # Compute settled start-up time (last point where |vrlo - settled| > 0.05 LSB)
    m_pre = t <= case["tconn"] - 20e-9
    v_set = float(np.interp(case["tconn"] - 50e-9, t, vl))
    bad_idx = np.where(m_pre & (np.abs(vl - v_set) > 0.05 * LSB))[0]
    t_start_us = float(t[bad_idx[-1]] * 1e6) if len(bad_idx) else 0.0
    # S1 kick residual at TR
    vr0 = float(np.interp(case["tconn"] - 2e-9, t, vr))
    vl0 = float(np.interp(case["tconn"] - 2e-9, t, vl))
    m_s1 = (t >= case["tconn"]) & (t <= case["tr"])
    s1_vr_pk_mv = float((vr[m_s1].max() - vr0) * 1e3)
    s1_vl_pk_mv = float((vl[m_s1].max() - vl0) * 1e3)
    s1_res_tr_mv = float((np.interp(case["tr"], t, vr) - vr0) * 1e3)
    # Dump peak and recovery to 0.05 LSB (6.70 mV grid = 0.335 mV, and 5.86 mV alloc = 0.293 mV)
    m_dmp = t >= case["trst2"]
    vl_pk_v = float(vl[m_dmp].max())
    vr_top_v = float(np.interp(case["trst2"] - 2e-9, t, vr))
    bad_rec = np.where(m_dmp & (np.abs(vr - vr0) > 0.05 * LSB))[0]
    rec_ns = float((t[bad_rec[-1]] - case["trst2"]) * 1e9) if len(bad_rec) else 0.0

    # Keep dense points in the 3 plotted windows: [0..tconn], [tconn-40n..tr+80n], [trst2-100n..tstop]
    keep = (t <= case["tconn"] - 10e-9) | ((t >= case["tconn"] - 40e-9) & (t <= case["tr"] + 80e-9)) | (t >= case["trst2"] - 100e-9)
    sub = raw[keep]
    # Decimate lightly only if > 6000 rows while keeping event neighborhoods dense
    if sub.shape[0] > 8000:
        idx = np.unique(np.concatenate([
            np.where((sub[:, 0] >= case["tconn"] - 30e-9) & (sub[:, 0] <= case["tr"] + 60e-9))[0],
            np.where((sub[:, 0] >= case["trst2"] - 50e-9) & (sub[:, 0] <= case["trst2"] + 600e-9))[0],
            np.arange(0, sub.shape[0], 3),
        ]))
        sub = sub[idx]
    np.savetxt(os.path.join(OUT, f"wave_{var}.csv"), sub[:, :3], delimiter=",",
               header="time_s,vramp_v,vrlo_v", comments="")
    ev = dict(case, vrlo_settled_v=round(v_set, 6), vrlo_start_us=round(t_start_us, 3),
              s1_vr_pk_mv=round(s1_vr_pk_mv, 3), s1_vl_pk_mv=round(s1_vl_pk_mv, 3),
              s1_res_tr_mv=round(s1_res_tr_mv, 4), vramp_top_v=round(vr_top_v, 4),
              vrlo_peak_v=round(vl_pk_v, 4), rec_0p05alloc_ns=round(rec_ns, 1))
    json.dump(ev, open(os.path.join(OUT, f"wave_events_{var}.json"), "w"), indent=2)
    return ev


def main():
    pre = json.load(open(os.path.join(AL, "data", "pre", "summary.json")))
    pex = json.load(open(os.path.join(AL, "data", "pex", "summary.json")))
    px = json.load(open(os.path.join(AL, "data", "pex_summary.json")))
    ab = json.load(open(os.path.join(AL, "data", "sens", "ablation.json")))
    rev1 = json.load(open(os.path.join(AL, "data", "rev1_before_fix.json")))
    sign = parse_kv(os.path.join(AL, "build", "layout-signoff.txt"))

    assert pre["n_fail"] == 0 and pre["n_pass"] == 38, pre
    assert pex["n_fail"] == 0 and pex["n_pass"] == 39, pex
    assert int(sign["vrlo_ref_drc_violations"]) == 0
    assert sign["vrlo_ref_lvs"] == "match"
    assert int(sign["vrlo_ref_names_unmatched"]) == 0
    assert sign["vrlo_ref_ctl_lvs"] == "mismatch"

    pvt_pre = build_pvt_csv("pre")
    pvt_pex = build_pvt_csv("pex")
    # Assert PVT tables agree with summary JSON
    assert abs(max(r["rec_mv"] for r in pvt_pex) - pex["metrics"]["tran_rec_worst_mv"]) < 1e-3
    assert abs(min(r["pm_ramp_deg"] for r in pvt_pex) - pex["metrics"]["loop_ramp_pm_min_deg"]) < 1e-2

    ev_pre = extract_wave("pre")
    ev_pex = extract_wave("pex")

    for var in ("pre", "pex"):
        for fn in ("mc_typ.csv", "nz_vrlo_typ.csv", "psr_typ.csv", "op_devices.csv"):
            shutil.copy2(os.path.join(AL, "data", var, fn), os.path.join(OUT, f"{var}_{fn}"))

    summary = dict(
        lsb_alloc_mv=round(LSB * 1e3, 4),
        layout=dict(
            width_um=float(sign["vrlo_ref_width_um"]),
            height_um=float(sign["vrlo_ref_height_um"]),
            area_um2=float(sign["vrlo_ref_area_um2"]),
            fingers_real=int(sign["vrlo_ref_fingers_real"]),
            fingers_dummy=int(sign["vrlo_ref_fingers_dummy"]),
            res_real=int(sign["vrlo_ref_resistors_real"]),
            res_dummy=int(sign["vrlo_ref_resistors_dummy"]),
            tap_contacts=int(sign["vrlo_ref_tap_contacts"]),
            centroid_worst_um=float(sign["vrlo_ref_centroid_worst_um"]),
            drc_violations=int(sign["vrlo_ref_drc_violations"]),
            lvs=sign["vrlo_ref_lvs"],
            ctl_lvs=sign["vrlo_ref_ctl_lvs"],
        ),
        pex_extraction=px,
        pre=pre,
        pex=pex,
        ablation=ab,
        rev1_before_fix=rev1,
        wave_pre=ev_pre,
        wave_pex=ev_pex,
    )
    json.dump(summary, open(os.path.join(OUT, "summary_pex.json"), "w"), indent=2)
    print(f"extract_pex.py OK: Pre {pre['n_pass']}/{pre['n_checks']} PASS, "
          f"PEX {pex['n_pass']}/{pex['n_checks']} PASS, "
          f"wave start Pre/PEX = {ev_pre['vrlo_start_us']}/{ev_pex['vrlo_start_us']} us, "
          f"rec = {ev_pre['rec_0p05alloc_ns']}/{ev_pex['rec_0p05alloc_ns']} ns")


if __name__ == "__main__":
    main()
