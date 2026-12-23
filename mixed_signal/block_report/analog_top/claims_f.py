"""claims_f -- every measured number on the open-item slides (f01..f90), read again from its run record.

    python3 claims_f.py [--list]

Each claim is (slide, text with format fields, values, record). The values come from the record, are printed with the
digits the slide shows, and the finished text must be on the slide. No tolerance: a number that rounds differently fails.
The slide texts are taken from the fig_f*.py scripts themselves (nothing is written). A second group compares the plotted
data files (data/f_*.json) with the records. Exit 1 on any mismatch. RECORDS = tree that holds runs/ (default: this
repository, else /root/github/asic_rd). Numbers without a record are listed in SOURCES_f.md."""
import csv
import glob
import json
import math
import os
import re
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
os.chdir(HERE)
sys.path.insert(0, HERE)


def find_records():
    if os.environ.get("RECORDS"):
        return os.environ["RECORDS"]
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, "runs", "analog-top-pex-stim")):
            return d
        d = os.path.dirname(d)
    return "/root/github/asic_rd"


ROOT = find_records()
STIM = "analog-top-pex-stim/20261221T070058Z"
PEX = "analog-top-pex/20261217T181508Z"          # slow and fast case, C
PTT = "analog-top-pex/20261217T181502Z"          # typical, C
SCH = "analog-top-pex/20261217T181349Z"          # schematic, same bench
CPV = "comparator-pvt/20261130T191715Z"
NOI = "cell-trannoise/20261130T083549Z"
NOP = "cell-trannoise-pex-mars/20261222T063422Z"
RMP = "ramp-simple/20261113T173433Z"
FLO = "chip-floorplan/20261119T004832Z"
LVS = "lvs/20261106T133311Z"
ICL = "mixed_signal/analog_layout/ic_source/"
_c = {}


def path(p):
    return os.path.join(ROOT, p)


def run(r):
    if r not in _c:
        _c[r] = json.load(open(path("runs/%s/metrics.json" % r)))
    return _c[r]


def read(p):
    return open(path(p), encoding="utf-8").read()


def grab(p, pattern):
    """first match in a document; the claim fails if the text has gone"""
    m = re.search(pattern, read(p), re.S)
    if not m:
        raise KeyError("%s: /%s/ not found" % (p, pattern))
    g = m.groups()
    return float(g[0]) if len(g) == 1 else tuple(float(x) for x in g)


def data(n):
    return json.load(open(os.path.join(HERE, "data", n)))


S, C, T, H = (run(r)["metrics"] for r in (STIM, PEX, PTT, SCH))
CK = {k: read(ICL + "data/%s/check.txt" % k) for k in ("pre", "pex")}


def ic(which, key):
    m = re.search(r"%s\|? = (-?[\d.]+)" % key, CK[which])
    return float(m.group(1))


def verdicts(r):
    c = run(r)["checks"]
    return sum(x.startswith("PASS") for x in c), sum(x.startswith("FAIL") for x in c)


def spread(m, suffix=""):
    e = [m["bps_err%d%s" % (k, suffix)] for k in range(4)]
    return max(e) - min(e)


def low(m, k, suffix=""):
    return (m["vref_bot%d%s" % (k, suffix)] - m["vref_ts_%d%s" % (k, suffix)]) * 1e3


