"""extract_pareto.py -- vrlo_ref sizing search Pareto data -> ./data/pareto.json.

Sources (read only):
  mixed_signal/vrlo_ref/data/stage_a.csv   800 random-sampled designs simulated in ngspice (typ + ss/85 C/3.0 V)
  mixed_signal/vrlo_ref/data/stage_b.json  Stage B verification in P*A order (p98 rejected by MC, p195 selected)
  mixed_signal/vrlo_ref/data/sizing.json   chosen design p195 (36.8 uW, 3382 um2)

Run (host venv): python extract_pareto.py
"""
import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLK = os.path.join(ROOT, "mixed_signal", "vrlo_ref")
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)

sa_raw = list(csv.DictReader(open(os.path.join(BLK, "data", "stage_a.csv"))))
sb = json.load(open(os.path.join(BLK, "data", "stage_b.json")))
sz = json.load(open(os.path.join(BLK, "data", "sizing.json")))


def pareto_front(rows):
    pts = sorted(rows, key=lambda r: (r["area_um2"], r["power_uw"]))
    fr, best = [], np.inf
    for r in pts:
        if r["power_uw"] < best - 1e-9:
            fr.append(r)
            best = r["power_uw"]
    return fr


def fnum(v):
    x = float(v)
    return x if np.isfinite(x) else None


sa = []
for r in sa_raw:
    pw = fnum(r["power_uw"])
    ar = fnum(r["area_um2"])
    if pw is None or ar is None:
        continue
    sa.append(dict(
        k=int(r["k"]),
        ok=(r["ok"] == "True"),
        ll=float(r["LL"]),
        cdw=float(r["CDW"]),
        area_um2=round(ar, 1),
        power_uw=round(pw, 3),
        pa=round(pw * ar, 1),
        w_kick_mv=round(1e3 * fnum(r["w_kick"]), 4) if fnum(r["w_kick"]) is not None else None,
        w_err_mv=round(1e3 * fnum(r["w_err"]), 3) if fnum(r["w_err"]) is not None else None,
        w_pm0_deg=round(fnum(r["w_pm0"]), 2) if fnum(r["w_pm0"]) is not None else None,
    ))

ok_all = [r for r in sa if r["ok"]]
ok_ll1 = [r for r in ok_all if abs(r["ll"] - 1.0) < 1e-6]
ok_ll05 = [r for r in ok_all if abs(r["ll"] - 0.5) < 1e-6]

front_all = pareto_front(ok_all)
front_ll1 = pareto_front(ok_ll1)

sb_clean = [dict(k=int(x["k"]), area_um2=round(float(x["area_um2"]), 1), power_uw=round(float(x["power_uw"]), 3),
                 pa=round(float(x["power_uw"]) * float(x["area_um2"]), 1),
                 fails=int(x["fails"]), mc_sigma_lsb=round(float(x["mc_sigma_lsb"]), 4),
                 noise_lsb=round(float(x["noise_lsb"]), 4),
                 cells_pass=sum(1 for c in x["cells"] if c["ok"]),
                 cells_total=len(x["cells"])) for x in sb]

sel = next(x for x in sb_clean if x["k"] == sz["stage_a_k"])
assert sel["k"] == 195 and sel["fails"] == 0, sel
assert any(r["k"] == 195 for r in front_ll1), "p195 should lie on the LL=1.0 Pareto front"

# Also check p195 is the lowest P*A among all LL=1.0 Stage A passers
best_ll1_pa = min(ok_ll1, key=lambda r: r["pa"])
assert best_ll1_pa["k"] == 195, best_ll1_pa

out = dict(
    chosen=dict(
        k=sel["k"], area_um2=sel["area_um2"], power_uw=sel["power_uw"], pa=sel["pa"],
        mc_sigma_lsb=sel["mc_sigma_lsb"], noise_lsb=sel["noise_lsb"],
        design=sz["design"],
    ),
    stats=dict(
        n_stage_a=len(sa), n_stage_a_pass=len(ok_all),
        n_pass_ll1=len(ok_ll1), n_pass_ll05=len(ok_ll05),
        n_stage_b=len(sb_clean),
    ),
    constraints=dict(
        eps_mv=0.293, eps_stage_a_w_mv=round(0.85 * 0.293, 3),
        err_mv=11.72, err_stage_a_w_mv=round(0.85 * 11.72, 2),
        pm_min_deg=45.0, mc_stage_b_max_lsb=0.85, mc_spec_max_lsb=1.0,
        noise_stage_b_max_lsb=0.034, noise_spec_max_lsb=0.040,
    ),
    stage_a=sa,
    front_all=front_all,
    front_ll1=front_ll1,
    stage_b=sb_clean,
)
json.dump(out, open(os.path.join(OUT, "pareto.json"), "w"), indent=1)
print("wrote vrlo_ref/data/pareto.json: %d Stage-A (%d pass: %d LL=1, %d LL=0.5), front_ll1=%d pts, chosen=p%d (%.1f uW, %.0f um2)"
      % (len(sa), len(ok_all), len(ok_ll1), len(ok_ll05), len(front_ll1), sel["k"], sel["power_uw"], sel["area_um2"]))
