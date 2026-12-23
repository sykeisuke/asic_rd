"""bias_gen_pex_03_results -- Pre-layout vs PEX results against gates + ramp mirror-line noise."""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

DATA = os.path.join(HERE, "data")
S = json.load(open(os.path.join(DATA, "summary_pex.json")))
mp = S["pre"]["metrics"]
mx = S["pex"]["metrics"]
sg = S["signoff"]
nz_pex = np.loadtxt(os.path.join(DATA, "noise_pex.csv"), delimiter=",", skiprows=1)
nz_pre = np.loadtxt(os.path.join(DATA, "noise_pre.csv"), delimiter=",", skiprows=1)

fig = plt.figure(figsize=(17.0, 7.4))
ax = fig.add_axes([0.05, 0.13, 0.28, 0.78])
ax.loglog(nz_pex[:, 0], nz_pex[:, 1] * 1e9, color=BLUE, lw=2.2, label="bias_gen PEX (ramp sink)")
ax.loglog(nz_pre[:, 0], nz_pre[:, 1] * 1e9, color=ORANGE, lw=1.4, ls=":", label="bias_gen Pre-layout")
ax.loglog(nz_pex[:, 0], nz_pex[:, 2] * 1e9, color=GREY, lw=1.6, ls="--", label="old bias_gen, shared pbias")
fb = 1.0 / (2 * np.pi * 12.8e-6)
ax.axvspan(1, fb, color="#EAF2FB", zorder=0)
ax.text(22, nz_pex[:, 1].min() * 1e9 * 1.9, "integrated band\n1 Hz – %.1f kHz" % (fb / 1e3), fontsize=FS_T, color=BLUE)
ax.set_xlabel("frequency [Hz]", fontsize=FS_S)
ax.set_ylabel("noise on the ramp mirror line [nV/√Hz]", fontsize=FS_S)
ax.legend(fontsize=FS_T - 0.5, frameon=False, loc="upper right")
ax.grid(True, which="major", color="#E6E6E6", lw=0.6)
ax.tick_params(labelsize=FS_T)
ax.text(0.02, 0.02,
        "PEX %.2f µV rms (Pre %.2f µV)\nold %.2f µV (×%.2f) → %.4f LSB"
        % (mx["noise_line_new_uv"], mp["noise_line_new_uv"], mx["noise_line_old_uv"],
           mx["noise_ratio_int"], mx["noise_ramp_bias_est_lsb"]),
        transform=ax.transAxes, fontsize=FS_T - 0.5)

