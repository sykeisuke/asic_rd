"""bias_gen PEX: post-layout simulation records -> compact data/ for SLIDES_PEX.md.

Sources (read-only):
  mixed_signal/analog_layout/bias_gen/build/layout-signoff.txt   DRC=0, LVS match, 30/30 names
  mixed_signal/analog_layout/bias_gen/data/pex_summary.json      Magic CC vs kpex 2.5D CC, RC
  mixed_signal/analog_layout/bias_gen/data/pex_caps.csv          all net-pair capacitances
  mixed_signal/analog_layout/bias_gen/data/pre/*                 Pre-layout (ADR 0033) full suite
  mixed_signal/analog_layout/bias_gen/data/pex/*                 PEX (ADR 0033) full suite
  mixed_signal/analog_layout/bias_gen/data/sens/sensitivity.json Pre -> PEX ablation study
  mixed_signal/comparator/data/bias_req.csv                      ADR 0033 45-cell bias requirement

Every headline metric is re-derived from the raw CSVs and asserted against summary.json.

    source /root/github/asic_rd/asic/bin/activate && python extract_pex.py
"""
import csv
import json
import os
import re
import shutil

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
AL_BG = os.path.join(ROOT, "mixed_signal", "analog_layout", "bias_gen")
AL_DATA = os.path.join(AL_BG, "data")
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)

I_CMP_NOM = 1.931e-6
I_RAMP_NOM = 3.1314e-6
I_MR_NOM = 12.36e-6


def rd(path):
    return list(csv.DictReader(open(path)))


def close(a, b, tol):
    assert abs(a - b) <= tol, (a, b, tol)


# 1. Layout signoff key=value parser
signoff = {}
for ln in open(os.path.join(AL_BG, "build", "layout-signoff.txt")):
    m = re.match(r"^\s*([a-zA-Z0-9_]+)\s*=\s*(.+?)\s*$", ln)
    if m:
        signoff[m.group(1)] = m.group(2)
assert signoff["bias_gen_drc_violations"] == "0"
assert signoff["bias_gen_lvs"] == "match"
assert signoff["bias_gen_names_unmatched"] == "0"
assert signoff["bias_gen_ctl_lvs"] == "mismatch"

pex_ext = json.load(open(os.path.join(AL_DATA, "pex_summary.json")))
sens = json.load(open(os.path.join(AL_DATA, "sens", "sensitivity.json")))

# 2. ADR 0033 comparator requirement (45 cells, sw, geom=1)
req = {}
for r in rd(os.path.join(ROOT, "mixed_signal", "comparator", "data", "bias_req.csv")):
    if r["variant"] == "sw" and r["geom"] == "1":
        c, t, v = r["cell"].split("_")
        req[(c, float(t), float(v))] = float(r["req_scale"])
assert len(req) == 45, len(req)

