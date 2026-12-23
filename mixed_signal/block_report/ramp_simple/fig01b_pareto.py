"""fig01b_pareto -- ramp_simple design-recipe Pareto frontiers (size_simple.py):
  (a) Ramp capacitor N_RAMP (unit MIMs): MIM area & dump charge into vrlo_ref vs
      capacitive kick / crosstalk (anchored at measured 0.283 LSB) and near-trip cell-load
      excursion, bounded by R9 crosstalk <= 0.30 LSB (left) and R3 slow-slope >= 0.982 (right);
  (b) Reset switch W_RST (0.1 um grid, L 0.28 um): drain junction C_j & charge injection vs
      worst-case static drop (R8a <= 0.50 LSB) and reset time constant tau (R8b <= 30 ns).
Data: data/pareto.json (from extract_pareto.py)."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FILL_GREY, FS_S, FS_T, GREEN, GREY, INK, LIGHT, ORANGE, RED, save_fig  # noqa: E402

D = json.load(open(os.path.join("data", "pareto.json")))
CH = D["chosen"]
C = D["constraints"]

fig, (a0, a1) = plt.subplots(1, 2, figsize=(16.2, 5.8), gridspec_kw=dict(wspace=0.30, bottom=0.19, top=0.84))

# ---- (a) Ramp capacitor Pareto: MIM area (and dump charge) vs crosstalk & near-trip excursion
cx = [p["mim_area_um2"] for p in D["cap_pts"]]
xt = [p["xtalk_est_lsb"] for p in D["cap_pts"]]
nt = [p["near_trip_pct"] for p in D["cap_pts"]]

a0.plot(cx, xt, "-", color=BLUE, lw=2.2, zorder=3, label="3-aggressor crosstalk (1/C from 0.283 LSB [M])")
a0.plot(cx, nt, "--", color=ORANGE, lw=1.6, zorder=2, label="near-trip cell-load excursion (% of C$_{tot}$)")
# Show the recorded 2..5 pF sweep points on near-trip excursion
a0.scatter([r["mim_area_um2"] for r in D["sweep_rec"]], [r["near_trip_pct"] for r in D["sweep_rec"]],
           s=32, color=ORANGE, facecolor="white", lw=1.3, zorder=4, label="size_simple.py 2..5 pF sweep")

# Infeasible region R9: crosstalk > 0.30 LSB
a0.axhspan(C["xtalk_max_lsb"], 0.85, color=RED, alpha=0.06, zorder=0)
a0.axhline(C["xtalk_max_lsb"], color=RED, ls="--", lw=1.1)
a0.text(930, C["xtalk_max_lsb"] + 0.015, "R9 crosstalk gate: 0.30 LSB", color=RED, fontsize=FS_T, ha="left", va="bottom")

# Infeasible region R3: N >= 74 -> slowest slope < 0.982 (I/C unit ratio locked)
n74 = next(p for p in D["cap_pts"] if p["n_units"] == CH["n_units"] + 1)
a0.axvspan(n74["mim_area_um2"] - 12, 2550, color=RED, alpha=0.07, zorder=0)
a0.axvline(n74["mim_area_um2"] - 12, color=RED, ls=":", lw=1.3)
a0.text(n74["mim_area_um2"] + 25, 0.56, "R3 slow-slope\nwall: N $\\geq$ 74\n(slowest 0.970\n< 0.982)",
        color=RED, fontsize=FS_T - 0.5, ha="left", va="top")

# Chosen N=73 star
a0.scatter(CH["mim_area_um2"], CH["xtalk_meas_lsb"], s=200, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
a0.annotate("chosen: N = %d units (%.2f pF)\n%.0f µm², %.2f pC dump\nxtalk 0.283 LSB, slow 0.983"
            % (CH["n_units"], CH["c_ramp_pf"], CH["mim_area_um2"], CH["dump_pc"]),
            (CH["mim_area_um2"], CH["xtalk_meas_lsb"]), xytext=(1020, 0.10), textcoords="data",
            fontsize=FS_T - 0.5, color=GREEN, arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))

a0.set_xlim(900, 2520)
a0.set_ylim(0.05, 0.80)
a0.set_xlabel("ramp MIM array area (µm²; N × 25 µm²)", fontsize=FS_S)
a0.set_ylabel("crosstalk (LSB)  /  near-trip excursion (%)", fontsize=FS_S)
a0.legend(fontsize=FS_T - 1, frameon=False, loc="upper right", bbox_to_anchor=(0.99, 0.99))
a0.set_title("(a) ramp array N: pinched between R9 crosstalk and R3 slow slope", fontsize=FS_S, loc="left", pad=22)

# Secondary top x-axis: dump charge into vrlo_ref (pC) = C_R * 1.736 V
# area = N*25 um2, C_R = N*54.52 fF -> dump_pc = area * (54.52e-3 * 1.73572 / 25)
k_dump = 54.5176e-3 * 1.73572 / 25.0
a0t = a0.secondary_xaxis("top", functions=(lambda x: x * k_dump, lambda y: y / k_dump))
a0t.set_xlabel("end-of-ramp dump into V$_{RLO}$ (pC)", fontsize=FS_T, color=GREY)
a0t.tick_params(labelsize=FS_T - 1, colors=GREY)

# ---- (b) Reset switch W_RST Pareto: junction C_j vs worst-case drop (R8a) & tau (R8b)
wx = [p["cj_ff"] for p in D["sw_pts"]]
wd = [p["drop_worst_lsb"] for p in D["sw_pts"]]
wt = [p["tau_worst_ns"] for p in D["sw_pts"]]

a1.plot(wx, wd, "-", color=BLUE, lw=2.2, zorder=3, label="worst drop 1.1 I R$_{on}$ (LSB, left)")
a1.scatter(wx, wd, s=26, color=BLUE, zorder=4)
a1.axhspan(C["drop_max_lsb"], 0.85, color=RED, alpha=0.06, zorder=0)
a1.axhline(C["drop_max_lsb"], color=RED, ls="--", lw=1.1)
a1.text(2.05, C["drop_max_lsb"] + 0.015, "R8a drop gate: 0.50 LSB", color=RED, fontsize=FS_T, ha="right", va="bottom")

a1r = a1.twinx()
a1r.spines["top"].set_visible(False)
a1r.spines["right"].set_visible(True)
a1r.spines["right"].set_color(ORANGE)
a1r.plot(wx, wt, "--", color=ORANGE, lw=1.8, zorder=2, label="worst $\\tau$ = R$_{on}$ C$_{tot}$ (ns, right)")
a1r.axhline(C["tau_max_ns"], color=ORANGE, ls=":", lw=1.1)
a1r.text(2.05, C["tau_max_ns"] + 0.8, "R8b $\\tau$ gate: 30 ns", color=ORANGE, fontsize=FS_T, ha="right", va="bottom")
a1r.set_ylabel("reset time constant $\\tau$ at ss/85 °C/3.0 V (ns)", fontsize=FS_S, color=ORANGE)
a1r.tick_params(axis="y", colors=ORANGE)
a1r.set_ylim(0, 42)

# Mark W = 0.4 um failing R8a
p04 = next(p for p in D["sw_pts"] if abs(p["w_um"] - 0.4) < 1e-6)
a1.scatter(p04["cj_ff"], p04["drop_worst_lsb"], s=60, marker="x", color=RED, lw=1.6, zorder=5)
a1.annotate("W = 0.4 µm:\n0.55 LSB (fails R8a)", (p04["cj_ff"], p04["drop_worst_lsb"]),
            xytext=(0.68, 0.61), fontsize=FS_T - 0.5, color=RED,
            arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))

# Chosen W = 0.5 um star
a1.scatter(CH["cj_ff"], CH["drop_worst_lsb"], s=200, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
a1.annotate("chosen: W$_{RST}$ = %.1f µm [M]\ndrop %.3f LSB, $\\tau$ %.1f ns\nC$_j$ %.2f fF, inj %.2f mV"
            % (CH["w_rst_um"], CH["drop_worst_lsb"], CH["tau_worst_ns"], CH["cj_ff"], CH["inj_mv"]),
            (CH["cj_ff"], CH["drop_worst_lsb"]), xytext=(0.95, 0.29), textcoords="data",
            fontsize=FS_T - 0.5, color=GREEN, arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))

for p in D["sw_pts"]:
    if p["w_um"] in (0.3, 1.2, 1.8):
        a1.text(p["cj_ff"] + 0.02, p["drop_worst_lsb"] + 0.022, "W=%.1f" % p["w_um"], fontsize=FS_T - 2, color=GREY)

a1.set_xlim(0.25, 2.10)
a1.set_ylim(0.0, 0.82)
a1.set_xlabel("reset switch drain junction C$_j$ (fF; 1.02 fF/µm of W$_{RST}$)", fontsize=FS_S)
a1.set_ylabel("worst drop 1.1 I R$_{on}$ at ss/85 °C/3.0 V (LSB)", fontsize=FS_S)
# Combined legend
h0, l0 = a1.get_legend_handles_labels()
h1, l1 = a1r.get_legend_handles_labels()
a1.legend(h0 + h1, l0 + l1, fontsize=FS_T - 1, frameon=False, loc="upper right", bbox_to_anchor=(0.99, 0.99))
a1.set_title("(b) reset switch W$_{RST}$: smallest 0.1 µm step meeting R8a & R8b", fontsize=FS_S, loc="left", pad=22)

fig.text(0.5, 0.03,
         "Objective: minimise MIM area, V$_{RLO}$ dump charge & switch junction C$_j$ / charge injection.   "
         "Constraints: R9 crosstalk $\\leq$ 0.30 LSB, R3 slowest slope $\\geq$ 0.982 × grid (N $\\leq$ 73), "
         "R8a drop $\\leq$ 0.50 LSB & R8b $\\tau \\leq$ 30 ns at ss/85 °C/3.0 V.",
         ha="center", va="center", fontsize=FS_T, color=INK,
         bbox=dict(boxstyle="round,pad=0.35", facecolor=FILL_GREY, edgecolor=LIGHT, lw=0.8))

save_fig(fig, "ramp_simple_01b_pareto")
