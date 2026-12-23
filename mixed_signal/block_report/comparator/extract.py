"""extract.py -- compact slide data for the comparator block report.

Reads the comparator's run records and data files and writes everything the
figures need into ./data/. The figures read only ./data/.

    source /root/github/asic_rd/asic/bin/activate && python extract.py

Cell: the 11-device `comparator` of ADR 0033 (designed 2026-11-21 as comp_swap):
PMOS 5T OTA + three plain skewed inverters INV1 (strong N) / INV2 (strong P) /
INV3 (strong N); plate on inp, VREF on inn; dout falls once. Macro form
`comparator_d` (+ bias diode XREFP). Layout `comparator_sk`.
Variant names in the metric lines: `sw` = this cell, `base` = the previous
12-device comparator (frozen in comparator/ref/comparator_12dev.spice).

Sources (fixed run stamps, not `latest`):
  runs/comparator/20261130T034438Z            typical gates at the ideal 1.931 uA, offset_lin (3 cells), bias table
  runs/comparator-schematic/20261130T083601Z  drawing vs deck, design currents vs ngspice, gain / static power at 3.25 uA
  runs/comparator-pvt/20261130T191715Z        45-cell PVT, ngspice MC at 7 cells, offset_lin at 7 cells
  runs/comparator-layout/20261217T050124Z     comparator_sk: DRC / LVS / names (final)
  runs/comparator-pex/20261217T050211Z        pre-layout comparator_d vs extracted comparator_sk
  runs/comparator-layout|pex/20261130T05..09  the layout steps of REPORT_SK.md "How it got here"
  runs/analog-top/20261217T014027Z            Analog_top v9 (this comparator) at typical
  runs/analog-top-pvt/20261130T083549Z        Analog_top v9 over 45 PVT cells
  runs/cell-trannoise/20261130T083549Z        one-cell VACASK transient noise, v9
  runs/cell-trannoise-pex-mars/20261222T063422Z   the same with the extracted comparator_sk
  mixed_signal/comparator/data/*.csv, sizing.json   pvt, pvt_base, pvt_mc, pvt_offset_lin, bias_req, stage_a/b
  mixed_signal/comparator/pex/data/pex_compare.csv
  mixed_signal/comparator/pex/work/<dut>_<corner>/tran_<level>/tran.csv   PEX bench waveforms (by script only)
  mixed_signal/analog_layout/misc/assets/comparator_sk.png                layout render
"""
import csv
import glob
import json
import os
import re
import shutil

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MS = os.path.normpath(os.path.join(HERE, "..", ".."))
ROOT = os.path.normpath(os.path.join(MS, ".."))
CMP = os.path.join(MS, "comparator")
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)

RUN_TYP = "runs/comparator/20261130T034438Z"
RUN_SCH = "runs/comparator-schematic/20261130T083601Z"
RUN_PVT = "runs/comparator-pvt/20261130T191715Z"
RUN_LAY = "runs/comparator-layout/20261217T050124Z"
RUN_PEX = "runs/comparator-pex/20261217T050211Z"
RUN_TOP = "runs/analog-top/20261217T014027Z"
RUN_TOP_SAME = "runs/analog-top/20261130T034858Z"    # typical run of the circuit RUN_TOP_PVT was made with
RUN_TOP_PVT = "runs/analog-top-pvt/20261130T083549Z"
RUN_CTN = "runs/cell-trannoise/20261130T083549Z"
RUN_CTNX = "runs/cell-trannoise-pex-mars/20261222T063422Z"
LSB_MV = 6.701613                    # ADR 0025 grid at 3.3 V


def metrics(run):
    return json.load(open(os.path.join(ROOT, run, "metrics.json")))


def dump(name, obj):
    with open(os.path.join(OUT, name), "w") as f:
        json.dump(obj, f, indent=1)
    print("wrote data/" + name)


def copy(src, name):
    shutil.copy(src, os.path.join(OUT, name))
    print("wrote data/" + name)


def rep(pattern, lines):
    for s in lines:
        m = re.search(pattern, s)
        if m:
            return m
    raise SystemExit("not found: " + pattern)


# start clean: nothing of the 12-device deck may be plotted
for f in glob.glob(os.path.join(OUT, "*")):
    os.remove(f)

