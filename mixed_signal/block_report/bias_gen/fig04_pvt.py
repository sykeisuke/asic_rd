"""bias_gen_04_pvt -- output currents over 135 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V
x resistor typ/ss/ff, untrimmed).

data/pvt_op.csv <- bias_gen/data/verify_op.csv (op phase of runs/bias-gen/20261222T015024Z),
requirement per (corner, T, VDD) from comparator/data/bias_req.csv (the macro's 11-device
comparator, variant sw, drawn S/D geometry, 45 cells; all 135 cells above 1 + 3 sigma).
(a) comparator sink / (1.931 uA x the comparator's own requirement); gate 1 + 3 sigma
    (sigma = the MC's 4.74 %); (b) ramp sink / 3.1314 uA; (c) buffer source / 12.36 uA.
"""
import csv
import json
import os

import matplotlib.pyplot as plt
import numpy as np

import style
style.set_block(__file__)
import pvtmap as P  # noqa: E402
from style import FS_S, FS_T, GREY, INK, RED, save_fig  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "data", "pvt_op.csv"))))
S = json.load(open(os.path.join(HERE, "data", "summary.json")))
need = S["need_3sigma"]

fig, axs = plt.subplots(1, 3, figsize=(18, 8.2), gridspec_kw=dict(wspace=0.32))
panels = [("margin", "(a) comparator current ÷ requirement", 1.0, 1.9, "%.2f", need,
           "gate ≥ %.3f (1 + 3σ); red: below it at %d cells, below 1.0 at %d" % (need, S["n_below_need"], S["n_below_1"])),
          ("ir_rel", "(b) ramp sink ÷ 3.131 µA", 0.7, 1.7, "%.2f", None, "no gate (spread reported)"),
          ("iv_rel", "(c) $V_{DD}$/2 buffer source ÷ 12.36 µA", 0.6, 1.4, "%.2f", None, "no gate (headroom gated in midref)")]
for ax, (key, title, lo, hi, fmt, gate, gl) in zip(axs, panels):
    a = P.grid(rows, key)
    lo, hi = float(np.nanmin(a)), float(np.nanmax(a))
    if gate is not None:
        lo = min(lo, gate) - 0.05
    if gate is not None:
        ij = np.unravel_index(np.nanargmin(a), a.shape)
        im = P.draw(ax, a, fmt, lo, hi, worst_ij=ij, bad=lambda v: v < gate)
    else:
        ij_lo = np.unravel_index(np.nanargmin(a), a.shape)
        im = P.draw(ax, a, fmt, lo, hi, worst_ij=ij_lo)
        ij_hi = np.unravel_index(np.nanargmax(a), a.shape)
        ax.add_patch(plt.Rectangle((ij_hi[1] - 0.5, ij_hi[0] - 0.5), 1, 1, fill=False, ec=INK, lw=2.0, ls="--"))
    ax.set_title(title, fontsize=FS_S, loc="left", pad=26)
    cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03)
    cb.ax.tick_params(labelsize=FS_T - 1)
    if gate is not None:
        cb.ax.axhline(gate, color=RED, lw=2)
    ax.text(0.0, -0.085, gl, transform=ax.transAxes, fontsize=FS_T, color=GREY, va="top")
    vals = a[~np.isnan(a)]
    lo_r = min(rows, key=lambda r: float(r[key]))
    hi_r = max(rows, key=lambda r: float(r[key]))
    cell = lambda r: f"{P.CLAB[r['corner']]}/{float(r['temp']):g} °C/{P.RLAB[r['rcorner']]}/{float(r['vdd']):g} V"
    ax.text(0.0, -0.13, "min %.3f (%s, red box)\nmax %.3f (%s, dashed)" % (vals.min(), cell(lo_r), vals.max(), cell(hi_r))
            if gate is None else "worst %.3f at %s (red box)" % (vals.min(), cell(lo_r)),
            transform=ax.transAxes, fontsize=FS_T, color=INK, va="top")
save_fig(fig, "bias_gen_04_pvt")
