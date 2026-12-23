"""fig03_results -- vrlo_ref: every gated result against its gate, worst over the 49 cells
(45 PVT + bias 0.69 / 1.77x + ramp current 0.74 / 1.62x) where the gate is judged there.

Data: data/record.json (runs/vrlo-ref/20261118T211050Z), data/pvt.csv.
Bar length = fraction of the gate used (value / limit; for a minimum, limit / value).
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
P = list(csv.DictReader(open(os.path.join(D, "pvt.csv"))))
LSBmv = R["lsb_alloc_mv"]
worst = lambda k: max(P, key=lambda r: float(r[k]))
best = lambda k: min(P, key=lambda r: float(r[k]))

rows = []   # (label, value text, limit text, fraction, where)
w = worst("err_mv")
rows.append(("level |V$_{RLO}$ − 7/55 $AV_{DD}$|  (R9)", "%.2f mV" % float(w["err_mv"]),
             "≤ %.2f mV (2 LSB)" % (2 * LSBmv), float(w["err_mv"]) / (2 * LSBmv), w["cell"]))
for k, lab, r in (("start_mv", "start-up at $T_0$ = 10 µs  (R8)", "R8"),
                  ("kick_mv", "S1 charge left at TR  (R5)", "R5"),
                  ("rec_mv", "1 µs after the dump  (R4)", "R4"),
                  ("rep_mv", "record 2 − record 1  (R7)", "R7")):
    w = worst(k)
    rows.append((lab, "%.3f mV" % float(w[k]), "≤ %.3f mV (0.05 LSB)" % (0.05 * LSBmv),
                 float(w[k]) / (0.05 * LSBmv), w["cell"]))
for k, lab in (("pm_reset_deg", "phase margin, reset state  (R12)"), ("pm_ramp_deg", "phase margin, ramp state  (R12)")):
    w = best(k)
    rows.append((lab, "%.2f°" % float(w[k]), "≥ 45°", 45.0 / float(w[k]), w["cell"]))
nz = max(R["noise_typical_27_3p3_lsb"], R["noise_ss_85_3_lsb"], R["noise_ff_0_3p6_lsb"])
rows.append(("noise 1 Hz–1 GHz  (R11)", "%.4f LSB" % nz, "≤ 0.04 LSB", nz / 0.04, "worst of tt / ss85 3.0 / ff0 3.6"))
rows.append(("mismatch σ(V$_{RLO}$), 200 draws  (R10)", "%.3f LSB" % R["mc_sigma_lsb"], "≤ 1 LSB",
             R["mc_sigma_lsb"], "typical"))
rows.append(("in the v5 macro: pedestal spread over 4 cells", "%.4f LSB" % R["macro_spread_lsb"], "≤ 0.05 LSB",
             R["macro_spread_lsb"] / 0.05, "typical"))
rows.append(("in the v5 macro: S1 kick, real − ideal", "%.4f LSB" % abs(R["macro_kick_lsb"]), "≤ 0.05 LSB",
             abs(R["macro_kick_lsb"]) / 0.05, "typical"))
rows.append(("in the v5 macro: two records, real − ideal", "%.4f LSB" % R["macro_rep_diff_max_lsb"], "≤ 0.05 LSB",
             R["macro_rep_diff_max_lsb"] / 0.05, "typical"))

fig = plt.figure(figsize=(16, 6.4))
ax = fig.add_axes([0.30, 0.08, 0.33, 0.86])
n = len(rows)
for i, (lab, val, lim, fr, where) in enumerate(rows):
    y = n - 1 - i
    col = GREEN if fr <= 1 else RED
    ax.barh(y, 1.0, color=LIGHT, height=0.62, zorder=0)
    ax.barh(y, max(fr, 0.004), color=col, height=0.62, zorder=1)
    ax.text(-0.02, y, lab, ha="right", va="center", fontsize=FS_S)
    ax.text(1.03, y + 0.13, "%s   %s" % (val, lim), ha="left", va="center", fontsize=FS_S)
    ax.text(1.03, y - 0.25, where, ha="left", va="center", fontsize=FS_T - 1, color=GREY)
ax.axvline(1.0, color=INK, lw=1.0)
ax.set_xlim(0, 1.0)
ax.set_ylim(-0.6, n - 0.4)
ax.set_yticks([])
ax.set_xticks([0, 0.5, 1.0])
ax.set_xticklabels(["0", "½", "gate"])
ax.spines["left"].set_visible(False)
ax.set_xlabel("fraction of the gate used (worst cell)", fontsize=FS_S)
fig.text(0.30, -0.05,
         "Typical: %.1f µW incl. the ideal $I_B$, area %.0f µm² of devices (MOS %.0f, poly %.0f, MIM %.0f); "
         "frozen v5 macro codes %d / %d / %d / %d ideal = real.  %d / %d checks PASS."
         % (R["power_uw"], R["area_um2"], R["area_mos"], R["area_poly"], R["area_mim"], R["macro_code0_real"],
            R["macro_code1_real"], R["macro_code2_real"], R["macro_code3_real"], R["n_checks"] - R["n_fail"],
            R["n_checks"]), fontsize=FS_T, color=GREY, ha="left", va="bottom")
save_fig(fig, "vrlo_ref_03_results")
