"""extract.py -- ramp_simple (Ramp): run records -> compact data in ./data/.

Sources (read only; files under work/ are parsed here, never printed):
  runs/ramp-simple/20261118T211331Z/metrics.json   record: size schematic ramp pvt adc4 plot check, all
                                                   re-run 2026-11-18; its src lines re-used from the
                                                   2026-11-13 re-simulation on 792ef670 (container run
                                                   20261113T163227Z), so SRC_RUN is the same record
  mixed_signal/ramp_simple/data/pvt.csv            45 PVT cells x MIM typ / ss / ff
  mixed_signal/ramp_simple/data/adc4_levels.csv    32 levels, four cells on the ramp vs an ideal ramp
  mixed_signal/ramp_simple/data/sizing.json
  mixed_signal/ramp_simple/work/ramp_nom/          the typical waveform (ramp.csv, case.json, residual.csv):
                                                   ideal 0.5452 uA, real vrlo_ref, 4 cells' S1 charge
  mixed_signal/ramp_simple/work/adc4/c*_s, c*_pi   real ic_source / ideal ramp, 32 levels (meas.txt)
  runs/ic-source/20261106T052524Z/metrics.json     the I/C source's current (chain slide)
Run (host venv): python extract.py
"""
import csv
import glob
import json
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLK = os.path.join(ROOT, "mixed_signal", "ramp_simple")
RUN = "runs/ramp-simple/20261118T211331Z"
IC_RUN = "runs/ic-source/20261106T052524Z"
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)


def metrics(run):
    return json.load(open(os.path.join(ROOT, run, "metrics.json")))


# the src lines: re-simulated on 792ef670 in container run 20261113T163227Z (wrapper killed, ph_src
# written 17:34Z), judged in 20261113T173433Z, re-used unchanged by the latest record 20261118T211331Z
# (its report says "src not run this time"), so the latest record is named here.
SRC_RUN = "runs/ramp-simple/20261118T211331Z"
for p in [] if SRC_RUN else sorted(glob.glob(os.path.join(ROOT, "runs", "ramp-simple", "2*", "metrics.json")), reverse=True):
    m = json.load(open(p))
    rep = " ".join(m.get("reports", []))
    if "adc4_src_inl_lsb" in m["metrics"] and "phase src not run" not in rep:
        SRC_RUN = os.path.relpath(os.path.dirname(p), ROOT).replace(os.sep, "/")
        break

met = metrics(RUN)
M = met["metrics"]
siz = json.load(open(os.path.join(BLK, "data", "sizing.json")))
rec = {"run": RUN, "pass": met["pass"], "n_checks": len(met["checks"]),
       "n_fail": sum(1 for c in met["checks"] if c.startswith("FAIL")), "src_run": SRC_RUN, "ic_run": IC_RUN}
rec.update({k: v for k, v in M.items() if not k.startswith(("n16_", "n64_", "nokick_", "islow_", "ifast_",
                                                             "mimss_", "mimff_", "kick_"))})
for k in ("islow_vr_255_v", "ifast_drop_tr_lsb", "kick_kick3_lsb", "n16_slope_err_pct", "n64_slope_err_pct",
          "mimss_slope_err_pct", "mimff_slope_err_pct", "islow_slope_err_pct"):
    rec[k] = M[k]
if SRC_RUN:
    S = metrics(SRC_RUN)
    rec["src_pass"] = S["pass"]
    rec["src_n_checks"] = len(S["checks"])
    rec["src_n_fail"] = sum(1 for c in S["checks"] if c.startswith("FAIL"))
    for k, v in S["metrics"].items():
        if k.startswith(("adc4_src", "adc4_showp_s", "adc4_lowp_s", "adc4_fine_s", "adc4_xts", "src_")):
            rec["new_" + k] = v
IC = metrics(IC_RUN)["metrics"]
for k in ("nom_i_out_ua", "nom_i_ideal_ua", "nom_i_err_pct", "op_rout_gohm", "op_ripple_ramp_lsb",
          "noise_noise_code255_lsb", "mc_i_3sigma_pct", "pvt_i_err_min_pct", "pvt_i_err_max_pct"):
    rec["ic_" + k] = IC[k]
rec["sizing"] = siz
json.dump(rec, open(os.path.join(OUT, "record.json"), "w"), indent=1)

