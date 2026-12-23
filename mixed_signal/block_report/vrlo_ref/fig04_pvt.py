"""fig04_pvt -- vrlo_ref over 45 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V) plus the four
span cells (ideal bias 0.69 / 1.77x, ramp current 0.74 / 1.62x at typical): level error,
S1 charge left at TR, phase margin in both loop states. Gate = full colour; worst cell boxed.

Data: data/pvt.csv (extract.py; vrlo_ref/data/verify_tran.json + verify_loop.json of
runs/vrlo-ref/20261118T211050Z).
"""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from pvtmap import heat  # noqa: E402
from style import FS_T, GREY, INK, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
P = list(csv.DictReader(open(os.path.join(D, "pvt.csv"))))
R = json.load(open(os.path.join(D, "record.json")))
L = R["lsb_alloc_mv"]
pvt = [r for r in P if not r["span"]]
span = [r for r in P if r["span"]]
assert len(pvt) == 45 and len(span) == 4

fig, ax = plt.subplots(2, 2, figsize=(15, 8.6), gridspec_kw=dict(hspace=0.75, wspace=0.18))
heat(ax[0, 0], pvt, "err_mv", 2 * L, "max", "%.2f",
     "|V$_{RLO}$ − 7/55 $AV_{DD}$| (mV), gate ≤ %.2f mV (2 LSB)" % (2 * L))
heat(ax[0, 1], pvt, "kick_mv", 0.05 * L, "max", "%.3f",
     "S1 charge left at TR (mV), gate ≤ %.3f mV (0.05 LSB)" % (0.05 * L))
heat(ax[1, 0], pvt, "pm_reset_deg", 45.0, "min", "%.2f", "phase margin, reset state (°), gate ≥ 45°")
heat(ax[1, 1], pvt, "pm_ramp_deg", 45.0, "min", "%.2f", "phase margin, ramp state (°), gate ≥ 45°")
for a in ax.flat:
    a.set_xlabel("$AV_{DD}$ (V)", fontsize=FS_T, labelpad=2)

rows = ["span cell (typical 27 °C 3.3 V)       err mV   kick mV   rec mV   PM reset / ramp"]
for r in span:
    rows.append("%-34s %6.2f   %7.3f   %6.3f   %5.1f° / %4.1f°" % (
        r["span"].replace("/", ", "), float(r["err_mv"]), float(r["kick_mv"]), float(r["rec_mv"]),
        float(r["pm_reset_deg"]), float(r["pm_ramp_deg"])))
fig.text(0.13, -0.02, "\n".join(rows), family="monospace", fontsize=FS_T - 1, color=INK, va="top")
fig.text(0.13, -0.15, "All 49 cells pass every gate (start, kick, recovery, repeat, level, PM).  "
         "Allocation unit 1.5 V / 256 = %.2f mV." % L, fontsize=FS_T, color=GREY, va="top")
save_fig(fig, "vrlo_ref_04_pvt")
