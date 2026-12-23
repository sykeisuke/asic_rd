"""extract -- compact data for the comparator_gp slides (GP sizing study of the old 10-device
comparator f003). Reads only the study's saved data and run records; runs nothing.

Sources (read-only):
  mixed_signal/comparator_gp/data/*.json, *.csv     (the study's own outputs)
  mixed_signal/comparator_gp/generated/gp_comparator.py  (SPEC and the kept delay/fall coefficients)
  runs/comparator-gp/<stamp>/metrics.json           (verdict lines and scalar metrics)
  mixed_signal/comparator_bkp/comparator_10dev/data/stage_a_front_s2.csv  (the earlier random-search
      front, sigma <= 2 LSB, that f003 was picked from; optional, plotted only for context)

Writes <this folder>/data/. Every figure reads only that folder.
    python studies/comparator_gp/extract.py      (from mixed_signal/block_report)
"""
import ast
import csv
import json
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data")
MS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
REPO = os.path.dirname(MS)
GP = os.path.join(MS, "comparator_gp")
GD = os.path.join(GP, "data")
OLD_FRONT = os.path.join(MS, "comparator_bkp", "comparator_10dev", "data", "stage_a_front_s2.csv")

RUN_MAIN = "runs/comparator-gp/20261117T000531Z"     # parse, fit, emit, DGP check, solve, SPICE loop
RUN_CMP = "runs/comparator-gp/20261117T003434Z"      # PHASES=compare: PVT, bias, MC, offset linearity
RUN_EXPL = "runs/comparator-gp/20261117T213457Z"     # PHASES='explain report': duals, what-if, sweeps
RUN_REP = "runs/comparator-gp/20261117T214028Z"      # PHASES=report only (latest; no new numbers)
os.makedirs(OUT, exist_ok=True)


def load(p):
    return json.load(open(p))


def dump(name, obj):
    json.dump(obj, open(os.path.join(OUT, name), "w"), indent=1)
    print("wrote data/" + name)


def metrics(run):
    m = load(os.path.join(REPO, run, "metrics.json"))
    assert m["pass"] and m["exit_status"] == 0, run
    return m


def copy(name, new=None):
    shutil.copy(os.path.join(GD, name), os.path.join(OUT, new or name))
    print("wrote data/" + (new or name))


# ---------------------------------------------------------------- run records
mm, mc, me, mr = metrics(RUN_MAIN), metrics(RUN_CMP), metrics(RUN_EXPL), metrics(RUN_REP)
M = mm["metrics"]
assert M["best_loop"] == 3 and M["spice_loops"] == 4 and M["dgp_violations"] == 0
assert me["metrics"]["explain_cases"] == 14
uniq = lambda xs: list(dict.fromkeys(xs))
dump("records.json", dict(
    run_main=RUN_MAIN, run_cmp=RUN_CMP, run_expl=RUN_EXPL, run_rep=RUN_REP,
    checks_main=uniq(mm["checks"]), reports_main=uniq(mm["reports"]),
    checks_cmp=uniq(mc["checks"]), reports_cmp=uniq(mc["reports"]),
    checks_expl=uniq(me["checks"]), checks_rep=uniq(mr["checks"]),
    metrics_main=M, metrics_cmp=mc["metrics"]))

# ---------------------------------------------------------------- the GP itself (SPEC, kept coefficients)
src = open(os.path.join(GP, "generated", "gp_comparator.py")).read()
spec = ast.literal_eval(re.search(r"^SPEC = (\{.*?^\})", src, re.S | re.M).group(1))
mcf = re.search(r"^CD0, CF0 = (\(.*?\)), (\(.*?\))\s", src, re.M)
cd0, cf0 = ast.literal_eval(mcf.group(1)), ast.literal_eval(mcf.group(2))
deltas = ast.literal_eval(re.search(r"^DELTAS = (\(.*?\))", src, re.M).group(1))
body = src.split("    cons = {", 1)[1].split("    objective =", 1)[0]
n_cons = len(re.findall(r'"([A-Za-z_0-9]+)":\s', body))
assert n_cons == 30, n_cons
ver = load(os.path.join(GD, "verify.json"))
best = ver["best"]
assert [round(x, 9) for x in best["cd"]] == [round(x, 9) for x in cd0], "generated GP is not the kept loop's"
net = load(os.path.join(GD, "netlist.json"))
dump("problem.json", dict(spec=spec, cd=list(cd0), cf=list(cf0), deltas=list(deltas), lines=src.count("\n"),
                          n_constraints=n_cons, constraint_names=re.findall(r'"([A-Za-z_0-9]+)":\s', body),
                          generated="mixed_signal/comparator_gp/generated/gp_comparator.py",
                          roles=net["roles"], conventions=net["conventions"]))

# ---------------------------------------------------------------- device fits
fits = load(os.path.join(GD, "fits.json"))
copy("fit_errors.csv")
kept_L = dict(pair="%.2f" % best["gp"]["l_in"], load="%.2f" % best["gp"]["l_ld"], bias="%.2f" % best["gp"]["l_b"])
dump("fits_kept.json", dict(L=kept_L, ranges=fits["ranges"], bias_points=fits["bias_points"],
                            pair=fits["pair"][kept_L["pair"]], load=fits["load"][kept_L["load"]],
                            bias=fits["bias"][kept_L["bias"]], n1=fits["n1"][kept_L["load"]],
                            inv=fits["inv"][kept_L["load"]], all_pair_winv={L: fits["pair"][L]["winv"] for L in fits["pair"]}))