# ---------------------------------------------------------------- circuit
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("cmp_intent", os.path.join(CMP, "intent.py"))
INT = importlib.util.module_from_spec(spec)
spec.loader.exec_module(INT)


def devices(path, sub):
    out, on = {}, False
    for line in open(path):
        if line.startswith(".subckt " + sub + " "):
            on = True
        elif line.startswith(".ends"):
            on = False
        elif on and line.startswith("X"):
            f = line.split()
            p = dict(kv.split("=") for kv in f[6:])
            out[f[0]] = dict(d=f[1], g=f[2], s=f[3], b=f[4], model=f[5], L=p["L"], W=p["W"], nf=int(p["nf"]))
    return out


devs = devices(os.path.join(CMP, "comparator.spice"), "comparator")
devs_d = devices(os.path.join(CMP, "comparator_d.spice"), "comparator_d")
assert len(devs) == 11 and len(devs_d) == 12, (len(devs), len(devs_d))
assert devs["XINP"]["g"] == "inp" and devs["XINP"]["d"] == "left" and devs["XINN"]["d"] == "outa"
assert devs["XINV1N"]["g"] == "outa" and devs["XINV1N"]["d"] == "outb"
assert devs["XINV2P"]["g"] == "outb" and devs["XINV2P"]["d"] == "outc"
assert devs["XINV3N"]["g"] == "outc" and devs["XINV3N"]["d"] == "dout"
ms = metrics(RUN_SCH)
assert ms["pass"]
S = ms["metrics"]
dump("circuit.json", dict(
    source="mixed_signal/comparator/comparator.spice, comparator_d.spice + intent.py (design currents)",
    macro_i_b_ua=INT.MACRO_I_B_UA, i_b_ua=INT.I_B_UA, macro_ua=INT.MACRO_UA, intent_ua=INT.INTENT_UA,
    tracking_only=list(INT.TRACKING_ONLY), devices=devs, bias_diode=devs_d["XREFP"],
    run_sch=RUN_SCH,
    ngspice_macro_ua={k[len("intent_mtrip_"):-3]: v for k, v in S.items() if k.startswith("intent_mtrip_")},
    ngspice_ib_ua={k[len("intent_ib_"):-3]: v for k, v in S.items() if k.startswith("intent_ib_")}))

# ---------------------------------------------------------------- sizing (size.py stages A / B)
sz = json.load(open(os.path.join(CMP, "data", "sizing.json")))
copy(os.path.join(CMP, "data", "stage_a.csv"), "sizing_stage_a.csv")
copy(os.path.join(CMP, "data", "stage_b.csv"), "sizing_stage_b.csv")
sb = list(csv.DictReader(open(os.path.join(OUT, "sizing_stage_b.csv"))))
pick = [r for r in sb if (r["inv1"], r["inv2"], r["inv3"]) == (sz["inv1"], sz["inv2"], sz["inv3"])]
assert len(pick) == 1 and abs(float(pick[0]["delay_worst"]) - sz["delay_worst_s"]) < 1e-12
assert len(sb) == 128 and all(r["polarity"] == "1" for r in sb)
dump("sizing_meta.json", dict(sz, n_combos=len(sb), source="mixed_signal/comparator/size.py, data/stage_a.csv, "
                                                             "data/stage_b.csv, data/sizing.json"))

