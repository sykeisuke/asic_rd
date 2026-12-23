"""fig03_waveform -- one decision of the pre-layout comparator_d on the comparator-pex bench
(54.52 fF MIM, ADR 0025 ramp, 40.5 LSB, typical 27 C 3.3 V, dout 10 fF) at the macro's
3.25 uA and at the ideal 1.931 uA. t = 0 where the plate (inp) crosses the static trip.
Data: data/wave_pre_{tt,tti}_40p5.npz (extract.py, runs/comparator-pex/20261217T050211Z)."""
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, save_fig  # noqa: E402

W = {k: np.load(os.path.join("data", "wave_pre_%s_40p5.npz" % k)) for k in ("tt", "tti")}
LAB = dict(tt="3.25 µA (macro)", tti="1.931 µA (ideal)")
LS = dict(tt="-", tti="--")

fig, (a0, a1) = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True,
                             gridspec_kw=dict(height_ratios=[1, 1.7], hspace=0.08))
for k, w in W.items():
    a0.plot(w["t_ns"], w["plate_mv"], color=BLUE, lw=1.8, ls=LS[k], label="inp, " + LAB[k])
    a0.axhline(float(w["vtrip_mv"]), color=GREY, lw=0.8, ls=LS[k])
a0.axhline(0, color=ORANGE, lw=1.2)
a0.text(-58, 0.3, "inn = $V_{REF}$", color=ORANGE, fontsize=FS_S, va="bottom")
a0.text(-58, float(W["tt"]["vtrip_mv"]) - 0.3, "static trip, 3.25 µA", color=GREY, fontsize=FS_T, va="top")
a0.set_ylabel("inp − $V_{REF}$ (mV)")
a0.set_ylim(-9, 6)
a0.legend(fontsize=FS_T, frameon=False, loc="lower right")

for k, w in W.items():
    a1.plot(w["t_ns"], w["outa"], color=ORANGE, lw=1.6, ls=LS[k])
    a1.plot(w["t_ns"], w["dout"], color=GREEN, lw=1.8, ls=LS[k])
    d = float(w["delay_ns"])
    for ax in (a0, a1):
        ax.axvline(d, color=GREEN, lw=0.7, ls=":")
    y = 1.65 if k == "tt" else 2.6
    a1.annotate("", xy=(d, y), xytext=(0, y),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=1.1, shrinkA=0, shrinkB=0))
    a1.text(12, y, "%.2f ns at %s" % (d, LAB[k]), ha="left", va="center", fontsize=FS_S)
w = W["tt"]
a1.text(-58, np.interp(-58, w["t_ns"], w["outa"]) + 0.08, "outa", color=ORANGE, fontsize=FS_S, va="bottom")
a1.text(-58, np.interp(-58, w["t_ns"], w["dout"]) - 0.1, "dout", color=GREEN, fontsize=FS_S, va="top")
for ax in (a0, a1):
    ax.axvline(0, color=INK, lw=0.7)
a1.plot([], [], color=GREY, ls="-", label=LAB["tt"])
a1.plot([], [], color=GREY, ls="--", label=LAB["tti"])
a1.legend(fontsize=FS_T, frameon=False, loc="center left", bbox_to_anchor=(0.0, 0.42))
a1.set_ylabel("V")
a1.set_xlabel("time from the static-trip crossing of inp (ns)")
a1.set_ylim(-0.15, 3.5)
a1.set_xlim(-60, 50)
save_fig(fig, "comparator_03_waveform")
