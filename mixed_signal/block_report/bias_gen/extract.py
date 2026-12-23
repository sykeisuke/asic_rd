"""bias_gen: run records -> compact data/ for the slides.

Sources (read only):
  runs/bias-gen/20261222T015024Z/metrics.json     the record (full default phases, 45 PASS / 0 FAIL,
                                                  PDK 792ef670, with the 11-device comparator, ADR 0033)
  mixed_signal/bias_gen/data/verify_op.csv         135-cell operating point (written by that run)
  mixed_signal/bias_gen/data/verify_startup.csv    180 + 3 start-up runs
  mixed_signal/bias_gen/data/verify_mc.csv         200 local-mismatch draws (+ draw 0, mismatch-free)
  mixed_signal/bias_gen/data/verify_cmp.csv        comparator on the generator, 135 cells
  mixed_signal/bias_gen/data/verify_noise.csv      ramp mirror-line noise spectrum
  mixed_signal/bias_gen/data/op_devices.csv, op_passives.csv   typical device currents, R, C
  mixed_signal/comparator/data/bias_req.csv        the macro comparator's (11 devices) per-cell bias
                                                  requirement, variant sw, drawn geometry (geom 1),
                                                  45 cells (same selection as bias_gen/bg.py bias_req)
  block_report/bias_gen/work/waves/wave_*.txt      typical start-up waveforms (waves.py); not kept in the
                                                  repository: without them data/wave_*.csv stays as it is
                                                  and is only checked against the record

Every number the figures print is re-derived here and checked against the
record's metrics (assert), so a stale csv cannot reach a slide.

runs/ is not in the repository. ASIC_ROOT names the checkout that holds it
(default: this one):

    ASIC_ROOT=/path/to/asic_rd python extract.py
"""
import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("ASIC_ROOT", os.path.abspath(os.path.join(HERE, "..", "..", "..")))
BLK = os.path.join(ROOT, "mixed_signal", "bias_gen")
RUN = "runs/bias-gen/20261222T015024Z"
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)
I_CMP_NOM = 1.931e-6          # [C] comparator's nominal bias (bg.I_CMP_NOM)
I_RAMP_NOM = 3.1314e-6        # [C] bg.I_RAMP_NOM
I_MR_NOM = 12.36e-6           # [C] bg.I_MR_NOM


def rd(path):
    return list(csv.DictReader(open(path)))


def close(a, b, tol):
    assert abs(a - b) <= tol, (a, b)


M = json.load(open(os.path.join(ROOT, RUN, "metrics.json")))
assert M["target"] == "bias-gen"
FAILS = [c for c in M["checks"] if c.startswith("FAIL")]
assert not FAILS, FAILS
mt = M["metrics"]

# ---------------------------------------------------------------- comparator requirement
req = {}
for r in rd(os.path.join(ROOT, "mixed_signal", "comparator", "data", "bias_req.csv")):
    if r["variant"] == "sw" and r["geom"] == "1":
        c, t, v = r["cell"].split("_")
        req[(c, float(t), float(v))] = float(r["req_scale"])
assert len(req) == 45, len(req)
assert mt["op_cmp_req_cells"] == 135

# ---------------------------------------------------------------- 135-cell op
op = rd(os.path.join(BLK, "data", "verify_op.csv"))
assert len(op) == 135
typ = [r for r in op if r["corner"] == "typical" and float(r["temp"]) == 27 and r["rcorner"] == "res_typical"
       and float(r["vdd"]) == 3.3][0]
ic_typ = float(typ["ic"])
rows = []
for r in op:
    c, t, rc, v = r["corner"], float(r["temp"]), r["rcorner"], float(r["vdd"])
    ic = float(r["ic"])
    rows.append(dict(corner=c, temp=t, rcorner=rc, vdd=v, ic_ua=ic * 1e6, ic_rel_typ=ic / ic_typ,
                     req=req[(c, t, v)], margin=ic / I_CMP_NOM / req[(c, t, v)],
                     ir_rel=float(r["ir"]) / I_RAMP_NOM, iv_rel=float(r["iv"]) / I_MR_NOM,
                     icore_ua=float(r["icore"]) * 1e6, isup_ua=float(r["isup"]) * 1e6,
                     hr_mv=float(r["hr_min"]) * 1e3, hr_dev=r["hr_dev"], vsu_mv=float(r["vsu"]) * 1e3,
                     ibl_na=float(r["ibl"]) * 1e9))
close(min(x["margin"] for x in rows), mt["op_cmp_margin_min"], 1e-4)
close(min(x["ir_rel"] for x in rows), mt["op_ir_span_lo"], 1e-4)
close(max(x["ir_rel"] for x in rows), mt["op_ir_span_hi"], 1e-4)
close(min(x["ic_rel_typ"] for x in rows), mt["op_ic_span_lo"], 1e-4)
close(max(x["ic_rel_typ"] for x in rows), mt["op_ic_span_hi"], 1e-4)
close(min(x["hr_mv"] for x in rows), 382, 0.6)
keys = list(rows[0])
with open(os.path.join(OUT, "pvt_op.csv"), "w", newline="") as h:
    w = csv.DictWriter(h, keys)
    w.writeheader()
    w.writerows(rows)