# ---------------------------------------------------------------- typical (block bench, ideal 1.931 uA)
mt = metrics(RUN_TYP)
assert mt["pass"]
M = mt["metrics"]
lvl = dict(c4=4.5, plat=40.5, mid=128.5, top=250.5)
cells3 = ("typical_27_3p3", "ss_85_3", "ff_85_3p6")
typ = dict(
    run_typ=RUN_TYP, run_sch=RUN_SCH, run_pvt=RUN_PVT,
    n_pass=sum(s.startswith("PASS") for s in mt["checks"]), n_fail=sum(s.startswith("FAIL") for s in mt["checks"]),
    bias_ua=1.931, macro_ua=3.25, lsb_mv=LSB_MV,
    levels_lsb=lvl,
    **{v + "_" + q: {k: M["%s_%s_%s" % (v, k, q)] * 1e9 for k in lvl} for v in ("sw", "base")
       for q in ("delay_dyn",)},
    delay_spread_ns=M["sw_delay_spread"] * 1e9,
    delay_macro_ns=M["sw_mac_delay_dyn"] * 1e9, base_delay_macro_ns=M["base_mac_delay_dyn"] * 1e9,
    edge_ns=M["sw_edge_max"] * 1e9, base_edge_ns=M["base_edge_max"] * 1e9,
    latency_ns=M["sw_latency_ns_mean"], base_latency_ns=M["base_latency_ns_mean"],
    alpha=M["sw_alpha_trip_mean"], base_alpha=M["base_alpha_trip_mean"],
    p_avg_uw=M["sw_p_avg_max"] * 1e6, base_p_avg_uw=M["base_p_avg_max"] * 1e6,
    noise_pins_mv=M["sw_nz_own_vin"] * 1e3, base_noise_pins_mv=M["base_nz_own_vin"] * 1e3,
    ota_gain_vv=M["sw_ota_gain_vv"], ota_pole_mhz=M["sw_ota_pole_hz"] / 1e6,
    sigma_vos_mv=M["sw_mc_sigma_vos_v"] * 1e3, sigma_vos_lsb=M["sw_mc_sigma_in_lsb"], mc_samples=M["sw_mc_samples"],
    base_sigma_vos_mv=M["base_mc_sigma_vos_v"] * 1e3, base_sigma_vos_lsb=M["base_mc_sigma_in_lsb"],
    mc_crossed=M["sw_mc_n"],
    ncross={k: M["sw_%s_ncross" % k] for k in lvl},
    lin_spread_lsb={c: M["lin_sw_%s_worst_level_spread_lsb" % c] for c in cells3},
    lin_sigma_lsb={c: M["lin_sw_%s_code_offset_sigma_lsb" % c] for c in cells3},
    lin_mean_lsb={c: M["lin_sw_%s_code_offset_mean_lsb" % c] for c in cells3},
    gain_macro_stages_vv=[S["gain_macro_%s_vv" % k] for k in ("ota", "inv1", "inv2", "inv3")],
    gain_macro_vv=S["gain_macro_total_vv"], gain_macro_db=20 * np.log10(S["gain_macro_total_vv"]),
    p_macro_trip_uw=S["static_power_mtrip_uw"],
    p_macro_conv_uw=max(S["static_power_mbelow_uw"], S["static_power_mabove_uw"]),
    p_ib_trip_uw=S["static_power_ib_uw"],
    xtb_geom_delay_ns=S["xtb_geom_delay_dyn"] * 1e9,
    checks_typ=mt["checks"],
)
assert abs(max(typ["sw_delay_dyn"].values()) - 5.92) < 0.006
dump("typical.json", typ)