# every gated check line `PASS|FAIL: <req> ...: |name| = value <= limit` -> checks.csv
CHK = re.compile(r"^(PASS|FAIL): (.*?): \|?([a-z0-9_]+)\|? = ([-+0-9.eE]+) (<=|>=) ([-+0-9.eE]+)")
with open(os.path.join(OUT, "checks.csv"), "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["verdict", "text", "metric", "value", "op", "limit", "run"])
    for run in [RUN] + ([SRC_RUN] if SRC_RUN and SRC_RUN != RUN else []):
        for c in metrics(run)["checks"]:
            mm = CHK.match(c)
            if mm:
                wr.writerow(list(mm.groups()) + [run])
print("record: %s, %d checks, src run %s" % (RUN, rec["n_checks"], SRC_RUN))

# ---------------------------------------------------------------- PVT (45 cells x 3 MIM corners)
rows = list(csv.DictReader(open(os.path.join(BLK, "data", "pvt.csv"))))
with open(os.path.join(OUT, "pvt.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["cell", "corner", "temp", "vdd", "mim", "slope_dev_pct", "inl_end_lsb", "drop_tr_lsb",
                "start_settle_k", "vr_255_v"])
    for r in rows:
        mm = re.match(r"pvt_(\w+?)_(\d+)c_(\d)p(\d)v_(\w+)", r["cell"])
        corner, temp, vdd, mim = mm.group(1), int(mm.group(2)), float(mm.group(3) + "." + mm.group(4)), mm.group(5)
        w.writerow([r["cell"], corner, temp, vdd, mim, r["slope_dev_pct"], r["inl_end_lsb"], r["drop_tr_lsb"],
                    r["start_settle_k"], r["vr_255_v"]])
print("pvt.csv: %d rows" % len(rows))

# ---------------------------------------------------------------- four-cell transfer, ideal current
src = os.path.join(BLK, "data", "adc4_levels.csv")
open(os.path.join(OUT, "adc4_levels.csv"), "w").write(open(src).read())

# ---------------------------------------------------------------- crosstalk vs distance (record)
with open(os.path.join(OUT, "crosstalk.csv"), "w") as f:
    f.write("d_lsb,ramp_share_lsb,without_ramp_lsb\n")
    for tag, dd in (("0p25", 0.25), ("1", 1), ("4", 4), ("16", 16), ("24", 24), ("32", 32), ("64", 64)):
        f.write("%g,%.4f,%.4f\n" % (dd, M["adc4_xtr_d%s_lsb" % tag], M["adc4_xti_d%s_lsb" % tag]))

# ---------------------------------------------------------------- real I/C source, 32 levels (if on disk)
def load_meas(p):
    v = {}
    for line in open(p, errors="replace"):
        mm = re.match(r"^\s*([a-z_][a-z_0-9]*)\s*=\s*([-+0-9.eE]+)", line)
        if mm:
            v[mm.group(1)] = float(mm.group(2))
    return v


cases = [ln.split() for ln in open(os.path.join(BLK, "data", "src_cases.txt")) if ln.strip()]
lv = []
for c in cases:
    if c[0] != "coarse" or not c[1].endswith("_s"):
        continue
    ts, ti = c[1], c[1][:-2] + "_pi"
    ps, pi = (os.path.join(BLK, "work", "adc4", t, "meas.txt") for t in (ts, ti))
    if not (os.path.exists(ps) and os.path.exists(pi)):
        continue
    ms, mi = load_meas(ps), load_meas(pi)
    if not all("code%d" % k in ms and "err_d%d" % k in ms and "err_d%d" % k in mi for k in range(4)):
        continue
    kv = dict(x.split("=") for x in c[2:])
    for k in range(4):
        lv.append((float(kv["POS%d" % k]), ms["p_vr_lo"], ms["p_lsb"], int(ms["code%d" % k]), ms["err_d%d" % k],
                   mi["err_d%d" % k], int(mi["code%d" % k])))
lv.sort()
if lv:
    with open(os.path.join(OUT, "src_levels.csv"), "w") as f:
        f.write("pos,vr_lo,lsb,code_src,err_src_lsb,err_ideal_lsb,code_ideal\n")
        for x in lv:
            f.write("%.4f,%.6f,%.6e,%d,%.6f,%.6f,%d\n" % x)
    print("src_levels.csv: %d levels" % len(lv))
else:
    # the src case directories are gone (the 2026-11-18 adc4 phase rewrote work/adc4); keep the file
    # extracted on 2026-11-13 from container run 20261113T163227Z, whose lines the record re-uses
    assert os.path.exists(os.path.join(OUT, "src_levels.csv")), "no src levels on disk and no kept file"
    print("src_levels.csv: kept (extracted 2026-11-13 from container run 20261113T163227Z)")

# ---------------------------------------------------------------- typical waveform (case nom)
W = os.path.join(BLK, "work", "ramp_nom")
case = json.load(open(os.path.join(W, "case.json")))
d = np.loadtxt(os.path.join(W, "ramp.csv"), skiprows=1)
t, vr, vl, rst = d[:, 0], d[:, 1], d[:, 2], d[:, 3]
keep = np.zeros(len(t), bool)
keep[::6] = True
for a, b in ((case["tconn"] - 50e-9, case["tr"] + 200e-9), (case["trst2"] - 50e-9, case["tstop"])):
    keep |= (t >= a) & (t <= b)
np.savetxt(os.path.join(OUT, "wave.csv"), np.column_stack([t[keep], vr[keep], vl[keep], rst[keep]]),
           delimiter=",", header="t,vramp,vrlo,rst", comments="", fmt="%.7e")
json.dump(case, open(os.path.join(OUT, "wave_case.json"), "w"), indent=1)
res = np.loadtxt(os.path.join(W, "residual.csv"), delimiter=",", skiprows=1)
np.savetxt(os.path.join(OUT, "residual_nom.csv"), res, delimiter=",", header="k,vramp,res_lsb", comments="",
           fmt="%.7g")
print("wave.csv: %d points" % keep.sum())
