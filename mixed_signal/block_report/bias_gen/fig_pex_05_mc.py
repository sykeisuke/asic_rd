"""bias_gen_pex_05_mc -- local mismatch (200 draws): PEX vs Pre-layout overlaid."""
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
mx = S["pex"]["metrics"]
mp = S["pre"]["metrics"]
a = np.loadtxt(os.path.join(DATA, "mc_rel_pex.csv"), delimiter=",", skiprows=1) * 100
ap = np.loadtxt(os.path.join(DATA, "mc_rel_pre.csv"), delimiter=",", skiprows=1) * 100
cmp_ = a[:, 0:4]
cmp_p = ap[:, 0:4]
sig = float(np.std(cmp_))
assert abs(sig - mx["mc_sigma_cmp_pct"]) < 0.01

fig, axs = plt.subplots(1, 3, figsize=(17.2, 5.5), gridspec_kw=dict(wspace=0.28))

ax = axs[0]
bins = np.linspace(-16, 16, 41)
ax.hist(cmp_.ravel(), bins=bins, color=PURPLE, alpha=0.80, edgecolor="white", lw=0.6,
        label="PEX (σ %.2f %%)" % mx["mc_sigma_cmp_pct"])
ax.hist(cmp_p.ravel(), bins=bins, histtype="step", color=INK, lw=1.6, ls="--",
        label="Pre-layout (σ %.2f %%)" % mp["mc_sigma_cmp_pct"])
for k in (-3, 3):
    ax.axvline(k * sig, color=RED if k < 0 else GREY, lw=1.6, ls="--")
ax.text(-3 * sig + 0.4, ax.get_ylim()[1] * 0.92, "−3σ = %.1f %%" % (-3 * sig),
        color=RED, fontsize=FS_T, ha="left", va="top")
ax.set_xlabel("comparator sink $I_{CMP0..3}$ deviation [%]", fontsize=FS_S)
ax.set_ylabel("count (4 outputs × 200 draws)", fontsize=FS_S)
ax.set_ylim(0, 1.25 * ax.get_ylim()[1])
ax.legend(fontsize=FS_T - 0.5, frameon=False, loc="upper right")
ax.set_title("(a) σ = %.2f %% PEX vs %.2f %% Pre (Pelgrom %.2f %%)"
             % (mx["mc_sigma_cmp_pct"], mp["mc_sigma_cmp_pct"], S["pelgrom_pct"]), fontsize=FS_S, loc="left")

ax = axs[1]
core = a[:, 7]
ax.scatter(core, cmp_[:, 0], s=14, color=PURPLE, label="$I_{CMP0}$ (PEX)", zorder=3)
ax.scatter(core, cmp_[:, 1], s=14, color=BLUE, label="$I_{CMP1}$ (PEX)", zorder=3)
lim = 15
ax.plot([-lim, lim], [-lim, lim], color=GREY, lw=1, ls=":")
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)
ax.set_aspect("equal")
ax.set_xlabel("core current $I_{core}$ deviation [%]", fontsize=FS_S)
ax.set_ylabel("output deviation [%]", fontsize=FS_S)
ax.legend(fontsize=FS_T, frameon=False, loc="upper left")
ax.set_title("(b) common (core) %.2f %%, per output %.2f %%"
             % (mx["mc_sigma_core_pct"], mx["mc_sigma_cmp_local_pct"]), fontsize=FS_S, loc="left")

ax = axs[2]
ax.hist(a[:, 4], bins=bins, color=ORANGE, alpha=0.72, edgecolor="white", lw=0.6,
        label="$I_{RAMP}$ PEX σ %.2f %% (Pre %.2f %%)" % (mx["mc_sigma_ramp_pct"], mp["mc_sigma_ramp_pct"]))
ax.hist(a[:, 5:7].ravel(), bins=bins, color=BLUE, alpha=0.58, edgecolor="white", lw=0.6,
        label="buffers PEX σ %.2f %% (Pre %.2f %%)" % (mx["mc_sigma_midref_pct"], mp["mc_sigma_midref_pct"]))
ax.set_xlabel("deviation [%]", fontsize=FS_S)
ax.set_ylabel("count", fontsize=FS_S)
ax.set_ylim(0, 58)
ax.legend(fontsize=FS_T - 0.5, frameon=False, loc="upper left")
ax.set_title("(c) ramp sink and $V_{DD}$/2 buffer sources", fontsize=FS_S, loc="left")

for ax in axs:
    ax.grid(True, color="#E6E6E6", lw=0.6)
    ax.tick_params(labelsize=FS_T)

need = mx["mc_need_3sigma"]
w = mx["op_cmp_margin_min"]
ok = w >= need
fig.text(0.125, -0.065,
         "Gate (mc + op, ADR 0033 comparator): %s worst 135-PVT margin %.3f ≥ 1 + 3 × %.2f %% = %.3f "
         "(%s; 135/135 cells PASS).\n200 local-mismatch draws reproduced identically across 2 seed runs "
         "(typical / 27 °C / 3.3 V); ppolyf_u local mismatch is not modeled by the PDK."
         % ("PASS," if ok else "FAIL,", w, mx["mc_sigma_cmp_pct"], need,
            mx["op_cmp_margin_min_cell"].replace("C/", " °C/")),
         fontsize=FS_T, color=GREEN if ok else RED)
save_fig(fig, "bias_gen_pex_05_mc")
