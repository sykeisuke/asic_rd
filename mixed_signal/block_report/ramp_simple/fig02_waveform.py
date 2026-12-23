"""fig02_waveform -- ramp_simple, typical: reset -> S1 charge -> release at TR -> ramp to count 259 -> reset.

Data: data/wave.csv, data/wave_case.json, data/residual_nom.csv (extract.py) from the `nom` case of
runs/ramp-simple/20261118T211331Z: ideal 0.5452 uA (ic_source's place), the real vrlo_ref, four
cells' S1 charge at TCONN, typical 27 C 3.3 V. Grid of ADR 0025: LSB 6.702 mV, 50 ns counts.
"""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
w = np.loadtxt(os.path.join(D, "wave.csv"), delimiter=",", skiprows=1)
C = json.load(open(os.path.join(D, "wave_case.json")))
R = json.load(open(os.path.join(D, "record.json")))
res = np.loadtxt(os.path.join(D, "residual_nom.csv"), delimiter=",", skiprows=1)
t, vr, vl, rst = w.T
LSB, T = R["size_lsb_mv"] * 1e-3, 50e-9
TR = C["tr"]
us = 1e6

fig = plt.figure(figsize=(16, 5.0))
gs = fig.add_gridspec(1, 3, width_ratios=[2.0, 1.0, 1.0], wspace=0.32)
a = fig.add_subplot(gs[0])
a.plot(t * us, vr, color=ORANGE, lw=1.8, label="$V_{RAMP}$")
a.plot(t * us, vl, color=GREY, lw=1.0, ls="--", label="$V_{RLO}$")
for v, s in ((0.5, "window 0.5 V"), (2.0, "window 2.0 V")):
    a.axhline(v, color=BLUE, lw=0.8, ls=":")
    a.text(0.2, v + 0.03, s, color=BLUE, fontsize=FS_T)
for k, s in ((0, "TR, count 0"), (255, "255: %.3f V" % R["nom_vr_255_v"]), (259, "259")):
    tk = TR + k * T
    a.plot([tk * us], [np.interp(tk, t, vr)], "o", color=INK, ms=4)
    dx, dy, ha = {0: (0.3, -0.12, "left"), 255: (-0.3, 0.05, "right"), 259: (0.3, 0.0, "left")}[k]
    a.text(tk * us + dx, np.interp(tk, t, vr) + dy, s, fontsize=FS_T, ha=ha)
a.annotate("S1 of 4 cells", xy=(C["tconn"] * us, np.interp(C["tconn"] + 5e-9, t, vr)), xytext=(0.6, 0.9),
           fontsize=FS_T, arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
a.set_xlabel("time (µs)")
a.set_ylabel("V")
a.set_ylim(0, 2.45)
a.legend(loc="center right", fontsize=FS_T, frameon=False, bbox_to_anchor=(1.0, 0.3))
sec = a.secondary_xaxis("top", functions=(lambda x: (x / us - TR) / T, lambda k: (TR + k * T) * us))
sec.set_xticks([0, 50, 100, 150, 200, 255])
sec.set_xlabel("count", fontsize=FS_T)
sec.tick_params(labelsize=FS_T)

# (b) the release: vramp - vrlo in LSB around TR
b = fig.add_subplot(gs[1])
m = (t >= TR - 150e-9) & (t <= TR + 4 * T)
vl0 = np.interp(TR - 0.5e-9, t, vl)
b.plot((t[m] - TR) * 1e9, (vr[m] - vl0) / LSB, color=ORANGE, lw=1.8)
kk = np.arange(0, 5)
b.plot(kk * 50, kk * 1.0 + R["nom_offset_lsb"], color=GREY, lw=0.8, ls="--")
b.axhline(R["nom_drop_tr_lsb"], color=RED, lw=0.6, ls=":")
b.text(-145, R["nom_drop_tr_lsb"] + 0.15, "drop at TR %.3f LSB\n(gate ≤ 0.5)" % R["nom_drop_tr_lsb"],
       fontsize=FS_T, color=RED)
b.set_xlabel("time from TR (ns)")
b.set_ylabel("$V_{RAMP}$ − $V_{RLO}$ (LSB)")
b.set_xticks([-100, 0, 100, 200])

# (c) residual from the best-fit line, at the count boundaries
c = fig.add_subplot(gs[2])
k, rl = res[:, 0], res[:, 2]
c.plot(k, 1e3 * rl, color=ORANGE, lw=1.4, marker=".", ms=2)
c.axvspan(R["size_k_lo"], 255, color="#F2F2F2", zorder=0)
c.set_ylim(-1.0, 2.0)
c.text(133, 1.75, "conversion window", ha="center", fontsize=FS_T, color=GREY)
c.set_xlabel("count")
c.set_ylabel("residual from the line (mLSB)")
c.text(133, 1.2, "INL end-point %.4f LSB\n(gate ≤ 0.2 LSB)" % R["nom_inl_end_lsb"],
       fontsize=FS_T, ha="center")
c.text(14, -0.85, "count 0: %+.0f mLSB (start, in the pre-roll)" % (1e3 * rl[0]), fontsize=FS_T - 1,
       color=GREY)
save_fig(fig, "ramp_simple_02_waveform")
