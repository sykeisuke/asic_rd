"""midref_pex_06_ablation -- Six-stage physical ablation, Magic vs kpex convergence, & real-bias check.

Separates:
  1. Pre-layout (schematic)
  2. +MIMTM.8a XCT (5x5 um) & 4-strip folded Order-2 Thue-Morse R
  3. +Drawn MOS S/D geometry (CPEX = 0)
  4. +18 Hard-off MOS dummies (CPEX = 0)
  5. PEX Magic CC (primary)
  6. PEX kpex 2.5D CC (cross-check)
across (a) S0' kick peak & settling time (typ & worst ss/85/3.0), (b) integrated noise
(one-node LSB & divider uV), and (c) real bias_gen PEX (11.17 uA) & ADR 0033 comparator check.
"""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FILL_BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
stages = S["ablation"]["stages"]
rb = S["ablation"]["real_bias_pex"]
pre, pex = S["pre"], S["pex"]

short_labs = [
    "1. Pre\nschem.",
    "2. +4-R\nstrips",
    "3. +MOS\nS/D",
    "4. +18\nDums",
    "5. PEX\nMagic",
    "6. PEX\nkpex",
]
x = np.arange(len(stages))

fig, axs = plt.subplots(1, 3, figsize=(17.6, 5.4), gridspec_kw=dict(wspace=0.34))

# (a) S0' kick peak & settling time across the 6 ablation stages
ax = axs[0]
pk = [r["kick_typ_pk_mv"] for r in stages]
ts_typ = [r["kick_typ_ts_ns"] for r in stages]
ts_ss = [r["kick_ss85_ts_ns"] for r in stages]

ax_r = ax.twinx()
ax_r.spines["top"].set_visible(False)
bars = ax.bar(x, pk, width=0.52, color=[GREY, GREEN, BLUE, BLUE, ORANGE, PURPLE], alpha=0.35,
              edgecolor=INK, lw=0.8, label="typ kick peak [mV]")
l1, = ax_r.plot(x, ts_typ, "o-", color=BLUE, lw=2.0, ms=6, label="typ $t_s$ to ½ LSB [ns]")
l2, = ax_r.plot(x, ts_ss, "s-", color=RED, lw=2.0, ms=6, label="worst ss/85/3.0 $t_s$ [ns]")
for xi, v in enumerate(pk):
    ax.text(xi, v + 1.5, f"{v:.1f}", ha="center", va="bottom", fontsize=FS_T - 2.0, color=INK)
for xi, v in enumerate(ts_ss):
    ax_r.text(xi, v + 0.45, f"{v:.1f}", ha="center", va="bottom", fontsize=FS_T - 1.8, color=RED)
for xi, v in enumerate(ts_typ):
    ax_r.text(xi, v - 0.85, f"{v:.1f}", ha="center", va="top", fontsize=FS_T - 1.8, color=BLUE)

ax.set_xticks(x)
ax.set_xticklabels(short_labs, fontsize=FS_T - 1.5)
ax.set_ylabel("typ S0′ kick peak [mV]", fontsize=FS_S)
ax_r.set_ylabel("settling $t_s$ to ½ LSB [ns]", fontsize=FS_S)
ax.set_ylim(110, 250)
ax_r.set_ylim(4, 28)
ax.set_title("(a) S0′ kick ablation: peak %+.0f%%, Magic/kpex agree 1–3%%" % (100 * (pk[4] / pk[0] - 1)), fontsize=FS_S - 0.5, loc="left")
ax.grid(True, axis="y", color="#E6E6E6", lw=0.6)
handles = [bars, l1, l2]
ax.legend(handles, [h.get_label() for h in handles], fontsize=FS_T - 1.8, frameon=True,
          facecolor="white", edgecolor="#DDDDDD", framealpha=0.92, loc="upper left")

# (b) Noise ablation (one-node LSB & divider-referred uV rms)
ax = axs[1]
nz = [r["noise_typ_lsb"] for r in stages]
ndiv = [r["noise_div_uv"] for r in stages]
ax_r2 = ax.twinx()
ax_r2.spines["top"].set_visible(False)
b2 = ax.bar(x - 0.17, nz, width=0.34, color=BLUE, alpha=0.88, label="one-node noise [LSB] (left)")
b3 = ax_r2.bar(x + 0.17, ndiv, width=0.34, color=ORANGE, alpha=0.82, label="divider noise [µV rms] (right)")
for xi, v in enumerate(nz):
    ax.text(xi - 0.17, v + 0.0007, f"{v:.4f}", ha="center", va="bottom", fontsize=FS_T - 2.6, color=BLUE, rotation=90)
for xi, v in enumerate(ndiv):
    ax_r2.text(xi + 0.17, v + 0.7, f"{v:.1f}", ha="center", va="bottom", fontsize=FS_T - 2.4, color=ORANGE)
