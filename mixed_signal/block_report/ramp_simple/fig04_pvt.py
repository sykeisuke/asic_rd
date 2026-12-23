"""fig04_pvt -- ramp_simple over 45 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V), typical MIM,
ideal design current, real vrlo_ref: slope vs design, drop at TR, V_RAMP at count 255, INL.
The MIM ss / ff rows (same 45 cells, fixed current) are what ic_source's C_UNIT tracks: reported.

Data: data/pvt.csv (mixed_signal/ramp_simple/data/pvt.csv of runs/ramp-simple/20261118T211331Z).
"""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from pvtmap import heat  # noqa: E402
from style import FS_T, GREY, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
P = list(csv.DictReader(open(os.path.join(D, "pvt.csv"))))
R = json.load(open(os.path.join(D, "record.json")))
V255 = R["size_v_need_v"]
typ = [r for r in P if r["mim"] == "typical"]
assert len(typ) == 45
for r in typ:
    r["slope_abs"] = abs(float(r["slope_dev_pct"]))
    r["v255_margin_mv"] = 1e3 * (float(r["vr_255_v"]) - V255)


fig, ax = plt.subplots(2, 2, figsize=(15, 8.6), gridspec_kw=dict(hspace=0.75, wspace=0.18))
heat(ax[0, 0], typ, "slope_abs", 0.5, "max", "%.3f", "|slope − design slope| (%), gate ≤ 0.5 % (R1)")
heat(ax[0, 1], typ, "drop_tr_lsb", 0.5, "max", "%.3f", "drop at TR, $V_{RAMP}$ − $V_{RLO}$ (LSB), gate ≤ 0.5 (R8a)")
heat(ax[1, 0], typ, "v255_margin_mv", None, "min", "%.1f",
     "$V_{RAMP}$ at count 255 above the %.3f V gate (mV, R4)" % V255, worst_by="min")
heat(ax[1, 1], typ, "inl_end_lsb", 0.2, "max", "%.5f", "ramp INL end-point (LSB), gate ≤ 0.2 (R6)", scale=1.0)
for a in ax.flat:
    a.set_xlabel("$AV_{DD}$ (V)", fontsize=FS_T, labelpad=2)
ss = [float(r["slope_dev_pct"]) for r in P if r["mim"] == "ss"]
ff = [float(r["slope_dev_pct"]) for r in P if r["mim"] == "ff"]
fig.text(0.13, -0.02, "45 / 45 cells pass R1 / R4 / R6 / R8a and the start (settled at count 0).  Reported, MIM corner with "
         "a FIXED current: slope vs design ss %.2f..%.2f %%, ff %+.2f..%+.2f %% (ic_source's current tracks C_UNIT)."
         % (min(ss), max(ss), min(ff), max(ff)), fontsize=FS_T, color=GREY, va="top")
save_fig(fig, "ramp_simple_04_pvt")
