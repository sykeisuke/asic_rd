"""extract.py -- vrlo_ref (V_RLO regulator): run records -> compact data in ./data/.

Sources (read only; nothing under work/ is printed):
  runs/vrlo-ref/20261118T211050Z/metrics.json      the record (41-check set + xtb, pass)
  mixed_signal/vrlo_ref/data/verify_tran.json      49 cells: start / kick / rec / rep / err (V)
  mixed_signal/vrlo_ref/data/verify_loop.json      49 cells x {reset, ramp}: PM, UGB
  mixed_signal/vrlo_ref/data/mc_typ.csv            200 mismatch draws at typical
  mixed_signal/vrlo_ref/data/sizing.json           power, area
  mixed_signal/ramp_simple/work/ramp_nom/ramp.csv  the typical waveform: the real vrlo_ref under the
      73-unit ramp_simple on an ideal 0.5452 uA, four full-scale S1 cells, cold supply
      (written by `./scripts/sim.sh ramp-simple`, run 20261118T211331Z, case `nom`)
The verify / mc / macro data files of vrlo_ref/data carry the 2026-11-18 21:12Z stamp of that record;
ramp_nom/ was rewritten by the ramp-simple record at 2026-11-18 21:13Z.

Run (host venv): python extract.py   -> data/*.csv, data/record.json
"""
import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLK = os.path.join(ROOT, "mixed_signal", "vrlo_ref")
RUN = "runs/vrlo-ref/20261118T211050Z"
WAVE = os.path.join(ROOT, "mixed_signal", "ramp_simple", "work", "ramp_nom")
WAVE_RUN = "runs/ramp-simple/20261118T211331Z"
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)

LSB_ALLOC = 1.5 / 256          # the 5.86 mV unit vrlo_ref's allocations are written in (README s.4.0)


def cellsplit(c):
    p = c.split("/")
    corner, temp, vdd = p[0], int(p[1].split()[0]), float(p[2].split()[0])
    span = "/".join(p[3:]) if len(p) > 3 else ""
    return corner, temp, vdd, span


# ---------------------------------------------------------------- record scalars
met = json.load(open(os.path.join(ROOT, RUN, "metrics.json")))
M = met["metrics"]
siz = json.load(open(os.path.join(BLK, "data", "sizing.json")))
rec = {"run": RUN, "pass": met["pass"], "n_checks": len(met["checks"]),
       "n_fail": sum(1 for c in met["checks"] if c.startswith("FAIL")),
       "lsb_alloc_mv": LSB_ALLOC * 1e3, "power_uw": siz["power_uw"], "area_um2": siz["area_um2"],
       "area_mos": siz["area_mos"], "area_poly": siz["area_poly"], "area_mim": siz["area_mim"],
       "wave_run": WAVE_RUN}
for k in ("op_err_typ_mv", "op_err_min_mv", "op_err_max_mv", "op_ireg_typ_ua", "op_power_typ_uw",
          "tran_kick_worst_mv", "tran_rec_worst_mv", "tran_rep_worst_mv", "tran_err_worst_mv",
          "tran_start_worst_mv", "tran_kick_total_worst_lsb", "tran_vr_pk_max_v", "tran_power_max_uw",
          "loop_reset_pm_min_deg", "loop_ramp_pm_min_deg", "loop_reset_typ_pm_deg", "loop_ramp_typ_pm_deg",
          "loop_reset_typ_ugb_mhz", "loop_ramp_typ_ugb_mhz", "loop_reset_typ_t0_db",
          "noise_typical_27_3p3_lsb", "noise_ss_85_3_lsb", "noise_ff_0_3p6_lsb", "noise_typical_27_3p3_uv",
          "mc_sigma_mv", "mc_sigma_lsb", "mc_mean_mv", "psr_typ_10hz", "psr_typ_1000000hz",
          "macro_shift_lsb", "macro_spread_lsb", "macro_kick_lsb", "macro_rep_diff_max_lsb",
          "macro_code0_real", "macro_code1_real", "macro_code2_real", "macro_code3_real"):
    rec[k] = M[k]
json.dump(rec, open(os.path.join(OUT, "record.json"), "w"), indent=1)

