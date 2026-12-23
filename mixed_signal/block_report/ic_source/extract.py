"""extract.py -- ic_source (I/C current source): run records -> compact data in ./data/.

Sources (read only; files under work/ are parsed here, never printed):
  runs/ic-source/20261106T052524Z/metrics.json   the record (29 checks, pass)
  mixed_signal/ic_source/data/pvt.csv            45 PVT cells (current error, headroom, start)
  mixed_signal/ic_source/data/mc.csv             100 mismatch draws (current error)
  mixed_signal/ic_source/data/op.csv             the named cases (nom, corners, duty, MIM, ramp level)
  mixed_signal/ic_source/work/cases/nom/wave.csv the typical transient: i(vld), v(a), v(vg), 70 us,
                                                 cold supply, 20 MHz clock from 150 ns, ramp node at 1.2 V
  mixed_signal/ic_source/work/cases/mc_*/red.txt the start-up time of each mismatch draw
All dated 2026-11-06 05:2x-07:58Z, the record's run.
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
BLK = os.path.join(ROOT, "mixed_signal", "ic_source")
RUN = "runs/ic-source/20261106T052524Z"
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)

met = json.load(open(os.path.join(ROOT, RUN, "metrics.json")))
M = met["metrics"]
rec = {"run": RUN, "pass": met["pass"], "n_checks": len(met["checks"]),
       "n_fail": sum(1 for c in met["checks"] if c.startswith("FAIL"))}
rec.update({k: v for k, v in M.items() if not re.match(r"^(rlo|rhi|rhis|rhiw|rhif|d45|d55|v30|v36|mss|mff|slow|fast"
                                                         r"|loop|loophi|loopss|loopff)_", k)})
for k in ("loop_pm_deg", "loopss_pm_deg", "loopff_pm_deg", "loophi_pm_deg", "loop_f_unity_khz",
          "loopss_f_unity_khz", "loopff_f_unity_khz", "loop_loop_dc_db", "mss_i_err_pct", "mff_i_err_pct",
          "d45_i_err_pct", "d55_i_err_pct", "v30_i_err_pct", "v36_i_err_pct", "rhi_hr_min_mv", "rhis_hr_min_mv",
          "rhiw_hr_min_mv", "rhif_hr_min_mv", "slow_i_err_pct", "fast_i_err_pct"):
    rec[k] = M[k]
mm = re.search(r"slow_total_pct = ([0-9.]+)", " ".join(met["checks"]))
rec["slow_total_pct"] = float(mm.group(1))
rec["sizing"] = json.load(open(os.path.join(BLK, "data", "sizing.json")))
json.dump(rec, open(os.path.join(OUT, "record.json"), "w"), indent=1)

CHK = re.compile(r"^(PASS|FAIL): (.*?): \|?([a-z0-9_]+)\|? = ([-+0-9.eE]+) (<=|>=) ([-+0-9.eE]+)")
with open(os.path.join(OUT, "checks.csv"), "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["verdict", "text", "metric", "value", "op", "limit"])
    for c in met["checks"]:
        m = CHK.match(c)
        if m:
            wr.writerow(m.groups())
print("record %s: %d checks" % (RUN, rec["n_checks"]))

# ---------------------------------------------------------------- PVT
rows = list(csv.DictReader(open(os.path.join(BLK, "data", "pvt.csv"))))
with open(os.path.join(OUT, "pvt.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["case", "corner", "temp", "vdd", "i_err_pct", "hr_min_mv", "hr_min_dev", "t_start_us", "i_out_ua",
                "va_err_mv", "p_avdd_uw", "p_dvdd_uw"])
    for r in rows:
        m = re.match(r"pvt_(\w+?)_(\d+)c_(\d)p(\d)v", r["case"])
        w.writerow([r["case"], m.group(1), int(m.group(2)), float(m.group(3) + "." + m.group(4)), r["i_err_pct"],
                    r["hr_min_mv"], r["hr_min_dev"], r["t_start_us"], r["i_out_ua"], r["va_err_mv"],
                    r["p_avdd_uw"], r["p_dvdd_uw"]])
print("pvt.csv: %d cells" % len(rows))

# ---------------------------------------------------------------- MC: current error + start-up per draw
err = np.loadtxt(os.path.join(BLK, "data", "mc.csv"), skiprows=1)
ts = {}
for p in glob.glob(os.path.join(BLK, "work", "cases", "mc_*", "red.txt")):
    k = int(re.search(r"mc_(\d+)", p).group(1))
    for line in open(p):
        m = re.match(r"mc_\d+_t_start_us = ([-+0-9.eE]+)", line)
        if m:
            ts[k] = float(m.group(1))
with open(os.path.join(OUT, "mc.csv"), "w") as f:
    f.write("i_err_pct\n" + "".join("%.5f\n" % e for e in err))
with open(os.path.join(OUT, "mc_start.csv"), "w") as f:
    f.write("draw,t_start_us\n" + "".join("%d,%.3f\n" % (k, ts[k]) for k in sorted(ts)))
print("mc: %d draws, sigma %.4f %%; start-up of %d draws, max %.2f us"
      % (len(err), np.std(err, ddof=1), len(ts), max(ts.values())))

# ---------------------------------------------------------------- typical waveform (nom)
w = np.loadtxt(os.path.join(BLK, "work", "cases", "nom", "wave.csv"))
t, i, va, vg = w[:, 0], w[:, 1], w[:, 3], w[:, 5]       # i(vld): the current into the ramp node (positive)
# full start-up at 10 ns resolution (one-period moving average and raw), last 300 ns at full resolution
n = 25
ia = np.convolve(i, np.ones(n) / n, mode="same")
ia[:n] = np.nan
ia[-n:] = np.nan
sel = (np.arange(len(t)) % 5 == 0)
np.savetxt(os.path.join(OUT, "wave_start.csv"), np.column_stack([t[sel], i[sel], ia[sel], va[sel], vg[sel]]),
           delimiter=",", header="t,i_out,i_avg,va,vg", comments="", fmt="%.7e")
z = t >= t[-1] - 300e-9
np.savetxt(os.path.join(OUT, "wave_zoom.csv"), np.column_stack([t[z], i[z], va[z], vg[z]]), delimiter=",",
           header="t,i_out,va,vg", comments="", fmt="%.8e")
print("wave: %d / %d points; step %.2g s" % (sel.sum(), z.sum(), t[1] - t[0]))