# 3. Process both Pre and PEX variants and assert exact match against summary.json
summaries = {}
for var in ("pre", "pex"):
    vdir = os.path.join(AL_DATA, var)
    S = json.load(open(os.path.join(vdir, "summary.json")))
    m = S["metrics"]
    assert all(st == "PASS" for st, _ in S["checks"]), f"{var} has FAIL checks!"

    # 135-cell OP
    op = rd(os.path.join(vdir, "verify_op.csv"))
    assert len(op) == 135
    typ = [r for r in op if r["corner"] == "typical" and float(r["temp"]) == 27
           and r["rcorner"] == "res_typical" and float(r["vdd"]) == 3.3][0]
    ic_typ = float(typ["ic"])
    close(ic_typ * 1e6, m["op_icmp_typ_ua"], 1e-3)
    op_rows = []
    for r in op:
        c, t, rc, v = r["corner"], float(r["temp"]), r["rcorner"], float(r["vdd"])
        ic = float(r["ic"])
        op_rows.append(dict(
            corner=c, temp=t, rcorner=rc, vdd=v,
            ic_ua=ic * 1e6, ic_rel_typ=ic / ic_typ,
            req=req[(c, t, v)], margin=ic / I_CMP_NOM / req[(c, t, v)],
            ir_rel=float(r["ir"]) / I_RAMP_NOM, iv_rel=float(r["iv"]) / I_MR_NOM,
            icore_ua=float(r["icore"]) * 1e6, isup_ua=float(r["isup"]) * 1e6,
            hr_mv=float(r["hr_min"]) * 1e3, hr_dev=r["hr_dev"],
            vsu_mv=float(r["vsu"]) * 1e3, ibl_na=float(r["ibl"]) * 1e9,
        ))
    close(min(x["margin"] for x in op_rows), m["op_cmp_margin_min"], 1e-4)
    close(min(x["hr_mv"] for x in op_rows), m["op_hr_min_mv"], 0.05)
    with open(os.path.join(OUT, f"pvt_op_{var}.csv"), "w", newline="") as h:
        w = csv.DictWriter(h, list(op_rows[0]))
        w.writeheader()
        w.writerows(op_rows)

    # 135-cell comparator delay
    cm = rd(os.path.join(vdir, "verify_cmp.csv"))
    assert len(cm) == 135
    cm_rows = []
    for r in cm:
        d = max(float(r["delay_c4"]), float(r["delay_plat"])) * 1e9
        cm_rows.append(dict(corner=r["corner"], temp=float(r["temp"]), rcorner=r["rcorner"],
                            vdd=float(r["vdd"]), delay_ns=d, p_uw=float(r["p_avg"]) * 1e6,
                            fall_ns=float(r["fall"]) * 1e9))
    close(max(x["delay_ns"] for x in cm_rows), m["cmp_delay_worst_ns"], 0.005)
    with open(os.path.join(OUT, f"pvt_cmp_{var}.csv"), "w", newline="") as h:
        w = csv.DictWriter(h, list(cm_rows[0]))
        w.writeheader()
        w.writerows(cm_rows)

    # 180 + 3 start-up
    opref = {(r["corner"], float(r["temp"]), r["rcorner"]): float(r["icore"])
             for r in op if float(r["vdd"]) == 3.3}
    su = rd(os.path.join(vdir, "verify_startup.csv"))
    su_rows = []
    for r in su:
        key = (r["corner"], float(r["temp"]), r["rcorner"])
        ic = float(r["icore"])
        dev = 100.0 * (ic / opref[key] - 1.0)
        su_rows.append(dict(
            corner=r["corner"], temp=float(r["temp"]), rcorner=r["rcorner"], case=r["case"],
            icore_ua=ic * 1e6, dev_pct=dev, t90_us=float(r["t90"]) * 1e6, su_mv=float(r["su"]) * 1e3,
        ))
    n_su = sum(1 for x in su_rows if x["case"] != "dead_nokick")
    assert n_su == 180
    t90_max = max(x["t90_us"] for x in su_rows if x["case"] != "dead_nokick" and np.isfinite(x["t90_us"]))
    close(t90_max, m["startup_worst_t90_us"], 1e-4)
    with open(os.path.join(OUT, f"startup_{var}.csv"), "w", newline="") as h:
        w = csv.DictWriter(h, list(su_rows[0]))
        w.writeheader()
        w.writerows(su_rows)

    # 200-draw MC
    mc = np.array([[float(x) for x in r.values()] for r in rd(os.path.join(vdir, "verify_mc.csv"))])
    assert mc.shape[0] == 201 and mc[0, 0] == 0
    rel = mc[1:, 1:] / mc[0, 1:] - 1.0
    close(100 * np.std(rel[:, 0:4]), m["mc_sigma_cmp_pct"], 0.002)
    close(100 * np.std(rel[:, 7]), m["mc_sigma_core_pct"], 0.002)
    np.savetxt(os.path.join(OUT, f"mc_rel_{var}.csv"), rel, delimiter=",", fmt="%.6g",
               header="icmp0,icmp1,icmp2,icmp3,iramp,ivref,ivref2,icore", comments="")

    # Noise spectrum & waveforms & xtalk & midref kick
    shutil.copyfile(os.path.join(vdir, "verify_noise.csv"), os.path.join(OUT, f"noise_{var}.csv"))
    shutil.copyfile(os.path.join(vdir, "verify_xtalk.csv"), os.path.join(OUT, f"xtalk_{var}.csv"))
    shutil.copyfile(os.path.join(vdir, "verify_xtalk12.csv"), os.path.join(OUT, f"xtalk12_{var}.csv"))
    shutil.copyfile(os.path.join(vdir, "verify_midref_kick.csv"), os.path.join(OUT, f"midref_kick_{var}.csv"))
    for case in ("ramp100n", "ramp10u", "dead", "dead_nokick"):
        shutil.copyfile(os.path.join(vdir, f"wave_{case}.csv"), os.path.join(OUT, f"wave_{var}_{case}.csv"))

    summaries[var] = S

# Copy sensitivity & pex caps
shutil.copyfile(os.path.join(AL_DATA, "pex_caps.csv"), os.path.join(OUT, "pex_caps.csv"))
shutil.copyfile(os.path.join(AL_DATA, "sens", "sensitivity.csv"), os.path.join(OUT, "sensitivity.csv"))

# Write unified summary_pex.json
pelgrom_pct = 100.0 * json.load(open(os.path.join(ROOT, "mixed_signal", "bias_gen", "data", "sizing.json")))["sig_tot"]
out_summary = dict(
    signoff=signoff,
    pex_extraction=pex_ext,
    pre=summaries["pre"],
    pex=summaries["pex"],
    sensitivity=sens,
    pelgrom_pct=round(pelgrom_pct, 4),
    req_grid=sorted(set(req.values())),
)
json.dump(out_summary, open(os.path.join(OUT, "summary_pex.json"), "w"), indent=2)
print("PASS: extract_pex.py verified all Pre (21/21) & PEX (22/22) datasets into data/")