# ---------------------------------------------------------------- 49 PVT / span cells
tran = json.load(open(os.path.join(BLK, "data", "verify_tran.json")))
loop = json.load(open(os.path.join(BLK, "data", "verify_loop.json")))
pm = {(r["cell"], r["state"]): r for r in loop}
with open(os.path.join(OUT, "pvt.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["cell", "corner", "temp", "vdd", "span", "start_mv", "kick_mv", "rec_mv", "rep_mv", "err_mv",
                "vr_pk_v", "ireg_ua", "pm_reset_deg", "pm_ramp_deg", "ugb_reset_mhz", "ugb_ramp_mhz"])
    for r in tran:
        c = r["cell"]
        corner, temp, vdd, span = cellsplit(c)
        w.writerow([c, corner, temp, vdd, span, "%.4f" % (1e3 * r["start"]), "%.4f" % (1e3 * r["kick"]),
                    "%.4f" % (1e3 * r["rec"]), "%.4f" % (1e3 * r["rep"]), "%.4f" % (1e3 * r["err"]),
                    "%.4f" % r["vr_pk"], "%.4f" % (1e6 * r["ireg_q"]),
                    "%.2f" % pm[(c, "reset")]["pm"], "%.2f" % pm[(c, "ramp")]["pm"],
                    "%.3f" % (pm[(c, "reset")]["ugb"] / 1e6), "%.3f" % (pm[(c, "ramp")]["ugb"] / 1e6)])
print("pvt.csv: %d cells" % len(tran))

# ---------------------------------------------------------------- Monte Carlo
mc = np.loadtxt(os.path.join(BLK, "data", "mc_typ.csv"), delimiter=",", skiprows=1)
# row k = 0 is the mismatch-free point (+0.974 mV = the record's nominal); draws are k = 1..200
assert abs(1e3 * mc[0, 1] - M["xtb_mc_er_nom_mv"]) < 1e-3
mc = mc[1:]
np.savetxt(os.path.join(OUT, "mc.csv"), np.column_stack([mc[:, 0], 1e3 * mc[:, 1], 1e3 * mc[:, 2]]),
           delimiter=",", header="draw,vrlo_err_mv,vramp_err_mv", comments="", fmt="%.5f")
print("mc.csv: %d draws, sigma %.3f mV" % (len(mc), 1e3 * np.std(mc[:, 1], ddof=1)))

# ---------------------------------------------------------------- typical waveform
case = json.load(open(os.path.join(WAVE, "case.json")))
d = np.loadtxt(os.path.join(WAVE, "ramp.csv"), skiprows=1)
t, vr, vl, rst = d[:, 0], d[:, 1], d[:, 2], d[:, 3]
# decimate the long flat stretches, keep full resolution around the events
keep = np.zeros(len(t), bool)
keep[::8] = True
for t0, t1 in ((0, 1.5e-6), (case["tconn"] - 50e-9, case["tr"] + 100e-9),
               (case["trst2"] - 50e-9, case["trst2"] + 1.5e-6)):
    keep |= (t >= t0) & (t <= t1)
np.savetxt(os.path.join(OUT, "wave.csv"), np.column_stack([t[keep], vr[keep], vl[keep], rst[keep]]),
           delimiter=",", header="t,vramp,vrlo,rst", comments="", fmt="%.6e")
ev = {k: case[k] for k in ("tconn", "tr", "te", "trst2", "tstop", "vr_lo", "vdd", "qkick", "i_ramp", "ncell",
                           "vkick")}
# a few scalars measured on the waveform by this script ([M] from the same file)
ev["vrlo_settled_v"] = float(np.interp(case["tconn"] - 2e-9, t, vl))
ev["vrlo_at_1us_v"] = float(np.interp(1e-6, t, vl))
w2 = t >= case["trst2"]
ev["vrlo_peak_v"] = float(vl[w2].max())
ev["vramp_kick_peak_mv"] = float(1e3 * (vr[(t >= case["tconn"]) & (t <= case["tr"])].max()
                                         - np.interp(case["tconn"] - 2e-9, t, vr)))
ev["vrlo_kick_peak_mv"] = float(1e3 * (vl[(t >= case["tconn"]) & (t <= case["tr"])].max()
                                        - np.interp(case["tconn"] - 2e-9, t, vl)))
# start-up: first time vrlo stays within 0.05 LSB (5.86 mV unit) of its settled value
bad = np.where(np.abs(vl[t < case["tconn"]] - ev["vrlo_settled_v"]) > 0.05 * LSB_ALLOC)[0]
ev["vrlo_start_us"] = float(1e6 * t[bad[-1]]) if bad.size else 0.0
json.dump(ev, open(os.path.join(OUT, "wave_events.json"), "w"), indent=1)
print("wave.csv: %d points; events %s" % (keep.sum(), json.dumps({k: round(v, 9) for k, v in ev.items()
                                                                     if isinstance(v, float)})))
