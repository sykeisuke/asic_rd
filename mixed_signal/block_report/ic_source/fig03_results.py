"""fig03_results -- ic_source: every gated result of the record against its gate.

Data: data/checks.csv, data/record.json (runs/ic-source/20261106T052524Z, 29 / 29 PASS).
Bar = fraction of the gate used (|value| / limit; for a minimum, limit / value).
"""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import FS_S, FS_T, GREEN, GREY, INK, LIGHT, RED, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
R = json.load(open(os.path.join(D, "record.json")))
CK = {r["metric"]: r for r in csv.DictReader(open(os.path.join(D, "checks.csv")))}
SEL = [
    ("nom_i_err_pct", "current vs $C_U V_{REF} f_{CLK}$, typical (R1)", "%", "%.2f"),
    ("nom_va_err_mv", "node a vs $V_{REF}$ (R1)", "mV", "%.2f"),
    ("op_mim_track_err_pct", "tracking at the MIM ss / ff corners (R2)", "%", "%.3f"),
    ("op_rout_gohm", "output resistance over the ramp span (R3)", "GΩ", "%.1f"),
    ("op_ripple_ramp_lsb", "20 MHz ripple on the ramp (R4)", "LSB", "%.4f"),
    ("noise_noise_code255_lsb", "current noise at code 255 (R5)", "LSB", "%.4f"),
    ("loopff_pm_deg", "loop phase margin, worst (ff) (R6)", "°", "%.1f"),
    ("nom_t_start_us", "start-up to 1 %, typical (R7)", "µs", "%.1f"),
    ("mc_t_start_max_us", "start-up to 1 %, worst of 100 draws (R7)", "µs", "%.1f"),
    ("op_duty_sens_pct_per_pct", "clock-duty sensitivity (R9)", "%/%", "%.3f"),
    ("op_vdd_dev_pct", "AVDD 3.0 / 3.6 V, ratiometric (R10)", "%", "%.4f"),
    ("op_p_total_uw", "power AVDD + DVDD (R12)", "µW", "%.1f"),
    ("mc_i_3sigma_pct", "mismatch 3σ of the current (R13)", "%", "%.2f"),
    ("slow_total_pct", "slowest current vs the ramp's 2.0 % (R13)", "%", "%.3f"),
]
fig = plt.figure(figsize=(15, 6.6))
ax = fig.add_axes([0.32, 0.10, 0.36, 0.86])
n = len(SEL)
for i, (k, lab, u, fmt) in enumerate(SEL):
    y = n - 1 - i
    c = CK[k]
    v, lim = float(c["value"]), float(c["limit"])
    fr = abs(v) / lim if c["op"] == "<=" else lim / v
    ax.barh(y, 1.0, color=LIGHT, height=0.62, zorder=0)
    ax.barh(y, max(fr, 0.004), color=GREEN if c["verdict"] == "PASS" else RED, height=0.62, zorder=1)
    ax.text(-0.02, y, lab, ha="right", va="center", fontsize=FS_S - 1)
    ax.text(1.03, y, "%s %s   %s %s %s" % (fmt % v, u, "≤" if c["op"] == "<=" else "≥", fmt % lim, u),
            ha="left", va="center", fontsize=FS_S - 1)
ax.axvline(1.0, color=INK, lw=1.0)
ax.set_xlim(0, 1.0)
ax.set_ylim(-0.6, n - 0.4)
ax.set_yticks([])
ax.set_xticks([0, 0.5, 1.0])
ax.set_xticklabels(["0", "½", "gate"])
ax.spines["left"].set_visible(False)
ax.set_xlabel("fraction of the gate used", fontsize=FS_S)
fig.text(0.32, -0.03,
         "Headroom $V_{DS}$ − $V_{dsat}$ of every loop and pass device ≥ 0 (R8): min %.0f mV typical, %.0f mV with the ramp "
         "at its top (ff/85/3.0, XPLC2).\nPower: AVDD %.1f µW + DVDD %.1f µW (phase generator).  %d / %d checks PASS."
         % (R["nom_hr_min_mv"], R["op_hr_top_min_mv"], R["nom_p_avdd_uw"], R["nom_p_dvdd_uw"],
            R["n_checks"] - R["n_fail"], R["n_checks"]), fontsize=FS_T, color=GREY, va="top")
save_fig(fig, "ic_source_03_results")
