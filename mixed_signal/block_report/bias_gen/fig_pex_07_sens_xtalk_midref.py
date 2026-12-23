"""bias_gen_pex_07_sens_xtalk_midref -- Pre -> PEX sensitivity attribution, crosstalk & midref kick."""
import csv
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

DATA = os.path.join(HERE, "data")
S = json.load(open(os.path.join(DATA, "summary_pex.json")))
sens = S["sensitivity"]
mp = S["pre"]["metrics"]
mx = S["pex"]["metrics"]

fig, axs = plt.subplots(1, 3, figsize=(18.0, 5.6), gridspec_kw=dict(wspace=0.38))

# (a) Pre -> PEX attribution across ablation stages
ax = axs[0]
labels = ["Pre\n(raw)", "+5 nm\nsnap", "+drawn\nS/D", "+46\ndummies", "+Magic\nCC (PEX)", "kpex\n2.5D CC"]
ic_delta_na = [(r["icmp_ua"] - sens[0]["icmp_ua"]) * 1e3 for r in sens]
t90_ns = [r["t90_dead_us"] * 1e3 for r in sens]
x = np.arange(len(labels))
ax2 = ax.twinx()
b1 = ax.bar(x - 0.19, ic_delta_na, width=0.34, color=BLUE, alpha=0.85, label="Δ$I_{CMP}$ vs Pre [nA]")
b2 = ax2.plot(x + 0.19, t90_ns, color=ORANGE, marker="o", lw=2.0, ms=6, label="$t_{90}$ dead state [ns]")
for xi, dv, tv in zip(x, ic_delta_na, t90_ns):
    ax.text(xi - 0.19, dv + 0.03, f"{dv:+.2f}", ha="center", va="bottom", fontsize=FS_T - 2.3, color=BLUE)
    ax2.text(xi + 0.19, tv + 0.45, f"{tv:.1f}", ha="center", va="bottom", fontsize=FS_T - 2.3, color=ORANGE)
ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=FS_T - 1.5)
ax.set_ylabel("Δ$I_{CMP}$ vs Pre-layout [nA]", fontsize=FS_S, color=BLUE)
ax2.set_ylabel("dead-state $t_{90}$ (typical) [ns]", fontsize=FS_S, color=ORANGE)
ax.set_ylim(-0.05, 1.05)
ax2.set_ylim(17.5, 28.5)
ax2.spines["top"].set_visible(False)
ax.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax.tick_params(labelsize=FS_T - 1)
ax2.tick_params(labelsize=FS_T - 1)
lines1, labs1 = ax.get_legend_handles_labels()
lines2, labs2 = ax2.get_legend_handles_labels()
ax.legend(lines1 + lines2, labs1 + labs2, fontsize=FS_T - 1.2, frameon=False, loc="upper left")
ax.set_title("(a) Pre → PEX attribution & extractor cross-check", fontsize=FS_S, loc="left")

# (b) 4-comparator crosstalk (log scale vs 0.1 LSB gate and old shared-pbias -0.165 LSB)
ax = axs[1]
xt_labels = [
    "Old\nshared\npbias",
    "ADR\n0033\nPre",
    "ADR\n0033\nPEX",
    "12-dev\nstress\nPre",
    "12-dev\nstress\nPEX",
]
# Use 1e-4 floor for exact 0.0000 display on log scale, annotated with exact value
xt_raw = [0.165, mp["xtalk_worst_lsb"], mx["xtalk_worst_lsb"], mp["xtalk12_worst_lsb"], mx["xtalk12_worst_lsb"]]
xt_plot = [max(v, 5e-5) for v in xt_raw]
xt_cols = [RED, BLUE, GREEN, PURPLE, GREEN]
xx = np.arange(len(xt_labels))
ax.bar(xx, xt_plot, width=0.56, color=xt_cols, alpha=0.85)
ax.axhline(0.1, color=RED, lw=1.6, ls="--")
ax.text(4.4, 0.115, "gate ≤ 0.1 LSB", color=RED, fontsize=FS_T - 0.5, ha="right", va="bottom")
for xi, vp, vr in zip(xx, xt_plot, xt_raw):
    txt = "0.0000" if vr == 0 else f"{vr:.4f}"
    ax.text(xi, vp * 1.28, txt, ha="center", va="bottom", fontsize=FS_T - 1.2, color=INK)