SS, FF = "__ss_85_3p0", "__ff_0_3p6"
slow8 = [S["d_spread_lsb_slow_ss_%d_%s" % (t, v)] for t in (0, 27, 85) for v in ("3_0", "3_3", "3_6") if (t, v) != (85, "3_0")]
PV = list(csv.DictReader(open(path("mixed_signal/Analog_top/data/pvt_cells.csv"))))
ssv = [float(r["plate_spread_lsb"]) for r in PV if r["corner"] == "ss"]
bot = {v: [float(r["bot_max_v"]) for r in PV if float(r["vdd"]) == v] for v in (3.0, 3.3, 3.6)}
room = [float(r["vdd"]) - float(r["bot_max_v"]) for r in PV]
ff036 = [float(r["bot_max_v"]) for r in PV if r["corner"] == "ff" and float(r["temp"]) == 0 and float(r["vdd"]) == 3.6][0]
ovn = sum(b > 3.3 for b in bot[3.6])
icp = {k: [float(r["i_err_pct"]) for r in csv.DictReader(open(path(ICL + "data/%s/pvt.csv" % k)))] for k in ("pre", "pex")}
OFF = [r for r in csv.DictReader(open(path("mixed_signal/comparator/data/pvt_offset_lin.csv"))) if r["variant"] == "sw"]
REF, WAV = data("f_ref.json"), data("f_tests.json")["wave"]
CMP = data("f_cmp.json")
ABL = json.load(open(path(ICL + "data/sens/ablation.json"))) if os.path.exists(path(ICL + "data/sens/ablation.json")) else None
CT = json.load(open(path(ICL + "data/pex_summary.json")))["ctot_magic_ff"]
LSB_SS, C0 = WAV["s0"]["lsb_mv"], 54.52e-15
A_IN = math.pi * 224 * LSB_SS * 1e-3             # slope of a full-range sine per hertz, V
Z = S["c_low_slope0_mv"] * 1e-3 / (4 * C0 * A_IN * 10e6)
K = S["c_res_pp_lsb"] / 0.25
FOK = 0.25 * LSB_SS * 1e-3 / (S["c_delay_spread_ns"] * 1e-9) / A_IN / 1e6
CPF = 1 / (2 * math.pi * 10e6 * Z / K) * 1e12
PRE_ROLL = grab("docs/decisions/0025-ramp-code-budget-vrlo-crosstalk.md", r"VR_LO = 0\.5 V - ([\d.]+) mV") / 6.70
WORST, WORST0 = (min(float(r["code_offset_lsb"]) for r in OFF if r["cell"].startswith(c) and r["code_offset_lsb"] not in ("", "nan"))
                 for c in ("ss_85", "ss_0"))
P = run(CPV)["metrics"]
N, NP, R = (run(r)["metrics"] for r in (NOI, NOP, RMP))
SW = {k: REF[k]["swing_mv"] for k in ("sch", "lay_tt", "lay_ss")}
DIP = REF["lay_ss"]["dip_mv"]
clr = min(float(re.search(r"min clearance ([\d.]+) ns", c).group(1)) for r in (PTT, PEX) for c in run(r)["checks"] if "min clearance" in c)
RL = "mixed_signal/analog_layout/ramp_simple/REPORT.md"
VL = "mixed_signal/analog_layout/vrlo_ref/REPORT.md"
rec, reclim = grab(VL, r"\(([\d.]+) against ([\d.]+) mV at ss")
u0, u1 = grab(ICL + "REPORT.md", r"`(\d+) → (\d+)`")
xt = R["adc4_xts_d24_lsb"]
npt = [S["a_err%d_lsb_pos%s" % (k, p)] for p in ("16p5", "80p5", "160p5", "240p5") for k in range(4)]
ap = {p: npt[4 * i:4 * i + 4] + [S["a_spread_lsb_pos" + p]] for i, p in enumerate(("16p5", "80p5", "160p5", "240p5"))}
lost = sum("lost twice" in c for c in run(NOI)["checks"])
nsim = [int(re.search(r"ct: (\d+) VACASK", x).group(1)) for x in run(NOI)["reports"] if "VACASK runs to simulate" in x][0]

