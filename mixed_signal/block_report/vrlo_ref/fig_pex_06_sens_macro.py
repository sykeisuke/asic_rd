"""vrlo_ref_pex_06_sens_macro -- Pre -> PEX ablation (incl. Rev 1 -> Rev 2 fix) & frozen macro verification."""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
ab = S["ablation"]
rev1 = S["rev1_before_fix"]
mp = S["pre"]["metrics"]
mx = S["pex"]["metrics"]
L = S["lsb_alloc_mv"]

fig, axs = plt.subplots(1, 2, figsize=(16.5, 5.4), gridspec_kw=dict(width_ratios=[1.35, 1.0], wspace=0.34))

# (a) Ablation: 1 us dump recovery (ss/85/3.0) + worst ramp PM (ff/0/3.6) across stages + Rev 1
ax = axs[0]
stages = [
    ("Pre\n(schem.)", ab["pre"]["ss_85_3"]["rec_mv"], ab["pre"]["ff_0_3p6"]["pm_ramp_deg"], BLUE),
    ("+drawn\nS/D", ab["drawn_sd"]["ss_85_3"]["rec_mv"], ab["drawn_sd"]["ff_0_3p6"]["pm_ramp_deg"], BLUE),
    ("+12\ndummies", ab["plus_dummies"]["ss_85_3"]["rec_mv"], ab["plus_dummies"]["ff_0_3p6"]["pm_ramp_deg"], BLUE),
    ("Rev 1\nMagic CC", rev1["tran_rec_worst_mv"], rev1["loop_ramp_pm_min_deg"], RED),
    ("Rev 2 PEX\nMagic CC", ab["pex_magic"]["ss_85_3"]["rec_mv"], ab["pex_magic"]["ff_0_3p6"]["pm_ramp_deg"], GREEN),
    ("Rev 2\nkpex 2.5D", ab["pex_kpex"]["ss_85_3"]["rec_mv"], ab["pex_kpex"]["ff_0_3p6"]["pm_ramp_deg"], PURPLE),
]
x = np.arange(len(stages))
recs = [s[1] for s in stages]
pms = [s[2] for s in stages]
cols = [s[3] for s in stages]

ax2 = ax.twinx()
ax.bar(x - 0.18, recs, width=0.34, color=cols, alpha=0.86, label="1 µs recovery, ss/85 °C/3.0 V [mV]")
ax2.plot(x + 0.18, pms, color=ORANGE, marker="o", lw=2.0, ms=6.5, label="worst $PM_{ramp}$, ff/0 °C/3.6 V [°]")
ax.axhline(0.05 * L, color=RED, lw=1.4, ls="--")
ax.text(5.42, 0.05 * L + 0.008, "rec gate ≤ 0.293 mV", ha="right", va="bottom", fontsize=FS_T - 1.2, color=RED)
ax2.axhline(45.0, color=ORANGE, lw=1.2, ls=":")
ax2.text(5.42, 44.3, "PM gate ≥ 45°", ha="right", va="top", fontsize=FS_T - 1.2, color=ORANGE)

for xi, rv, pv, col in zip(x, recs, pms, cols):
    if xi == 4:
        ax.text(xi - 0.18, rv - 0.028, f"{rv:.3f}", ha="center", va="center", fontsize=FS_T - 1.8,
                color="white", fontweight="bold")
    else:
        ax.text(xi - 0.18, rv + 0.010, f"{rv:.3f}", ha="center", va="bottom", fontsize=FS_T - 2.0,
                color=RED if rv > 0.05 * L else INK, fontweight="bold" if xi == 3 else "normal")
    ax2.text(xi + 0.18, pv + 0.9, f"{pv:.1f}°", ha="center", va="bottom", fontsize=FS_T - 2.0, color=ORANGE)

ax.set_xticks(x)
ax.set_xticklabels([s[0] for s in stages], fontsize=FS_T - 1.2)
ax.set_ylabel("1 µs dump recovery at ss/85 °C/3.0 V [mV]", fontsize=FS_S)
ax2.set_ylabel("worst ramp-state phase margin [°]", fontsize=FS_S, color=ORANGE)
ax.set_ylim(0, 0.46)
ax2.set_ylim(40, 69)
ax2.spines["top"].set_visible(False)
ax.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax.tick_params(labelsize=FS_T - 1)
ax2.tick_params(labelsize=FS_T - 1, colors=ORANGE)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=FS_T - 1.5, frameon=True,
          facecolor="white", framealpha=0.92, edgecolor="none")
