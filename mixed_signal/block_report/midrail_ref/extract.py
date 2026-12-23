"""midref: run records -> compact data/ for the slides.

Sources (read only):
  runs/midrail-ref/20261217T013936Z/metrics.json   the record (verify + schematic, 44/44, 792ef670)
  mixed_signal/midrail_ref/work/verify/op_*/op.log  45 PVT cells x 3 VDD + 0.69x / 1.77x bias (the
        `OP` echo lines the op phase parses; the files of the same run, rewritten by every midrail-ref run; asserted against the record)
  mixed_signal/midrail_ref/data/verify_kick.json    47 cells x 2 S0' (netlist S2) cases
  mixed_signal/midrail_ref/data/mc_typ.csv          200 draws at typical (+ draw 0)
  mixed_signal/midrail_ref/work/verify/mchr_{ff_85,ss_0}_<k>/mc.log   200 draws each (`HR` lines)
  mixed_signal/midrail_ref/data/op_devices.csv, op_passives.csv     device currents, R, C
  block_report/midrail_ref/work/waves/kick_typ/wave_c*.txt         typical kick waveforms (waves.py)

Every number a figure prints is re-derived here and checked against the record's metrics
(assert), so a stale or overwritten file cannot reach a slide.

    source /root/github/asic_rd/asic/bin/activate && python extract.py
"""
import csv
import glob
import json
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLK = os.path.join(ROOT, "mixed_signal", "midrail_ref")
VW = os.path.join(BLK, "work", "verify")
RUN = "runs/midrail-ref/20261217T013936Z"
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)
LSB = 1.5 / 256          # [C] the block's LSB (bench.py), 5.859 mV
VDD = 3.3


def close(a, b, tol):
    assert abs(a - b) <= tol, (a, b)


M = json.load(open(os.path.join(ROOT, RUN, "metrics.json")))
assert M["pass"] and M["target"] == "midrail-ref"
mt = M["metrics"]

# ---------------------------------------------------------------- op, PVT + bias span
COLS = ("hr1", "hr4", "hrib", "hrit", "hr2", "hr5", "hr3", "hr6", "err", "isup")
rows = []
for f in sorted(glob.glob(os.path.join(VW, "op_*", "op.log"))):
    for m in re.finditer(r"^OP (\S+) (\S+) (\S+) (\S+) (.*)$", open(f, errors="replace").read(), re.M):
        v = [float(x) for x in m.group(5).split()]
        rows.append(dict(corner=m.group(1), temp=float(m.group(2)), bias=float(m.group(3)), vdd=float(m.group(4)),
                         **dict(zip(COLS, v))))
nom = [r for r in rows if r["bias"] == 1.0]
assert len(nom) == 45 and len(rows) == 51, (len(nom), len(rows))
hrf = min(min(r["hr1"], r["hr4"]) for r in rows)
close(hrf, mt["op_hr_f_min_v"], 1e-4)
werr = max(nom, key=lambda r: abs(r["err"]))
close(werr["err"] * 1e3, mt["op_err_worst_mv"], 1e-3)
typ = [r for r in rows if r["corner"] == "typical" and r["temp"] == 27 and r["bias"] == 1 and r["vdd"] == 3.3][0]
close(typ["err"] * 1e3, mt["op_err_typ_mv"], 1e-3)
close(typ["isup"] * 1e6, mt["op_isup_typ_ua"], 1e-3)
with open(os.path.join(OUT, "pvt_op.csv"), "w", newline="") as h:
    h.write("corner,temp,bias,vdd,hr_f_mv,hr1_mv,hr4_mv,hr_ib_mv,hr_diode_mv,err_mv,isup_ua\n")
    for r in rows:
        h.write(f"{r['corner']},{r['temp']:g},{r['bias']:g},{r['vdd']:g},{1e3 * min(r['hr1'], r['hr4']):.3f},"
                f"{1e3 * r['hr1']:.3f},{1e3 * r['hr4']:.3f},{1e3 * min(r['hrib'], r['hrit']):.3f},"
                f"{1e3 * min(r['hr2'], r['hr5']):.3f},{1e3 * r['err']:.4f},{1e6 * r['isup']:.3f}\n")

# ---------------------------------------------------------------- kick, 47 cells x 2 cases
K = json.load(open(os.path.join(BLK, "data", "verify_kick.json")))
assert len(K) == 94
close(max(k["ts_ns"] for k in K), mt["kick_ts_worst_ns"], 0.051)
close(max(k["pk_mv"] for k in K), mt["kick_pk_worst_mv"], 1e-3)
with open(os.path.join(OUT, "pvt_kick.csv"), "w", newline="") as h:
    h.write("corner,temp,vdd,bias,case,pk_mv,ts_ns,rr_mv,q_fc\n")
    for k in K:
        h.write(f"{k['corner']},{k['temp']:g},{k['vdd']:g},{k['bias']:g},{k['case']},{k['pk_mv']:.4f},{k['ts_ns']:.3f},"
                f"{k['rr_mv']:.6f},{k['q_fc']:.3f}\n")

