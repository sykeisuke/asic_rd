"""fig_pex_03_results -- Pre vs PEX gated scorecard (R1-R13), Loop Bode gain/phase, and Noise PSD."""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, LIGHT, ORANGE, PURPLE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
ck_pre = {c["metric"]: c for c in S["pre"]["checks"]}
ck_pex = {c["metric"]: c for c in S["pex"]["checks"]}
r1 = S["rev1"]

SEL = [
    ("nom_i_err_pct",             "current vs $C_U V_{REF} f_{CLK}$ (R1)",      "%",    "%.2f", None),
    ("nom_va_err_mv",             "node a vs $V_{REF}$ (R1)",                  "mV",   "%.2f", None),
    ("op_mim_track_err_pct",      "MIM ss / ff tracking (R2)",                 "%",    "%.3f", None),
    ("op_rout_gohm",              "output resistance ≥ 2 GΩ (R3)",             "GΩ",   "%.0f", None),
    ("op_ripple_ramp_lsb",        "20 MHz ripple on ramp (R4)",                "LSB",  "%.4f", r1["op_ripple_ramp_lsb"] / 0.05),
    ("noise_noise_code255_lsb",   "current noise at code 255 (R5)",            "LSB",  "%.4f", None),
    ("loop_pm_deg",               "loop PM, typical ≥ 60° (R6)",               "°",    "%.1f", None),
    ("loopff_pm_deg",             "loop PM, worst ff/85 °C ≥ 60° (R6)",        "°",    "%.1f", 60.0 / r1["loop"]["loopff"]["pm_deg"]),
    ("nom_t_start_us",            "start-up to 1 %, typical (R7)",             "µs",   "%.1f", None),
    ("mc_t_start_max_us",         "start-up, worst of 100 draws (R7)",         "µs",   "%.1f", None),
    ("op_duty_sens_pct_per_pct",  "clock-duty sensitivity (R9)",               "%/%",  "%.3f", None),
    ("op_vdd_dev_pct",            "AV$_{DD}$ 3.0 / 3.6 V ratiometric (R10)",   "%",    "%.4f", None),
    ("op_p_total_uw",             "power AV$_{DD}$ + DV$_{DD}$ (R12)",         "µW",   "%.1f", None),
    ("mc_i_3sigma_pct",           "mismatch 3σ of current (R13)",              "%",    "%.2f", None),
    ("slow_total_pct",            "slowest current vs ramp 2.0 % (R13)",       "%",    "%.3f", None),
]

fig = plt.figure(figsize=(18.2, 7.6))

# Left panel: Pre vs PEX gate-fraction bars (clipped visually at 1.40 with arrow for R1 = 2.99x)
ax = fig.add_axes([0.21, 0.10, 0.27, 0.78])
n = len(SEL)
h = 0.36
XMAX = 1.40
for i, (k, lab, u, fmt, fr1) in enumerate(SEL):
    y = n - 1 - i
    cp, cx = ck_pre[k], ck_pex[k]
    vp, vx, lim = cp["value"], cx["value"], cx["limit"]
    fp = abs(vp) / lim if cp["op"] == "<=" else lim / vp
    fx = abs(vx) / lim if cx["op"] == "<=" else lim / vx
    is_pass = (cx["verdict"] == "PASS")
    ax.barh(y, 1.0, color=LIGHT, height=0.78, zorder=0)
    ax.barh(y + h / 2, min(max(fp, 0.012), XMAX), color=GREY, alpha=0.72, height=h, zorder=2)
    ax.barh(y - h / 2, min(max(fx, 0.012), XMAX), color=GREEN if is_pass else RED, height=h, zorder=2)
    if fx > XMAX:
        ax.annotate("", xy=(XMAX, y - h / 2), xytext=(XMAX - 0.14, y - h / 2),
                    arrowprops=dict(arrowstyle="->", color="white", lw=1.6), zorder=5)
    if fr1 is not None:
        ax.plot(min(fr1, XMAX - 0.03), y - h / 2, marker="x", ms=7.5, mew=2.0, color=RED, zorder=5)
    ax.text(-0.03, y, lab, ha="right", va="center", fontsize=FS_T - 0.8)
    flag = "" if is_pass else " [FAIL]"
    ax.text(XMAX + 0.04, y, f"{fmt % vx} {u} (Pre {fmt % vp}){flag}",
            ha="left", va="center", fontsize=FS_T - 1.5,
            color=INK if is_pass else RED, fontweight="normal" if is_pass else "bold")

from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
leg_handles = [
    Patch(facecolor=GREY, alpha=0.72, label=f"Pre ({S['pre']['n_pass']}/{S['pre']['n_checks']} PASS)"),
    Patch(facecolor=GREEN, label="PEX Rev 2 PASS"),
    Patch(facecolor=RED, label="PEX Rev 2 FAIL"),
    Line2D([0], [0], color="none", marker="x", ms=7.0, mew=2.0, mec=RED, label="Rev 1 PEX"),
]
ax.axvline(1.0, color=INK, lw=1.1)
ax.set_xlim(0, XMAX)
ax.set_ylim(-0.6, n - 0.4)
ax.set_yticks([])
ax.set_xticks([0, 0.5, 1.0, 1.35])
ax.set_xticklabels(["0", "½", "gate", "1.35+"], fontsize=FS_T - 0.8)
ax.spines["left"].set_visible(False)
ax.set_xlabel("fraction of gate used (bar clipped at 1.40×)", fontsize=FS_S)
ax.legend(handles=leg_handles, loc="lower center", bbox_to_anchor=(0.60, 1.005), ncol=4,
          fontsize=FS_T - 2.3, frameon=False, columnspacing=0.65, handletextpad=0.30)
