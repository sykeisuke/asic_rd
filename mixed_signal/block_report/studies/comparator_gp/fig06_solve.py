"""fig06_solve -- how the GP was solved (comparator_gp/step4_solve.py, step5_verify.py, generated
gp_comparator.py solve()). Top: the flow, with the counts of the record. Bottom left: the calibration of
the delay / fall expressions on the 14 earlier ngspice designs (data/calibration.json). Bottom right:
the SPICE loop, GP model at the optimum vs ngspice at the whole-finger pick (data/loops.json).
Record: runs/comparator-gp/20261117T000531Z."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

from style import (BLUE, FILL_BLUE, FILL_GREEN, FILL_GREY, FILL_ORANGE, FS, FS_S, FS_T, GREEN, GREY, INK,  # noqa: E402
                   ORANGE, RED, save_fig)

C = json.load(open(os.path.join("data", "calibration.json")))
Lp = json.load(open(os.path.join("data", "loops.json")))
R = json.load(open(os.path.join("data", "records.json")))
Pb = json.load(open(os.path.join("data", "problem.json")))
M = R["metrics_main"]
loops, kept = Lp["loops"], Lp["best_loop"]

fig = plt.figure(figsize=(16.5, 9.4))
top = fig.add_axes([0.0, 0.62, 1.0, 0.38])
top.set_xlim(0, 100)
top.set_ylim(0, 30)
top.axis("off")


def box(x, y, w, h, title, body, fc, ec=INK):
    top.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=0.8", fc=fc, ec=ec, lw=1.4))
    top.text(x + w / 2, y + h - 1.2, title, ha="center", va="top", fontsize=FS, color=ec)
    top.text(x + w / 2, y + h - 5.2, body, ha="center", va="top", fontsize=FS_T + 0.5, color=INK, linespacing=1.35)


def arrow(a, b, col=INK, rad=0.0):
    top.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=16, color=col, lw=1.5,
                                  connectionstyle="arc3,rad=%g" % rad))


box(0.8, 12, 17, 15, "1  emit + check", "CVXPY program, %d lines\nis_dgp(): %d checks,\n%d violations\n"
    "(objective + 30 constraints\nx 125 length choices)" % (Pb["lines"], M["dgp_checks"], M["dgp_violations"]),
    FILL_GREY)
box(21.5, 12, 19.5, 15, "2  sequential GP, each L", "condense posynomials at the last point\n"
    "solve: CLARABEL (SCS fallback)\nband δ %s\nstop at ΔJ < 1e-5;  kept: %d condensations"
    % (" → ".join("%g" % d for d in Pb["deltas"]), loops[kept - 1]["condensations"]), FILL_BLUE, BLUE)
box(44.5, 12, 17, 15, "3  best of 125", "%d of %d L choices feasible\n(last loop)\nround to whole fingers\n"
    "(floor / ceil, 2 bias modes)\nscore with the table model" % (M["gp_feasible_length_choices"],
                                                                  M["gp_length_choices"]), FILL_GREEN, GREEN)
box(65, 12, 15.5, 15, "4  ngspice", "tb_sel_dc, tb_sel 4.5 / 40.5 LSB,\ntb_nz at the pick\n"
    "delay, fall, noise,\ngm/Id at the trip", FILL_ORANGE, ORANGE)
box(84, 12, 15.2, 15, "5  keep", "best passing pick\nof %d loops: loop %d\n\nsteps 2-3, one pass\n(last loop): %.1f s"
    % (M["spice_loops"], kept, M["step4_seconds"]), FILL_GREY)
arrow((18.4, 19.5), (21.2, 19.5))
arrow((41.4, 19.5), (44.2, 19.5))
arrow((61.8, 19.5), (64.7, 19.5))
arrow((80.8, 19.5), (83.7, 19.5))
arrow((72.7, 11.6), (31.2, 11.6), ORANGE, rad=-0.15)
top.text(52, 3.5, "rescale delay / fall coefficients by ngspice / model at the pick, re-solve (≤ 4 loops)",
         ha="center", va="center", fontsize=FS_S, color=ORANGE)

# ---- calibration on the 14 earlier designs
for k, (key, lab, col, kk) in enumerate((("d_ratio", "delay", BLUE, "kd"), ("f_ratio", "fall", GREEN, "kf"))):
    ax = fig.add_axes([0.05 + 0.20 * k, 0.08, 0.15, 0.42])
    v = [p[key] for p in C["points"]]
    ax.plot(range(len(v)), v, "o", color=col, ms=6)
    ax.axhline(C[kk], color=RED, lw=1.5)
    ax.text(len(v) - 0.5, C[kk], "scale %.3f (max)" % C[kk], color=RED, fontsize=FS_T, ha="right", va="bottom")
    ax.set_xticks(range(len(v)))
    ax.set_xticklabels([p["tag"][1:] for p in C["points"]], fontsize=FS_T - 2, rotation=90)
    ax.tick_params(labelsize=FS_T)
    ax.set_title("%s: ngspice / model" % lab, fontsize=FS_S)
    ax.set_xlabel("earlier design f0...", fontsize=FS_T)
    lo, hi = min(v), max(v)
    ax.set_ylim(lo - 0.15 * (hi - lo), hi + 0.25 * (hi - lo))
fig.text(0.05, 0.585, "calibration: 14 earlier ngspice designs (largest ratio → never optimistic on them)",
         fontsize=FS_S, color=GREY)

# ---- the SPICE loop
ax = fig.add_axes([0.50, 0.10, 0.23, 0.40])
x = [lp["loop"] for lp in loops]
ax.plot(x, [lp["gp_delay_ns"] for lp in loops], "s--", color=BLUE, mfc="white", ms=8, label="delay, GP model")
ax.plot(x, [lp["spice_delay_ns"] for lp in loops], "s-", color=BLUE, ms=8, label="delay, ngspice")
ax.plot(x, [lp["gp_fall_ns"] for lp in loops], "o--", color=GREEN, mfc="white", ms=8, label="fall, GP model")
ax.plot(x, [lp["spice_fall_ns"] for lp in loops], "o-", color=GREEN, ms=8, label="fall, ngspice")
ax.axhline(Pb["spec"]["delay_max"] * 1e9, color=RED, lw=1.2)
ax.axhline(Pb["spec"]["fall_max"] * 1e9, color=RED, lw=1.2, ls=":")
ax.text(4.3, 12.5, "12.5 ns", color=RED, fontsize=FS_T, va="bottom", ha="right")
ax.text(4.3, 6.0, "6 ns", color=RED, fontsize=FS_T, va="bottom", ha="right")
ax.axvspan(kept - 0.3, kept + 0.3, color=FILL_ORANGE, zorder=0)
ax.set_xticks(x)
ax.set_xlim(0.6, 4.4)
ax.set_ylim(4.5, 13.5)
ax.set_xlabel("SPICE loop", fontsize=FS_S)
ax.set_ylabel("ns", fontsize=FS_S)
ax.tick_params(labelsize=FS_T)
ax.legend(fontsize=FS_T - 1, frameon=False, loc="center", bbox_to_anchor=(0.5, 0.36), ncol=2)
ax.text(kept, 13.3, "kept", ha="center", va="top", fontsize=FS_T, color=ORANGE)

tx = fig.add_axes([0.75, 0.08, 0.25, 0.44])
tx.axis("off")
H = ("loop", "scale d / f", "pick", "table P / A")
xs = (0.0, 0.13, 0.43, 0.70)
for xx, h in zip(xs, H):
    tx.text(xx, 0.97, h, fontsize=FS_T, color=GREY, va="top")
for i, lp in enumerate(loops):
    yy = 0.85 - i * 0.14
    col = ORANGE if lp["loop"] == kept else INK
    vals = ("%d" % lp["loop"], "%.3f / %.3f" % (lp["kd_scale"], lp["kf_scale"]),
            "L %.2f, %d / %d f" % (lp["l_in"], lp["nf_tail"], lp["nf_st"]),
            "%.1f µW / %.2f µm²" % (lp["table_power_uw"], lp["table_area_um2"]))
    for xx, v in zip(xs, vals):
        tx.text(xx, yy, v, fontsize=FS_T, color=col, va="top")
tx.text(0.0, 0.26, "pick: pair L (µm), tail / starve fingers\nbinding speed limit: loop 1 delay, loops 2-4 fall",
        fontsize=FS_T, color=GREY, va="top")
save_fig(fig, "comparator_gp_06_solve")
