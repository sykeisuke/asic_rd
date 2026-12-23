"""fig01b_pareto -- vrlo_ref sizing search Pareto frontier (size_vrlo.py):
  (a) Area vs Power over all 800 Stage A ngspice-simulated random samples, split by
      Stage A pass/fail and mirror length L_L (0.5 vs 1.0 um), with hyperbolic iso-(P*A)
      objective contours, the L_L = 1.0 um Pareto front, Stage B rejection of p98 (MC
      mismatch 1.020 > 0.85 LSB), and optimal pick p195 (min P*A feasible + knee);
  (b) Stage A binding transient constraints at ss/85 C/3.0 V (S1 kick residual vs
      systematic level error) and Stage B MC mismatch / noise gates.
Data: data/pareto.json (from extract_pareto.py)."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FILL_GREY, FS_S, FS_T, GREEN, GREY, INK, LIGHT, ORANGE, RED, save_fig  # noqa: E402

D = json.load(open(os.path.join("data", "pareto.json")))
CH = D["chosen"]
C = D["constraints"]
SA = D["stage_a"]
FR1 = D["front_ll1"]
SB = D["stage_b"]

fig, (a0, a1) = plt.subplots(1, 2, figsize=(16.2, 5.8), gridspec_kw=dict(wspace=0.26, bottom=0.19, top=0.86))

# ---- (a) Area vs Power Pareto frontier with P*A iso-cost contours
fail_a = [r for r in SA if (not r["ok"]) and 1200 <= r["area_um2"] <= 7200 and 15 <= r["power_uw"] <= 260]
pass_05 = [r for r in SA if r["ok"] and abs(r["ll"] - 0.5) < 1e-6]
pass_10 = [r for r in SA if r["ok"] and abs(r["ll"] - 1.0) < 1e-6]

# Hyperbolic iso-(P*A) contours
ax_grid = np.linspace(1500, 6900, 300)
for pa_k, ls, col, lbl_x in ((98.4, ":", RED, 2000), (124.3, "--", GREEN, 4450), (250.0, ":", LIGHT, 5400)):
    yy = (pa_k * 1e3) / ax_grid
    m = (yy >= 16) & (yy <= 230)
    a0.plot(ax_grid[m], yy[m], ls=ls, color=col, lw=1.0, alpha=0.85, zorder=1)
a0.text(4600, 124.3e3 / 4600 - 4.5, "P × A = 124k µW·µm²", fontsize=FS_T - 1.5, color=GREEN, ha="left", va="top")
a0.text(5400, 250e3 / 5400 + 3.0, "P × A = 250k", fontsize=FS_T - 1.5, color=GREY, ha="left", va="bottom")

a0.scatter([r["area_um2"] for r in fail_a], [r["power_uw"] for r in fail_a],
           s=10, color=LIGHT, alpha=0.75, lw=0, zorder=1, label="Stage A fail (714 / 800)")
a0.scatter([r["area_um2"] for r in pass_05], [r["power_uw"] for r in pass_05],
           s=28, color=ORANGE, alpha=0.65, lw=0, zorder=2, label="Stage A pass, L$_L$ = 0.5 µm (%d)" % len(pass_05))
a0.scatter([r["area_um2"] for r in pass_10], [r["power_uw"] for r in pass_10],
           s=30, color=BLUE, alpha=0.72, lw=0, zorder=3, label="Stage A pass, L$_L$ = 1.0 µm (%d)" % len(pass_10))

# Connected L_L = 1.0 um Pareto front
fx = [r["area_um2"] for r in FR1]
fy = [r["power_uw"] for r in FR1]
a0.plot(fx, fy, "-", color=BLUE, lw=2.2, zorder=4, label="L$_L$ = 1.0 µm Pareto front (%d pts)" % len(FR1))

# Rejected Stage B #1 (p98)
p98 = next(x for x in SB if x["k"] == 98)
a0.scatter(p98["area_um2"], p98["power_uw"], s=85, marker="x", color=RED, lw=2.0, zorder=5,
           label="Stage B rejected: p98 (MC 1.02 > 0.85 LSB)")
a0.annotate("p98: 44.0 µW, 2240 µm²\nP×A = 98k (1st tried)\nrejected: MC $\\sigma$ = 1.02 LSB",
            (p98["area_um2"], p98["power_uw"]), xytext=(1580, 128), textcoords="data",
            fontsize=FS_T - 1, color=RED, arrowprops=dict(arrowstyle="->", color=RED, lw=0.9))

# Chosen Stage B #2 (p195)
a0.scatter(CH["area_um2"], CH["power_uw"], s=210, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
a0.annotate("chosen p195 (L$_L$ = 1.0 µm)\n%.1f µW, %.0f µm² (P×A = 124k)\n10/10 Stage B, MC %.2f, noise %.3f LSB"
            % (CH["power_uw"], CH["area_um2"], CH["mc_sigma_lsb"], CH["noise_lsb"]),
            (CH["area_um2"], CH["power_uw"]), xytext=(3720, 96), textcoords="data",
            fontsize=FS_T - 0.5, color=GREEN,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="none", alpha=0.88),
            arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))

a0.set_xlim(1450, 6800)
a0.set_ylim(10, 225)
a0.set_xlabel("drawn device area: MOS + 55-strip poly + MIM (µm²)", fontsize=FS_S)
a0.set_ylabel("typical supply power, reset state (µW)", fontsize=FS_S)
a0.legend(fontsize=FS_T - 1.3, frameon=False, loc="upper right")
a0.set_title("(a) 800-point search: P × A objective & L$_L$ = 1.0 µm Pareto knee", fontsize=FS_S, loc="left")

# ---- (b) Binding spec constraints: ss/85 C/3.0 V S1 kick vs level error + Stage B MC gate
pts_b = [r for r in SA if r["w_kick_mv"] is not None and r["w_err_mv"] is not None
         and r["w_kick_mv"] > 0 and r["w_err_mv"] >= 0]
f_b = [r for r in pts_b if not r["ok"]]
p_05 = [r for r in pts_b if r["ok"] and abs(r["ll"] - 0.5) < 1e-6]
p_10 = [r for r in pts_b if r["ok"] and abs(r["ll"] - 1.0) < 1e-6]

a1.scatter([r["w_err_mv"] for r in f_b], [r["w_kick_mv"] for r in f_b],
           s=11, color=LIGHT, alpha=0.75, lw=0, zorder=1, label="Stage A fail")
a1.scatter([r["w_err_mv"] for r in p_05], [r["w_kick_mv"] for r in p_05],
           s=26, color=ORANGE, alpha=0.65, lw=0, zorder=2, label="Stage A pass (L$_L$ = 0.5 µm)")
a1.scatter([r["w_err_mv"] for r in p_10], [r["w_kick_mv"] for r in p_10],
           s=28, color=BLUE, alpha=0.75, lw=0, zorder=3, label="Stage A pass (L$_L$ = 1.0 µm)")

# Feasible box (Stage A 0.85x tightened & 1.0x spec limits)
a1.axhline(C["eps_mv"], color=RED, ls="--", lw=1.1)
a1.axhline(C["eps_stage_a_w_mv"], color=RED, ls=":", lw=1.0)
a1.axvline(C["err_mv"], color=RED, ls="--", lw=1.1)
a1.axvline(C["err_stage_a_w_mv"], color=RED, ls=":", lw=1.0)
a1.axhspan(C["eps_mv"], 15.0, color=RED, alpha=0.05, zorder=0)
a1.axvspan(C["err_mv"], 38.0, color=RED, alpha=0.05, zorder=0)
a1.text(34.5, C["eps_mv"] * 1.15, "R5 S1 kick: 0.293 mV (Stage A 0.249)", color=RED, fontsize=FS_T - 1, ha="right", va="bottom")
a1.text(C["err_mv"] + 0.5, 4.5, "R9 err\n11.7 mV", color=RED, fontsize=FS_T - 1, ha="left", va="top")

# Mark p98 and p195 in constraint space
r98 = next(r for r in SA if r["k"] == 98)
r195 = next(r for r in SA if r["k"] == 195)
a1.scatter(r98["w_err_mv"], r98["w_kick_mv"], s=85, marker="x", color=RED, lw=2.0, zorder=5)
a1.annotate("p98 (MC fail)", (r98["w_err_mv"], r98["w_kick_mv"]), xytext=(1.5, 0.008),
            fontsize=FS_T - 1, color=RED, arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
a1.scatter(r195["w_err_mv"], r195["w_kick_mv"], s=200, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
a1.annotate("p195: err %.2f mV, kick %.3f mV" % (r195["w_err_mv"], r195["w_kick_mv"]),
            (r195["w_err_mv"], r195["w_kick_mv"]), xytext=(14.0, 0.145),
            fontsize=FS_T - 0.5, color=GREEN, arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))

# Inset mini-bar for Stage B MC mismatch filter (p98 vs p195)
ins = a1.inset_axes([0.55, 0.14, 0.41, 0.27])
ins.barh([1, 0], [p98["mc_sigma_lsb"], CH["mc_sigma_lsb"]], height=0.55, color=[RED, GREEN], alpha=0.85)
ins.axvline(C["mc_stage_b_max_lsb"], color=RED, ls=":", lw=1.1)
ins.axvline(C["mc_spec_max_lsb"], color=RED, ls="--", lw=1.1)
ins.set_yticks([1, 0])
ins.set_yticklabels(["p98 (L 0.5)", "p195 (L 1.0)"], fontsize=FS_T - 2)
ins.set_xlim(0, 1.25)
ins.set_xlabel("Stage B 60-draw MC $\\sigma$ (LSB)", fontsize=FS_T - 2)
ins.tick_params(axis="x", labelsize=FS_T - 2)
ins.text(p98["mc_sigma_lsb"] + 0.02, 1, "1.02", va="center", fontsize=FS_T - 2, color=RED)
ins.text(CH["mc_sigma_lsb"] + 0.02, 0, "0.75", va="center", fontsize=FS_T - 2, color=GREEN)
ins.text(0.84, 1.48, "0.85", fontsize=FS_T - 2.5, color=RED, ha="right")
ins.text(1.01, 1.48, "R10: 1.0", fontsize=FS_T - 2.5, color=RED, ha="left")
ins.set_ylim(-0.55, 1.7)
ins.set_facecolor("white")

a1.set_yscale("log")
a1.set_xlim(0, 35)
a1.set_ylim(0.002, 12.0)
a1.set_xlabel("ss/85 °C/3.0 V level error $|V_{RLO} - \\frac{7}{55}AV_{DD}|$ (mV)", fontsize=FS_S)
a1.set_ylabel("ss/85 °C/3.0 V S1 kick residual at TR (mV)", fontsize=FS_S)
a1.legend(fontsize=FS_T - 1.3, frameon=False, loc="upper right")
a1.set_title("(b) binding constraints: ss/85 transient gates + Stage B MC filter", fontsize=FS_S, loc="left")

fig.text(0.5, 0.03,
         "Objective: minimise P × A over 9 free sizes (N$_K$ derived).   "
         "Constraints: R4/R5/R7/R8 residuals $\\leq$ 0.293 mV, R9 err $\\leq$ 11.7 mV, R12 PM $\\geq 45^\\circ$ "
         "(10 Stage-B PVT/span cells), R10 MC $\\sigma \\leq$ 0.85 LSB (1.0 spec), R11 noise $\\leq$ 0.034 LSB (0.04 spec).",
         ha="center", va="center", fontsize=FS_T, color=INK,
         bbox=dict(boxstyle="round,pad=0.35", facecolor=FILL_GREY, edgecolor=LIGHT, lw=0.8))

save_fig(fig, "vrlo_ref_01b_pareto")
