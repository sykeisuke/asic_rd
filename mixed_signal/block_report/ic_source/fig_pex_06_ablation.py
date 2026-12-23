"""fig_pex_06_ablation -- 6-stage Pre -> PEX physical ablation, Rev 1 -> Rev 2 R4 fix, and schematic back-annotation."""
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
r1_ab = S["rev1"]["ablation"]["pex_magic"]

stages = [
    ("Pre\n(schem.)",      ab["pre"],       BLUE),
    ("+drawn\nS/D",        ab["drawn_sd"],  BLUE),
    ("+52\ndummies",       ab["sd_dum"],    BLUE),
    ("Rev 1\nMagic CC",    r1_ab,           RED),
    ("Rev 2 PEX\nMagic CC", ab["pex_magic"], GREEN),
    ("Rev 2\nkpex 2.5D",   ab["pex_kpex"],  PURPLE),
]

x = np.arange(len(stages))
labels = [s[0] for s in stages]
i_err = [s[1]["i_err_pct"] for s in stages]
pm_ff = [s[1]["pm_ff_deg"] for s in stages]
i_pp = [s[1]["i_out_pp_na"] for s in stages]
r_lsb = [s[1]["ripple_ramp_lsb"] for s in stages]
cols = [s[2] for s in stages]

fig, axs = plt.subplots(1, 2, figsize=(17.2, 5.6), gridspec_kw=dict(width_ratios=[1.12, 1.0], wspace=0.34))

# (a) Current error (R1) + worst ff/85C phase margin (R6) across 6 stages
ax = axs[0]
ax2 = ax.twinx()
ax.bar(x - 0.18, i_err, width=0.34, color=cols, alpha=0.86, label="typical $I_{err}$ vs $C_U V_{REF} f_{CLK}$ [%]")
ax2.plot(x + 0.18, pm_ff, color=ORANGE, marker="o", lw=2.0, ms=6.5, label="worst $PM_{ff}$ (ff/85 °C/3.6 V) [°]")

ax.axhline(1.5, color=RED, lw=1.2, ls="--")
ax.text(-0.42, 1.5 + 0.14, "R1 gate ≤ 1.5 %", ha="left", va="bottom", fontsize=FS_T - 1.5, color=RED,
        bbox=dict(boxstyle="square,pad=0.08", facecolor="white", edgecolor="none", alpha=0.85))
ax2.axhline(60.0, color=ORANGE, lw=1.2, ls=":")
ax2.text(1.50, 60.15, "R6 gate ≥ 60°", ha="center", va="bottom", fontsize=FS_T - 1.4, color=ORANGE,
         bbox=dict(boxstyle="square,pad=0.08", facecolor="white", edgecolor="none", alpha=0.85))

for xi, ie, pm in zip(x, i_err, pm_ff):
    ax.text(xi - 0.18, ie + 0.12, f"+{ie:.2f}%", ha="center", va="bottom", fontsize=FS_T - 2.2,
            color=RED if ie > 1.5 and xi >= 3 else INK, fontweight="bold" if xi in (3, 4) else "normal")
    off = 0.55 if xi != 3 else -1.15
    va = "bottom" if off > 0 else "top"
    ax2.text(xi + 0.18, pm + off, f"{pm:.1f}°", ha="center", va=va, fontsize=FS_T - 2.0, color=ORANGE,
             fontweight="bold" if xi in (3, 4) else "normal")

ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=FS_T - 1.2)
ax.set_ylabel("typical current offset $I_{err}$ [%]", fontsize=FS_S)
ax2.set_ylabel("worst loop phase margin $PM_{ff}$ [°]", fontsize=FS_S, color=ORANGE)
ax.set_ylim(0, 7.1)
ax2.set_ylim(53.5, 65.5)
ax2.spines["top"].set_visible(False)
ax.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax.tick_params(labelsize=FS_T - 1.0)
ax2.tick_params(labelsize=FS_T - 1.0, colors=ORANGE)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=FS_T - 1.6, frameon=True,
          facecolor="white", framealpha=0.92, edgecolor="none")
ax.set_title("(a) $I_{err}$ (R1) and worst $PM_{ff}$ (R6), single-cut layout", fontsize=FS_S, loc="left")

# (b) 20 MHz output current ripple (R4) across 6 stages — Rev 1 FAIL -> Rev 2 5.6x fix
axb = axs[1]
r4_gate_na = 0.05 / (r_lsb[0] / i_pp[0])   # exact nA equivalent of 0.05 LSB (~190.1 nA)
bar_cols = [BLUE, BLUE, BLUE, RED, GREEN, PURPLE]
axb.bar(x, i_pp, width=0.52, color=bar_cols, alpha=0.88)
axb.axhline(r4_gate_na, color=RED, lw=1.3, ls="--")
axb.text(0.05, r4_gate_na + 4.0, f"R4 gate ≤ 0.050 LSB ({r4_gate_na:.0f} nA p-p)",
         ha="left", va="bottom", fontsize=FS_T - 1.2, color=RED)

for xi, ip, rl in zip(x, i_pp, r_lsb):
    tag = "FAIL" if rl > 0.05 else ""
    axb.text(xi, ip + 4.5, f"{ip:.1f} nA\n({rl:.4f} LSB){(' ' + tag) if tag else ''}",
             ha="center", va="bottom", fontsize=FS_T - 2.3,
             color=RED if rl > 0.05 else INK, fontweight="bold" if xi in (3, 4) else "normal")

axb.set_xticks(x)
axb.set_xticklabels(labels, fontsize=FS_T - 1.2)
axb.set_ylabel("20 MHz $I_{OUT}$ raw ripple [nA p-p]", fontsize=FS_S)
axb.set_ylim(0, 265)
axb.grid(True, axis="y", color="#E6E6E6", lw=0.6)
axb.tick_params(labelsize=FS_T - 1.0)
axb.set_title("(b) 20 MHz ripple (R4), single-cut layout", fontsize=FS_S, loc="left")

# Concise schematic back-annotation callout box inside open left whitespace (x=0..2.4, y=70..180)
axb.text(0.02, 0.67,
         "Proposed changes (not done):\n"
         "• R1 (+4.48%) & slow_total (2.29%):\n"
         "  model ~1.8 fF C_par(ct) (XSA/XSG\n"
         "  S/D + XCU fringe) & match ramp MIM.\n"
         "• R6 ff (57.9° vs 60°): +4 XCG units\n"
         "  (79→83, +5%) -> PM_ff ≥ 60.5° (est.).",
         transform=axb.transAxes, ha="left", va="top", fontsize=FS_T - 2.3, color=INK,
         bbox=dict(boxstyle="round,pad=0.32", facecolor="#F6F7F8", edgecolor="#D8DCDF", lw=0.8))

fig.text(0.125, -0.05,
         "Single-cut layout; not repeated on the two-cut layout (+4.83 %, 57.5°, 43.7 nA = 0.0115 LSB). (a) Magic / kpex: I_err +4.48 % vs +4.33 %, PM_ff 57.9° vs 58.7°, noise 0.0219 vs 0.0218 LSB, P_dvdd 32.2 vs 31.1 µW. "
         "Even at CPEX=0, minimum-width XSA/XSG S/D junction C lifts I_err to +1.71 % (>1.5 %) and 112-finger OTA S/D costs −1.15° of ff PM.\n"
         "(b) Separating XM1C (west) from XMOC (east) cut the ripple from 215.1 nA (0.0566 LSB, FAIL) to 38.2 nA (0.0101 LSB, PASS).",
         fontsize=FS_T - 0.8, color=GREY)
save_fig(fig, "ic_source_pex_06_ablation")
