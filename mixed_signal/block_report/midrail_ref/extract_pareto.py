"""extract_pareto.py -- midrail_ref (ADR 0016 sizing kept device-for-device in midref,
ADR 0021) Pareto data -> ./data/pareto.json.

Sources (read only):
  mixed_signal/midrail_ref/data/sizing.json                          selected design (r0_161135)
  mixed_signal/midrail_ref_bkp/midrail_ref_v2/data/stage_a_front.csv Stage A table Pareto front (8 pts)
  mixed_signal/midrail_ref_bkp/midrail_ref_v2/data/stage_b.json      Final Stage B ngspice front peel (17 pts, 16 PASS)
  mixed_signal/midrail_ref_bkp/midrail_ref_v2/data/stage_b_run1.json Run-1 Stage B ngspice sweep (230 pts, 14 PASS)

Run (host venv): python extract_pareto.py
"""
import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLK = os.path.join(ROOT, "mixed_signal", "midrail_ref")
V2D = os.path.join(ROOT, "mixed_signal", "midrail_ref_bkp", "midrail_ref_v2", "data")
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)
VDD = 3.3

sz = json.load(open(os.path.join(BLK, "data", "sizing.json")))
af = list(csv.DictReader(open(os.path.join(V2D, "stage_a_front.csv"))))
sb = json.load(open(os.path.join(V2D, "stage_b.json")))
sb1 = json.load(open(os.path.join(V2D, "stage_b_run1.json")))


def pareto_mask(pts):
    """pts: Nx2 array (minimise both columns)."""
    n = pts.shape[0]
    keep = np.ones(n, bool)
    for i in np.argsort(pts[:, 0], kind="stable"):
        if keep[i]:
            dom = np.all(pts[i] <= pts, 1) & np.any(pts[i] < pts, 1)
            keep &= ~dom
    return keep


def knee(power, area):
    """Exact knee() from size_v2.py: closest to utopia corner on log-normalised axes."""
    x, y = np.log(power), np.log(area)
    xn = (x - x.min()) / max(np.ptp(x), 1e-12)
    yn = (y - y.min()) / max(np.ptp(y), 1e-12)
    return int(np.argmin(np.hypot(xn, yn)))


def pack_b(r):
    return dict(
        tag=r["tag"],
        idx=int(r["idx"]),
        area_um2=round(float(r["a_area"]), 2),
        power_ng_uw=round(float(r["isup_typ_ua"]) * VDD, 2),
        power_tab_uw=round(float(r["a_power"]) * 1e6, 2),
        hr_f_mv=round(float(r["hr_f_min"]) * 1e3, 2),
        hr_ib_mv=round(float(r["hr_ib_min"]) * 1e3, 2),
        err_max_mv=round(float(r["err_max_mv"]), 2),
        nz_lsb=round(float(r["nz_lsb"]), 4),
        kick_ts_ns=round(max(float(r.get("k_c1_tsr_ns", 0)), float(r.get("k_c2_tsr_ns", 0))), 2),
        passed=bool(r["pass"]),
        fails=list(r.get("fails", [])),
    )


stage_b = [pack_b(r) for r in sb]
stage_b_run1 = [pack_b(r) for r in sb1 if np.isfinite(r.get("isup_typ_ua", np.nan)) and np.isfinite(r.get("a_area", np.nan))]
stage_a_front = [dict(idx=int(float(r["idx"])), area_um2=round(float(r["area"]), 2),
                      power_tab_uw=round(float(r["power"]) * 1e6, 2),
                      hr_f_mv=round(float(r["hr_f"]) * 1e3, 2)) for r in af]

# Compute exact Stage B Pareto front on passing designs (minimise area_um2, power_ng_uw)
good = [r for r in stage_b if r["passed"]]
arr = np.array([[r["power_ng_uw"], r["area_um2"]] for r in good])
m = pareto_mask(arr)
front = sorted([good[i] for i in np.flatnonzero(m)], key=lambda r: r["area_um2"])
k_idx = knee(np.array([r["power_ng_uw"] for r in front]), np.array([r["area_um2"] for r in front]))
sel = front[k_idx]
assert sel["tag"] == sz["stage_b"]["tag"] == "r0_161135", (sel, sz["stage_b"]["tag"])

out = dict(
    chosen=dict(
        tag=sel["tag"],
        area_per_buf_um2=sel["area_um2"],
        area_v3_total_um2=441.0,  # [P] midrail_ref/README.md (MOS 102.8 + full divider 182 + MIM 156.5)
        power_per_buf_uw=round(sz["power_w"] * 1e6, 2),
        power_v3_total_uw=sel["power_ng_uw"],  # 260.3 uW incl. full divider & ideal IB
        hr_f_mv=sel["hr_f_mv"],
        nz_lsb=sel["nz_lsb"],
        kick_ts_ns=sel["kick_ts_ns"],
        err_max_mv=sel["err_max_mv"],
        l_f=sz["design"]["l_f"],
        l_s=sz["design"]["l_s"],
        nf_1=int(sz["design"]["nf_1"]),
        nf_4=int(sz["design"]["nf_4"]),
        i_f_ua=round(sz["design"]["i_f"] * 1e6, 2),
    ),
    stats=dict(
        stage_a_total=180000,
        stage_a_feasible=27592,
        stage_b_total=len(stage_b),
        stage_b_pass=len(good),
        stage_b_front=len(front),
        run1_total=len(stage_b_run1),
        run1_pass=sum(1 for r in stage_b_run1 if r["passed"]),
        run1_fail_hr=sum(1 for r in stage_b_run1 if (not r["passed"]) and ("hr_f" in r["fails"] or r["hr_f_mv"] < 0)),
    ),
    constraints=dict(hr_f_min_mv=0.0, err_max_mv=50.0, kick_ts_max_ns=250.0, nz_max_lsb=0.080),
    stage_a_front=stage_a_front,
    stage_b=stage_b,
    stage_b_front=front,
    stage_b_run1=stage_b_run1,
)
json.dump(out, open(os.path.join(OUT, "pareto.json"), "w"), indent=1)
print("wrote midrail_ref/data/pareto.json: %d Stage-B pass, %d front pts, knee=%s (%.1f um2, %.1f uW, hr=%.1f mV)"
      % (len(good), len(front), sel["tag"], sel["area_um2"], sel["power_ng_uw"], sel["hr_f_mv"]))
