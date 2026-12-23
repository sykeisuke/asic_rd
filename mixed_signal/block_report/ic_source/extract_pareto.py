"""extract_pareto.py -- ic_source design-recipe Pareto sweeps -> ./data/pareto.json.

Evaluates the exact deterministic recipe equations of mixed_signal/ic_source/size_ic.py
using its own PDK gm/Id LUT tables (ic_source/work/lut/*.npz) and verifies every chosen
parameter against mixed_signal/ic_source/data/sizing.json. Read-only on ic_source/.

Run (host venv): python extract_pareto.py
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLK = os.path.join(ROOT, "mixed_signal", "ic_source")
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BLK)
import ic_common as ic  # noqa: E402

sz = json.load(open(os.path.join(BLK, "data", "sizing.json")))
rec = json.load(open(os.path.join(HERE, "data", "record.json")))
P = ic.Table("pfet_03v3")
N = ic.Table("nfet_03v3")

# Exact constants from size_ic.py
VDD = ic.VDD
V_REF = ic.V_REF
F_CLK = ic.F_CLK
I_BIAS = ic.I_BIAS
L_P, WF_P = 1.0, 2.0
L_C, WF_C, NF_C = 0.5, 2.0, 4
L_I, WF_I = 1.0, 2.0
L_N, WF_N = 1.0, 2.0
L_OL, WF_OL, NF_OL = 1.0, 2.0, 4
SINK_RATIO = (2, 3)
WF_D1, NF_D1 = 2.0, 4
SIG_MIRROR = 0.004
SIG_OS = 2.0e-3
V_DEG_MAX = 0.26
C_T_UNITS = 8
C_PAR_A = 5e-15
PM_TARGET_RATIO = 4.4

c_u = sz["predicted"]["c_unit_ff"] * 1e-15
i_ref = sz["predicted"]["i_ref_ua"] * 1e-6
r_u = sz["predicted"]["r_unit_kohm"] * 1e3
i_b = I_BIAS / 10
i_sink = i_b * SINK_RATIO[0] / SINK_RATIO[1]
i_pair = i_b / 2
i_fold = i_sink - i_pair

vgs_c = P.vgs_for(L_C, WF_C, i_ref / NF_C, 0.5)
vgs_d1 = P.vgs_for(L_C, WF_D1, i_sink / NF_D1, 0.5)
vgs_d2 = P.vgs_for(L_C, WF_C, i_sink, 0.5)
v_casp = VDD - vgs_d1 - vgs_d2

# 1. Pass mirror sweep: (nf_pass, rs_units)
pass_curves = []
for rs in (0, 2, 4, 6, 8, 9, 10):
    v_deg = i_ref * rs * r_u
    pts = []
    for nf in range(2, 41, 2):
        i_f = i_ref / nf
        vgs1 = P.vgs_for(L_P, WF_P, i_f, 0.3)
        gmid1 = P.at("gm", L_P, WF_P, vgs1, 0.3) / i_f
        vdsat1 = P.at("vdsat", L_P, WF_P, vgs1, 0.3)
        sig = ic.sig_dvt("pfet", L_P, WF_P, nf) / (1.0 / gmid1 + v_deg)
        vsd = VDD - v_deg - (v_casp + vgs_c)
        # Active device + resistor area of the matched pass pair (XM1, XMO + 2 x rs strips at 1x20 um on 2 um pitch)
        area_um2 = 2.0 * nf * WF_P * L_P + 2.0 * rs * 20.0 * 2.0
        pts.append(dict(nf=nf, area_um2=round(area_um2, 2), sigma_pct=round(100.0 * sig, 4),
                        vsd_margin_mv=round(1e3 * (vsd - vdsat1), 2)))
    pass_curves.append(dict(rs_units=rs, v_deg_v=round(v_deg, 4),
                            headroom_ok=(rs <= int(round(V_DEG_MAX / i_ref / r_u))), pts=pts))

# Verify chosen pass mirror matches sizing.json
p8 = next(c for c in pass_curves if c["rs_units"] == sz["params"]["rs_units"])
p_sel = next(pt for pt in p8["pts"] if pt["nf"] == sz["params"]["nf_pass"])
assert abs(p_sel["sigma_pct"] - sz["predicted"]["mirror_sigma_pct"]) < 1e-3, (p_sel, sz["predicted"])

# 2. OTA pair & fold-sink sweep: nf_pair = nf_sink (multiples of 4 for exact 2:3 ratio)
vgs_l = P.vgs_for(L_OL, WF_OL, i_fold / NF_OL, 0.8)
gm_l = P.at("gm", L_OL, WF_OL, vgs_l, 0.8) * NF_OL
sig_l = ic.sig_dvt("pfet", L_OL, WF_OL, NF_OL)
ota_pts = []
gm_in_chosen = None
for nf in range(4, 61, 4):
    vgs_in = P.vgs_for(L_I, WF_I, i_pair / nf, 1.0)
    gm_in = P.at("gm", L_I, WF_I, vgs_in, 1.0) * nf
    vgs_nb = N.vgs_for(L_N, WF_N, i_sink / nf, 0.3)
    gm_n = N.at("gm", L_N, WF_N, vgs_nb, 0.3) * nf
    sig_p = ic.sig_dvt("pfet", L_I, WF_I, nf)
    sig_n = ic.sig_dvt("nfet", L_N, WF_N, nf)
    sig_os = math.sqrt(sig_p ** 2 + (gm_n / gm_in * sig_n) ** 2 + (gm_l / gm_in * sig_l) ** 2)
    nf_nb = nf * SINK_RATIO[1] // SINK_RATIO[0]
    # Matched OTA gate area: 2 pair (XIA, XIR) + 3 sink copies (XN1, XN2, XNCS) + diode (XNB)
    area_um2 = (2 * nf + 3 * nf + nf_nb) * WF_I * L_I
    if nf == sz["params"]["nf_pair"]:
        gm_in_chosen = gm_in
    ota_pts.append(dict(nf=nf, nf_nb=nf_nb, area_um2=round(area_um2, 2),
                        sigma_mv=round(1e3 * sig_os, 4), sigma_pct=round(100.0 * sig_os / V_REF, 4),
                        gm_in_us=round(1e6 * gm_in, 4)))

o_sel = next(pt for pt in ota_pts if pt["nf"] == sz["params"]["nf_pair"])
assert abs(o_sel["sigma_mv"] - sz["predicted"]["ota_offset_sigma_mv"]) < 1e-3, (o_sel, sz["predicted"])

# 3. Compensation C_F vs C_g trade-off (at fixed PM_TARGET_RATIO = 4.4 and chosen gm_in)
comp_pts = []
t_start_typ_chosen = rec["nom_t_start_us"]
t_start_mc_max = 49.4  # [M] mc_2 in SLIDES.md
for cf_u in range(1, 11):
    c_f = cf_u * c_u
    g_a = F_CLK * c_u
    p_a = g_a / (c_f + c_u + C_PAR_A)
    omega_u = p_a / PM_TARGET_RATIO
    cg_u = int(math.ceil(gm_in_chosen / omega_u / c_u))
    duty_recipe = c_u / (c_f + c_u)  # % per % duty
    mim_units = 1 + cf_u + C_T_UNITS + cg_u
    mim_area = mim_units * 25.0
    # Start-up scales linearly with C_g at fixed OTA slew current I_sink / C_g
    t_start_est_typ = t_start_typ_chosen * (cg_u / sz["params"]["c_g_units"])
    t_start_est_mc_max = t_start_mc_max * (cg_u / sz["params"]["c_g_units"])
    comp_pts.append(dict(c_f_units=cf_u, c_g_units=cg_u, mim_units=mim_units,
                         mim_area_um2=round(mim_area, 1), duty_recipe_pct_per_pct=round(duty_recipe, 4),
                         p_a_khz=round(p_a / (2 * math.pi) * 1e-3, 2),
                         f_u_khz=round(gm_in_chosen / (cg_u * c_u) / (2 * math.pi) * 1e-3, 2),
                         t_start_est_typ_us=round(t_start_est_typ, 2),
                         t_start_est_mc_max_us=round(t_start_est_mc_max, 1)))

c_sel = next(pt for pt in comp_pts if pt["c_f_units"] == sz["params"]["c_f_units"])
assert c_sel["c_g_units"] == sz["params"]["c_g_units"], (c_sel, sz["params"])
assert c_sel["mim_units"] == sz["predicted"]["mim_units"], (c_sel, sz["predicted"])

out = dict(
    chosen=dict(
        nf_pass=sz["params"]["nf_pass"], rs_units=sz["params"]["rs_units"],
        pass_area_um2=p_sel["area_um2"], mirror_sigma_pct=p_sel["sigma_pct"],
        v_deg_v=sz["predicted"]["v_deg_v"],
        nf_pair=sz["params"]["nf_pair"], nf_nb=sz["params"]["nf_nb"],
        ota_area_um2=o_sel["area_um2"], ota_sigma_mv=o_sel["sigma_mv"],
        ota_sigma_pct=o_sel["sigma_pct"] if "sigma_pct" in o_sel else round(100 * o_sel["sigma_mv"] / 500.0, 4),
        c_f_units=sz["params"]["c_f_units"], c_g_units=sz["params"]["c_g_units"],
        mim_units=c_sel["mim_units"], mim_area_um2=c_sel["mim_area_um2"],
        duty_recipe=c_sel["duty_recipe_pct_per_pct"],
        duty_measured=rec["op_duty_sens_pct_per_pct"],
        t_start_typ_us=t_start_typ_chosen,
        t_start_mc_max_us=t_start_mc_max,
    ),
    constraints=dict(
        mirror_sigma_max_pct=100.0 * SIG_MIRROR,
        v_deg_max_v=V_DEG_MAX,
        ota_sigma_max_mv=1e3 * SIG_OS,
        duty_max_pct_per_pct=0.20,
        t_start_max_us=60.0,
        pm_min_deg=60.0,
        pm_ratio=PM_TARGET_RATIO,
    ),
    pass_curves=pass_curves,
    ota_pts=ota_pts,
    comp_pts=comp_pts,
)
json.dump(out, open(os.path.join(OUT, "pareto.json"), "w"), indent=1)
print("wrote ic_source/data/pareto.json: pass nf=%d rs=%d (%.3f%%), ota nf=%d (%.2f mV), comp CF=%d Cg=%d (%d MIMs)"
      % (out["chosen"]["nf_pass"], out["chosen"]["rs_units"], out["chosen"]["mirror_sigma_pct"],
         out["chosen"]["nf_pair"], out["chosen"]["ota_sigma_mv"],
         out["chosen"]["c_f_units"], out["chosen"]["c_g_units"], out["chosen"]["mim_units"]))
