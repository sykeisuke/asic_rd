"""ramp_simple_pex_04_pvt -- PEX ramp_simple over 45 typical-MIM PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V),
ideal design current: slope vs grid, drop at TR, V_RAMP(255) margin above 2.100 V, and end-point INL.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import style  # noqa: E402
style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from pvtmap import heat  # noqa: E402
from style import FS_T, GREY, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
P = list(csv.DictReader(open(os.path.join(D, "pvt_pex.csv"))))
S = json.load(open(os.path.join(D, "summary_pex.json")))
V255 = S["grid"]["v_need"]

typ = [r for r in P if r["mim"] == "typical"]
assert len(typ) == 45
for r in typ:
    r["v255_margin_mv"] = 1e3 * (float(r["vr_255_v"]) - V255)

fig, ax = plt.subplots(2, 2, figsize=(15.5, 9.0), gridspec_kw=dict(hspace=0.78, wspace=0.18))
heat(ax[0, 0], typ, "slope_err_pct", None, "min", "%.2f",
     "(a) PEX slope vs grid (%, ideal fixed I; −1.54 % against the schematic)", worst_by="min")
heat(ax[0, 1], typ, "drop_tr_lsb", 0.5, "max", "%.3f",
     "(b) PEX drop at $T_R$, $V_{RAMP}-V_{RLO}$ (LSB), gate ≤ 0.50 (R8a) — 45/45 PASS")
heat(ax[1, 0], typ, "v255_margin_mv", None, "min", "+%.1f",
     "(c) PEX $V_{RAMP}(255)$ margin above %.3f V (mV, R4) — 45/45 PASS" % V255, worst_by="min")
heat(ax[1, 1], typ, "inl_end_lsb", 0.2, "max", "%.5f",
     "(d) PEX ramp INL end-point (LSB), gate ≤ 0.20 (R6) — 45/45 PASS", scale=1.0)

for a in ax.flat:
    a.set_xlabel("$AV_{DD}$ (V)", fontsize=FS_T, labelpad=2)

ss = [float(r["slope_err_pct"]) for r in P if r["mim"] == "ss"]
ff = [float(r["slope_err_pct"]) for r in P if r["mim"] == "ff"]
fig.text(
    0.08, 0.005,
    f"45 / 45 PEX typical-MIM cells pass R4 (V255 ≥ 2.100 V), R6 (INL ≤ 0.0025 LSB), R8a (drop ≤ 0.402 LSB), and start settle (= 0). "
    f"Slope shift −1.54 % at every cell (stand-alone slope gate ± 0.5 %: FAIL).  "
    f"Fixed-I MIM corners: ss {min(ss):.2f}..{max(ss):.2f} %, ff {min(ff):+.2f}..{max(ff):+.2f} %.",
    fontsize=FS_T - 0.8, color=GREY, va="bottom",
)
save_fig(fig, "ramp_simple_pex_04_pvt")