# ---------------------------------------------------------------- PVT + MC
mp = metrics(RUN_PVT)
P = mp["metrics"]
copy(os.path.join(CMP, "data", "pvt.csv"), "pvt.csv")
copy(os.path.join(CMP, "data", "pvt_base.csv"), "pvt_base.csv")
rows = list(csv.DictReader(open(os.path.join(OUT, "pvt.csv"))))
assert len(rows) == 45
assert abs(max(float(r["delay_max"]) for r in rows) - P["pvt_delay_max_s"]) < 1e-12
assert abs(max(float(r["delay_macro"]) for r in rows) - P["pvt_delay_macro_max_s"]) < 1e-12
assert abs(max(float(r["fall"]) for r in rows) - P["pvt_fall_max_s"]) < 1e-12
assert abs(max(float(r["noise"]) for r in rows) - P["pvt_noise_max_v"]) < 1e-12
assert abs(min(float(r["vtrip_off"]) for r in rows) - P["pvt_trip_offset_min_v"]) < 1e-9
copy(os.path.join(CMP, "data", "pvt_mc.csv"), "pvt_mc.csv")
mc = [r for r in csv.DictReader(open(os.path.join(OUT, "pvt_mc.csv"))) if r["variant"] == "sw"]
assert abs(max(float(r["sigma_v"]) for r in mc) - P["mc_pvt_sigma_max_v"]) < 1e-9
copy(os.path.join(CMP, "data", "pvt_offset_lin.csv"), "pvt_offset_lin.csv")
lin_cells = ["typical_27_3p3", "ss_85_3", "ff_0_3p6", "sf_27_3p3", "fs_27_3p3", "ss_0_3", "ff_85_3p6"]
dump("pvt_meta.json", dict(
    run=RUN_PVT, checks=mp["checks"],
    n_pass=sum(s.startswith("PASS") for s in mp["checks"]), n_fail=sum(s.startswith("FAIL") for s in mp["checks"]),
    delay_max_ns=P["pvt_delay_max_s"] * 1e9, delay_min_ns=P["pvt_delay_min_s"] * 1e9,
    delay_le_12p5=P["pvt_delay_le_12p5_cells"],
    delay_macro_max_ns=P["pvt_delay_macro_max_s"] * 1e9, delay_macro_min_ns=P["pvt_delay_macro_min_s"] * 1e9,
    base_delay_max_ns=P["pvt_base_delay_max_s"] * 1e9, base_delay_min_ns=P["pvt_base_delay_min_s"] * 1e9,
    base_delay_le_12p5=P["pvt_base_delay_le_12p5_cells"],
    base_delay_macro_max_ns=P["pvt_base_delay_macro_max_s"] * 1e9,
    fall_max_ns=P["pvt_fall_max_s"] * 1e9, noise_max_mv=P["pvt_noise_max_v"] * 1e3,
    polarity_cells=P["pvt_polarity_cells"], alpha_min=P["pvt_alpha_trip_min"], alpha_max=P["pvt_alpha_trip_max"],
    latency_min_ns=P["pvt_latency_min_ns"], latency_max_ns=P["pvt_latency_max_ns"],
    p_avg_max_uw=P["pvt_power_avg_max_w"] * 1e6,
    trip_off_min_mv=P["pvt_trip_offset_min_v"] * 1e3, trip_off_max_mv=P["pvt_trip_offset_max_v"] * 1e3,
    base_trip_off_min_mv=P["pvt_base_trip_offset_min_v"] * 1e3,
    base_trip_off_max_mv=P["pvt_base_trip_offset_max_v"] * 1e3,
    armed=sum(float(r["armed"]) >= 0.9 for r in rows), armed_min=min(float(r["armed"]) for r in rows),
    plate_rise_min=min(float(r["plate_rise_min"]) for r in rows),
    plate_end_max=max(float(r["plate_end_max"]) for r in rows),
    mc_ng_min_mv=P["mc_pvt_sigma_min_v"] * 1e3, mc_ng_max_mv=P["mc_pvt_sigma_max_v"] * 1e3,
    mc_ng_min_lsb=P["mc_pvt_sigma_min_lsb"], mc_ng_max_lsb=P["mc_pvt_sigma_max_lsb"],
    mc_base_min_lsb=P["mc_pvt_base_sigma_min_lsb"], mc_base_max_lsb=P["mc_pvt_base_sigma_max_lsb"],
    lin_spread_lsb={c: P["lin_%s_worst_level_spread_lsb" % c] for c in lin_cells},
    lin_sigma_lsb={c: P["lin_%s_code_offset_sigma_lsb" % c] for c in lin_cells},
    lin_undecided={c: P["lin_%s_undecided" % c] for c in lin_cells}))

# ---------------------------------------------------------------- bias requirement
copy(os.path.join(CMP, "data", "bias_req.csv"), "bias_req.csv")
b = [r for r in csv.DictReader(open(os.path.join(OUT, "bias_req.csv"))) if r["variant"] == "sw"]
assert len(b) == 90
for g, key in (("0", "deck"), ("1", "geom")):
    assert abs(max(float(r["req_scale"]) for r in b if r["geom"] == g) - M["bias_sw_%s_req_max" % key]) < 1e-9

# ---------------------------------------------------------------- layout + post-layout
ml = metrics(RUN_LAY)
assert ml["pass"]
L = ml["metrics"]
copy(os.path.join(MS, "analog_layout", "misc", "assets", "comparator_sk.png"), "layout_sk.png")