ax.set_xticks(x)
ax.set_xticklabels(short_labs, fontsize=FS_T - 1.5)
ax.set_ylabel("one-node ADC noise [LSB] (gate 0.080)", fontsize=FS_S - 0.5)
ax_r2.set_ylabel("divider share at out [µV rms]", fontsize=FS_S - 0.5)
ax.set_ylim(0, 0.066)
ax_r2.set_ylim(0, 78)
ax.set_title("(b) Noise ablation: %+.1f%% LSB & %+.0f%% divider noise" % (100 * (nz[4] / nz[0] - 1), 100 * (ndiv[4] / ndiv[0] - 1)), fontsize=FS_S - 0.5, loc="left")
ax.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax.legend([b2, b3], [b2.get_label(), b3.get_label()], fontsize=FS_T - 1.6, frameon=True,
          facecolor="white", edgecolor="#DDDDDD", framealpha=0.92, loc="upper right")

# (c) Summary panel: Magic vs kpex, ADR 0033 comparator & real bias_gen PEX (11.17 uA)
ax = axs[2]
ax.axis("off")
ax.set_title("(c) Dual-extractor, ADR 0033 CMP & real bias_gen PEX", fontsize=FS_S - 0.5, loc="left")
rows_txt = [
    ("Metric", "Pre", "PEX Magic", "kpex 2.5D"),
    ("V_err typ [mV]", f"{stages[0]['err_typ_mv']:+.3f}", f"{stages[4]['err_typ_mv']:+.3f}", f"{stages[5]['err_typ_mv']:+.3f}"),
    ("Power typ [µW]", f"{stages[0]['power_uw']:.2f}", f"{stages[4]['power_uw']:.2f}", f"{stages[5]['power_uw']:.2f}"),
    ("hr ff/85/3.6 [mV]", f"{stages[0]['hr_ff85_mv']:+.1f}", f"{stages[4]['hr_ff85_mv']:+.1f}", f"{stages[5]['hr_ff85_mv']:+.1f}"),
    ("Kick peak [mV]", f"{stages[0]['kick_typ_pk_mv']:.1f}", f"{stages[4]['kick_typ_pk_mv']:.1f}", f"{stages[5]['kick_typ_pk_mv']:.1f}"),
    ("Kick t_s typ [ns]", f"{stages[0]['kick_typ_ts_ns']:.2f}", f"{stages[4]['kick_typ_ts_ns']:.2f}", f"{stages[5]['kick_typ_ts_ns']:.2f}"),
    ("Kick t_s ss85 [ns]", f"{stages[0]['kick_ss85_ts_ns']:.2f}", f"{stages[4]['kick_ss85_ts_ns']:.2f}", f"{stages[5]['kick_ss85_ts_ns']:.2f}"),
    ("Noise typ [LSB]", f"{stages[0]['noise_typ_lsb']:.4f}", f"{stages[4]['noise_typ_lsb']:.4f}", f"{stages[5]['noise_typ_lsb']:.4f}"),
    ("CMP Δt [LSB]", f"{stages[0]['cmp_dt_lsb']:+.5f}", f"{stages[4]['cmp_dt_lsb']:+.5f}", f"{stages[5]['cmp_dt_lsb']:+.5f}"),
    ("CMP pk_all [µV]", f"{pre['cmp']['pkall_uv']:.0f}", f"{pex['cmp']['pkall_uv']:.0f}", "—"),
]
tbl = ax.table(cellText=rows_txt[1:], colLabels=rows_txt[0], loc="upper center",
               cellLoc="center", bbox=[-0.05, 0.28, 1.05, 0.70], colWidths=[0.36, 0.2, 0.22, 0.22])
tbl.auto_set_font_size(False)
tbl.set_fontsize(FS_T - 1.5)
for (r_i, c_i), cell in tbl.get_celld().items():
    cell.set_edgecolor("#CCCCCC")
    if r_i == 0:
        cell.set_facecolor(FILL_BLUE)
        cell.set_text_props(weight="bold", color=INK)
    elif c_i == 2:
        cell.set_facecolor("#F7FAFF")

ax.text(
    0.0, 0.22,
    f"Real bias_gen PEX feed (I_VREF = {rb['i_bias_ua']:.2f} µA = 0.904×):\n"
    f"• V_REF − V_DD/2 = {rb['err_typ_mv']:+.3f} mV,  power = {rb['power_uw']:.2f} µW (−20 µW)\n"
    f"• Follower headroom = +{rb['hr_typ_mv']:.1f} mV,  kick t_s = {rb['kick_c1_ts_ns']:.2f} / {rb['kick_c2_ts_ns']:.2f} ns",
    transform=ax.transAxes, fontsize=FS_T - 1.2, va="top", ha="left",
    bbox=dict(boxstyle="round,pad=0.45", facecolor="#F4FAF6", edgecolor=GREEN, lw=1.0),
)

for ax in (axs[0], axs[1], ax_r, ax_r2):
    ax.tick_params(labelsize=FS_T - 1.0)

save_fig(fig, "midref_pex_06_ablation")