CLAIMS_F = [
    # f01
    ("f01", "Ramp current {:.1f} % high; loop margin {:.1f}°", (ic("pex", "nom_i_err_pct"), ic("pex", "loopff_pm_deg")), ICL + "data/pex/check.txt"),
    # f02
    ("f02", "Plate error | {:.2f} | {:.2f} | {:.2f} | {:.2f}", [C["bps_err%d%s" % (k, SS)] for k in range(4)], PEX),
    ("f02", "Above cell 0 | – | {:+.2f} | {:+.2f} | {:+.2f}", [C["bps_err%d%s" % (k, SS)] - C["bps_err0" + SS] for k in (1, 2, 3)], PEX),
    ("f02", "{:.2f} step against 0.25: the only failing check of 13", [spread(C, SS)], PEX),
    ("f02", "| {:.2f} | {:.2f} | {:.2f} | {:.2f} | {:.2f} | limit 0.25", (spread(H), float([r for r in PV if r["cell"] == "ss_85_3.0"][0]["plate_spread_lsb"]), spread(T), spread(C, FF), spread(C, SS)), "%s, %s, %s, Analog_top/data/pvt_cells.csv" % (SCH, PTT, PEX)),
    ("f02", "a 10 MHz sine is {:.1f} steps off ({:.1f} on the schematic)", (S["c_res_pp_lsb"], S["cs_res_pp_lsb"]), STIM),
    ("f02", "typical schematic: {:.0f} / {:.0f} / {:.0f} / {:.0f}", [C["code%d%s" % (k, SS)] for k in range(4)], PEX),
    ("f02", "typical schematic: {:.0f} / {:.0f} / {:.0f} / {:.0f}", [H["code%d" % k] for k in range(4)], SCH),
    ("f02", "four equal steady inputs agree to {:.3f} step", [S["a_spread_max_lsb"]], STIM),
    ("f02", "The eight other slow cases also fail after layout ({:.2f} to {:.2f} step)", (min(slow8), max(slow8)), STIM),
    ("f02", "1 step = {:.1f} mV at 3.3 V", [REF["lay_tt"]["lsb_mv"]], "data/f_ref.json"),
    # f03
    ("f03", "Schematic, typical | {:.2f} | {:.2f} | {:.2f} | {:.2f}", [low(H, k) for k in range(4)], SCH),
    ("f03", "After layout, typical | {:.2f} | {:.2f} | {:.2f} | {:.2f}", [low(T, k) for k in range(4)], PTT),
    ("f03", "After layout, slow case | {:.2f} | {:.2f} | {:.2f} | {:.2f}", [low(C, k, SS) for k in range(4)], PEX),
    ("f03", "{:.1f} mV low when cell 1 samples", [low(C, 1, SS)], PEX),
    ("f03", "1 mV low at the sample shifts that cell by about {:.1f} step", [1 / REF["lay_ss"]["lsb_mv"] / REF["lay_ss"]["alpha"][1]], "data/f_ref.json (computed)"),
    # f04
    ("f04", "| 0 | 3 | {:.2f} | {:.0f} | {:.1f} | 1 | 2 | {:.2f} | {:.0f} | {:.1f} | 2 | 1 | {:.2f} | {:.0f} | {:.1f} | 3 | 0 | none | {:.1f} | –",
     sum([[REF["lay_ss"]["step_v"][k], SW["lay_ss"][k], S["base_low%d_mv" % (k + 1)]] for k in range(3)], []) + [SW["lay_ss"][3]], STIM + "; swings: data/f_ref.json (waveform)"),
    ("f04", "a small dip ({:.0f} to {:.0f} mV", (-max(DIP), -min(DIP)), "data/f_ref.json (waveform)"),
    ("f04", "| {:.0f} mV | {:.0f} | {:.0f} mV | {:.0f} | {:.0f} mV | {:.0f}", (SW["lay_ss"][0], DIP[0], SW["lay_ss"][1], DIP[1], SW["lay_ss"][2], DIP[2]), "data/f_ref.json (waveform)"),
    ("f04", "{:.0f} to {:.0f} % of the swing", sorted(100 * S["base_low%d_mv" % (k + 1)] / SW["lay_ss"][k] for k in range(3))[::2], STIM + "; data/f_ref.json"),
    ("f04", "not milder: {:.1f} steps", [S["c_res_pp_lsb"]], STIM),
    # f05
    ("f05", "Usual test input (the failure) | {:.2f} | 0.25 | fails", [S["base_spread_lsb"]], STIM),
    ("f05", "Cells differ by, at worst | {:.3f} | 0.25 | passes", [S["a_spread_max_lsb"]], STIM),
    ("f05", "Same, over cells and levels | {:.3f}", [S["a_static_spread_lsb"]], STIM),
    ("f05", "Sample 30 ns after the step | {:+.2f} | {:.1f} % of step", (S["b_up_leak1_lsb"], S["b_up_leak1_pct_of_step"]), STIM),
    ("f05", "Samples 80, 130 ns after | {:+.2f}, {:+.2f}", (S["b_up_leak2_lsb"], S["b_up_leak3_lsb"]), STIM),
    ("f05", "Samples off a pure sine by | {:.1f} | 0.25 | fails | Same, schematic netlist | {:.1f} | 0.25 | fails", (S["c_res_pp_lsb"], S["cs_res_pp_lsb"]), STIM),
    ("f05", "Slow cases over the limit | {:.0f} of {:.0f} | worst {:.2f}", (S["d_cases_over_limit_or_missing"], S["d_cases"], max(slow8 + [S["base_spread_lsb"]])), STIM),
    ("f05", "Failing case, wire resistance | {:.2f} | 0.25 | fails", [S["d_spread_lsb_rc_ss_85_3_0"]], STIM),
    ("f05", "C fails by a factor of {:.0f}, by {:.0f} on the schematic", (K, S["cs_res_pp_lsb"] / 0.25), STIM),
    ("f05", "agree to {:.3f} step, at every level", [S["a_spread_max_lsb"]], STIM),
    ("f05", "The whole {:.2f} step is the input moving", [S["base_spread_lsb"]], STIM),
    ("f05", "distance of the {:.0f} sampled values", [S["c_points"]], STIM),
    # f06
    ("f06", "moves the reference by {:.0f} mV; it is still {:.1f} mV off when cell 1 samples", (WAV["up"]["swing_max_mv"], S["b_up_low1_mv"]), STIM + "; swing: data/f_tests.json (waveform)"),
] + [
    ("f06", "| %s | {:.3f} | {:.3f} | {:.3f} | {:.3f} | {:.3f}" % lab, ap[p], STIM)
    for lab, p in (("16", "16p5"), ("80", "80p5"), ("160", "160p5"), ("240", "240p5"))
] + [
    ("f06", "as is | {:.3f} | {:.3f} | {:.3f} | {:.3f} | {:.2f}", [S["base_err%d_lsb" % k] for k in range(4)] + [S["base_spread_lsb"]], STIM),
    ("f06", "added | {:+.3f} | {:+.3f} | {:+.3f} | {:+.3f} | {:.2f}", [S["dyn%d_lsb" % k] for k in range(4)] + [S["dyn_spread_lsb"]], STIM),
    ("f06", "The error of {:.2f} steps is the same", [sum(npt) / 16], STIM),
    ("f06", "At rest: {:.3f} step between cells", [S["a_spread_max_lsb"]], STIM),
    ("f06", "| 0 | before | {:+.2f} | {:+.2f} | 1 | 30 ns | {:+.2f} | {:+.2f} | 2 | 80 ns | {:+.2f} | {:+.2f} | 3 | 130 ns | {:+.2f} | {:+.2f}",
     sum([[S["b_up_leak%d_lsb" % k], S["b_down_leak%d_lsb" % k]] for k in range(4)], []), STIM),
    ("f06", "Cell 1 keeps {:.1f} % of it", [S["b_up_leak1_pct_of_step"]], STIM),
    ("f06", "({:.2f} mV at this case)", [LSB_SS], "data/f_tests.json"),
    # f07
    ("f07", "as cells stop following: {:.0f}, {:.0f}, {:.0f}, {:.0f} mV", [S["c_low_slope%d_mv" % k] for k in range(4)], STIM),
    ("f07", "One sine for all cells | {:.1f} | 0.25 | Plus one offset per cell | {:.1f} | 0.25 | Own instant per cell | {:.2f} | 0.25 | Schematic, one sine | {:.1f} | 0.25",
     (S["c_res_pp_lsb"], S["c_res_pp_cal_lsb"], S["c_res_pp_percell_lsb"], S["cs_res_pp_lsb"]), STIM),
    ("f07", "| 0 | 4 | {:.0f} | {:.2f} | 1 | 3 | {:.0f} | {:.2f} | 2 | 2 | {:.0f} | {:.2f} | 3 | 1 | {:.0f} | {:.2f}",
     sum([[S["c_low_slope%d_mv" % k], -S["c_delay%d_ns" % k]] for k in range(4)], []), STIM),
    ("f07", "about {:.0f} mV per cell", [S["c_low_slope0_mv"] / 4], STIM),
    ("f07", "shift of the sampling instant: {:.1f} ns between cell 0 and cell 3", [S["c_delay_spread_ns"]], STIM),
    ("f07", "about {:.0f} kΩ at 10 MHz here (computed)", [Z / 1e3], STIM + " (computed)"),
    ("f07", "| {:+.0f} | {:+.0f} | {:+.0f} | {:+.0f}", [-S["c_low_sine_0_c%d_mv" % k] for k in range(4)], STIM),
    ("f07", "up to about {:.1f} MHz at full range", [FOK], STIM + " (computed)"),
    # f08
    ("f08", "After layout {:.0f} of {:.0f} cases are over the limit (worst {:.2f} at 85 °C, 3.0 V)", (sum(x > 0.25 for x in slow8 + [S["base_spread_lsb"]]), len(slow8) + 1, max(slow8 + [S["base_spread_lsb"]])), STIM),
    ("f08", "With wire resistance at the failing case: {:.2f}", [S["d_spread_lsb_rc_ss_85_3_0"]], STIM),
    ("f08", "about {:.1f} MHz at full range (estimate)", [FOK], STIM + " (computed)"),
    ("f08", "must be {:.0f} × stiffer at 10 MHz: about {:.0f} pF", (K, round(CPF, -1)), STIM + " (computed)"),
    ("f08", "today about {:.0f} kΩ at 10 MHz at the slow case; target about {:.0f} Ω", (Z / 1e3, round(Z / K, -1)), STIM + " (computed)"),
    ("f08", "a sampling instant per cell leaves {:.2f} step", [S["c_res_pp_percell_lsb"]], STIM),
    ("f08", "a 10 MHz sine, {:.0f} samples within 0.25 step", [S["c_points"]], STIM),
    # f10
    ("f10", "Current at typical | {:+.2f} % | {:+.2f} %", [ic(k, "nom_i_err_pct") for k in ("pre", "pex")], ICL + "data/{pre,pex}/check.txt"),
    ("f10", "Slowest-case sum | {:.2f} % | {:.2f} %", [ic(k, "slow_total_pct") for k in ("pre", "pex")], ICL + "data/{pre,pex}/check.txt"),
    ("f10", "mismatch, 3 sigma | {:.2f} % | {:.2f} %", [ic(k, "mc_i_3sigma_pct") for k in ("pre", "pex")], ICL + "data/{pre,pex}/check.txt"),
    ("f10", "45 cases, lowest | {:+.2f} % | {:+.2f} %", [min(icp[k]) for k in ("pre", "pex")], ICL + "data/{pre,pex}/pvt.csv"),
    ("f10", "45 cases, highest | {:+.2f} % | {:+.2f} %", [max(icp[k]) for k in ("pre", "pex")], ICL + "data/{pre,pex}/pvt.csv"),
    ("f10", "Checks failing | {:d} of {:d} | {:d} of {:d}", sum([[len(re.findall(r"(?m)^FAIL", CK[k])), len(re.findall(r"(?m)^(?:PASS|FAIL)", CK[k]))] for k in ("pre", "pex")], []), ICL + "data/{pre,pex}/check.txt"),
    ("f10", "| Typical | {:+.2f} % | {:+.2f} %", (H["ramp_gain_err_pct"], T["ramp_gain_err_pct"]), SCH + ", " + PTT),
    ("f10", "| Slow case | {:+.2f} %", [C["ramp_gain_err_pct" + SS]], PEX),
    ("f10", "| {:+.2f} % against 1.5 %, and {:.2f} % against 2.0 %", (ic("pex", "nom_i_err_pct"), ic("pex", "slow_total_pct")), ICL + "data/pex/check.txt"),
    # f11
    ("f11", "{:.1f} fF of wire and plate edge", [CT["ct"]], ICL + "data/pex_summary.json"),
    ("f11", "2 fF of 54.5 fF = {:.1f} % more current", [100 * 2.0 / 54.52], "computed"),
    ("f11", "from {:.1f} to {:.1f} %.", [max(icp[k]) - min(icp[k]) for k in ("pre", "pex")], ICL + "data/{pre,pex}/pvt.csv"),
    ("f11", "sum from {:.2f} to {:.2f} %", [ic(k, "slow_total_pct") for k in ("pre", "pex")], ICL + "data/{pre,pex}/check.txt"),
    ("f11", "| spread {:.2f} % | spread {:.2f} %", [max(icp[k]) - min(icp[k]) for k in ("pre", "pex")], ICL + "data/{pre,pex}/pvt.csv"),
    # f12
    ("f12", "Typical | {:.1f} | {:.1f} |", [ic(k, "loop_pm_deg") for k in ("pre", "pex")], ICL + "data/{pre,pex}/check.txt"),
    ("f12", "Slow, 85 °C, 3.0 V | {:.1f} | {:.1f}", [ic(k, "loopss_pm_deg") for k in ("pre", "pex")], ICL + "data/{pre,pex}/check.txt"),
    ("f12", "Fast, 85 °C, 3.6 V | {:.1f} | {:.1f}", [ic(k, "loopff_pm_deg") for k in ("pre", "pex")], ICL + "data/{pre,pex}/check.txt"),
    ("f12", "nodes carry {:.0f} to {:.0f} fF after layout; the sizing assumed {:.0f} fF", (min(CT["fh1"], CT["fh2"], CT["a"]), max(CT["fh1"], CT["fh2"], CT["a"]), 1e15 * grab("mixed_signal/ic_source/size_ic.py", r"C_PAR_A = ([\de.-]+)")), ICL + "data/pex_summary.json, ic_source/size_ic.py"),
    ("f12", "settles in {:.0f} µs at typical, limit 60", [ic("pex", "nom_t_start_us")], ICL + "data/pex/check.txt"),
    ("f12", "{:.0f} more compensation capacitors ({:.0f} to {:.0f} units)", (u1 - u0, u0, u1), ICL + "REPORT.md"),
    ("f12", "Predicted {:.1f}°", [grab(ICL + "REPORT.md", r"≥ ([\d.]+)°`\*\* in Magic")], ICL + "REPORT.md"),
    ("f12", "Fails a margin rule by {:.1f}°", [60 - ic("pex", "loopff_pm_deg")], ICL + "data/pex/check.txt"),
    ("f12", "gain = 1 at {:.0f} kHz", [ic("pex", "loop_f_unity_khz")], ICL + "data/pex/check.txt"),
    # f13
    ("f13", "worst | {:.4f} step", [P["lin_worst_level_spread_lsb"]], CPV),
    ("f13", "slow / 85 °C / 3.0 V | {:.0f} of 30", [P["lin_ss_85_3_undecided"]], CPV),
    ("f13", "slow / 0 °C / 3.0 V | {:.0f} of 30", [P["lin_ss_0_3_undecided"]], CPV),
    ("f13", "other 5 conditions | {:.0f} of {:.0f}", (sum(v for k, v in P.items() if k.startswith("lin_") and k.endswith("undecided") and "_ss_" not in k), 30 * sum(1 for k in P if k.startswith("lin_") and k.endswith("undecided") and "_ss_" not in k)), CPV),
    ("f13", "offset −{:.2f} and −{:.2f} steps", (-WORST, -WORST0), "comparator/data/pvt_offset_lin.csv"),
    ("f13", "starts {:.1f} steps above ramp start; this sample still has {:.1f} steps of room", (PRE_ROLL, PRE_ROLL + WORST), "ADR 0025 (78.2 mV / 6.70 mV); pvt_offset_lin.csv"),
    ("f13", "(spread {:.1f} to {:.1f} steps, one sigma)", [f(v for k, v in P.items() if k.endswith("code_offset_sigma_lsb") and k.startswith("lin_")) for f in (min, max)], CPV),
    # f15
    ("f15", "3.0 V | {:.3f} to {:.3f} V | pass", (min(bot[3.0]), max(bot[3.0])), "Analog_top/data/pvt_cells.csv"),
    ("f15", "3.3 V | {:.3f} to {:.3f} V | pass", (min(bot[3.3]), max(bot[3.3])), "Analog_top/data/pvt_cells.csv"),
    ("f15", "3.6 V | {:.3f} to {:.3f} V | fail, all {:d}", (min(bot[3.6]), max(bot[3.6]), ovn), "Analog_top/data/pvt_cells.csv"),
    ("f15", "| {:.0f} to {:.0f} mV above 3.3 V", (1e3 * (min(bot[3.6]) - 3.3), 1e3 * (max(bot[3.6]) - 3.3)), "Analog_top/data/pvt_cells.csv"),
    ("f15", "plate reaches {:.2f} V at a 3.6 V supply", [max(bot[3.6])], "Analog_top/data/pvt_cells.csv"),
    ("f15", "The excess is at most {:.0f} mV ({:.0f} %)", (1e3 * (max(bot[3.6]) - 3.3), 100 * (max(bot[3.6]) / 3.3 - 1)), "Analog_top/data/pvt_cells.csv"),
    ("f15", "After layout the plate is lower: {:.2f} V at the one 3.6 V case simulated (schematic there: {:.2f} V)", (C["vbot_max0" + FF], ff036), PEX + ", pvt_cells.csv"),
    # f16
    ("f16", "cell 0 {:.2f} V | cell 1 {:.2f} V | cell 2 {:.2f} V | cell 3 {:.2f} V", [H["vbot_max%d" % k] for k in range(4)], SCH),
    ("f16", "too: {:.2f} V at 3.3 V", [H["vbot_max0"]], SCH),
    ("f16", ", {:.2f} V at 3.6 V.", [float([r for r in PV if r["cell"] == "typical_27_3.6"][0]["bot_max_v"])], "Analog_top/data/pvt_cells.csv"),
    ("f16", "the ramp ends {:.0f} clock periods after its start", [256 + grab("mixed_signal/Analog_top/tb_params.inc", r"TOVR='(\d+)\*TCOUNT'")], "Analog_top/tb_params.inc"),
    # f17
    ("f17", "Noise passes: {:.3f} / {:.3f} step", (N["ct_c16_sigma_lsb"], N["ct_c240_sigma_lsb"]), NOI),
    ("f17", "{:d} of {:d} simulations stopped early; the tolerance check is off (× {:.2f}, limit × {:.2f})", (lost, nsim, N["ct_tol_sigma_ratio"], 1 + N["ct_tol_ratio_tol"]), NOI),
    ("f17", "passes all {:d} checks, no simulation lost: {:.3f} / {:.3f} step", (verdicts(NOP)[0], NP["cmp_sk_c16_sigma_lsb"], NP["cmp_sk_c240_sigma_lsb"]), NOP),
    ("f17", "slope −{:.2f} % against", [-grab(RL, r"(?s)level_slope_dev_pct`[^|]*\| (-[\d.]+) %")], RL),
    ("f17", "ramp top {:.3f} V against {:.3f} V", grab(RL, r"islow_vr_255_v` \(fails by design, ideal fixed I\) \| ([\d.]+) V \| [\d.]+ V \| >= ([\d.]+)"), RL),
    ("f17", "{:.0f} of {:.0f} checks fail", (lambda a, b: (b - a, b))(*grab(RL, r"\*\*(\d+) / (\d+) PASS\*\* \(3 expected")), RL),
    ("f17", "the chain passes {:.0f} of {:.0f}", grab(RL, r"\*\*(\d+) / (\d+) PASS \(0 FAIL\)"), RL),
    ("f17", "Fill {:.1f} % against a {:.0f} % target", [float(x) for x in re.search(r"macro fill ([\d.]+) % < (\d+) %", " ".join(run(FLO)["checks"])).groups()], FLO),
    # f18
    ("f18", "{:.3f} step ({:.3f} after layout) | 0.30 step | {:.0f} %", (xt, grab(RL, r"XT_d24 = \+([\d.]+)"), 100 * (0.3 - xt) / 0.3), RMP + ", " + RL),
    ("f18", "{:.3f} mV, slow case, after layout | {:.3f} mV | {:.0f} %", (rec, reclim, 100 * (1 - rec / reclim)), VL),
    ("f18", "at its slowest | {:.2f} %", [R["size_slow_margin_cell_pct"]], RMP),
    ("f18", "(after layout) | {:.2f} ns clear", [clr], PTT + ", " + PEX),
    ("f18", "Cell difference, slow case | {:.2f} | {:.2f} | 0.25", (max(ssv), spread(C, SS)), "Analog_top/data/pvt_cells.csv, " + PEX),
    ("f18", "case sum (%) | {:.2f} | {:.2f} | 2.0", [ic(k, "slow_total_pct") for k in ("pre", "pex")], ICL + "data/{pre,pex}/check.txt"),
    ("f18", "fast case (°) | {:.1f} | {:.1f} | 60", [ic(k, "loopff_pm_deg") for k in ("pre", "pex")], ICL + "data/{pre,pex}/check.txt"),
    ("f18", "({:.0f} % and {:.0f} % of room). The cell difference was not ({:.0f} %)", (100 * (1 - ic("pre", "slow_total_pct") / 2), 100 * (ic("pre", "loopff_pm_deg") / 60 - 1), 100 * (1 - max(ssv) / 0.25)), "computed from the rows above"),
    # f90
    ("f90", "at the slow case, a 10 MHz sine: {:.0f} samples within 0.25 step", [S["c_points"]], STIM),
    ("f90", "{:.0f} instead of {:.0f} compensation units", (u1, u0), ICL + "REPORT.md"),
]
if ABL is not None:
    CLAIMS_F.append(("f11", "| {:.2f} | {:.2f} | {:.2f} | {:.2f} | {:.2f} | limit 1.5 %",
                     [data("f_ic.json")["ablation"][k]["i_err_pct"] for k in ("pre", "drawn_sd", "sd_dum", "pex_magic")] + [ic("pex", "nom_i_err_pct")], ICL + "data/sens/ablation.json"))