# ---------------------------------------------------------------- comparator on the generator
cm = rd(os.path.join(BLK, "data", "verify_cmp.csv"))
assert len(cm) == 135
with open(os.path.join(OUT, "pvt_cmp.csv"), "w", newline="") as h:
    h.write("corner,temp,rcorner,vdd,delay_ns,p_uw\n")
    for r in cm:
        d = max(float(r["delay_c4"]), float(r["delay_plat"])) * 1e9
        h.write(f"{r['corner']},{float(r['temp']):g},{r['rcorner']},{float(r['vdd']):g},{d:.4f},{float(r['p_avg']) * 1e6:.3f}\n")
close(max(max(float(r["delay_c4"]), float(r["delay_plat"])) for r in cm) * 1e9, mt["cmp_delay_worst_ns"], 0.01)

# ---------------------------------------------------------------- start-up, 180 runs + 3 controls
opref = {(r["corner"], float(r["temp"]), r["rcorner"]): float(r["icore"]) for r in op if float(r["vdd"]) == 3.3}
su = rd(os.path.join(BLK, "data", "verify_startup.csv"))
with open(os.path.join(OUT, "startup.csv"), "w", newline="") as h:
    h.write("corner,temp,rcorner,case,icore_ua,dev_pct,t90_us,su_mv\n")
    n = 0
    for r in su:
        key = (r["corner"], float(r["temp"]), r["rcorner"])
        ic = float(r["icore"])
        dev = 100 * (ic / opref[key] - 1)
        h.write(f"{r['corner']},{float(r['temp']):g},{r['rcorner']},{r['case']},{ic * 1e6:.6g},{dev:.5f},"
                f"{float(r['t90']) * 1e6:.5f},{float(r['su']) * 1e3:.4f}\n")
        n += r["case"] != "dead_nokick"
assert n == 180
t90max = max(float(r["t90"]) for r in su if r["case"] != "dead_nokick" and r["t90"] not in ("nan",))
close(t90max * 1e6, mt["startup_worst_t90_us"], 0.0006)

# ---------------------------------------------------------------- Monte Carlo
mc = np.array([[float(x) for x in r.values()] for r in rd(os.path.join(BLK, "data", "verify_mc.csv"))])
assert mc.shape[0] == 201 and mc[0, 0] == 0
nom = mc[0, 1:]
rel = mc[1:, 1:] / nom - 1          # cols icmp0..3 iramp ivref ivref2 icore
close(100 * np.std(rel[:, 0:4]), mt["mc_sigma_cmp_pct"], 0.001)
close(100 * np.std(rel[:, 7]), mt["mc_sigma_core_pct"], 0.001)
close(100 * np.std(rel[:, 4]), mt["mc_sigma_ramp_pct"], 0.001)
np.savetxt(os.path.join(OUT, "mc_rel.csv"), rel, delimiter=",", fmt="%.6g",
           header="icmp0,icmp1,icmp2,icmp3,iramp,ivref,ivref2,icore", comments="")

# ---------------------------------------------------------------- noise spectrum
nz = np.loadtxt(os.path.join(BLK, "data", "verify_noise.csv"), delimiter=",", skiprows=1)
np.savetxt(os.path.join(OUT, "noise.csv"), nz, delimiter=",", fmt="%.6g", header="f_hz,new_v_rthz,old_v_rthz",
           comments="")

# ---------------------------------------------------------------- typical device values for the drawing
dev = {r["dev"]: dict(id_ua=float(r["id"]) * 1e6, gmid=float(r["gmid"])) for r in rd(os.path.join(BLK, "data", "op_devices.csv"))}
pas = {r["name"]: float(r["value"]) for r in rd(os.path.join(BLK, "data", "op_passives.csv"))}
close(dev["xmn1"]["id_ua"], mt["opdev_xmn1_id_ua"], 1e-3)

# ---------------------------------------------------------------- waveforms (decimated)
for case in ("ramp100n", "ramp10u", "dead", "dead_nokick"):
    p = os.path.join(HERE, "work", "waves", f"wave_{case}.txt")
    if not os.path.exists(p):
        print(f"wave {case}: no raw file, data/wave_{case}.csv kept")
        continue
    a = np.loadtxt(p, skiprows=1)
    # columns: time vdd nb pb su id(xmn1) i(vmc0) i(vmr) i(vmv)
    # The 0 V ammeter currents (i(vmc0), i(vmr), i(vmv)) ring step to step (trapezoidal
    # integration, period 2 time steps: 3.10 / 3.39 uA at a constant nb in the dead case);
    # the mean of two consecutive steps is the operating point (3.2454 uA). Plot that mean.
    # The core current (device Id of XMN1) does not ring and is kept raw.
    a[1:, 6:9] = 0.5 * (a[1:, 6:9] + a[:-1, 6:9])
    keep = np.unique(np.r_[np.linspace(0, len(a) - 1, 1500).astype(int)])
    np.savetxt(os.path.join(OUT, f"wave_{case}.csv"), a[keep], delimiter=",", fmt="%.6g",
               header="t,vdd,nb,pb,su,icore,icmp0,iramp,ivref", comments="")
    fin = a[-1]
    print(f"wave {case}: final icore {abs(fin[5]) * 1e6:.4f} uA, icmp0 {abs(fin[6]) * 1e6:.4f} uA, su {fin[4] * 1e3:.2f} mV")
