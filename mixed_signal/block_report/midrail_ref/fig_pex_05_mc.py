"""midref_pex_05_mc -- Monte Carlo local mismatch (Pre-layout vs PEX, 200 seed-matched draws).

Shows:
  (a) Typical VDD/2 offset distribution (Pre vs PEX, 200 draws, |mu|+3sig = 17.07 mV <= 50 mV),
  (b) 1:1 seed-matched Pre vs PEX scatter across all 200 typical draws (r = 1.000000),
  (c) Follower headroom under mismatch at ff/85C/3.6V and ss/0C/3.0V (Pre vs PEX).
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
from style import BLUE, FS_S, FS_T, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
corr = S["mc_corr"]

mc_pre = np.loadtxt(os.path.join(D, "pre_mc_typ.csv"), delimiter=",", skiprows=1)[1:, 1] * 1e3
mc_pex = np.loadtxt(os.path.join(D, "pex_mc_typ.csv"), delimiter=",", skiprows=1)[1:, 1] * 1e3
ff_pre = np.loadtxt(os.path.join(D, "pre_mchr_ff.csv"), delimiter=",", skiprows=1)[1:]
ff_pex = np.loadtxt(os.path.join(D, "pex_mchr_ff.csv"), delimiter=",", skiprows=1)[1:]
ss_pre = np.loadtxt(os.path.join(D, "pre_mchr_ss.csv"), delimiter=",", skiprows=1)[1:]
ss_pex = np.loadtxt(os.path.join(D, "pex_mchr_ss.csv"), delimiter=",", skiprows=1)[1:]

hf_pre = np.minimum(ff_pre[:, 1], ff_pre[:, 2]) * 1e3
hf_pex = np.minimum(ff_pex[:, 1], ff_pex[:, 2]) * 1e3
hs_pre = np.minimum(ss_pre[:, 1], ss_pre[:, 2]) * 1e3
hs_pex = np.minimum(ss_pex[:, 1], ss_pex[:, 2]) * 1e3

fig, axs = plt.subplots(1, 3, figsize=(17.5, 5.4), gridspec_kw=dict(wspace=0.28))

# (a) Typical VDD/2 offset histogram (Pre outline vs PEX filled)
ax = axs[0]
bins = np.linspace(-22, 14, 37)
ax.hist(mc_pex, bins=bins, color=BLUE, alpha=0.65, edgecolor="white", lw=0.6,
        label=f"PEX (μ={np.mean(mc_pex):+.2f}, σ={np.std(mc_pex, ddof=1):.2f} mV)")
ax.hist(mc_pre, bins=bins, histtype="step", color=INK, lw=1.6, ls="--",
        label=f"Pre (μ={np.mean(mc_pre):+.2f}, σ={np.std(mc_pre, ddof=1):.2f} mV)")
mu, sg = np.mean(mc_pex), np.std(mc_pex, ddof=1)
for k in (-3, 3):
    ax.axvline(mu + k * sg, color=GREY, lw=1.2, ls="--")
ax.axvline(mu, color=BLUE, lw=1.2)
ax.text(0.03, 0.72, f"|μ| + 3σ = {abs(mu) + 3 * sg:.2f} mV\n(Pre 17.07 mV)\nbound ≤ 50 mV",
        transform=ax.transAxes, ha="left", va="top", fontsize=FS_T - 0.8)
ax.set_xlabel("$V_{REF} - V_{DD}/2$ [mV]", fontsize=FS_S)
ax.set_ylabel("count (200 draws)", fontsize=FS_S)
ax.set_ylim(0, 28)
ax.set_title("(a) Typical offset: Pre & PEX overlap identically", fontsize=FS_S, loc="left")
ax.legend(fontsize=FS_T - 1.2, frameon=False, loc="upper left")

# (b) 1:1 seed-matched scatter (Pre vs PEX)
ax = axs[1]
lim = [-20, 12]
ax.plot(lim, lim, color=GREY, lw=1.2, ls="--", label="y = x (zero PEX shift)")
ax.scatter(mc_pre, mc_pex, s=20, color=BLUE, alpha=0.72, edgecolors="none",
           label=f"200 draws (r = {corr['typ_r']:.6f})")
ax.text(0.05, 0.74,
        f"Δ(PEX − Pre):\n  mean {corr['typ_delta_mean_mv']:+.4f} mV\n  std  {corr['typ_delta_std_mv']:.4f} mV\n"
        f"ff/85/3.6 r = {corr['mchr_ff_err_r']:.6f}\nss/0/3.0  r = {corr['mchr_ss_err_r']:.6f}",
        transform=ax.transAxes, ha="left", va="top", fontsize=FS_T - 0.8)
ax.set_xlim(lim)
ax.set_ylim(lim)
ax.set_xlabel("Pre-layout $V_{REF} - V_{DD}/2$ [mV]", fontsize=FS_S)
ax.set_ylabel("PEX $V_{REF} - V_{DD}/2$ [mV]", fontsize=FS_S)
ax.set_title("(b) Exact 1:1 seed correspondence (device order preserved)", fontsize=FS_S, loc="left")
ax.legend(fontsize=FS_T - 1.0, frameon=False, loc="lower right")

# (c) Follower headroom under mismatch at ff/85/3.6 & ss/0/3.0 (Pre outline vs PEX filled)
ax = axs[2]
hb = np.linspace(-80, 980, 44)
ax.hist(hf_pex, bins=hb, color=RED, alpha=0.58, edgecolor="white", lw=0.6, label="PEX ff/85 °C/3.6 V")
ax.hist(hf_pre, bins=hb, histtype="step", color=INK, lw=1.3, ls="--")
ax.hist(hs_pex, bins=hb, color=BLUE, alpha=0.58, edgecolor="white", lw=0.6, label="PEX ss/0 °C/3.0 V")
ax.hist(hs_pre, bins=hb, histtype="step", color=INK, lw=1.3, ls="--", label="Pre outline")
ax.axvline(0, color=INK, lw=1.4)
nb = int(np.sum(hf_pex < 0))
ax.text(440, 0.48,
        f"ff/85/3.6: {nb}/200 < 0\n  worst {hf_pex.min():+.1f} mV (Pre {hf_pre.min():+.1f})\n"
        f"  |μ|+3σ = {S['pex']['mchr']['ff']['abs_mean_3sig_mv']:.2f} mV\n"
        f"ss/0/3.0: 0/200 < 0\n  worst {hs_pex.min():+.1f} mV\n"
        f"  |μ|+3σ = {S['pex']['mchr']['ss']['abs_mean_3sig_mv']:.2f} mV",
        transform=ax.get_xaxis_transform(), ha="center", va="center", fontsize=FS_T - 1.0)
ax.set_xlabel("min(XM1, XM4) |$V_{DS}$| − |$V_{DSAT}$| [mV]", fontsize=FS_S)
ax.set_title("(c) Follower headroom under mismatch (reported)", fontsize=FS_S, loc="left")
ax.legend(fontsize=FS_T - 1.0, frameon=False, loc="upper center")

for ax in axs:
    ax.grid(True, color="#E6E6E6", lw=0.6)
    ax.tick_params(labelsize=FS_T)

save_fig(fig, "midref_pex_05_mc")
