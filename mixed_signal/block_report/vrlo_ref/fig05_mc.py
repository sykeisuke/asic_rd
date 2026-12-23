"""fig05_mc -- vrlo_ref local mismatch, 200 draws at typical (ngspice, one process per draw,
.options seed per draw): V_RLO - 7/55 AVDD. Gate sigma <= 1 LSB (5.86 mV unit, R10).

Data: data/mc.csv, data/record.json (runs/vrlo-ref/20261118T211050Z). The divider strips
carry no local-mismatch model (ppolyf_u_3k: global variation only), so they are not in it.
"""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
mc = np.loadtxt(os.path.join(D, "mc.csv"), delimiter=",", skiprows=1)
R = json.load(open(os.path.join(D, "record.json")))
e = mc[:, 1]
L = R["lsb_alloc_mv"]
mu, sd = e.mean(), e.std(ddof=1)
nom = R["op_err_typ_mv"]

fig, ax = plt.subplots(figsize=(9.5, 4.6))
bins = np.arange(-16, 17, 1.0)
ax.hist(e, bins=bins, color=ORANGE, alpha=0.75, edgecolor="white", label="200 draws")
x = np.linspace(-18, 18, 400)
for s, col, ls, lab in ((sd, ORANGE, "-", "σ = %.2f mV = %.3f LSB" % (sd, sd / L)),
                        (L, GREEN, "--", "gate σ = 1 LSB = %.2f mV" % L)):
    ax.plot(x, len(e) * 1.0 * np.exp(-0.5 * ((x - mu) / s) ** 2) / (s * np.sqrt(2 * np.pi)), color=col,
            ls=ls, lw=1.6, label=lab)
ax.axvline(nom, color=INK, lw=1.0, ls=":")
ax.text(nom + 0.4, ax.get_ylim()[1] * 0.92, "mismatch-free\n+%.2f mV" % nom, fontsize=FS_T, va="top")
ax.set_xlabel("$V_{RLO}$ − 7/55 $AV_{DD}$ (mV), typical 27 °C 3.3 V")
ax.set_ylabel("draws per mV")
ax.set_xlim(-18, 18)
ax.legend(loc="upper left", fontsize=FS_T, frameon=False)
sec = ax.secondary_xaxis("top", functions=(lambda v: v / L, lambda v: v * L))
sec.set_xlabel("LSB (1.5 V / 256)", fontsize=FS_T)
sec.tick_params(labelsize=FS_T)
save_fig(fig, "vrlo_ref_05_mc")
