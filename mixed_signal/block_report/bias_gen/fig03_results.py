"""bias_gen_03_results -- typical results against the gates, and the ramp mirror-line noise.

Numbers: data/summary.json <- runs/bias-gen/20261222T015024Z/metrics.json (45 PASS / 0 FAIL);
requirement and delay are those of the 11-device comparator (ADR 0033).
Spectrum: data/noise.csv <- bias_gen/data/verify_noise.csv (same run): noise voltage on the
ramp's mirror line with this generator and with the old shared-pbias bias_gen (frozen
ref/bias_gen_prev), 1 Hz - 100 MHz; the band integrated for the gate ends at
1 / (2 pi 12.8 us) = 12.4 kHz.
"""
import json
import os

import matplotlib.pyplot as plt
import numpy as np

import style
style.set_block(__file__)
from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, RED, save_fig  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "data", "summary.json")))
m = S["metrics"]
nz = np.loadtxt(os.path.join(HERE, "data", "noise.csv"), delimiter=",", skiprows=1)

fig = plt.figure(figsize=(16, 7.0))
ax = fig.add_axes([0.05, 0.13, 0.30, 0.78])
ax.loglog(nz[:, 0], nz[:, 1] * 1e9, color=BLUE, lw=2.0, label="this generator (ramp sink)")
ax.loglog(nz[:, 0], nz[:, 2] * 1e9, color=GREY, lw=1.6, ls="--", label="old bias_gen, shared pbias")
fb = 1 / (2 * np.pi * 12.8e-6)
ax.axvspan(1, fb, color="#EAF2FB", zorder=0)
ax.text(30, nz[:, 1].min() * 1e9 * 1.6, "integrated band\n1 Hz – %.1f kHz" % (fb / 1e3), fontsize=FS_T, color=BLUE)
ax.set_xlabel("frequency [Hz]", fontsize=FS_S)
ax.set_ylabel("noise on the ramp mirror line [nV/√Hz]", fontsize=FS_S)
ax.legend(fontsize=FS_T, frameon=False, loc="upper right")
ax.grid(True, which="major", color="#E6E6E6", lw=0.6)
ax.tick_params(labelsize=FS_T)
ax.text(0.02, 0.02, "%.1f µV rms in band (old %.1f µV, ×%.2f)" % (m["noise_line_new_uv"], m["noise_line_old_uv"],
        m["noise_line_new_uv"] / m["noise_line_old_uv"]), transform=ax.transAxes, fontsize=FS_T)

tx = fig.add_axes([0.40, 0.0, 0.60, 0.97])
tx.axis("off")
G, R = GREEN, INK
wm = S["worst_margin"]
rows = [
    ("", "gate", "typical / worst of 135 cells", INK),
    ("Comparator sink $I_{CMP0..3}$", "—", "%.3f µA = %.3f × 1.931 µA" % (m["op_icmp_typ_ua"], m["op_scale_cmp_typ"]), R),
    ("Comparator current ÷ requirement", "≥ 1 + 3σ = %.3f" % S["need_3sigma"],
     ("FAIL: " if wm["value"] < S["need_3sigma"] else "") + "worst %.3f (%s); < 1 at %d cells" % (wm["value"],wm["cell"].replace(" C/", " °C/"), S["n_below_1"]),
     GREEN if wm["value"] >= S["need_3sigma"] else RED),
    ("Ramp sink $I_{RAMP}$", "—", "%.3f µA (%+.1f %% of 3.131 µA)" % (m["op_iramp_typ_ua"], 100 * (m["op_iramp_typ_ua"] / 3.1314 - 1)), R),
    ("$V_{DD}$/2 buffer source $I_{REF}$", "—", "%.2f µA = %.3f × 12.36 µA" % (m["op_imr_typ_ua"], m["op_scale_mr_typ"]), R),
    ("Core / supply current", "—", "%.3f µA per branch / %.2f µA" % (m["op_icore_typ_ua"], m["op_isup_typ_ua"]), R),
    ("Own power (supply − sourced)", "—", "%.1f µW" % m["op_own_power_typ_uw"], R),
    ("Saturation margin, matched MOS", "≥ 50 mV", "worst %+.0f mV (%s, %s)" % (S["worst_hr"]["value"], S["worst_hr"]["dev"], S["worst_hr"]["cell"]), G),
    ("Start-up (3 ramps + dead state)", "end within 1 %", "180 / 180 runs; slowest $t_{90}$ %.3f µs" % m["startup_worst_t90_us"], G),
    ("Mismatch σ, comparator output", "used in 1 + 3σ", "%.2f %% (Pelgrom %.2f %%), 200 draws" % (m["mc_sigma_cmp_pct"], S["pelgrom_pct"]), R),
    ("Ramp-bias noise share, code 255", "≤ 0.099 LSB", "%.4f LSB (scaled, 5.86 mV LSB)" % m["noise_ramp_bias_est_lsb"], G),
    ("Comparator delay on this generator", "≤ 12.5 ns",
     "%styp %.2f ns, worst %.2f ns; > 12.5 at %d cells" % ("FAIL: " if S["cmp_fail"] else "", m["cmp_delay_typ_ns"],
                                                        m["cmp_delay_worst_ns"], len(S["cmp_fail"])),
     RED if S["cmp_fail"] else G),
    ("Crosstalk, 3 aggressors 1 LSB early", "≤ 0.1 LSB", "%.4f LSB (shared pbias: −0.165)" % m["xtalk_worst_lsb"], G),
    ("Line regulation, $I_{CMP}$", "—", "%.1f %%/V (3.0 → 3.6 V)" % m["op_line_reg_pct_per_v"], R),
    ("Footprint (two rows + R)", "—", "%.0f µm² (estimate; drawn 87.24 × 51.20 µm)" % m["fp_footprint_um2"], R),
]
y = 0.97
for i, (a, b, c, col) in enumerate(rows):
    w = "bold" if i == 0 else None
    tx.text(0.0, y, a, fontsize=FS_S, va="top", fontweight=w)
    tx.text(0.39, y, b, fontsize=FS_S, va="top", fontweight=w)
    tx.text(0.585, y, c, fontsize=FS_S, va="top", color=col, fontweight=w)
    y -= 0.062
    tx.plot([0, 1], [y + 0.012] * 2, color=INK if i == 0 else "#D9D9D9", lw=0.9)
tx.text(0.0, y - 0.01, "Typical / 27 °C / res_typical / 3.3 V unless a worst case is named; green = gated, passing; red = gated, failing.\n"
        "Requirement and delay: the macro's 11-device comparator (ADR 0033). %s, %d PASS / %d FAIL." % (S["run"], S["n_pass"], S["n_fail"]),
        fontsize=FS_T, color=GREY, va="top")
tx.set_xlim(0, 1)
tx.set_ylim(0, 1)
save_fig(fig, "bias_gen_03_results")