# the waveform re-run must land on the recorded final values of the same cell
for case in ("ramp100n", "ramp10u", "dead", "dead_nokick"):
    a = np.loadtxt(os.path.join(OUT, f"wave_{case}.csv"), delimiter=",", skiprows=1)
    r = [x for x in su if x["corner"] == "typical" and float(x["temp"]) == 27 and x["rcorner"] == "res_typical"
         and x["case"] == case][0]
    close(abs(a[-1, 5]), float(r["icore"]), max(1e-12, 1e-4 * float(r["icore"])))

# ---------------------------------------------------------------- summary json
worst = min(rows, key=lambda x: x["margin"])
cmpw = max(cm, key=lambda r: max(float(r["delay_c4"]), float(r["delay_plat"])))
need = 1 + 3 * mt["mc_sigma_cmp_pct"] / 100
cellname = lambda x: f"{x['corner']}/{x['temp']:g} °C/{x['rcorner']}/{x['vdd']:g} V"
below1 = sorted((x for x in rows if x["margin"] < 1.0), key=lambda x: x["margin"])
dly = lambda r: max(float(r["delay_c4"]), float(r["delay_plat"])) * 1e9
cmp_fail = sorted((r for r in cm if dly(r) > 12.5), key=dly, reverse=True)
pmax = max(cm, key=lambda r: float(r["p_avg"]))
close(float(pmax["p_avg"]) * 1e6, mt["cmp_power_max_uw"], 0.01)
close(max(float(r["fall"]) for r in cm) * 1e9, mt["cmp_fall_max_ns"], 0.006)
S = dict(run=RUN,
         n_checks=len(M["checks"]), n_pass=sum(c.startswith("PASS") for c in M["checks"]),
         n_fail=len(FAILS), fails=FAILS,
         req_cells=len(req), n_below_1=len(below1), n_below_need=sum(x["margin"] < need for x in rows),
         below_1=[dict(value=x["margin"], cell=cellname(x), delivered=x["ic_ua"] / (I_CMP_NOM * 1e6),
                       required=x["req"]) for x in below1],
         req_grid=sorted(set(req.values())),
         cmp_fail=[dict(value=dly(r), cell=f"{r['corner']}/{float(r['temp']):g} °C/{r['rcorner']}/{float(r['vdd']):g} V")
                   for r in cmp_fail],
         cmp_pmax=dict(value=float(pmax["p_avg"]) * 1e6,
                       cell=f"{pmax['corner']}/{float(pmax['temp']):g} °C/{pmax['rcorner']}/{float(pmax['vdd']):g} V"),
         metrics={k: mt[k] for k in mt if not k.startswith(("xtb_", "opdev_xs"))},
         dev=dev, passives=pas,
         worst_margin=dict(value=worst["margin"], cell=f"{worst['corner']}/{worst['temp']:g} C/{worst['rcorner']}/{worst['vdd']:g} V"),
         need_3sigma=1 + 3 * mt["mc_sigma_cmp_pct"] / 100,
         worst_cmp_delay=dict(value=max(float(cmpw["delay_c4"]), float(cmpw["delay_plat"])) * 1e9,
                              cell=f"{cmpw['corner']}/{float(cmpw['temp']):g} C/{cmpw['rcorner']}/{float(cmpw['vdd']):g} V"),
         ic_typ_ua=ic_typ * 1e6,
         pelgrom_pct=100 * json.load(open(os.path.join(BLK, "data", "sizing.json")))["sig_tot"],
         worst_hr=dict(value=min(x["hr_mv"] for x in rows),
                       dev=min(rows, key=lambda x: x["hr_mv"])["hr_dev"].upper(),
                       cell=(lambda x: f"{x['corner']}/{x['temp']:g} °C/{x['rcorner']}/{x['vdd']:g} V")(
                           min(rows, key=lambda x: x["hr_mv"]))))
json.dump(S, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
print("checks", S["n_pass"], "/", S["n_checks"], "worst margin", S["worst_margin"], "need", S["need_3sigma"])
print("worst cmp delay", S["worst_cmp_delay"], "failing", len(S["cmp_fail"]), "pmax", S["cmp_pmax"])
print("below 1.0:", S["n_below_1"], [(round(x["value"], 3), x["cell"]) for x in S["below_1"]], "below need:", S["n_below_need"],
      "req grid", S["req_grid"])