ax.set_title("(a) Pre → PEX ablation & Rev 1 → Rev 2 coupling fix", fontsize=FS_S, loc="left")

# (b) Frozen v5 macro verification (Pre vs PEX)
axm = axs[1]
m_labels = ["Pedestal\nspread", "S1 kick\n|real − ideal|", "Two-record\nrepeat diff"]
v_pre = [mp["macro_spread_lsb"], abs(mp["macro_kick_lsb"]), mp["macro_rep_diff_max_lsb"]]
v_pex = [mx["macro_spread_lsb"], abs(mx["macro_kick_lsb"]), mx["macro_rep_diff_max_lsb"]]
xm = np.arange(len(m_labels))
axm.bar(xm - 0.18, v_pre, width=0.34, color=GREY, alpha=0.80, label="Pre-layout")
axm.bar(xm + 0.18, v_pex, width=0.34, color=GREEN, alpha=0.88, label="PEX (Rev 2)")
axm.axhline(0.05, color=RED, lw=1.4, ls="--")
axm.text(2.42, 0.0512, "gate ≤ 0.050 LSB", ha="right", va="bottom", fontsize=FS_T - 1.0, color=RED)
for xi, vp, vx in zip(xm, v_pre, v_pex):
    axm.text(xi - 0.18, vp + 0.0012, f"{vp:.4f}", ha="center", va="bottom", fontsize=FS_T - 1.8, color=GREY)
    axm.text(xi + 0.18, vx + 0.0012, f"{vx:.4f}", ha="center", va="bottom", fontsize=FS_T - 1.8, color=GREEN)
axm.set_xticks(xm)
axm.set_xticklabels(m_labels, fontsize=FS_T - 0.8)
axm.set_ylabel("macro error vs ideal $V_{RLO}$ [LSB]", fontsize=FS_S)
axm.set_ylim(0, 0.060)
axm.grid(True, axis="y", color="#E6E6E6", lw=0.6)
axm.legend(loc="upper left", fontsize=FS_T - 0.8, frameon=False)
axm.text(0.97, 0.68,
         "4-cell ADC codes (ideal = Pre = PEX):\n  %d / %d / %d / %d\n\nCommon pedestal shift:\n  Pre %+.4f LSB\n  PEX %+.4f LSB\n\nDump peak on $V_{RLO}$:\n  Pre %.4f V, PEX %.4f V"
         % (mx["macro_code0_real"], mx["macro_code1_real"], mx["macro_code2_real"], mx["macro_code3_real"],
            mp["macro_shift_lsb"], mx["macro_shift_lsb"], mp["macro_vrlo_pk_v"], mx["macro_vrlo_pk_v"]),
         transform=axm.transAxes, ha="right", va="top", fontsize=FS_T - 1.4, color=INK,
         bbox=dict(boxstyle="round,pad=0.35", facecolor="#F6F7F8", edgecolor="#D8DCDF", lw=0.8))
axm.tick_params(labelsize=FS_T - 1)
axm.set_title("(b) Frozen v5 macro (ref_analog_top): Pre vs PEX", fontsize=FS_S, loc="left")

fig.text(0.125, -0.05,
         "(a) Drawn S/D (−1.65°) + dummies (−1.30°) + OTA wiring C (−5.35°) leave +7.3° PM margin at ff/0 °C/3.6 V; "
         "Rev 2 dual-sided P0 gate isolation + M3 shield cut tap–vrlo C 3.0× (Magic) / 6.7× (kpex), turning 0.392 mV FAIL into 0.275 / 0.169 mV PASS.\n"
         "(b) Inside the full frozen v5 macro, PEX matches ideal codes 4/4 identically with all dynamic errors > 12× below the 0.05 LSB gate.",
         fontsize=FS_T - 0.5, color=GREY)
save_fig(fig, "vrlo_ref_pex_06_sens_macro")
