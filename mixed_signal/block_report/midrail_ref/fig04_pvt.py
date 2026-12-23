"""midref_04_pvt -- 45 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V) + typical / 27 C at
0.69x and 1.77x the bias current (the old bias_gen's PVT span, bench.py; bias_gen's own span
is 0.66-1.38x of 12.36 uA): follower headroom, V_DD/2 error, return after the S0' kick.

data/pvt_op.csv <- the op phase's OP lines (midrail_ref/work/verify/op_*/op.log),
data/pvt_kick.csv <- midrail_ref/data/verify_kick.json; both runs/midrail-ref/20261217T013936Z.
The bias-span kick runs are at 3.3 V only (verify.py); the op ones at 3.0 / 3.3 / 3.6 V.
"""
import csv
import os

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

import style
style.set_block(__file__)
from style import FS_S, FS_T, GREY, INK, RED, save_fig  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
op = list(csv.DictReader(open(os.path.join(HERE, "data", "pvt_op.csv"))))
kk = list(csv.DictReader(open(os.path.join(HERE, "data", "pvt_kick.csv"))))
CORN = ("typical", "ff", "ss", "sf", "fs")
ROWS = [(c, "1") for c in CORN] + [("typical", "0.69"), ("typical", "1.77")]
RLAB = ["tt", "ff", "ss", "sf", "fs", "tt, 0.69× $I_B$", "tt, 1.77× $I_B$"]
TEMPS, VDDS = ("0", "27", "85"), ("3", "3.3", "3.6")
BLUES = LinearSegmentedColormap.from_list("b", ["#F2F7FC", "#9CC3E6", "#2F6EA8", "#0B3C6B"])


def grid(rows, f):
    a = np.full((7, 9), np.nan)
    for r in rows:
        key = (r["corner"], r["bias"])
        if key not in ROWS:
            continue
        a[ROWS.index(key), TEMPS.index(r["temp"]) * 3 + VDDS.index(r["vdd"])] = f(r)
    return a


def draw(ax, a, fmt, lo, hi, cmap, bad, mark):
    im = ax.imshow(a, cmap=cmap, vmin=lo, vmax=hi, aspect="auto")
    for i in range(7):
        for j in range(9):
            v = a[i, j]
            if np.isnan(v):
                ax.text(j, i, "–", ha="center", va="center", fontsize=FS_T - 2, color=GREY)
                continue
            light = (v - lo) / (hi - lo) > 0.55
            ax.text(j, i, fmt % v, ha="center", va="center", fontsize=FS_T - 1.5,
                    color=RED if bad(v) else ("white" if light else INK))
    ax.axhline(4.5, color="white", lw=4)
    for k in (3, 6):
        ax.axvline(k - 0.5, color="white", lw=2.5)
    ax.set_xticks(range(9))
    ax.set_xticklabels(["%.1f" % float(v) for _ in TEMPS for v in VDDS], fontsize=FS_T - 1)
    ax.set_yticks(range(7))
    ax.set_yticklabels(RLAB, fontsize=FS_T - 1)
    for k, t in enumerate(TEMPS):
        ax.text(3 * k + 1, -0.75, "%s °C" % t, ha="center", va="bottom", fontsize=FS_T)
    ax.set_xlabel("$V_{DD}$ [V]", fontsize=FS_T)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    i, j = mark
    ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, ec=RED, lw=2.2))
    return im


def name(i, j):
    return f"{RLAB[i].replace('$I_B$', 'I_B')}/{TEMPS[j // 3]} °C/{float(VDDS[j % 3]):.1f} V"


fig, axs = plt.subplots(1, 3, figsize=(18, 5.6), gridspec_kw=dict(wspace=0.36))
# (a) follower headroom
a = grid(op, lambda r: float(r["hr_f_mv"]))
ij = np.unravel_index(np.nanargmin(a), a.shape)
im = draw(axs[0], a, "%.0f", min(0, np.nanmin(a)), np.nanmax(a), BLUES, lambda v: v < 0, ij)
axs[0].set_title("(a) follower headroom XM1 / XM4 [mV], gate ≥ 0", fontsize=FS_S, loc="left", pad=24)
cb = fig.colorbar(im, ax=axs[0], fraction=0.05, pad=0.03)
cb.ax.tick_params(labelsize=FS_T - 1)
axs[0].text(0, -0.14, "worst %+.0f mV at %s (red box)" % (np.nanmin(a), name(*ij)), transform=axs[0].transAxes,
            fontsize=FS_T, va="top")
# (b) V_DD/2 error
a = grid(op, lambda r: float(r["err_mv"]))
ij = np.unravel_index(np.nanargmax(np.abs(a)), a.shape)
lim = 10
im = draw(axs[1], a, "%.1f", -lim, lim, plt.get_cmap("RdBu_r"), lambda v: abs(v) > 50, ij)
axs[1].set_title("(b) $V_{REF}$ − $V_{DD}$/2 [mV], bound |error| ≤ 50 mV", fontsize=FS_S, loc="left", pad=24)
cb = fig.colorbar(im, ax=axs[1], fraction=0.05, pad=0.03)
cb.ax.tick_params(labelsize=FS_T - 1)
axs[1].text(0, -0.14, "worst %+.2f mV at %s (red box)" % (a[ij], name(*ij)), transform=axs[1].transAxes,
            fontsize=FS_T, va="top")
# (c) kick: slower of the two charge directions
kmax = {}
for r in kk:
    k = (r["corner"], r["temp"], r["vdd"], r["bias"])
    kmax[k] = max(kmax.get(k, 0), float(r["ts_ns"]))
kr = [dict(corner=k[0], temp=k[1], vdd=k[2], bias=k[3], ts=v) for k, v in kmax.items()]
assert len(kr) == 47
a = grid(kr, lambda r: r["ts"])
ij = np.unravel_index(np.nanargmax(a), a.shape)
im = draw(axs[2], a, "%.1f", np.nanmin(a), np.nanmax(a), BLUES, lambda v: v > 250, ij)
axs[2].set_title("(c) $S_0$′ kick: back within ½ LSB [ns], gate ≤ 250 ns", fontsize=FS_S, loc="left", pad=24)
cb = fig.colorbar(im, ax=axs[2], fraction=0.05, pad=0.03)
cb.ax.tick_params(labelsize=FS_T - 1)
axs[2].text(0, -0.14, "worst %.1f ns at %s (red box); slower of the two charge directions;\n"
            "bias span at 3.3 V only" % (np.nanmax(a), name(*ij)), transform=axs[2].transAxes, fontsize=FS_T, va="top")
fig.text(0.125, -0.13, "Ideal bias 12.36 µA (rows tt, 0.69× and 1.77× $I_B$: typical / 27 °C). In the macro bias_gen_s "
         "supplies 11.17 µA typical, 0.66–1.38× of 12.36 µA over its 135 cells. runs/midrail-ref/20261217T013936Z.",
         fontsize=FS_T, color=GREY)
save_fig(fig, "midref_04_pvt")
