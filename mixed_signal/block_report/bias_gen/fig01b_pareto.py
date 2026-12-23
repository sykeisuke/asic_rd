"""fig01b_pareto -- bias_gen sizing Pareto frontier (size_bg.py):
  (a) Footprint Area vs Comparator System Power P_sys: 855 Stage A table-feasible designs,
      33 Stage A front points, 33 Stage B ngspice-verified points (135 PVT x resistor cells;
      9 rejected by ramp-bias noise > 0.099 LSB), connected 16-point Stage B Pareto front,
      kneedle chord and optimal knee a016 (2811 um2, 675.0 uW);
  (b) Stage B noise constraint (<= 0.099 LSB) and total comparator output mismatch sigma_tot
      vs Footprint Area across all 33 Stage B candidates.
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
SAF = D["stage_a_front"]
SB = D["stage_b"]
FB = D["stage_b_front"]

fig, (a0, a1) = plt.subplots(1, 2, figsize=(16.2, 5.8), gridspec_kw=dict(wspace=0.28, bottom=0.19, top=0.86))

# ---- (a) Area vs Comparator System Power P_sys Pareto frontier
sa_in = [r for r in SA if r["area"] <= 6400 and r["p_sys_uw"] <= 860]
a0.scatter([r["area"] for r in sa_in], [r["p_sys_uw"] for r in sa_in],
           s=10, color=LIGHT, alpha=0.75, lw=0, zorder=1, label="Stage A table-feasible (855)")
a0.scatter([r["area"] for r in SAF], [r["p_sys_uw"] for r in SAF],
           s=28, facecolor="none", edgecolor=GREY, lw=0.9, zorder=2, label="Stage A front (33 -> Stage B)")

sb_fail = [r for r in SB if not r["noise_ok"]]
sb_pass = [r for r in SB if r["noise_ok"]]
a0.scatter([r["area"] for r in sb_fail], [r["p_sys_uw"] for r in sb_fail],
           s=52, marker="x", color=RED, lw=1.5, zorder=3, label="Stage B fail noise > 0.099 LSB (9)")
a0.scatter([r["area"] for r in sb_pass], [r["p_sys_uw"] for r in sb_pass],
           s=32, color=BLUE, alpha=0.55, lw=0, zorder=3, label="Stage B ngspice pass (24 / 33)")

# Connected Stage B Pareto front (16 pts)
fx = [r["area"] for r in FB]
fy = [r["p_sys_uw"] for r in FB]
a0.plot(fx, fy, "-", color=BLUE, lw=2.3, zorder=4, label="Stage B Pareto front (%d pts)" % len(FB))
a0.scatter(fx, fy, s=36, color=BLUE, edgecolor="white", lw=0.6, zorder=5)

# Kneedle chord from first to last Pareto point
p_lo_a, p_hi_a = FB[0], FB[-1]
a0.plot([p_lo_a["area"], p_hi_a["area"]], [p_lo_a["p_sys_uw"], p_hi_a["p_sys_uw"]],
        "--", color=GREY, lw=1.1, zorder=3, label="kneedle chord (normalised A, P)")
# Point on chord at CH["area"]
t_ch = (CH["area"] - p_lo_a["area"]) / (p_hi_a["area"] - p_lo_a["area"])
y_ch_chord = p_lo_a["p_sys_uw"] + t_ch * (p_hi_a["p_sys_uw"] - p_lo_a["p_sys_uw"])
a0.annotate("", xy=(CH["area"], CH["p_sys_uw"] + 3), xytext=(CH["area"], y_ch_chord - 2),
            arrowprops=dict(arrowstyle="<->", color=GREEN, lw=1.1))
a0.text(CH["area"] + 260, 0.5 * (CH["p_sys_uw"] + y_ch_chord) - 14, "max knee\ndistance",
        fontsize=FS_T - 1.5, color=GREEN, va="center")

# Chosen knee star (a016)
a0.scatter(CH["area"], CH["p_sys_uw"], s=210, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
a0.annotate("chosen knee: %s\n%.0f µm², %.1f µW\nL = 0.9, W$_f$ = 4 µm, K = %d\n$\\sigma$ = %.2f %%, noise %.4f LSB"
            % (CH["tag"], CH["area"], CH["p_sys_uw"], CH["K"], CH["sig_tot_pct"], CH["noise_lsb"]),
            (CH["area"], CH["p_sys_uw"]), xytext=(1010, 610), textcoords="data",
            fontsize=FS_T - 0.5, color=GREEN,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="none", alpha=0.88),
            arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))

# Endpoint callouts
a0.annotate("a007: %.0f µm²\n+93.5 µW (+14 %%)" % p_lo_a["area"],
            (p_lo_a["area"], p_lo_a["p_sys_uw"]), xytext=(1050, 795), fontsize=FS_T - 1, color=GREY,
            arrowprops=dict(arrowstyle="->", color=GREY, lw=0.8))
a0.annotate("a032: %.0f µm² (+113 %% area)\nsaves only 18.9 µW (−2.8 %%)" % p_hi_a["area"],
            (p_hi_a["area"], p_hi_a["p_sys_uw"]), xytext=(4150, 610), fontsize=FS_T - 1, color=GREY,
            arrowprops=dict(arrowstyle="->", color=GREY, lw=0.8))

a0.set_xlim(900, 6350)
a0.set_ylim(590, 860)
a0.set_xlabel("row + resistor footprint area (µm²)", fontsize=FS_S)
a0.set_ylabel("comparator system power P$_{sys}$ (µW)", fontsize=FS_S)
a0.legend(fontsize=FS_T - 1.5, frameon=False, loc="upper right")
a0.set_title("(a) Stage A -> Stage B (135 PVT cells) Pareto front & kneedle pick", fontsize=FS_S, loc="left")

# ---- (b) Binding noise gate (<= 0.099 LSB) and 3-sigma mismatch vs Area across Stage B
sb_sorted = sorted(SB, key=lambda r: r["area"])
a1.axhspan(C["noise_max_lsb"], 0.145, color=RED, alpha=0.06, zorder=0)
a1.axhline(C["noise_max_lsb"], color=RED, ls="--", lw=1.2)
a1.text(6250, C["noise_max_lsb"] + 0.0018, "ramp-bias noise gate: 0.099 LSB (0.9 × 0.110)", color=RED, fontsize=FS_T - 0.5, ha="right", va="bottom")

a1.scatter([r["area"] for r in sb_fail], [r["noise_lsb"] for r in sb_fail],
           s=58, marker="x", color=RED, lw=1.6, zorder=4, label="Stage B fail noise (9; area < 2336 µm²)")
a1.scatter([r["area"] for r in sb_pass], [r["noise_lsb"] for r in sb_pass],
           s=34, color=BLUE, alpha=0.75, lw=0, zorder=3, label="Stage B pass noise (24)")
a1.plot([r["area"] for r in FB], [r["noise_lsb"] for r in FB], "-", color=BLUE, lw=1.5, alpha=0.8, zorder=3)

a1.scatter(CH["area"], CH["noise_lsb"], s=210, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
a1.annotate("a016: %.4f LSB, $\\sigma$ = %.2f %%" % (CH["noise_lsb"], CH["sig_tot_pct"]),
            (CH["area"], CH["noise_lsb"]), xytext=(1050, 0.0845), textcoords="data",
            fontsize=FS_T - 0.5, color=GREEN,
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.85),
            arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))

# Secondary axis: total comparator output mismatch sigma_tot (%) along the Pareto front
a1r = a1.twinx()
a1r.spines["top"].set_visible(False)
a1r.spines["right"].set_visible(True)
a1r.spines["right"].set_color(ORANGE)
a1r.plot([r["area"] for r in FB], [r["sig_tot_pct"] for r in FB], "--o", color=ORANGE, ms=3.5, lw=1.5,
         zorder=2, label="Pareto front $\\sigma_{tot}$ (%, right)")
a1r.set_ylabel("comparator output mismatch $\\sigma_{tot}$ (%)", fontsize=FS_S, color=ORANGE)
a1r.tick_params(axis="y", colors=ORANGE)
a1r.set_ylim(3.6, 6.4)

a1.set_xlim(900, 6350)
a1.set_ylim(0.080, 0.138)
a1.set_xlabel("row + resistor footprint area (µm²)", fontsize=FS_S)
a1.set_ylabel("Stage B ramp-bias noise share (LSB)", fontsize=FS_S)
h0, l0 = a1.get_legend_handles_labels()
h1, l1 = a1r.get_legend_handles_labels()
a1.legend(h0 + h1, l0 + l1, fontsize=FS_T - 1.3, frameon=False, loc="upper right", bbox_to_anchor=(0.99, 0.96))
a1.set_title("(b) Stage B noise wall & mismatch diminishing returns past knee", fontsize=FS_S, loc="left")

fig.text(0.5, 0.03,
         "Objective: minimise (footprint Area, comparator system power P$_{sys}$) via kneedle knee; L < 1 µm, even fingers.   "
         "Constraints: 135 PVT × R cells + 3$\\sigma$ mismatch (×1.06 cal.), ramp I within ±5 %, ramp-bias noise $\\leq$ 0.099 LSB.",
         ha="center", va="center", fontsize=FS_T, color=INK,
         bbox=dict(boxstyle="round,pad=0.35", facecolor=FILL_GREY, edgecolor=LIGHT, lw=0.8))

save_fig(fig, "bias_gen_01b_pareto")