# ---------------------------------------------------------------- calibration and the SPICE loop
cal = load(os.path.join(GD, "calibration.json"))
dump("calibration.json", dict(kd=cal["kd"], kf=cal["kf"], points=[
    dict(tag=p["tag"], d_ratio=p["d_ng"] / p["d_m"], f_ratio=p["f_ng"] / p["f_m"], d_ng_ns=p["d_ng"] * 1e9,
         f_ng_ns=p["f_ng"] * 1e9) for p in cal["points"]]))
loops = []
for h in ver["history"]:
    loops.append(dict(loop=h["loop"], kd_scale=h["kd_scale"], kf_scale=h["kf_scale"],
                      gp_delay_ns=h["gp"]["delay"] * 1e9, gp_fall_ns=h["gp"]["fall"] * 1e9,
                      gp_objective=h["gp"]["objective"], condensations=h["gp"]["condensations"],
                      gp_active=h["gp"]["active"], l_in=h["pick"]["l_in"], nf_in=h["pick"]["nf_in"],
                      nf_tail=h["pick"]["nf_tail"], nf_st=h["pick"]["nf_st"], iref_ua=h["pick"]["i_f"] * 1e6,
                      spice_delay_ns=h["spice"]["delay"] * 1e9, spice_fall_ns=h["spice"]["fall"] * 1e9,
                      spice_pass=h["spice"]["pass_"], table_power_uw=h["table"]["power"] * 1e6,
                      table_area_um2=h["table"]["area"], table_sigma_lsb=h["table"]["sigma_in_lsb"]))
dump("loops.json", dict(loops=loops, best_loop=best["loop"]))

# ---------------------------------------------------------------- optimum, pick, f003, sizes
g = best["gp"]
gp_net = {}
for line in open(os.path.join(GD, "gp_netlist.spice")):
    if line.startswith("X"):
        f = line.split()
        p = dict(kv.split("=") for kv in f[6:])
        gp_net[f[0]] = dict(L_um=float(p["L"].rstrip("u")), W_um=float(p["W"].rstrip("u")), nf=int(p["nf"]))
f003_net = {d["name"]: dict(L_um=round(d["L"] * 1e6, 3), W_um=round(d["W"] * 1e6, 3), nf=d["nf"]) for d in net["devices"]}
dump("design.json", dict(
    gp_opt=dict((k, g[k]) for k in ("l_in", "l_ld", "l_b", "objective", "g_in", "g_ld", "g_b", "I_b", "I_st", "W_in",
                                  "W_ld", "W_tail", "W_st", "power", "area", "delay", "fall", "noise", "sigma_lsb",
                                  "active", "condensations")),
    pick=best["pick"], table=best["table"], spice=best["spice"], f003_spice=ver["f003"],
    f003_model=load(os.path.join(GD, "gp_solution.json"))["f003_model"],
    gp_net=gp_net, f003_net=f003_net,
    devices=[dict(name=d["name"], d=d["d"], g=d["g"], s=d["s"], model=d["model"], role=net["roles"][d["name"]])
             for d in net["devices"]]))

# ---------------------------------------------------------------- Pareto: GP-model front (last step-4 pass) + earlier front
P = list(csv.DictReader(open(os.path.join(GD, "gp_pareto.csv"))))
with open(os.path.join(OUT, "gp_pareto.csv"), "w", newline="") as fo:
    w = csv.writer(fo)
    w.writerow(["w_area", "l_in", "l_ld", "l_b", "power_uw", "area_um2", "objective", "delay_ns", "status", "active"])
    for r in P:
        w.writerow([r["w_area"], r["l_in"], r["l_ld"], r["l_b"], float(r["power"]) * 1e6, r["area"], r["objective"],
                    float(r["delay"]) * 1e9, r["status"], r["active"]])
print("wrote data/gp_pareto.csv")
if os.path.exists(OLD_FRONT):
    with open(os.path.join(OUT, "old_front_s2.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["power_uw", "area_um2", "sigma_in_lsb", "nf_tail", "nf_st", "l_in"])
        for r in csv.DictReader(open(OLD_FRONT)):
            w.writerow([float(r["power"]) * 1e6, r["area"], r["sigma_in_lsb"], r["nf_tail"], r["nf_st"], r["l_in"]])
    print("wrote data/old_front_s2.csv")

# ---------------------------------------------------------------- enumeration over the 125 lengths
E = list(csv.DictReader(open(os.path.join(GD, "gp_enum.csv"))))
ex = load(os.path.join(GD, "explain.json"))
dump("enum.json", dict(
    step4_status={s: sum(r["status"] == s for r in E) for s in sorted(set(r["status"] for r in E))},
    kept=[dict(l_in=r["l_in"], l_ld=r["l_ld"], l_b=r["l_b"], objective=r["objective"]) for r in ex["enum"]],
    n_kept_feasible=len(ex["enum"])))

# ---------------------------------------------------------------- explanation: duals, FD, what-if, sweeps
dump("explain.json", dict(L=ex["L"], base=dict((k, v) for k, v in ex["base"].items()), fd=ex["fd_sensitivity"],
                          sweeps=ex["sweeps"], f003_ratio=ex["f003"]["ratio"], f003=dict(
                              (k, v) for k, v in ex["f003"].items() if k not in ("ratio", "dual")),
                          sigma_split=ex["sigma_split"],
                          cases=[dict((k, v) for k, v in c.items() if k not in ("ratio", "dual")) for c in ex["cases"]]))

# ---------------------------------------------------------------- verification in ngspice (PHASES=compare)
for n in ("compare.json", "compare_pvt.csv", "compare_bias.csv", "compare_mc_samples.csv", "compare_mc.csv"):
    copy(n)