r2 = {r["cell"]: r for r in PV}

# plotted data against the records: (file, what, same?)
F = data("f_tests.json")["m"]
DATA_F = [
    ("f_tests.json", "all %d metrics equal the record %s" % (len(F), STIM), all(S.get(k) == v for k, v in F.items())),
    ("f_tests.json", "schematic spread at the nine slow cases equals pvt_cells.csv", all(abs(v - float(r2["ss_" + k]["plate_spread_lsb"])) < 1e-9 for k, v in data("f_tests.json")["sch_ss"].items())),
    ("f_ref.json", "plate errors equal the records", all(REF[a]["bps_err"][k] == m["bps_err%d%s" % (k, x)] for a, m, x in (("sch", H, ""), ("lay_tt", T, ""), ("lay_ss", C, SS), ("lay_ff", C, FF)) for k in range(4))),
    ("f_pvt45.json", "45 cases, plate level and spread equal pvt_cells.csv", all(c["bot_max_v"] == float(r2[c["cell"]]["bot_max_v"]) and c["spread"] == float(r2[c["cell"]]["plate_spread_lsb"]) for c in data("f_pvt45.json")["cells"]) and len(PV) == 45),
    ("f_ic.json", "45 cases before and after layout equal pvt.csv", all(sorted(c["i_err_pct"] for c in data("f_ic.json")[k + "_pvt"]) == sorted(icp[k]) for k in ("pre", "pex"))),
    ("f_cmp.json", "worst level spread equals the record", CMP["worst_level_spread_lsb"] == P["lin_worst_level_spread_lsb"]),
    ("records", "failing checks: slow+fast run 25 of 26 pass, typical 13 of 13", verdicts(PEX) == (25, 1) and verdicts(PTT) == (13, 0)),
    ("records", "cell noise after layout 37 of 37; schematic run 34 / 9", verdicts(NOP) == (37, 0) and verdicts(NOI) == (34, 9)),
    ("records", "tool example fails its connectivity check (LVS 3 of 4)", verdicts(LVS) == (3, 1)),
    ("records", "equal-input and sine runs are at ss / 85 C / 3.0 V", all("ss_85_3.0]" in x for x in run(STIM)["reports"] if re.match(r"REPORT: \[(A|B|C|CS) ", x))),
    ("f15", "plate at least 0.26 V (3.6 V) and 0.23 V (all) below the supply", min(3.6 - b for b in bot[3.6]) >= 0.26 and min(room) >= 0.23),
    ("f08", "schematic stays below 0.14 at all nine slow cases", max(ssv) < 0.14 and len(ssv) == 9),
]
# slides that show the sine or steady-input results must name the slow case
SLOW = ["f02", "f04", "f05", "f06", "f07", "f08", "f90"]


