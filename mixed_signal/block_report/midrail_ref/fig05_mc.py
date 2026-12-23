"""midref_05_mc -- V_DD/2 offset and follower headroom under local mismatch, 200 draws each.

data/mc.csv <- midrail_ref/data/mc_typ.csv (typical / 27 C / 3.3 V) and the mchr phase's HR lines
(ff / 85 C / 3.6 V and ss / 0 C / 3.0 V, midrail_ref/work/verify/mchr_*/mc.log), all
runs/midrail-ref/20261217T013936Z; .options seed per draw, reproduced by a second run.
The divider (ppolyf_u_3k) has no local-mismatch term in the PDK model.
"""
import json
import os

import matplotlib.pyplot as plt
import numpy as np

import style
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "data", "summary.json")))
m = S["metrics"]
a = np.loadtxt(os.path.join(HERE, "data", "mc.csv"), delimiter=",", skiprows=1)
e_t, e_f, e_s, h_f, h_s = a.T
assert abs(np.std(e_t, ddof=1) - m["mc_sigma_out_mv"]) < 1e-3

fig, axs = plt.subplots(1, 3, figsize=(17, 5.4), gridspec_kw=dict(wspace=0.28))
ax = axs[0]
bins = np.linspace(-22, 14, 37)
ax.hist(e_t, bins=bins, color=ORANGE, edgecolor="white", lw=0.6)
mu, sg = np.mean(e_t), np.std(e_t, ddof=1)
for k in (-3, 3):
    ax.axvline(mu + k * sg, color=GREY, lw=1.4, ls="--")
ax.axvline(mu, color=INK, lw=1.2)
ax.set_title("(a) typical: σ %.2f mV, μ %+.2f mV" % (sg, mu), fontsize=FS_S, loc="left")
# inside the -3 sigma line, above the low-count bars (x in data, y in axes units)
ax.text(mu - 3 * sg + 0.6, 0.97, "|μ| + 3σ\n= %.1f mV\nbound 50 mV" % (abs(mu) + 3 * sg),
        transform=ax.get_xaxis_transform(), ha="left", va="top", fontsize=FS_T)
ax.set_xlabel("$V_{REF}$ − $V_{DD}$/2 [mV]", fontsize=FS_S)
ax.set_ylabel("count (200 draws)", fontsize=FS_S)

ax = axs[1]
ax.hist(e_f, bins=bins, color=RED, alpha=0.6, edgecolor="white", lw=0.6,
        label="ff/85 °C/3.6 V  σ %.2f, μ %+.2f" % (np.std(e_f, ddof=1), np.mean(e_f)))
ax.hist(e_s, bins=bins, color=BLUE, alpha=0.6, edgecolor="white", lw=0.6,
        label="ss/0 °C/3.0 V  σ %.2f, μ %+.2f" % (np.std(e_s, ddof=1), np.mean(e_s)))
ax.legend(fontsize=FS_T, frameon=False, loc="upper left")
ax.set_title("(b) ends of the follower window: |μ| + 3σ %.1f / %.1f mV" % (abs(np.mean(e_f)) + 3 * np.std(e_f, ddof=1), abs(np.mean(e_s)) + 3 * np.std(e_s, ddof=1)), fontsize=FS_S, loc="left")
ax.set_xlabel("$V_{REF}$ − $V_{DD}$/2 [mV]", fontsize=FS_S)

ax = axs[2]
hb = np.linspace(-100, 1000, 45)
ax.hist(h_f, bins=hb, color=RED, alpha=0.6, edgecolor="white", lw=0.6, label="ff/85 °C/3.6 V")
ax.hist(h_s, bins=hb, color=BLUE, alpha=0.6, edgecolor="white", lw=0.6, label="ss/0 °C/3.0 V")
ax.axvline(0, color=INK, lw=1.4)
nb = int(np.sum(h_f < 0))
# in the empty gap between the two clusters (data x, axes y)
ax.text(415, 0.35, "ff/85/3.6: %d of 200 < 0\nworst %+.0f mV\nnominal %+.0f mV\nss/0/3.0: worst %+.0f mV"
        % (nb, h_f.min(), S["mc_nom_hr_mv"]["ff"], h_s.min()), transform=ax.get_xaxis_transform(), ha="center",
        fontsize=FS_T)
ax.legend(fontsize=FS_T, frameon=False, loc="upper right")
ax.set_title("(c) follower headroom under mismatch (reported)", fontsize=FS_S, loc="left")
ax.set_xlabel("min(XM1, XM4) |$V_{DS}$| − |$V_{DSAT}$| [mV]", fontsize=FS_S)
for ax in axs:
    ax.grid(True, color="#E6E6E6", lw=0.6)
    ax.tick_params(labelsize=FS_T)
fig.text(0.125, -0.06, "The offset moves $V_{DD}$/2, the common level of every cell's plate and comparator input: a "
         "pedestal common to all four cells (calibrated), gated at |μ| + 3σ ≤ 50 mV. Divider ratio mismatch not modelled by the PDK.",
         fontsize=FS_T, color=INK)
save_fig(fig, "midref_05_mc")