mx = metrics(RUN_PEX)
assert mx["pass"]
X = mx["metrics"]
copy(os.path.join(CMP, "pex", "data", "pex_compare.csv"), "pex_compare.csv")
pex = {(r["corner"], r["metric"]): r for r in csv.DictReader(open(os.path.join(OUT, "pex_compare.csv")))}
assert abs(float(pex[("tt", "delay_max_ns")]["sk"]) - X["pex_sk_tt_delay_max_ns"]) < 1e-6
pairs = {}
for x in rep(r"delay change without one capacitor pair \(ns\) (.*)", mx["reports"]).group(1).split(", "):
    k, v = x.strip().rsplit(" ", 1)
    pairs[k] = float(v)
wnet = {}
mm = rep(r"delay ([\d.]+) ns at 128.5 LSB changes by: no wiring C at all ([-+\d.]+), pre-layout junction areas "
         r"([-+\d.]+), no dummies ([-+\d.]+) ns; without the wiring C of (.*)", mx["reports"])
for x in mm.group(5).replace(" ns", "").split(", "):
    k, v = x.rsplit(" ", 1)
    wnet[k] = float(v)
rc = rep(r"supply wiring \(sum of segments\) vdd ([\d.]+) ohm, vss ([\d.]+) ohm", mx["reports"])
dump("pex_meta.json", dict(
    run=RUN_PEX, run_layout=RUN_LAY,
    n_pass=sum(s.startswith("PASS") for s in mx["checks"]), n_fail=sum(s.startswith("FAIL") for s in mx["checks"]),
    area_um2=L["comparator_sk_area_um2"], w_um=L["comparator_sk_width_um"], h_um=L["comparator_sk_height_um"],
    drc=L["comparator_sk_drc_violations"], density=L["comparator_sk_density_violations"],
    lvs=L["comparator_sk_lvs_match"], names=L["comparator_sk_names_devices"],
    dummies=L["comparator_sk_ref_dummies"],
    fingers=int(rep(r"comparator_sk drawn with gdsfactory and rendered: (\d+) fingers", ml["checks"]).group(1)),
    layout_checks=ml["checks"], layout_reports=ml["reports"], bias_ua=3.25,
    rc_bound_ps=float(rep(r"RC bound ([\d.]+) ps", mx["checks"]).group(1)),
    supply_r_vdd=float(rc.group(1)), supply_r_vss=float(rc.group(2)),
    sens_delay_ns=float(mm.group(1)), sens_nowire_ns=float(mm.group(2)), sens_prejunction_ns=float(mm.group(3)),
    sens_nodummies_ns=float(mm.group(4)), sens_net_ns=wnet, sens_pair_ns=pairs,
    caps={k[len("pex_sk_c_"):-3]: v for k, v in X.items() if re.match(r"pex_sk_c_[a-z]+_ff$", k)},
    caps_to={k[len("pex_sk_c_"):-3]: v for k, v in X.items() if re.match(r"pex_sk_c_[a-z]+_to_[a-z]+_ff$", k)}))

# PEX bench waveforms: plate, dout, outa; t = 0 at the plate's static-trip crossing
VDD = dict(tt=3.3, tti=3.3, ss=3.0, ff=3.6)


def wave(dut, corner, level):
    f = os.path.join(CMP, "pex", "work", "%s_%s" % (dut, corner), "tran_%s" % level, "tran.csv")
    a = np.loadtxt(f, skiprows=1, ndmin=2)            # t, bot (plate), top, dout, outa, i(vdd)
    t, plate, dout, outa = a[:, 0], a[:, 1], a[:, 3], a[:, 4]
    vdd = VDD[corner]
    vtrip = vdd / 2 + float(pex[(corner, "offset_mv")][dut]) * 1e-3
    after = 360e-9
    i = np.where((t > after) & (plate >= vtrip))[0][0]
    tc = t[i - 1] + (vtrip - plate[i - 1]) * (t[i] - t[i - 1]) / (plate[i] - plate[i - 1])
    j = np.where((t > after) & (dout <= vdd / 2))[0][0]
    td = t[j - 1] + (vdd / 2 - dout[j - 1]) * (t[j] - t[j - 1]) / (dout[j] - dout[j - 1])
    d = (td - tc) * 1e9
    rec = float(pex[(corner, "delay_ns_%s" % str(level).replace(".", "p"))][dut])
    assert abs(d - rec) < 0.05, (dut, corner, level, d, rec)
    keep = (t > tc - 150e-9) & (t < tc + 80e-9)
    np.savez_compressed(os.path.join(OUT, "wave_%s_%s_%s.npz" % (dut, corner, str(level).replace(".", "p"))),
                        t_ns=(t[keep] - tc) * 1e9, plate_mv=(plate[keep] - vdd / 2) * 1e3, dout=dout[keep],
                        outa=outa[keep], vtrip_mv=(vtrip - vdd / 2) * 1e3, delay_ns=d, delay_rec_ns=rec)
    print("wrote data/wave_%s_%s_%s.npz (delay %.2f ns, record %.2f)" % (dut, corner, level, d, rec))