ax.set_title("(a) All gated specs: Pre vs PEX Rev 2 (red × = Rev 1 before fix)", fontsize=FS_S, loc="left", pad=30)

# Top right: Loop Bode gain & phase (typical, Pre vs PEX)
axb = fig.add_axes([0.67, 0.55, 0.30, 0.35])
bp = np.loadtxt(os.path.join(D, "pre_loop_bode.csv"), delimiter=",", skiprows=1)
bx = np.loadtxt(os.path.join(D, "pex_loop_bode.csv"), delimiter=",", skiprows=1)
lp_p, lp_x = S["pre"]["loop"]["loop"], S["pex"]["loop"]["loop"]

axb.semilogx(bp[:, 0], bp[:, 1], color=GREY, lw=2.2, alpha=0.80,
             label=f"Pre gain ({lp_p['f_unity_khz']:.0f} kHz, PM {lp_p['pm_deg']:.1f}°)")
axb.semilogx(bx[:, 0], bx[:, 1], color=BLUE, lw=1.7,
             label=f"PEX gain ({lp_x['f_unity_khz']:.0f} kHz, PM {lp_x['pm_deg']:.1f}°)")
axb.axhline(0.0, color=INK, lw=0.7, ls=":")
axb.set_xlim(10, 2e7)
axb.set_ylim(-45, 78)
axb.set_ylabel("loop gain |T| [dB]", color=BLUE, fontsize=FS_S)
axb.tick_params(axis="y", colors=BLUE, labelsize=FS_T - 1.0)
axb.tick_params(axis="x", labelsize=FS_T - 1.0)
axb.grid(True, which="major", color="#E6E6E6", lw=0.6)

axb2 = axb.twinx()
# Phase margin convention: phase starts near 0 deg at DC and drops to -180 at HF
axb2.semilogx(bp[:, 0], bp[:, 2], color=GREY, lw=1.3, ls="--", alpha=0.75, label="Pre phase")
axb2.semilogx(bx[:, 0], bx[:, 2], color=ORANGE, lw=1.4, ls="--", label="PEX phase")
axb2.axhline(-120.0, color=RED, lw=0.8, ls=":")
axb2.set_ylabel("phase [°]", color=ORANGE, fontsize=FS_S)
axb2.set_ylim(-210, 20)
axb2.tick_params(axis="y", colors=ORANGE, labelsize=FS_T - 1.0)
axb2.spines["right"].set_visible(True)
axb2.spines["top"].set_visible(False)

h1, l1 = axb.get_legend_handles_labels()
h2, l2 = axb2.get_legend_handles_labels()
axb.legend(h1 + h2, l1 + l2, loc="lower left", fontsize=FS_T - 2.0, frameon=True,
           facecolor="white", framealpha=0.90, edgecolor="none")
axb.set_title("(b) Loop transfer function (typical; PEX ss 68.9°, ff 57.5° FAIL)", fontsize=FS_S, loc="left")

# Bottom right: Output current noise PSD (typical, Pre vs PEX)
axn = fig.add_axes([0.67, 0.10, 0.30, 0.35])
np_p = np.loadtxt(os.path.join(D, "pre_noise_psd.csv"), delimiter=",", skiprows=1)
np_x = np.loadtxt(os.path.join(D, "pex_noise_psd.csv"), delimiter=",", skiprows=1)
ns_p, ns_x = S["pre"]["noise"]["noise"], S["pex"]["noise"]["noise"]
axn.loglog(np_p[:, 0], np_p[:, 1] * 1e12, color=GREY, lw=2.3, alpha=0.82,
           label=f"Pre ({ns_p['noise_code255_lsb']:.4f} LSB, 1 kHz: {ns_p['noise_i_1khz_pa_rthz']:.3f} pA/√Hz)")
axn.loglog(np_x[:, 0], np_x[:, 1] * 1e12, color=PURPLE, lw=1.7,
           label=f"PEX ({ns_x['noise_code255_lsb']:.4f} LSB, 1 kHz: {ns_x['noise_i_1khz_pa_rthz']:.3f} pA/√Hz)")
axn.set_xlim(1, 1e8)
axn.set_xlabel("frequency [Hz]", fontsize=FS_S)
axn.set_ylabel("$i_{OUT}$ noise [pA/√Hz]", fontsize=FS_S)
axn.grid(True, which="major", color="#E6E6E6", lw=0.6)
axn.legend(loc="lower left", fontsize=FS_T - 1.8, frameon=True, facecolor="white", framealpha=0.90, edgecolor="none")
axn.tick_params(labelsize=FS_T - 1.0)
axn.set_title("(c) Output current noise PSD (code 255 gate ≤ 0.11 LSB, R5)", fontsize=FS_S, loc="left")

fig.text(0.02, 0.008,
         "Headroom ≥ 0 (R8): PEX min %.1f mV typ, %.1f mV ramp-top (ff/85/3.0 XPLC2; +11.6 mV vs Pre); 23 dummy groups (52 fingers) 0.0000 pA. "
         "PEX: 18 PASS / 3 FAIL: R1 (+4.83 %%), R6 ff (57.5°), slowest-current sum (2.329 %%)."
         % (S["pex"]["op"]["nom"]["hr_min_mv"], S["pex"]["op"]["op_hr_top_min_mv"]),
         fontsize=FS_T - 0.8, color=GREY)
save_fig(fig, "ic_source_pex_03_results")
