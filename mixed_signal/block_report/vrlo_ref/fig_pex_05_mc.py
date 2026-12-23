"""vrlo_ref_pex_05_mc -- 200-draw Monte Carlo local mismatch: Pre-layout vs PEX."""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
mc_pre = np.loadtxt(os.path.join(D, "pre_mc_typ.csv"), delimiter=",", skiprows=1)
mc_pex = np.loadtxt(os.path.join(D, "pex_mc_typ.csv"), delimiter=",", skiprows=1)
ep = mc_pre[1:, 1] * 1e3
ex = mc_pex[1:, 1] * 1e3
nom = mc_pex[0, 1] * 1e3
L = S["lsb_alloc_mv"]
mup, sdp = ep.mean(), ep.std(ddof=1)
mux, sdx = ex.mean(), ex.std(ddof=1)
diff_max_uv = float(np.max(np.abs(ex - ep)) * 1e3)
corr = float(np.corrcoef(ep, ex)[0, 1])

fig, axs = plt.subplots(1, 2, figsize=(15.5, 4.9), gridspec_kw=dict(width_ratios=[1.45, 1.0], wspace=0.28))

# (a) Paired histogram + Gaussian fits
ax = axs[0]
bins = np.arange(-16, 17, 1.0)
ax.hist(ep, bins=bins, color=GREY, alpha=0.45, edgecolor="white", label=f"Pre (200 draws, σ = {sdp:.2f} mV)")
ax.hist(ex, bins=bins, color=ORANGE, alpha=0.60, edgecolor="white", label=f"PEX (200 draws, σ = {sdx:.2f} mV)")
x = np.linspace(-18, 18, 400)
ax.plot(x, len(ex) * 1.0 * np.exp(-0.5 * ((x - mux) / sdx) ** 2) / (sdx * np.sqrt(2 * np.pi)),
        color=ORANGE, lw=1.8, label=f"PEX fit: σ = {sdx/L:.3f} LSB")
ax.plot(x, len(ex) * 1.0 * np.exp(-0.5 * ((x - mux) / L) ** 2) / (L * np.sqrt(2 * np.pi)),
        color=GREEN, ls="--", lw=1.6, label=f"gate σ = 1 LSB = {L:.2f} mV")
ax.axvline(nom, color=INK, lw=1.0, ls=":")
ax.text(nom + 0.5, ax.get_ylim()[1] * 0.90, f"mismatch-free\n+{nom:.2f} mV", fontsize=FS_T - 0.5, va="top")
ax.set_xlabel("$V_{RLO}$ − 7/55 $AV_{DD}$ [mV], typical 27 °C 3.3 V", fontsize=FS_S)
ax.set_ylabel("draws per mV", fontsize=FS_S)
ax.set_xlim(-18, 18)
ax.legend(loc="upper left", fontsize=FS_T - 0.8, frameon=False)
sec = ax.secondary_xaxis("top", functions=(lambda v: v / L, lambda v: v * L))
sec.set_xlabel("LSB (1.5 V / 256 = 5.86 mV)", fontsize=FS_T)
sec.tick_params(labelsize=FS_T - 0.5)
ax.set_title("(a) 200-draw mismatch distribution (Pre vs PEX)", fontsize=FS_S, loc="left", pad=28)

# (b) Per-draw Pre vs PEX scatter (exact seed-matched!)
ax2 = axs[1]
ax2.scatter(ep, ex, s=20, color=BLUE, alpha=0.70, edgecolors="none", label="200 seed-matched draws")
lim = max(np.max(np.abs(ep)), np.max(np.abs(ex))) * 1.1
ax2.plot([-lim, lim], [-lim, lim], color=INK, lw=1.0, ls="--", label="y = x")
ax2.set_xlim(-lim, lim)
ax2.set_ylim(-lim, lim)
ax2.set_xlabel("Pre-layout $V_{RLO}$ error [mV]", fontsize=FS_S)
ax2.set_ylabel("PEX $V_{RLO}$ error [mV]", fontsize=FS_S)
ax2.grid(True, color="#E6E6E6", lw=0.6)
ax2.legend(loc="upper left", fontsize=FS_T - 0.5, frameon=False)
ax2.text(0.96, 0.06, f"r = {corr:.6f}\nmax |PEX − Pre| = {diff_max_uv:.1f} µV\nPre mean {mup:+.3f} mV\nPEX mean {mux:+.3f} mV",
         transform=ax2.transAxes, ha="right", va="bottom", fontsize=FS_T - 0.8, color=INK)
ax2.set_title("(b) Exact per-draw Pre vs PEX correlation", fontsize=FS_S, loc="left", pad=28)

fig.text(0.125, -0.05,
         "Exact schematic device order preserved in vrlo_ref_pex.spice so ngspice MC seeds match 1:1 (draws 0–10 reproduced identically). "
         "Divider strips (ppolyf_u_3k) carry global corner variation only; physical matching relies on the 2×30-strip array + 5 end dummies + guard ring.",
         fontsize=FS_T - 0.5, color=GREY)
save_fig(fig, "vrlo_ref_pex_05_mc")