for dut in ("pre", "sk"):
    for corner in ("tt", "tti"):
        wave(dut, corner, 40.5)

# ---------------------------------------------------------------- layout steps (REPORT_SK.md "How it got here")
# step labels are REPORT_SK.md's [D]; every number is read from the two records of each step
STEPS = [
    ("1", "opt12 ported, columns aligned", "20261130T055741Z", "20261130T083548Z"),
    ("2a", "rows packed", "20261130T084014Z", None),
    ("2b", "left column one pitch from inn", "20261130T084344Z", "20261130T084509Z"),
    ("3", "outb / outc shield", "20261130T084856Z", "20261130T085014Z"),
    ("4", "PB straps: inp next to diffusion", "20261130T085244Z", "20261130T085407Z"),
    ("5a", "inverter gaps 0.5 / 0.5", "20261130T085653Z", None),
    ("5b", "inverter gaps 0.7 / 0.5", "20261130T085758Z", "20261130T085919Z"),
    ("final", "two cuts per connection", RUN_LAY.split("/")[-1], RUN_PEX.split("/")[-1]),
]
steps = []
for tag, what, lay, px in STEPS:
    a = metrics("runs/comparator-layout/" + lay)
    la = a["metrics"]
    row = dict(step=tag, what=what, layout_run="runs/comparator-layout/" + lay, layout_pass=a["pass"],
               area_um2=la.get("comparator_sk_area_um2"), drc=la.get("comparator_sk_drc_violations"))
    if not a["pass"]:
        row["fail"] = [s for s in a["checks"] if s.startswith("FAIL")][:2]
    if px:
        q = metrics("runs/comparator-pex/" + px)["metrics"]
        row.update(pex_run="runs/comparator-pex/" + px, delay_ns=q["pex_sk_tt_delay_max_ns"],
                   kick_mv=q["pex_sk_tt_kick_mv"], c_outa_ff=q["pex_sk_c_outa_ff"],
                   c_inp_outa_ff=q["pex_sk_c_inp_to_outa_ff"], c_outa_outb_ff=q["pex_sk_c_outa_to_outb_ff"],
                   c_outb_outc_ff=q["pex_sk_c_outb_to_outc_ff"])
    steps.append(row)
assert abs(steps[-1]["delay_ns"] - X["pex_sk_tt_delay_max_ns"]) < 1e-9
dump("layout_steps.json", steps)

# ---------------------------------------------------------------- in the macro (Analog_top v9)
mtop = metrics(RUN_TOP)
T = mtop["metrics"]
prev = rep(r"prev compare: codes current ([\d/]+) / previous ([\d/]+)", mtop["reports"])
pw = rep(r"power over the ramp: total ([\d.]+) uW = AVDD ([\d.]+) .*cells ([\d.]+) = .*tracking \[T0, TS0\]: AVDD "
         r"([\d.]+) .*cells ([\d.]+)\)", mtop["reports"])
mpv = metrics(RUN_TOP_PVT)
pv = []
for s in mpv["reports"]:
    m = re.match(r"REPORT: pvt (\w+)_(\d+)_([\d.]+): .*codes ([\d /]+) \(vs typical ([-+\d/]+)\).*bottom plate max "
                 r"([\d.]+) V, comparator delay (-?[\d.]+)-(-?[\d.]+) ns", s)    # "A--B" = A to -B
    if m:
        pv.append(dict(corner=m.group(1), temp=m.group(2), vdd=m.group(3).replace("3.0", "3"),
                       codes=[int(c) for c in m.group(4).split("/")],
                       dcode=[int(c) for c in m.group(5).split("/")],
                       plate_max_v=float(m.group(6)), cmp_delay_min_ns=float(m.group(7)),
                       cmp_delay_max_ns=float(m.group(8))))
