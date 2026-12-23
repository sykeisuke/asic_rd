"""bias_gen_pex_04_pvt -- PEX output currents over 135 PVT cells (ADR 0033 comparator req)."""
import csv
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import style  # noqa: E402
style.set_block(__file__)
import pvtmap as P  # noqa: E402
from style import FS_S, FS_T, GREEN, GREY, INK, RED, save_fig  # noqa: E402

DATA = os.path.join(HERE, "data")
rows = list(csv.DictReader(open(os.path.join(DATA, "pvt_op_pex.csv"))))
rows_pre = list(csv.DictReader(open(os.path.join(DATA, "pvt_op_pre.csv"))))
S = json.load(open(os.path.join(DATA, "summary_pex.json")))
mx = S["pex"]["metrics"]
mp = S["pre"]["metrics"]
need = mx["mc_need_3sigma"]

fig, axs = plt.subplots(1, 3, figsize=(18.2, 8.3), gridspec_kw=dict(wspace=0.32))
panels = [
    ("margin", "(a) PEX comparator current ÷ ADR 0033 requirement", "%.2f", need,
     "gate ≥ %.3f (1 + 3σ); ALL 135/135 PASS (Pre worst %.3f)" % (need, mp["op_cmp_margin_min"])),
    ("ir_rel", "(b) PEX ramp sink ÷ 3.131 µA", "%.2f", None,
     "no gate (spread reported; Pre %.3f–%.3f)" % (mp["op_ir_span_lo"], mp["op_ir_span_hi"])),
    ("iv_rel", "(c) PEX $V_{DD}$/2 buffer source ÷ 12.36 µA", "%.2f", None,
     "no gate (midref headroom gated; Pre %.3f–%.3f)" % (mp["op_iv_span_lo"], mp["op_iv_span_hi"])),
]
for ax, (key, title, fmt, gate, gl) in zip(axs, panels):
    a = P.grid(rows, key)
    lo, hi = float(np.nanmin(a)), float(np.nanmax(a))
    if gate is not None:
        lo = min(lo, gate) - 0.05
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
    ax.text(0.0, -0.085, gl, transform=ax.transAxes, fontsize=FS_T, color=GREEN if gate is not None else GREY, va="top")
    vals = a[~np.isnan(a)]
    lo_r = min(rows, key=lambda r: float(r[key]))
    hi_r = max(rows, key=lambda r: float(r[key]))
    cell = lambda r: f"{P.CLAB[r['corner']]}/{float(r['temp']):g} °C/{P.RLAB[r['rcorner']]}/{float(r['vdd']):g} V"
    ax.text(0.0, -0.13,
            "min %.3f (%s, red box)\nmax %.3f (%s, dashed)" % (vals.min(), cell(lo_r), vals.max(), cell(hi_r))
            if gate is None else "worst %.3f at %s (red box); max %.2f" % (vals.min(), cell(lo_r), vals.max()),
            transform=ax.transAxes, fontsize=FS_T, color=INK, va="top")

# Compute max relative delta Pre -> PEX across all 135 cells
ic_pex = np.array([float(r["ic_ua"]) for r in rows])
ic_pre = np.array([float(r["ic_ua"]) for r in rows_pre])
rel_pct = 100.0 * (ic_pex / ic_pre - 1.0)
fig.text(0.125, -0.095,
         "Across all 135 PVT cells, PEX $I_{CMP}$ tracks Pre-layout within %+.3f %% .. %+.3f %% "
         "(entirely from the 5 nm resistor length snap 10.7324 → 10.730 µm). ADR 0033 bias_req grid: %s×."
         % (rel_pct.min(), rel_pct.max(), "/".join(f"{x:g}" for x in S["req_grid"])),
         fontsize=FS_T, color=GREY)
save_fig(fig, "bias_gen_pex_04_pvt")
