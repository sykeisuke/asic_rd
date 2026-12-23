"""fig_pex_05_mc -- ic_source 100-draw Monte Carlo local mismatch: Pre-layout vs PEX."""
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

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
mc_pre_s = S["pre"]["mc"]
mc_pex_s = S["pex"]["mc"]
corr = S["mc_corr"]

rp = list(csv.DictReader(open(os.path.join(D, "pre_mc.csv"))))
rx = list(csv.DictReader(open(os.path.join(D, "pex_mc.csv"))))
ep = np.array([float(r["i_err_pct"]) for r in rp])
ex = np.array([float(r["i_err_pct"]) for r in rx])
tsp = np.array([float(r["t_start_us"]) for r in rp])
tsx = np.array([float(r["t_start_us"]) for r in rx])

mup, sdp = ep.mean(), ep.std(ddof=1)
mux, sdx = ex.mean(), ex.std(ddof=1)
dep = ep - mup
dex = ex - mux

fig, axs = plt.subplots(1, 3, figsize=(17.6, 5.1), gridspec_kw=dict(width_ratios=[1.25, 1.0, 1.15], wspace=0.28))

# (a) Mean-centered mismatch histogram (Pre vs PEX) + part sigma breakdown
ax = axs[0]
bins = np.arange(-1.8, 1.81, 0.18)
ax.hist(dep, bins=bins, color=GREY, alpha=0.45, edgecolor="white",
        label=f"Pre (σ={sdp:.3f} %, 3σ={3*sdp:.2f} %)")
ax.hist(dex, bins=bins, color=PURPLE, alpha=0.58, edgecolor="white",
        label=f"PEX (σ={sdx:.3f} %, 3σ={3*sdx:.2f} %)")
ax.axvline(0.0, color=INK, lw=0.9, ls=":")
for sgn in (-1, 1):
    ax.axvline(sgn * 3 * sdx, color=PURPLE, lw=1.1, ls="--")
    ax.axvline(sgn * 2.0, color=RED, lw=1.1, ls=":")