def slide_texts():
    import matplotlib
    matplotlib.use("Agg")
    import fk
    out = {}

    def grab_fig(fig, key, name, links=()):
        t = [x.get_text() for x in fig.texts]
        for ax in fig.axes:
            t += [x.get_text() for x in ax.texts]
        out[key] = " | ".join(re.sub(r"\s+", " ", x).strip() for x in t if x.strip())
        fk.K.plt.close(fig)
    fk.save = grab_fig
    for f in sorted(glob.glob("fig_f*.py")):
        runpy.run_path(f)
    return {k: v.replace("\u2212", "-").replace("–", "-") for k, v in out.items()}


def main():
    txt = slide_texts()
    bad = 0
    for slide, tpl, vals, rec_ in CLAIMS_F:
        want = tpl.format(*vals).replace("\u2212", "-").replace("–", "-")
        ok = want in txt[slide]
        bad += not ok
        if not ok or "--list" in sys.argv:
            print("%s: %s: %s  [%s]" % ("PASS" if ok else "FAIL", slide, want, rec_))
    for f, what, ok in DATA_F:
        bad += not ok
        if not ok or "--list" in sys.argv:
            print("%s: %s: %s" % ("PASS" if ok else "FAIL", f, what))
    for s in SLOW:
        said = bool(re.search(r"slow (case|transistors)", txt[s], re.I))
        print("REPORT: %s: slow case %s" % (s, "named" if said else "NOT NAMED"), re.findall(r"[^|]{0,60}[Ss]low case[^|]{0,30}", txt[s])[:1])
    n = len(CLAIMS_F) + len(DATA_F)
    print("%s: claims_f: %d of %d (%d texts on slides, %d data checks), records in %s" % ("FAIL" if bad else "PASS", n - bad, n, len(CLAIMS_F), len(DATA_F), ROOT))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
