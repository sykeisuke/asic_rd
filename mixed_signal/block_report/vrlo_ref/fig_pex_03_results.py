"""vrlo_ref_pex_03_results -- Pre vs PEX gated results, noise PSD, and AVDD -> vrlo PSR."""
import csv
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, LIGHT, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
mp = S["pre"]["metrics"]
mx = S["pex"]["metrics"]
rev1 = S["rev1_before_fix"]
L = S["lsb_alloc_mv"]

# Build paired (label, pre_frac, pex_frac, pex_text, pre_text, rev1_frac)
rows = [
    ("level |V$_{RLO}$ − 7/55 $AV_{DD}$| (R9)",
     mp["tran_err_worst_mv"] / (2 * L), mx["tran_err_worst_mv"] / (2 * L),
     f"{mx['tran_err_worst_mv']:.2f} mV", f"Pre {mp['tran_err_worst_mv']:.2f}", None),
    ("start-up at $T_0$ = 10 µs (R8)",
     mp["tran_start_worst_mv"] / (0.05 * L), mx["tran_start_worst_mv"] / (0.05 * L),
     f"{mx['tran_start_worst_mv']:.3f} mV", f"Pre {mp['tran_start_worst_mv']:.3f}", None),
    ("S1 kick left at TR (R5)",
     mp["tran_kick_worst_mv"] / (0.05 * L), mx["tran_kick_worst_mv"] / (0.05 * L),
     f"{mx['tran_kick_worst_mv']:.3f} mV", f"Pre {mp['tran_kick_worst_mv']:.3f}", None),
    ("1 µs dump recovery (R4)",
     mp["tran_rec_worst_mv"] / (0.05 * L), mx["tran_rec_worst_mv"] / (0.05 * L),
     f"{mx['tran_rec_worst_mv']:.3f} mV", f"Pre {mp['tran_rec_worst_mv']:.3f}",
     rev1["tran_rec_worst_mv"] / (0.05 * L)),
    ("record 2 − record 1 (R7)",
     mp["tran_rep_worst_mv"] / (0.05 * L), mx["tran_rep_worst_mv"] / (0.05 * L),
     f"{mx['tran_rep_worst_mv']:.3f} mV", f"Pre {mp['tran_rep_worst_mv']:.3f}", None),
    ("PM, reset state ≥ 45° (R12)",
     45.0 / mp["loop_reset_pm_min_deg"], 45.0 / mx["loop_reset_pm_min_deg"],
     f"{mx['loop_reset_pm_min_deg']:.1f}°", f"Pre {mp['loop_reset_pm_min_deg']:.1f}°", None),
    ("PM, ramp state ≥ 45° (R12)",
     45.0 / mp["loop_ramp_pm_min_deg"], 45.0 / mx["loop_ramp_pm_min_deg"],
     f"{mx['loop_ramp_pm_min_deg']:.1f}°", f"Pre {mp['loop_ramp_pm_min_deg']:.1f}°", None),
    ("noise 1 Hz–1 GHz (R11)",
     max(mp["noise_typical_27_3p3_lsb"], mp["noise_ss_85_3_lsb"], mp["noise_ff_0_3p6_lsb"]) / 0.04,
     max(mx["noise_typical_27_3p3_lsb"], mx["noise_ss_85_3_lsb"], mx["noise_ff_0_3p6_lsb"]) / 0.04,
     f"{max(mx['noise_typical_27_3p3_lsb'], mx['noise_ss_85_3_lsb'], mx['noise_ff_0_3p6_lsb']):.4f} LSB",
     f"Pre {max(mp['noise_typical_27_3p3_lsb'], mp['noise_ss_85_3_lsb'], mp['noise_ff_0_3p6_lsb']):.4f}", None),
    ("mismatch σ(V$_{RLO}$), 200 draws (R10)",
     mp["mc_sigma_lsb"] / 1.0, mx["mc_sigma_lsb"] / 1.0,
     f"{mx['mc_sigma_lsb']:.3f} LSB", f"Pre {mp['mc_sigma_lsb']:.3f}", None),
    ("v5 macro: pedestal spread",
     mp["macro_spread_lsb"] / 0.05, mx["macro_spread_lsb"] / 0.05,
     f"{mx['macro_spread_lsb']:.4f} LSB", f"Pre {mp['macro_spread_lsb']:.4f}", None),
    ("v5 macro: S1 kick, real − ideal",
     abs(mp["macro_kick_lsb"]) / 0.05, abs(mx["macro_kick_lsb"]) / 0.05,
     f"{abs(mx['macro_kick_lsb']):.4f} LSB", f"Pre {abs(mp['macro_kick_lsb']):.4f}", None),
    ("v5 macro: two records, real − ideal",
     mp["macro_rep_diff_max_lsb"] / 0.05, mx["macro_rep_diff_max_lsb"] / 0.05,
     f"{mx['macro_rep_diff_max_lsb']:.4f} LSB", f"Pre {mp['macro_rep_diff_max_lsb']:.4f}", None),
]

fig = plt.figure(figsize=(17.8, 7.2))

