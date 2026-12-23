"""fig07_lengths -- the discrete channel lengths: all 125 (L_in, L_ld, L_b) re-solved with the kept
coefficients (data/enum.json <- comparator_gp/data/explain.json, runs/comparator-gp/20261117T213457Z).
Left: the best J reachable with each length of each class (the other two free). Right: best J over
L_b for each (L_in, L_ld); blank = infeasible for every L_b."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from style import BLUE, FILL_GREY, FS, FS_S, FS_T, GREEN, GREY, INK, PURPLE, RED, save_fig  # noqa: E402

E = json.load(open(os.path.join("data", "enum.json")))
X = json.load(open(os.path.join("data", "explain.json")))
rows = [dict(l_in=float(r["l_in"]), l_ld=float(r["l_ld"]), l_b=float(r["l_b"]), J=float(r["objective"])) for r in E["kept"]]
LS = [0.28, 0.30, 0.32, 0.34, 0.36]
kept = tuple(X["L"])
best = min(rows, key=lambda r: r["J"])
assert (best["l_in"], best["l_ld"], best["l_b"]) == kept, (best, kept)

fig = plt.figure(figsize=(15.5, 6.2))
ax = fig.add_axes([0.06, 0.13, 0.38, 0.78])
for key, col, lab in (("l_in", BLUE, "pair $L_{in}$"), ("l_ld", GREEN, "load $L_{ld}$"), ("l_b", PURPLE, "bias $L_b$")):
    ys = [min([r["J"] for r in rows if abs(r[key] - L) < 1e-9] or [float("nan")]) for L in LS]
    ax.plot(LS, ys, "o-", color=col, lw=2, ms=7, label=lab)
    for L, yv in zip(LS, ys):
        if yv > 2.6:
            ax.annotate("%.2f" % yv, (L, 2.6), xytext=(0, -14), textcoords="offset points", ha="center",
                        fontsize=FS_T, color=col, arrowprops=dict(arrowstyle="-|>", color=col, lw=1))
ax.axhline(2.0, color=GREY, lw=1, ls="--")
ax.text(0.281, 2.02, "f003 = 2.00", color=GREY, fontsize=FS_T, va="bottom")
ax.axhline(best["J"], color=RED, lw=1, ls=":")
ax.text(0.359, best["J"] - 0.02, "kept %.4f" % best["J"], color=RED, fontsize=FS_T, va="top", ha="right")
ax.set_ylim(1.4, 2.65)
ax.set_xticks(LS)
ax.set_xlabel("channel length of the class (µm)", fontsize=FS_S)
ax.set_ylabel("best objective J (others free)", fontsize=FS_S)
ax.tick_params(labelsize=FS_T)
ax.legend(fontsize=FS_T, frameon=False, loc="upper right")

ax2 = fig.add_axes([0.55, 0.13, 0.40, 0.78])
best_lb = set()
for i, li in enumerate(LS):
    for j, ll in enumerate(LS):
        sub = [r for r in rows if abs(r["l_in"] - li) < 1e-9 and abs(r["l_ld"] - ll) < 1e-9]
        if not sub:
            ax2.add_patch(Rectangle((j, i), 1, 1, facecolor=FILL_GREY, edgecolor="white", lw=1.5))
            ax2.text(j + 0.5, i + 0.5, "infeasible", ha="center", va="center", fontsize=FS_T - 1, color=GREY)
            continue
        b = min(sub, key=lambda r: r["J"])
        v = b["J"]
        fc = plt.cm.Blues(0.65 * (1 - max(0.0, min(1.0, (v - 1.5) / 1.5))) + 0.05)
        ax2.add_patch(Rectangle((j, i), 1, 1, facecolor=fc, edgecolor="white", lw=1.5))
        ax2.text(j + 0.5, i + 0.5, "%.3f" % v if v < 10 else "%.1f" % v, ha="center", va="center", fontsize=FS_S,
                 color="white" if v < 1.75 else INK)
        best_lb.add(b["l_b"])
ki, kj = LS.index(kept[0]), LS.index(kept[1])
ax2.add_patch(Rectangle((kj, ki), 1, 1, facecolor="none", edgecolor=RED, lw=2.6))
ax2.set_xlim(0, 5)
ax2.set_ylim(5, 0)
ax2.set_xticks([k + 0.5 for k in range(5)])
ax2.set_xticklabels(["%.2f" % L for L in LS], fontsize=FS_T)
ax2.set_yticks([k + 0.5 for k in range(5)])
ax2.set_yticklabels(["%.2f" % L for L in LS], fontsize=FS_T)
ax2.set_xlabel("load $L_{ld}$ (µm)", fontsize=FS_S)
ax2.set_ylabel("pair $L_{in}$ (µm)", fontsize=FS_S)
ax2.tick_params(length=0)
for s in ax2.spines.values():
    s.set_visible(False)
lb_txt = ("best $L_b$ = %.2f µm in every cell" % best_lb.pop()) if len(best_lb) == 1 else "best over $L_b$"
ax2.set_title("best J over $L_b$ (%s);  %d of 125 length choices feasible" % (lb_txt, E["n_kept_feasible"]), fontsize=FS_S)
save_fig(fig, "comparator_gp_07_lengths")
