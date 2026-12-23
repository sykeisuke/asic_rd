"""extract_pareto.py -- bias_gen sizing Pareto frontier -> ./data/pareto.json.

Sources (read only):
  mixed_signal/bias_gen/data/stage_a.csv        855 Stage A table-feasible candidates
  mixed_signal/bias_gen/data/stage_a_front.csv  33 Stage A Pareto front points
  mixed_signal/bias_gen/data/stage_b.csv        33 Stage B ngspice-verified points (135 PVT cells + noise)
  mixed_signal/bias_gen/data/sizing.json        kneedle-selected optimum (a016)

Run (host venv): python extract_pareto.py
"""
import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLK = os.path.join(ROOT, "mixed_signal", "bias_gen")
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)


def rd(path):
    return list(csv.DictReader(open(path)))


def pareto(rows, kx, ky):
    pts = sorted(rows, key=lambda r: (r[kx], r[ky]))
    front, best = [], np.inf
    for r in pts:
        if r[ky] < best - 1e-12:
            front.append(r)
            best = r[ky]
    return front


sa = [dict(area=round(float(r["area"]), 1), p_sys_uw=round(float(r["p_sys"]) * 1e6, 2),
           L=float(r["L"]), K=int(float(r["K"])), sig_tot_pct=round(float(r["sig_tot"]) * 100, 3))
      for r in rd(os.path.join(BLK, "data", "stage_a.csv"))]

saf = [dict(area=round(float(r["area"]), 1), p_sys_uw=round(float(r["p_sys"]) * 1e6, 2),
            L=float(r["L"]), K=int(float(r["K"])))
       for r in rd(os.path.join(BLK, "data", "stage_a_front.csv"))]

sb = [dict(tag=r["tag"], area=round(float(r["area"]), 1), p_sys_uw=round(float(r["p_sys"]) * 1e6, 2),
           L=float(r["L"]), wf=float(r["wf"]), K=int(float(r["K"])),
           na=int(float(r["na"])), npm=int(float(r["npm"])), nr=int(float(r["nr"])),
           nc=int(float(r["nc"])), nm=int(float(r["nm"])),
           s_pvt=round(float(r["s_pvt"]), 4), sig_tot_pct=round(float(r["sig_tot"]) * 100, 3),
           s_c=round(float(r["s_c"]), 4), noise_lsb=round(float(r["noise_lsb"]), 5),
           noise_ok=bool(int(r["noise_ok"])))
      for r in rd(os.path.join(BLK, "data", "stage_b.csv"))]

sz = json.load(open(os.path.join(BLK, "data", "sizing.json")))

# Exact Stage B Pareto front and kneedle selection from size_bg.py lines 358-366
fb = pareto([r for r in sb if r["noise_ok"]], "area", "p_sys_uw")
A = np.array([r["area"] for r in fb])
P = np.array([r["p_sys_uw"] for r in fb])
an = (A - A.min()) / max(np.ptp(A), 1e-12)
pn = (P - P.min()) / max(np.ptp(P), 1e-12)
k_idx = int(np.argmax(1.0 - an - pn))
sel = fb[k_idx]

assert abs(sel["area"] - sz["area"]) < 0.2 and abs(sel["p_sys_uw"] - sz["p_sys"] * 1e6) < 0.2, (sel, sz)

out = dict(
    chosen=sel,
    knee_idx=k_idx,
    stats=dict(
        n_stage_a=len(sa), n_stage_a_front=len(saf),
        n_stage_b=len(sb), n_stage_b_noise_ok=sum(r["noise_ok"] for r in sb),
        n_stage_b_front=len(fb),
    ),
    constraints=dict(
        noise_max_lsb=0.099,
        noise_alloc_lsb=0.110,
        l_max_um=1.0,
        ramp_tol_pct=5.0,
        n_sigma=3.0,
        n_pvt_cells=135,
    ),
    stage_a=sa,
    stage_a_front=saf,
    stage_b=sb,
    stage_b_front=fb,
)
json.dump(out, open(os.path.join(OUT, "pareto.json"), "w"), indent=1)
print("wrote bias_gen/data/pareto.json: %d Stage-A -> %d front -> %d/%d Stage-B noise_ok -> %d Pareto pts, knee=%s (%.0f um2, %.1f uW)"
      % (len(sa), len(saf), out["stats"]["n_stage_b_noise_ok"], len(sb), len(fb), sel["tag"], sel["area"], sel["p_sys_uw"]))