ax.set_xlim(-2.25, 2.25)
ax.set_ylim(0, 25)
ax.set_xlabel("mean-centered current mismatch ($I_{err} - \\mu$) [%]", fontsize=FS_S)
ax.set_ylabel("draws (out of 100)", fontsize=FS_S)
ax.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax.legend(loc="upper left", fontsize=FS_T - 1.5, frameon=True, facecolor="white", framealpha=0.9, edgecolor="none")
ax.text(0.98, 0.97,
        "Part σ (Pre / PEX):\n"
        f"  OTA loop: {mc_pre_s['loop_err_sigma']:.3f} / {mc_pex_s['loop_err_sigma']:.3f} %\n"
        f"  Mirror:   {mc_pre_s['mirror_err_sigma']:.3f} / {mc_pex_s['mirror_err_sigma']:.3f} %\n"
        f"  SC:       {mc_pre_s['sc_err_sigma']:.3f} / {mc_pex_s['sc_err_sigma']:.3f} %\n"
        "±2.0 % R13 gate (red)",
        transform=ax.transAxes, ha="right", va="top", fontsize=FS_T - 2.0, color=INK,
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#F7F8F9", edgecolor="#D8DCDF", lw=0.7))
ax.tick_params(labelsize=FS_T - 1.0)
ax.set_title("(a) Mean-centered mismatch (gate 3σ ≤ 2.0 %, R13)", fontsize=FS_S, loc="left")

# (b) Exact 1:1 seed-matched scatter: Pre vs PEX i_err_pct
ax2 = axs[1]
ax2.scatter(ep, ex, s=22, color=BLUE, alpha=0.72, edgecolors="none", label="100 seed-matched draws")
xline = np.linspace(ep.min() - 0.15, ep.max() + 0.15, 50)
ax2.plot(xline, xline + corr["i_err_delta_mean_pct"], color=ORANGE, lw=1.4, ls="--",
         label=f"y = x {corr['i_err_delta_mean_pct']:+.2f} %")
ax2.set_xlabel("Pre-layout current error [%]", fontsize=FS_S)
ax2.set_ylabel("PEX current error [%]", fontsize=FS_S)
ax2.grid(True, color="#E6E6E6", lw=0.6)
ax2.legend(loc="upper left", fontsize=FS_T - 1.4, frameon=True, facecolor="white", framealpha=0.9, edgecolor="none")
ax2.text(0.96, 0.06,
         f"r = {corr['i_err_r']:.5f}\n"
         f"Pre mean: {mup:+.2f} %\n"
         f"PEX mean: {mux:+.2f} %\n"
         f"Δ(PEX−Pre): {corr['i_err_delta_mean_pct']:+.3f} ± {corr['i_err_delta_std_pct']:.3f} %",
         transform=ax2.transAxes, ha="right", va="bottom", fontsize=FS_T - 1.5, color=INK,
         bbox=dict(boxstyle="round,pad=0.30", facecolor="#F7F8F9", edgecolor="#D8DCDF", lw=0.7))
ax2.tick_params(labelsize=FS_T - 1.0)
ax2.set_title("(b) Exact 1:1 seed-matched Pre vs PEX", fontsize=FS_S, loc="left")

# (c) Start-up tail histogram (Pre vs PEX)
ax3 = axs[2]
tbins = np.arange(18, 62, 2.0)
ax3.hist(tsp, bins=tbins, color=GREY, alpha=0.45, edgecolor="white",
         label=f"Pre (med {np.median(tsp):.1f}, max {tsp.max():.1f} µs)")
ax3.hist(tsx, bins=tbins, color=GREEN, alpha=0.62, edgecolor="white",
         label=f"PEX (med {np.median(tsx):.1f}, max {tsx.max():.1f} µs)")
ax3.axvline(60.0, color=RED, lw=1.3, ls="--")
ax3.text(59.2, ax3.get_ylim()[1] * 0.90, "gate 60 µs (R7)", color=RED, ha="right", fontsize=FS_T - 1.0)
ax3.axvline(np.median(tsx), color=INK, lw=1.0, ls=":")
ax3.set_xlim(18, 62)
ax3.set_xlabel("start-up to 1 % of final current [µs]", fontsize=FS_S)
ax3.set_ylabel("draws (out of 100)", fontsize=FS_S)
ax3.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax3.legend(loc="upper right", bbox_to_anchor=(0.98, 0.82), fontsize=FS_T - 1.6,
           frameon=True, facecolor="white", framealpha=0.9, edgecolor="none")
ax3.tick_params(labelsize=FS_T - 1.0)
ax3.set_title(f"(c) Start-up tail ({corr['pex_over_30us']}/100 PEX > 30 µs, max {tsx.max():.1f} µs)",
              fontsize=FS_S, loc="left")

fig.text(0.125, -0.05,
         "Exact schematic device order preserved in ic_source_pex.spice for 1:1 seed correspondence (seeds 20261029..20261128).  "
         "Slowest-current sum (3σ + PVT below mean + 2 %%×R9): Pre %.3f %% vs PEX %.3f %% (ramp allocation ≤ 2.0 %%, ADR 0025; "
         "PEX increase driven by fixed C_par(ct) not tracking MIM corner over PVT: %.3f %% vs Pre %.3f %%)."
         % (S["pre"]["slow_total_pct"], S["pex"]["slow_total_pct"],
            S["pex"]["pvt"]["pvt_i_err_mean_pct"] - S["pex"]["pvt"]["pvt_i_err_min_pct"],
            S["pre"]["pvt"]["pvt_i_err_mean_pct"] - S["pre"]["pvt"]["pvt_i_err_min_pct"]),
         fontsize=FS_T - 0.8, color=GREY)
save_fig(fig, "ic_source_pex_05_mc")
