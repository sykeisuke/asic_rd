"""fig04_fits -- device models for the GP (comparator_gp/step2_fit.py). Left: the width-per-current
posynomials W/I_D = sum c_k g^e_k at the kept lengths, with the pair's individual monomial terms
(data/fits_kept.json). Right: largest relative fit error over each fit range, every role x quantity x L
(data/fit_errors.csv; gate: core fits W/I_D, gm/gds, VSG within 10 %, runs/comparator-gp/20261117T000531Z)."""
import csv
import json
import os

import numpy as np

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from style import BLUE, FILL_GREEN, FILL_ORANGE, FS, FS_S, FS_T, GREEN, GREY, INK, PURPLE, RED, save_fig  # noqa: E402

F = json.load(open(os.path.join("data", "fits_kept.json")))
rows = list(csv.DictReader(open(os.path.join("data", "fit_errors.csv"))))
R = json.load(open(os.path.join("data", "records.json")))
rg, L = F["ranges"], F["L"]


def posy(f, g):
    return sum(c * g ** e for c, e in f["terms"])


fig = plt.figure(figsize=(16.5, 7.4))
ax = fig.add_axes([0.06, 0.12, 0.34, 0.78])
for key, role, sub, col, lab, lw in (("winv", "pair", "pair", BLUE, "pair", 3.2), ("winv", "load", "load", GREEN, "load", 2.2),
                                     ("winv_tail", "bias", "bias", PURPLE, "tail", 1.4)):
    f = F[role][key]
    g = np.linspace(*rg[sub], 200)
    ax.plot(g, posy(f, g), color=col, lw=lw, label="%s, L %s µm  (max err %.1f %%)" % (lab, L[sub], f["err"] * 100))
fp = F["pair"]["winv"]
g = np.linspace(*rg["pair"], 200)
for c, e in fp["terms"]:
    ax.plot(g, c * g ** e if e else np.full_like(g, c), color=BLUE, lw=1.0, ls="--", alpha=0.7)
ax.text(rg["pair"][0] + 0.2, fp["terms"][0][0] * (rg["pair"][0] + 0.2) * 0.62, "pair terms $c_k g^{e_k}$",
        color=BLUE, fontsize=FS_T, va="top")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_ylim(1e-3, 10)
ax.set_xlim(3.8, 22)
ax.set_xticks([4, 5, 7, 10, 15, 20])
ax.set_xticklabels(["4", "5", "7", "10", "15", "20"])
ax.xaxis.set_minor_formatter(plt.NullFormatter())
ax.set_xlabel("gm/Id  $g$  (S/A)", fontsize=FS)
ax.set_ylabel("$W/I_D = p(g)$  (µm/µA)", fontsize=FS)
ax.tick_params(labelsize=FS_T)
ax.legend(fontsize=FS_T, frameon=False, loc="upper left")

# ---- error map
QL = [("pair", "winv", "W/I_D"), ("pair", "gmgds", "gm/gds"), ("pair", "vsg", "V_SG"), ("pair", "vsg_hi", "V_SG at 1.77x"),
      ("pair", "cgg", "C_gg/W"), ("pair", "cdd", "C_dd/W"), ("pair", "cgd", "C_gd/W"), ("pair", "gamma", "gamma"),
      ("pair", "awl", "flicker A_f WL"),
      ("load", "winv", "W/I_D"), ("load", "gmgds", "gm/gds"), ("load", "vgs", "V_GS"), ("load", "cdd", "C_dd/W"),
      ("load", "gamma", "gamma"), ("load", "awl", "flicker A_f WL"),
      ("bias", "winv_ref", "W/I_D ref"), ("bias", "winv_tail", "W/I_D tail"), ("bias", "winv_st", "W/I_D starve"),
      ("bias", "vsg", "V_SG"), ("bias", "vdsat_hi", "V_dsat at 1.77x"),
      ("n1", "gmid", "gm/Id(J)"), ("n1", "gmgds", "gm/gds(J)"), ("n1", "vgs", "V_GS(J)")]
CORE = {"winv", "gmgds", "vsg", "winv_tail", "winv_st", "winv_ref"}   # step2_fit.py line 146
LS = ["0.28", "0.30", "0.32", "0.34", "0.36"]
err = {(r["role"], r["qty"], r["l_um"]): float(r["max_rel_err"]) for r in rows}
assert all((ro, q, l) in err for ro, q, _ in QL for l in LS), "fit_errors.csv lacks a row"
assert len(err) == len(QL) * len(LS)
FILL_RED = "#F8DADA"
ax2 = fig.add_axes([0.60, 0.05, 0.36, 0.88])
for i, (ro, q, lab) in enumerate(QL):
    core = q in CORE
    for j, l in enumerate(LS):
        e = err[(ro, q, l)]
        fc = FILL_GREEN if e <= 0.10 else (FILL_RED if core else FILL_ORANGE)
        ax2.add_patch(Rectangle((j, i), 1, 1, facecolor=fc, edgecolor="white", lw=1.2))
        ax2.text(j + 0.5, i + 0.5, "%.1f" % (e * 100), ha="center", va="center", fontsize=FS_T - 1)
    ax2.text(-0.12, i + 0.5, lab, ha="right", va="center", fontsize=FS_T, color=INK if core else GREY)
    if i == 0 or QL[i - 1][0] != ro:
        ax2.axhline(i, color=INK, lw=1.0)
        ax2.text(5.15, i + 0.1, {"pair": "pair", "load": "load", "bias": "bias mirror", "n1": "XBUF1"}[ro],
                 ha="left", va="top", fontsize=FS_S)
ax2.set_xlim(0, 5)
ax2.set_ylim(len(QL), 0)
ax2.set_xticks([k + 0.5 for k in range(5)])
ax2.set_xticklabels(LS, fontsize=FS_T)
ax2.xaxis.tick_top()
ax2.set_yticks([])
ax2.tick_params(length=0)
for s in ax2.spines.values():
    s.set_visible(False)
fig.text(0.78, 0.985, "L (µm)", ha="center", va="top", fontsize=FS_S)
fig.text(0.50, 0.985, "largest relative fit error (%)", ha="left", va="top", fontsize=FS_S)
core_max = R["metrics_main"]["fit_err_core_max"]
fig.text(0.60, 0.0, "black labels: core fits, gate ≤ 10 %% (worst %.1f %%); grey: reported only "
         "(orange > 10 %%: noise fits, noise has ~7x margin)" % (core_max * 100), fontsize=FS_T, va="bottom")
save_fig(fig, "comparator_gp_04_fits")
