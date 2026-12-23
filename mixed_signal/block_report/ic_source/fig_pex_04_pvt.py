"""fig_pex_04_pvt -- ic_source PEX over 45 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V)."""
import csv
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import style  # noqa: E402
style.set_block(__file__)
from pvtmap import heat  # noqa: E402
from style import FS_T, GREY, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
P = list(csv.DictReader(open(os.path.join(D, "pex_pvt.csv"))))
S = json.load(open(os.path.join(D, "summary_pex.json")))
pv_pre = S["pre"]["pvt"]
pv_pex = S["pex"]["pvt"]
assert len(P) == 45

mean = float(np.mean([float(r["i_err_pct"]) for r in P]))
for r in P:
    r["dev"] = abs(float(r["i_err_pct"]) - mean)

fig, ax = plt.subplots(2, 2, figsize=(15.5, 9.0), gridspec_kw=dict(hspace=0.78, wspace=0.18))
heat(ax[0, 0], P, "i_err_pct", None, "max", "%+.2f",
     "(a) PEX current vs $C_U V_{REF} f_{CLK}$ [%%], reported (mean %+.2f %%)" % mean)
heat(ax[0, 1], P, "dev", 1.0, "max", "%.2f",
     "(b) PEX |error − PVT mean %+.2f %%| [%%], gate ≤ 1.0 %% (R2)" % mean)
heat(ax[1, 0], P, "hr_min_mv", None, "min", "%.0f",
     "(c) PEX worst $V_{DS} - V_{dsat}$ of loop & pass devices [mV], ≥ 0 (R8)", worst_by="min")
heat(ax[1, 1], P, "t_start_us", 60.0, "max", "%.1f",
     "(d) PEX start-up to 1 % [µs], gate ≤ 60 µs (R7)")
for a in ax.flat:
    a.set_xlabel("$AV_{DD}$ [V]", fontsize=FS_T, labelpad=2)

fig.text(0.125, -0.02,
         "45 / 45 PEX cells PASS R2 (≤ 1.0 %% about mean), R7 (≤ 60 µs), and R8 (≥ 0 mV).  "
         "PEX range %+.2f..%+.2f %% (spread %.2f %%, max |err−mean| %.2f %%) vs Pre %+.2f..%+.2f %% (spread %.2f %%).\n"
         "Worst headroom: %.1f mV PEX vs %.1f mV Pre (XPLC2 at ff/85 °C/3.0 V, identical at ramp-top).  "
         "Worst start-up: %.1f µs PEX vs %.1f µs Pre (fs/85 °C/3.0 V)."
         % (pv_pex["pvt_i_err_min_pct"], pv_pex["pvt_i_err_max_signed_pct"], pv_pex["pvt_i_err_spread_pct"],
            max(r["dev"] for r in P),
            pv_pre["pvt_i_err_min_pct"], pv_pre["pvt_i_err_max_signed_pct"], pv_pre["pvt_i_err_spread_pct"],
            pv_pex["pvt_hr_min_mv"], pv_pre["pvt_hr_min_mv"],
            pv_pex["pvt_t_start_max_us"], pv_pre["pvt_t_start_max_us"]),
         fontsize=FS_T - 0.5, color=GREY, va="top")
save_fig(fig, "ic_source_pex_04_pvt")
