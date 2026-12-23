"""vrlo_ref_pex_04_pvt -- PEX 49-cell PVT heatmaps (45 PVT + 4 span cells)."""
import csv
import json
import os
import sys

import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from pvtmap import heat  # noqa: E402
from style import FS_T, GREY, INK, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
P = list(csv.DictReader(open(os.path.join(D, "pvt_pex.csv"))))
S = json.load(open(os.path.join(D, "summary_pex.json")))
L = S["lsb_alloc_mv"]
pvt = [r for r in P if not r["span"]]
span = [r for r in P if r["span"]]
assert len(pvt) == 45 and len(span) == 4

fig, ax = plt.subplots(2, 2, figsize=(15.5, 8.8), gridspec_kw=dict(hspace=0.75, wspace=0.18))
heat(ax[0, 0], pvt, "err_mv", 2 * L, "max", "%.2f",
     "PEX |V$_{RLO}$ − 7/55 $AV_{DD}$| (mV), gate ≤ %.2f mV (2 LSB)" % (2 * L))
heat(ax[0, 1], pvt, "rec_mv", 0.05 * L, "max", "%.3f",
     "PEX 1 µs dump recovery (mV), gate ≤ %.3f mV (0.05 LSB)" % (0.05 * L))
heat(ax[1, 0], pvt, "pm_reset_deg", 45.0, "min", "%.1f",
     "PEX phase margin, reset state (°), gate ≥ 45°")
heat(ax[1, 1], pvt, "pm_ramp_deg", 45.0, "min", "%.1f",
     "PEX phase margin, ramp state (°), gate ≥ 45°")
for a in ax.flat:
    a.set_xlabel("$AV_{DD}$ (V)", fontsize=FS_T, labelpad=2)

rows = ["PEX span cell (typical 27 °C 3.3 V)   err mV   kick mV   rec mV   rep mV   PM reset / ramp"]
for r in span:
    rows.append("%-35s %6.2f   %7.3f   %6.3f   %6.3f   %5.1f° / %4.1f°" % (
        r["span"].replace("/", ", "), float(r["err_mv"]), float(r["kick_mv"]), float(r["rec_mv"]),
        float(r["rep_mv"]), float(r["pm_reset_deg"]), float(r["pm_ramp_deg"])))
fig.text(0.125, -0.02, "\n".join(rows), family="monospace", fontsize=FS_T - 1.2, color=INK, va="top")
fig.text(0.125, -0.15,
         "All 49 PEX cells PASS every gate (start ≤ 0.001 mV, kick ≤ 0.104 mV, rec ≤ 0.275 mV, rep ≤ 0.125 mV, "
         "level ≤ 7.08 mV, PM_reset ≥ 80.4°, PM_ramp ≥ 52.3°).  Allocation unit 1.5 V / 256 = %.2f mV." % L,
         fontsize=FS_T - 0.3, color=GREY, va="top")
save_fig(fig, "vrlo_ref_pex_04_pvt")