# ---------------------------------------------------------------- Monte Carlo
mc = np.loadtxt(os.path.join(BLK, "data", "mc_typ.csv"), delimiter=",", skiprows=1)
assert mc.shape[0] == 201
e = mc[1:, 1]
close(np.std(e, ddof=1) * 1e3, mt["mc_sigma_out_mv"], 1e-3)
close(np.mean(e) * 1e3, mt["mc_mean_out_mv"], 1e-3)
mch = {}
for tag, key in (("mchr_ff_85", "ff"), ("mchr_ss_0", "ss")):
    a = []
    for k in range(201):
        p = os.path.join(VW, f"{tag}_{k}", "mc.log")
        m = re.search(r"^HR (\S+) (\S+) (\S+) (\S+)$", open(p, errors="replace").read(), re.M)
        a.append([float(x) for x in m.groups()])
    a = np.array(a)
    hmin = np.minimum(a[1:, 1], a[1:, 2])
    close(hmin.min(), mt[f"mchr_{key}_hr_min_v"], 1e-4)
    close(np.std(a[1:, 3], ddof=1) * 1e3, mt[f"mchr_{key}_sigma_out_mv"], 1e-3)
    assert int(np.sum(hmin < 0)) == mt[f"mchr_{key}_triode_draws"]
    mch[key] = a
np.savetxt(os.path.join(OUT, "mc.csv"),
           np.column_stack([e, mch["ff"][1:, 3], mch["ss"][1:, 3], np.minimum(mch["ff"][1:, 1], mch["ff"][1:, 2]),
                            np.minimum(mch["ss"][1:, 1], mch["ss"][1:, 2])]) * 1e3,
           delimiter=",", fmt="%.5f", header="err_typ_mv,err_ff85_mv,err_ss0_mv,hr_ff85_mv,hr_ss0_mv", comments="")
nomhr = dict(ff=1e3 * min(mch["ff"][0, 1], mch["ff"][0, 2]), ss=1e3 * min(mch["ss"][0, 1], mch["ss"][0, 2]))
nomerr = dict(ff=1e3 * mch["ff"][0, 3], ss=1e3 * mch["ss"][0, 3])

# ---------------------------------------------------------------- devices
dev = {r["dev"]: float(r["id"]) * 1e6 for r in csv.DictReader(open(os.path.join(BLK, "data", "op_devices.csv")))}
pas = {r["name"]: float(r["value"]) for r in csv.DictReader(open(os.path.join(BLK, "data", "op_passives.csv")))}
close(dev["xm1"], mt["opdev_xm1_id_ua"], 1e-3)

# ---------------------------------------------------------------- kick waveforms
w = {}
for c in (1, 2):
    a = np.loadtxt(os.path.join(HERE, "work", "waves", "kick_typ", f"wave_c{c}.txt"), skiprows=1)
    # columns: time vref top bot i(vsns)
    v0 = np.mean(a[(a[:, 0] >= 0.8e-6) & (a[:, 0] <= 0.99e-6), 1])
    close(v0, typ["err"] + VDD / 2, 2e-6)                 # same node level as the op record
    dev_mv = np.abs(a[:, 1] - v0) * 1e3
    close(dev_mv[a[:, 0] >= 1e-6].max(), [k for k in K if k["corner"] == "typical" and k["temp"] == 27
                                           and k["vdd"] == 3.3 and k["bias"] == 1 and k["case"] == c][0]["pk_mv"], 0.05)
    keep = (a[:, 0] >= 0.9e-6) & (a[:, 0] <= 1.4e-6)
    np.savetxt(os.path.join(OUT, f"wave_kick_c{c}.csv"), a[keep], delimiter=",", fmt="%.9g",
               header="t,vref,top,bot,i_s0p", comments="")
    w[c] = dict(v0=v0)

S = dict(run=RUN, n_checks=len(M["checks"]), n_pass=sum(c.startswith("PASS") for c in M["checks"]),
         metrics=mt, dev=dev, passives=pas, lsb_mv=LSB * 1e3,
         i_f_ua=float(json.load(open(os.path.join(BLK, "data", "sizing.json")))["design"]["i_f"]) * 1e6,
         v0_typ=w[1]["v0"], mc_nom_hr_mv=nomhr, mc_nom_err_mv=nomerr,
         worst_err=dict(value=werr["err"] * 1e3, cell=f"{werr['corner']}/{werr['temp']:g} °C/{werr['vdd']:g} V"))
json.dump(S, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
print("checks", S["n_pass"], "/", S["n_checks"], "hr_f", hrf, "worst err", S["worst_err"], "v0", w[1]["v0"])