assert len(pv) == 45, len(pv)
assert all(r["cmp_delay_min_ns"] <= r["cmp_delay_max_ns"] < 0 for r in pv)
tt = next(r for r in pv if (r["corner"], r["temp"], r["vdd"]) == ("typical", "27", "3.3"))
# the PVT run predates the midref tap MIM of 2026-12-17: compared with the typical run of that same circuit
TS = metrics(RUN_TOP_SAME)["metrics"]
low = {k: min(m["cmp_delay%d" % i] for i in range(4)) * 1e9 for k, m in (("pvt circuit", TS), ("today", T))}
assert abs(tt["cmp_delay_min_ns"] - low["pvt circuit"]) < 0.01, (tt["cmp_delay_min_ns"], low)
print("comparator delay in the macro, typical: %.3f ns in the PVT run's circuit, %.3f ns today" % (low["pvt circuit"], low["today"]))
mct = metrics(RUN_CTN)
g = rep(r"c16 groups: ramp ([\d.]+), cmp ([\d.]+), ff ([\d.]+), sw ([\d.]+) LSB", mct["checks"])
t16 = rep(r"c16 total transient noise ([\d.]+) \+- ([\d.]+) LSB", mct["checks"])
t240 = rep(r"c240 total transient noise ([\d.]+) \+- ([\d.]+) LSB", mct["checks"])
mcx = metrics(RUN_CTNX)
gx = rep(r"c16 groups: ramp ([\d.]+), cmp ([\d.]+), ff ([\d.]+), sw ([\d.]+) LSB", mcx["checks"])
x16 = rep(r"c16 total transient noise ([\d.]+) \+- ([\d.]+) LSB", mcx["checks"])
x240 = rep(r"c240 total transient noise ([\d.]+) \+- ([\d.]+) LSB", mcx["checks"])
dump("macro.json", dict(
    run_ctnx=RUN_CTNX, ctnx_pass=mcx["pass"],
    noise_ext_c16_groups=dict(ramp=float(gx.group(1)), cmp=float(gx.group(2)), ff=float(gx.group(3)),
                              sw=float(gx.group(4))),
    noise_ext_c16_total=float(x16.group(1)), noise_ext_c16_se=float(x16.group(2)),
    noise_ext_c240_total=float(x240.group(1)), noise_ext_c240_se=float(x240.group(2)),
    run=RUN_TOP, run_pvt=RUN_TOP_PVT, run_ctn=RUN_CTN, pass_=mtop["pass"],
    n_pass=sum(s.startswith("PASS") for s in mtop["checks"]), n_fail=sum(s.startswith("FAIL") for s in mtop["checks"]),
    codes=[int(T["code%d" % k]) for k in range(4)], codes_ideal=[int(T["code_ideal%d" % k]) for k in range(4)],
    codes_prev=[int(c) for c in prev.group(2).split("/")],
    cmp_delay_raw=[T["cmp_delay%d" % k] for k in range(4)],
    p_ramp_total_uw=float(pw.group(1)), p_ramp_avdd_uw=float(pw.group(2)), p_ramp_cells_uw=float(pw.group(3)),
    p_track_avdd_uw=float(pw.group(4)), p_track_cells_uw=float(pw.group(5)),
    pvt=pv, pvt_checks=[s for s in mpv["checks"]],
    noise_c16_groups=dict(ramp=float(g.group(1)), cmp=float(g.group(2)), ff=float(g.group(3)), sw=float(g.group(4))),
    noise_c16_total=float(t16.group(1)), noise_c16_se=float(t16.group(2)),
    noise_c240_total=float(t240.group(1)), noise_c240_se=float(t240.group(2)),
    ctn_pass=mct["pass"], ctn_fails=[s for s in mct["checks"] if s.startswith("FAIL")]))