tx = fig.add_axes([0.37, 0.01, 0.62, 0.96])
tx.axis("off")
G, R = GREEN, INK
rows = [
    ("Metric", "Gate", "Pre-layout (ADR 0033)", "PEX (this layout)", INK),
    ("Layout area / signoff", "DRC 0 / LVS", "2,872 µm² (estimate)",
     "4,467 µm² (1.70:1), DRC 0, LVS match", G),
    ("Comparator sink $I_{CMP0..3}$", "—", "%.4f µA (%.3f×)" % (mp["op_icmp_typ_ua"], mp["op_scale_cmp_typ"]),
     "%.4f µA (+0.02 %%)" % mx["op_icmp_typ_ua"], R),
    ("Comparator ÷ requirement (135 PVT)", "≥ 1+3σ (%.3f)" % mx["mc_need_3sigma"],
     "worst %.3f (135/135)" % mp["op_cmp_margin_min"],
     "worst %.3f (135/135 PASS)" % mx["op_cmp_margin_min"], G),
    ("Ramp sink $I_{RAMP}$", "—", "%.4f µA (%+.1f %%)" % (mp["op_iramp_typ_ua"], 100 * (mp["op_iramp_typ_ua"] / 3.1314 - 1)),
     "%.4f µA (%+.1f %%)" % (mx["op_iramp_typ_ua"], 100 * (mx["op_iramp_typ_ua"] / 3.1314 - 1)), R),
    ("$V_{DD}$/2 buffer source $I_{REF}$", "—", "%.3f µA (%.3f×)" % (mp["op_imr_typ_ua"], mp["op_scale_mr_typ"]),
     "%.3f µA (%.3f×)" % (mx["op_imr_typ_ua"], mx["op_scale_mr_typ"]), R),
    ("Core / supply / own power", "—", "%.3f / %.2f µA / %.1f µW" % (mp["op_icore_typ_ua"], mp["op_isup_typ_ua"], mp["op_own_power_typ_uw"]),
     "%.3f / %.2f µA / %.1f µW" % (mx["op_icore_typ_ua"], mx["op_isup_typ_ua"], mx["op_own_power_typ_uw"]), R),
    ("Saturation margin (135 PVT)", "≥ 50 mV", "worst %+.1f mV (XMN1)" % mp["op_hr_min_mv"],
     "worst %+.1f mV (PASS)" % mx["op_hr_min_mv"], G),
    ("Startup $su$ / bleeder (135 PVT)", "≤ 300 mV / 1 µA", "%.2f mV / %.1f nA" % (mp["op_su_max_mv"], mp["op_bleed_max_na"]),
     "%.2f mV / %.1f nA (PASS)" % (mx["op_su_max_mv"], mx["op_bleed_max_na"]), G),
    ("Start-up (180 PVT + 3 controls)", "within ±1 %", "180/180, worst $t_{90}$ %.3f µs" % mp["startup_worst_t90_us"],
     "180/180, worst $t_{90}$ %.3f µs (PASS)" % mx["startup_worst_t90_us"], G),
    ("Mismatch σ, $I_{CMP}$ (200 draws)", "repro ×2", "%.2f %% (core %.2f %%)" % (mp["mc_sigma_cmp_pct"], mp["mc_sigma_core_pct"]),
     "%.2f %% (core %.2f %%, PASS)" % (mx["mc_sigma_cmp_pct"], mx["mc_sigma_core_pct"]), G),
    ("Ramp-bias noise share (code 255)", "≤ 0.099 LSB", "%.4f LSB (%.2f µV)" % (mp["noise_ramp_bias_est_lsb"], mp["noise_line_new_uv"]),
     "%.4f LSB (%.2f µV, PASS)" % (mx["noise_ramp_bias_est_lsb"], mx["noise_line_new_uv"]), G),
    ("ADR 0033 comparator delay (135 PVT)", "≤ 12.5 ns", "typ %.2f ns, worst %.2f ns" % (mp["cmp_delay_typ_ns"], mp["cmp_delay_worst_ns"]),
     "typ %.2f ns, worst %.2f ns (PASS)" % (mx["cmp_delay_typ_ns"], mx["cmp_delay_worst_ns"]), G),
    ("Crosstalk (ADR 0033 / 12-dev)", "≤ 0.1 LSB", "%.4f / %.4f LSB" % (mp["xtalk_worst_lsb"], mp["xtalk12_worst_lsb"]),
     "%.4f / %.4f LSB (PASS)" % (mx["xtalk_worst_lsb"], mx["xtalk12_worst_lsb"]), G),
    ("Midref OP (135 PVT) & S2 kick (5)", "≤ 50 mV / 250 ns", "err %.2f mV, kick %.1f ns" % (mp["midref_verr_worst_mv"], mp["midref_kick_ts_worst_ns"]),
     "err %.2f mV, kick %.1f ns (PASS)" % (mx["midref_verr_worst_mv"], mx["midref_kick_ts_worst_ns"]), G),
]
y = 0.98
for i, (a, b, c, d, col) in enumerate(rows):
    w = "bold" if i == 0 else None
    tx.text(0.00, y, a, fontsize=FS_T + 0.5, va="top", fontweight=w)
    tx.text(0.35, y, b, fontsize=FS_T + 0.2, va="top", fontweight=w, color=GREY if i > 0 else INK)
    tx.text(0.51, y, c, fontsize=FS_T + 0.2, va="top", fontweight=w)
    tx.text(0.75, y, d, fontsize=FS_T + 0.2, va="top", color=col, fontweight=w)
    y -= 0.060
    tx.plot([0, 1], [y + 0.011] * 2, color=INK if i == 0 else "#D9D9D9", lw=0.9)
tx.text(0.0, y - 0.01,
        "Pre-layout 21/21 PASS, PEX 22/22 PASS (incl. dummy leakage 0.000 pA). Comparator gates use the current ADR 0033 skewed-inverter\n"
        "comparator (requirement ≤ 0.8×). This is the single-cut layout; the macro uses bias_gen_s (two cuts per connection).",
        fontsize=FS_T - 0.5, color=GREY, va="top")
tx.set_xlim(0, 1)
tx.set_ylim(0, 1)
save_fig(fig, "bias_gen_pex_03_results")
