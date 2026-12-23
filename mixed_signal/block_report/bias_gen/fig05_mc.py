"""bias_gen_05_mc -- local mismatch, 200 draws at typical / 27 C / res_typical / 3.3 V.

data/mc_rel.csv <- bias_gen/data/verify_mc.csv (mc phase of runs/bias-gen/20261222T015024Z;
.options seed per draw, reproduced by a second run). Columns: each output / its
mismatch-free value - 1. ppolyf_u carries no local-mismatch term in the PDK model, so the
resistor does not vary here.
"""
import json
import os

import matplotlib.pyplot as plt
import numpy as np

import style
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "data", "summary.json")))
m = S["metrics"]
a = np.loadtxt(os.path.join(HERE, "data", "mc_rel.csv"), delimiter=",", skiprows=1) * 100
cmp_ = a[:, 0:4]
sig = np.std(cmp_)
assert abs(sig - m["mc_sigma_cmp_pct"]) < 1e-3

fig, axs = plt.subplots(1, 3, figsize=(17, 5.4), gridspec_kw=dict(wspace=0.28))
ax = axs[0]
bins = np.linspace(-16, 16, 41)
ax.hist(cmp_.ravel(), bins=bins, color=PURPLE, alpha=0.85, edgecolor="white", lw=0.6)
for k in (-3, 3):
    ax.axvline(k * sig, color=RED if k < 0 else GREY, lw=1.6, ls="--")
ax.text(-3 * sig + 0.4, ax.get_ylim()[1] * 0.97, "−3σ = %.1f %%" % (-3 * sig), color=RED, fontsize=FS_T, ha="left", va="top")
ax.set_xlabel("comparator sink $I_{CMP0..3}$ deviation [%]", fontsize=FS_S)
ax.set_ylabel("count (4 outputs × 200 draws)", fontsize=FS_S)
ax.set_title("(a) σ = %.2f %% (Pelgrom %.2f %%)" % (sig, S["pelgrom_pct"]), fontsize=FS_S, loc="left")

ax = axs[1]
core = a[:, 7]
ax.scatter(core, cmp_[:, 0], s=14, color=PURPLE, label="$I_{CMP0}$", zorder=3)
ax.scatter(core, cmp_[:, 1], s=14, color=BLUE, label="$I_{CMP1}$", zorder=3)
lim = 15
ax.plot([-lim, lim], [-lim, lim], color=GREY, lw=1, ls=":")
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)
ax.set_aspect("equal")
ax.set_xlabel("core current $I_{core}$ deviation [%]", fontsize=FS_S)
ax.set_ylabel("output deviation [%]", fontsize=FS_S)
ax.legend(fontsize=FS_T, frameon=False, loc="upper left")
ax.set_title("(b) common (core) %.2f %%, per output %.2f %%" % (m["mc_sigma_core_pct"], m["mc_sigma_cmp_local_pct"]),
             fontsize=FS_S, loc="left")

ax = axs[2]
ax.hist(a[:, 4], bins=bins, color=ORANGE, alpha=0.75, edgecolor="white", lw=0.6,
        label="$I_{RAMP}$  σ %.2f %%" % m["mc_sigma_ramp_pct"])
ax.hist(a[:, 5:7].ravel(), bins=bins, color=BLUE, alpha=0.6, edgecolor="white", lw=0.6,
        label="buffer sources  σ %.2f %%" % m["mc_sigma_midref_pct"])
ax.set_xlabel("deviation [%]", fontsize=FS_S)
ax.set_ylabel("count", fontsize=FS_S)
ax.set_ylim(0, 1.3 * ax.get_ylim()[1])
ax.legend(fontsize=FS_T, frameon=False, loc="upper left")
ax.set_title("(c) ramp sink and $V_{DD}$/2 buffer sources", fontsize=FS_S, loc="left")
for ax in axs:
    ax.grid(True, color="#E6E6E6", lw=0.6)
    ax.tick_params(labelsize=FS_T)
ok = S["worst_margin"]["value"] >= S["need_3sigma"]
fig.text(0.125, -0.06, "Gate: the comparator current at −3σ meets the 11-device comparator's per-cell requirement at all 135 PVT "
         "cells: %s worst %.3f %s 1 + 3 × %.2f %% = %.3f (%s; below it at %d cells).\n200 local-mismatch draws, "
         "typical / 27 °C / 3.3 V; resistor local mismatch not modelled by the PDK."
         % ("PASS," if ok else "FAIL,", S["worst_margin"]["value"], "≥" if ok else "<", sig, S["need_3sigma"],
            S["worst_margin"]["cell"].replace(" C/", " °C/"), S["n_below_need"]),
         fontsize=FS_T, color=INK if ok else RED)
save_fig(fig, "bias_gen_05_mc")