# Left panel: Pre vs PEX gate-fraction bars
ax = fig.add_axes([0.21, 0.10, 0.27, 0.77])
n = len(rows)
h = 0.34
for i, (lab, fp, fx, tx_, tp_, fr1) in enumerate(rows):
    y = n - 1 - i
    ax.barh(y, 1.0, color=LIGHT, height=0.76, zorder=0)
    ax.barh(y + h / 2, max(fp, 0.008), color=GREY, alpha=0.72, height=h, zorder=2,
            label="Pre (38/38)" if i == 0 else None)
    ax.barh(y - h / 2, max(fx, 0.008), color=GREEN if fx <= 1 else RED, height=h, zorder=2,
            label="PEX Rev 2 (39/39)" if i == 0 else None)
    if fr1 is not None:
        ax.plot(fr1, y - h / 2, marker="x", ms=8, mew=2.0, color=RED, zorder=5,
                label="Rev 1 (0.392 mV)")
    ax.text(-0.03, y, lab, ha="right", va="center", fontsize=FS_T - 0.5)
    ax.text(1.44, y, f"{tx_}  ({tp_})", ha="left", va="center", fontsize=FS_T - 1.2, color=INK)
ax.axvline(1.0, color=INK, lw=1.1)
ax.set_xlim(0, 1.40)
ax.set_ylim(-0.6, n - 0.4)
ax.set_yticks([])
ax.set_xticks([0, 0.5, 1.0, 1.34])
ax.set_xticklabels(["0", "½", "gate", "1.34"], fontsize=FS_T - 0.5)
ax.spines["left"].set_visible(False)
ax.set_xlabel("fraction of gate used (worst of 49 cells)", fontsize=FS_S)
ax.legend(loc="lower center", bbox_to_anchor=(0.56, 1.005), ncol=3, fontsize=FS_T - 1.8, frameon=False,
          columnspacing=0.9, handletextpad=0.4)
ax.set_title("(a) All 12 gated specs: Pre vs PEX (39/39 PASS)", fontsize=FS_S, loc="left", pad=30)

# Top right: Noise PSD (Pre vs PEX)
axn = fig.add_axes([0.66, 0.56, 0.31, 0.35])
np_pre = np.loadtxt(os.path.join(D, "pre_nz_vrlo_typ.csv"), delimiter=",", skiprows=1)
np_pex = np.loadtxt(os.path.join(D, "pex_nz_vrlo_typ.csv"), delimiter=",", skiprows=1)
axn.loglog(np_pre[:, 0], np_pre[:, 1] * 1e9, color=GREY, lw=2.2, alpha=0.8,
           label=f"Pre ({mp['noise_typical_27_3p3_uv']:.1f} µV rms)")
axn.loglog(np_pex[:, 0], np_pex[:, 1] * 1e9, color=BLUE, lw=1.7,
           label=f"PEX ({mx['noise_typical_27_3p3_uv']:.1f} µV rms, {100 * (mx['noise_typical_27_3p3_uv'] / mp['noise_typical_27_3p3_uv'] - 1):+.1f} %)")
axn.set_xlim(1, 1e9)
axn.set_ylabel("$V_{RLO}$ noise [nV/√Hz]", fontsize=FS_S)
axn.grid(True, which="major", color="#E6E6E6", lw=0.6)
axn.legend(loc="lower left", fontsize=FS_T - 0.8, frameon=False)
axn.tick_params(labelsize=FS_T - 1)
axn.set_title("(b) $V_{RLO}$ output noise PSD (typical, 1 Hz–1 GHz)", fontsize=FS_S, loc="left")

# Bottom right: PSR AVDD -> vrlo (Pre vs PEX)
axp = fig.add_axes([0.66, 0.11, 0.31, 0.35])
ps_pre = np.loadtxt(os.path.join(D, "pre_psr_typ.csv"), delimiter=",", skiprows=1)
ps_pex = np.loadtxt(os.path.join(D, "pex_psr_typ.csv"), delimiter=",", skiprows=1)
axp.semilogx(ps_pre[:, 0], ps_pre[:, 1], color=GREY, lw=2.3, alpha=0.8,
             label=f"Pre (1 MHz: {mp['psr_typ_1000000hz']:.4f})")
axp.semilogx(ps_pex[:, 0], ps_pex[:, 1], color=ORANGE, lw=1.7,
             label=f"PEX (1 MHz: {mx['psr_typ_1000000hz']:.4f})")
axp.axhline(7 / 55, color=GREEN, lw=0.9, ls=":")
axp.text(2.0, 7 / 55 + 0.005, "7/55 = 0.1273 (ratiometric)", fontsize=FS_T - 1.2, color=GREEN)
axp.set_xlim(1, 1e9)
axp.set_ylim(-0.005, 0.175)
axp.set_xlabel("frequency [Hz]", fontsize=FS_S)
axp.set_ylabel("|$V_{RLO}$ / $AV_{DD}$| [V/V]", fontsize=FS_S)
axp.grid(True, which="major", color="#E6E6E6", lw=0.6)
axp.legend(loc="upper right", fontsize=FS_T - 0.8, frameon=True, facecolor="white", framealpha=0.9, edgecolor="none")
axp.tick_params(labelsize=FS_T - 1)
axp.set_title("(c) Supply transfer $AV_{DD} \\rightarrow V_{RLO}$ (typical)", fontsize=FS_S, loc="left")

fig.text(0.02, 0.01,
         "Typical power 36.76 µW (Pre = PEX), 12 MOS dummies 0.000 pA leakage; frozen v5 macro codes 17/79/157/235 ideal = Pre = PEX. "
         "Red × on (a) marks Rev 1 PEX recovery (0.392 mV, FAIL) before Rev 2 dual-sided P0 gate isolation + M3 shield (0.275 mV, PASS).",
         fontsize=FS_T - 0.5, color=GREY)
save_fig(fig, "vrlo_ref_pex_03_results")
