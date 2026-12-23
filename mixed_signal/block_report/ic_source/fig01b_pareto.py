"""fig01b_pareto -- how size_ic.py constructs three coupled Pareto frontiers and picks the
minimum-area feasible design on each:
  (a) pass mirror (nf_pass, R_s strips): area vs sigma(dI/I), subject to sigma <= 0.40 % (R13)
      and V_deg = I*R_s <= 0.26 V (headroom under cascode at ss/85 C/3.0 V -> R_s <= 8);
  (b) folded-cascode OTA (nf_pair = nf_sink): matched MOS gate area vs input-referred sigma(V_os),
      subject to sigma(V_os) <= 2.0 mV = 0.40 % of V_REF (R13 loop share);
  (c) compensation (C_F, C_g at omega_u = p_A / 4.4 for PM >= 60 deg, R6): MIM area (and startup
      time) vs duty sensitivity, subject to duty <= 0.20 %/% (R9) and startup <= 60 us (R7).
Data: data/pareto.json (from extract_pareto.py, read-only on ic_source/ LUTs and sizing.json)."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FILL_GREY, FS_S, FS_T, GREEN, GREY, INK, LIGHT, ORANGE, RED, save_fig  # noqa: E402

D = json.load(open(os.path.join("data", "pareto.json")))
CH = D["chosen"]
C = D["constraints"]

fig, (a0, a1, a2) = plt.subplots(1, 3, figsize=(16.8, 5.7), gridspec_kw=dict(wspace=0.30, bottom=0.19, top=0.86))

# ---- (a) Pass mirror Pareto: area vs sigma(dI/I) across degeneration R_s
styles_rs = {
    0: (GREY, ":", "R$_s$ = 0 (no deg.)"),
    4: (ORANGE, "--", "R$_s$ = 4 (0.14 V)"),
    8: (BLUE, "-", "R$_s$ = 8 (0.28 V, max headroom)"),
    9: (RED, "-.", "R$_s$ = 9 (0.31 V, triode at ss/85)"),
}
for c in D["pass_curves"]:
    rs = c["rs_units"]
    if rs not in styles_rs:
        continue
    col, ls, lab = styles_rs[rs]
    xs = [p["area_um2"] for p in c["pts"]]
    ys = [p["sigma_pct"] for p in c["pts"]]
    lw = 2.2 if rs == 8 else 1.4
    alpha = 1.0 if rs == 8 else 0.78
    a0.plot(xs, ys, ls=ls, color=col, lw=lw, alpha=alpha, label=lab, zorder=3 if rs == 8 else 2)
    if rs == 8:
        a0.scatter(xs, ys, s=20, color=BLUE, zorder=4)
a0.axhspan(C["mirror_sigma_max_pct"], 1.45, color=RED, alpha=0.06, zorder=0)
a0.axhline(C["mirror_sigma_max_pct"], color=RED, ls="--", lw=1.1)
a0.text(25, C["mirror_sigma_max_pct"] + 0.03, "R13 mirror gate: 0.40 %", color=RED, fontsize=FS_T, ha="left", va="bottom")
a0.scatter(CH["pass_area_um2"], CH["mirror_sigma_pct"], s=190, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
a0.annotate("chosen: nf = %d, R$_s$ = %d\n%.2f %%, %.0f µm²"
            % (CH["nf_pass"], CH["rs_units"], CH["mirror_sigma_pct"], CH["pass_area_um2"]),
            (CH["pass_area_um2"], CH["mirror_sigma_pct"]), xytext=(430, 0.14), textcoords="data",
            fontsize=FS_T, color=GREEN, arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))
a0.set_xlim(0, 880)
a0.set_ylim(0.05, 1.35)
a0.set_xlabel("pass mirror + R$_s$ area (µm²)", fontsize=FS_S)
a0.set_ylabel("mirror mismatch $\\sigma(\\Delta I/I)$ (%)", fontsize=FS_S)
a0.legend(fontsize=FS_T - 1, frameon=False, loc="upper right")
a0.set_title("(a) pass mirror: min area at R$_s\\leq$8, $\\sigma\\leq$0.40 %", fontsize=FS_S, loc="left")

# ---- (b) OTA pair & fold-sink Pareto: matched gate area vs input-referred sigma(V_os)
ox = [p["area_um2"] for p in D["ota_pts"]]
oy = [p["sigma_mv"] for p in D["ota_pts"]]
a1.plot(ox, oy, "-", color=BLUE, lw=2.1, zorder=3, label="Pareto front (nf = 4..60, step 4)")
a1.scatter(ox, oy, s=26, color=BLUE, zorder=4)
a1.axhspan(C["ota_sigma_max_mv"], 5.3, color=RED, alpha=0.06, zorder=0)
a1.axhline(C["ota_sigma_max_mv"], color=RED, ls="--", lw=1.1)
a1.text(790, C["ota_sigma_max_mv"] + 0.08, "R13 loop gate: 2.0 mV (0.40 %)", color=RED, fontsize=FS_T, ha="right", va="bottom")
# Highlight the infeasible neighbour nf = 24
p24 = next(p for p in D["ota_pts"] if p["nf"] == 24)
a1.scatter(p24["area_um2"], p24["sigma_mv"], s=55, marker="x", color=RED, lw=1.6, zorder=5)
a1.annotate("nf = 24: 2.06 mV\n(fails gate)", (p24["area_um2"], p24["sigma_mv"]),
            xytext=(210, 2.95), fontsize=FS_T - 0.5, color=RED,
            arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
a1.scatter(CH["ota_area_um2"], CH["ota_sigma_mv"], s=190, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
a1.annotate("chosen: nf = %d (nb = %d)\n%.2f mV, %.0f µm²"
            % (CH["nf_pair"], CH["nf_nb"], CH["ota_sigma_mv"], CH["ota_area_um2"]),
            (CH["ota_area_um2"], CH["ota_sigma_mv"]), xytext=(430, 0.95), textcoords="data",
            fontsize=FS_T, color=GREEN, arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))
a1.set_xlim(0, 810)
a1.set_ylim(0.6, 5.2)
a1.set_xlabel("OTA matched MOS gate area (µm²)", fontsize=FS_S)
a1.set_ylabel("OTA offset $\\sigma(V_{os})$ (mV)", fontsize=FS_S)
a1.legend(fontsize=FS_T - 1, frameon=False, loc="upper right")
a1.set_title("(b) OTA pair + sinks: smallest nf meeting 2.0 mV", fontsize=FS_S, loc="left")

# ---- (c) Compensation C_F vs C_g Pareto: MIM area vs duty sensitivity
cx = [p["mim_area_um2"] for p in D["comp_pts"]]
cy = [p["duty_recipe_pct_per_pct"] for p in D["comp_pts"]]
a2.plot(cx, cy, "-", color=BLUE, lw=2.1, zorder=3, label="Pareto front ($\\omega_u = p_A / 4.4$, PM $\\geq 60^\\circ$)")
a2.scatter(cx, cy, s=26, color=BLUE, zorder=4)
a2.axhspan(C["duty_max_pct_per_pct"], 0.56, color=RED, alpha=0.06, zorder=0)
a2.axhline(C["duty_max_pct_per_pct"], color=RED, ls="--", lw=1.1)
a2.text(4750, C["duty_max_pct_per_pct"] + 0.012, "R9 duty gate: 0.20 %/%", color=RED, fontsize=FS_T, ha="right", va="bottom")
# Mark where MC startup tail approaches 60 us (C_F >= 5 -> C_g >= 94 -> MC tail ~58.8 us; C_F=6 -> 68.2 us > 60 us)
p6 = next(p for p in D["comp_pts"] if p["c_f_units"] == 6)
a2.axvspan(p6["mim_area_um2"] - 150, 4950, color=ORANGE, alpha=0.08, zorder=0)
a2.axvline(p6["mim_area_um2"] - 150, color=ORANGE, ls=":", lw=1.1)
a2.text(p6["mim_area_um2"] - 80, 0.45, "R7 MC start-up\ntail > 60 µs\n(C$_F \\geq 6$)", color=ORANGE, fontsize=FS_T - 0.5, ha="left", va="top")
a2.scatter(CH["mim_area_um2"], CH["duty_recipe"], s=190, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
# Also plot measured duty sensitivity at the chosen C_F=4
a2.scatter(CH["mim_area_um2"], CH["duty_measured"], s=52, marker="D", color=GREEN, facecolor="white", lw=1.5, zorder=5,
           label="measured duty sens. (0.155 %/%)")
a2.annotate("chosen: C$_F$ = %d, C$_g$ = %d\n0.20 recipe (0.155 meas.)\n%d MIMs = %.0f µm²"
            % (CH["c_f_units"], CH["c_g_units"], CH["mim_units"], CH["mim_area_um2"]),
            (CH["mim_area_um2"], CH["duty_recipe"]), xytext=(2550, 0.28), textcoords="data",
            fontsize=FS_T - 0.5, color=GREEN, arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))
for p in D["comp_pts"]:
    if p["c_f_units"] in (1, 2, 3, 8):
        a2.text(p["mim_area_um2"] + 45, p["duty_recipe_pct_per_pct"] + 0.012,
                "C$_F$=%d" % p["c_f_units"], fontsize=FS_T - 2, color=GREY)
    elif p["c_f_units"] == 5:
        a2.text(p["mim_area_um2"] - 30, p["duty_recipe_pct_per_pct"] - 0.025,
                "C$_F$=5", fontsize=FS_T - 2, color=GREY, ha="center")
a2.set_xlim(900, 4900)
a2.set_ylim(0.04, 0.55)
a2.set_xlabel("total MIM area (µm²; 25 µm² / unit)", fontsize=FS_S)
a2.set_ylabel("duty sensitivity $C_U / (C_F + C_U)$ (%/%)", fontsize=FS_S)
a2.legend(fontsize=FS_T - 1, frameon=False, loc="upper right")
a2.set_title("(c) compensation: min C$_g$ at duty $\\leq$0.20 %/%", fontsize=FS_S, loc="left")

# Footer banner stating objective and spec constraints clearly
fig.text(0.5, 0.03,
         "Objective: minimise area (MOS + R$_s$ + MIM) & start-up time at fixed I$_{BIAS}$ = 3.25 µA.   "
         "Constraints: mirror $\\sigma \\leq$ 0.40 %, V$_{deg} \\leq$ 0.26 V (headroom), OTA $\\sigma(V_{os}) \\leq$ 2.0 mV (R13), "
         "duty $\\leq$ 0.20 %/% (R9), PM $\\geq 60^\\circ$ (R6), start-up $\\leq$ 60 µs (R7).",
         ha="center", va="center", fontsize=FS_T, color=INK,
         bbox=dict(boxstyle="round,pad=0.35", facecolor=FILL_GREY, edgecolor=LIGHT, lw=0.8))

save_fig(fig, "ic_source_01b_pareto")
