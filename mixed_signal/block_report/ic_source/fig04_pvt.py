"""fig04_pvt -- ic_source over 45 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V, resistor corner tied
to the process corner, MIM typical, ramp node at 1.2 V, 70 us transients from a cold supply):
current error, its spread about the PVT mean (R2 gate 1.0 %), worst headroom (R8), start-up (R7).

Data: data/pvt.csv (ic_source/data/pvt.csv of runs/ic-source/20261106T052524Z).
"""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from pvtmap import heat  # noqa: E402
from style import FS_T, GREY, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
P = list(csv.DictReader(open(os.path.join(D, "pvt.csv"))))
R = json.load(open(os.path.join(D, "record.json")))
assert len(P) == 45
mean = np.mean([float(r["i_err_pct"]) for r in P])
for r in P:
    r["dev"] = abs(float(r["i_err_pct"]) - mean)

fig, ax = plt.subplots(2, 2, figsize=(15, 8.6), gridspec_kw=dict(hspace=0.75, wspace=0.18))
heat(ax[0, 0], P, "i_err_pct", None, "max", "%+.2f", "current vs $C_U V_{REF} f_{CLK}$ (%), reported")
heat(ax[0, 1], P, "dev", 1.0, "max", "%.2f", "|error − PVT mean %+.2f %%| (%%), gate ≤ 1.0 %% (R2)" % mean)
heat(ax[1, 0], P, "hr_min_mv", None, "min", "%.0f", "worst $V_{DS}$ − $V_{dsat}$ of loop and pass devices (mV), ≥ 0 (R8)",
     worst_by="min")
heat(ax[1, 1], P, "t_start_us", 60.0, "max", "%.1f", "start-up to 1 % (µs), gate ≤ 60 µs (R7)")
for a in ax.flat:
    a.set_xlabel("$AV_{DD}$ (V)", fontsize=FS_T, labelpad=2)
fig.text(0.13, -0.02, "45 / 45 cells pass R2 / R7 / R8 (record).  Headroom with the ramp node at 1.2 V; the worst device "
         "is XPLC2 (OTA load cascode), and the ramp-top case at ff/85/3.0 reads the same %.0f mV.  "
         "Current range %+.2f..%+.2f %%."
         % (R["op_hr_top_min_mv"], R["pvt_i_err_min_pct"], R["pvt_i_err_max_pct"]), fontsize=FS_T, color=GREY,
         va="top")
save_fig(fig, "ic_source_04_pvt")