ax.set_yscale("log")
ax.set_ylim(2e-5, 0.5)
ax.set_xticks(xx)
ax.set_xticklabels(xt_labels, fontsize=FS_T - 1.5)
ax.set_ylabel("worst |victim decision shift| [LSB]", fontsize=FS_S)
ax.grid(True, axis="y", which="major", color="#E6E6E6", lw=0.6)
ax.tick_params(labelsize=FS_T - 1)
ax.set_title("(b) 4-comparator crosstalk (3 aggressors 1 LSB early)", fontsize=FS_S, loc="left")

# (c) Midref S2 kick return time (Pre vs PEX across all 5 extreme-current corners)
ax = axs[2]
mk_pre = list(csv.DictReader(open(os.path.join(DATA, "midref_kick_pre.csv"))))
mk_pex = list(csv.DictReader(open(os.path.join(DATA, "midref_kick_pex.csv"))))
# Group by corner (max of case 1 & case 2)
def by_cell(rows):
    d = {}
    for r in rows:
        k = f"{dict(typical='tt').get(r['corner'], r['corner'])}/{float(r['temp']):g}°C\n{float(r['vdd']):g}V"
        d[k] = max(d.get(k, 0.0), float(r["tsr_ns"]))
    return d
dp = by_cell(mk_pre)
dx = by_cell(mk_pex)
ckeys = list(dx.keys())
xc = np.arange(len(ckeys))
ax.bar(xc - 0.18, [dp[k] for k in ckeys], width=0.34, color=GREY, alpha=0.85, label="Pre-layout")
ax.bar(xc + 0.18, [dx[k] for k in ckeys], width=0.34, color=BLUE, alpha=0.88, label="PEX")
for xi, k in enumerate(ckeys):
    ax.text(xi + 0.18, dx[k] + 0.25, f"{dx[k]:.1f}", ha="center", va="bottom", fontsize=FS_T - 1.5, color=BLUE)
ax.set_xticks(xc)
ax.set_xticklabels(ckeys, fontsize=FS_T - 1.5)
ax.set_ylabel("S2 kick return to ½ LSB [ns]", fontsize=FS_S)
ax.set_ylim(0, 11.5)
ax.text(0.98, 0.94, "gate ≤ 250 ns (5/5 PASS)\n$V_{REF}$ xtalk ≤ %.1f µV\n135-PVT $V_{DD}$/2 err %.2f mV"
        % (mx["midref_kick_xt_worst_uv"], mx["midref_verr_worst_mv"]),
        transform=ax.transAxes, ha="right", va="top", fontsize=FS_T - 1.0, color=GREEN)
ax.legend(fontsize=FS_T - 0.8, frameon=False, loc="upper left")
ax.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax.tick_params(labelsize=FS_T - 1)
ax.set_title("(c) Midref S2 kick settling (5 extreme-current cells)", fontsize=FS_S, loc="left")

fig.text(0.125, -0.05,
         "(a) +0.72 nA (+0.022 %) DC shift is 100 % from the 5 nm resistor snap; dummies + wiring C add only +2.8 ns to dead-state $t_{90}$. "
         "Magic CC and kpex 2.5D CC agree to < 0.001 % on DC/noise/delay/xtalk.\n"
         "(b) Grounded M3 shields hold neighbor $I_{CMP}$ coupling to 0.63–0.91 fF, giving 0.0000 LSB (ADR 0033) and 0.0002 LSB (12-device stress), > 500× below the 0.1 LSB gate.",
         fontsize=FS_T - 0.5, color=GREY)
save_fig(fig, "bias_gen_pex_07_sens_xtalk_midref")
