"""fig02_waveform -- vrlo_ref, typical: start-up, the S1 charge before TR, the end-of-ramp dump.

Data: data/wave.csv, data/wave_events.json (extract.py) from ramp_simple's `nom` case of
runs/ramp-simple/20261118T211331Z: the real vrlo_ref under the 73-unit ramp on an ideal
0.5452 uA, four full-scale cells' S1 charge injected at TCONN, typical 27 C 3.3 V.
"""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS_S, FS_T, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
w = np.loadtxt(os.path.join(D, "wave.csv"), delimiter=",", skiprows=1)
ev = json.load(open(os.path.join(D, "wave_events.json")))
rec = json.load(open(os.path.join(D, "record.json")))
t, vr, vl = w[:, 0], w[:, 1], w[:, 2]
us = 1e6
LSB = rec["lsb_alloc_mv"] / 1e3
vtar = 7 / 55 * ev["vdd"]

fig, ax = plt.subplots(1, 3, figsize=(16, 4.6), gridspec_kw=dict(wspace=0.32))

# (a) start-up from a cold supply
a = ax[0]
m = t <= ev["tconn"] - 20e-9
a.plot(t[m] * us, vl[m], color=ORANGE, lw=1.8, label="$V_{RLO}$")
a.plot(t[m] * us, vr[m], color=BLUE, lw=1.2, ls="--", label="$V_{RAMP}$ (reset)")
a.axhline(vtar, color=GREY, lw=0.8, ls=":")
a.text(0.1, vtar + 0.03, "7/55 $AV_{DD}$ = %.3f V" % vtar, color=GREY, fontsize=FS_T)
a.axvline(ev["vrlo_start_us"], color=INK, lw=0.8, ls=":")
a.text(ev["vrlo_start_us"] - 0.08, 0.12, "within 0.05 LSB\nat %.2f µs" % ev["vrlo_start_us"],
       ha="right", fontsize=FS_T)
a.set_xlabel("time (µs)")
a.set_ylabel("V")
a.set_ylim(0, 0.6)
a.legend(loc="lower right", fontsize=FS_T, frameon=False)
a.set_title("(a) start-up, $AV_{DD}$ 0 → 3.3 V in 100 ns", fontsize=FS_S, loc="left")

# (b) the four cells' S1 charge at TCONN, decayed through X_RST before TR
b = ax[1]
t0, t1 = ev["tconn"] - 30e-9, ev["tr"] + 60e-9
m = (t >= t0) & (t <= t1)
vr0 = np.interp(ev["tconn"] - 2e-9, t, vr)
vl0 = np.interp(ev["tconn"] - 2e-9, t, vl)
tn = (t[m] - ev["tconn"]) * 1e9
b.plot(tn, 1e3 * (vr[m] - vr0), color=BLUE, lw=1.6, label="Δ$V_{RAMP}$")
b.plot(tn, 1e3 * (vl[m] - vl0), color=ORANGE, lw=1.6, label="Δ$V_{RLO}$")
trn = (ev["tr"] - ev["tconn"]) * 1e9
b.axvline(trn, color=INK, lw=0.8, ls=":")
b.text(trn + 4, 29, "TR", ha="left", fontsize=FS_T)
b.set_xlabel("time after the S1 connection (ns)")
b.set_ylabel("mV")
b.legend(loc="center right", fontsize=FS_T, frameon=False)
b.set_title("(b) S1 charge of 4 full-scale cells, TR = +300 ns", fontsize=FS_S, loc="left")
ins = b.inset_axes([0.45, 0.45, 0.3, 0.3])
mi = (t >= ev["tr"] - 120e-9) & (t <= ev["tr"])
ins.plot((t[mi] - ev["tconn"]) * 1e9, 1e3 * (vr[mi] - vr0), color=BLUE, lw=1.2)
ins.plot((t[mi] - ev["tconn"]) * 1e9, 1e3 * (vl[mi] - vl0), color=ORANGE, lw=1.2)
ins.axhspan(-0.05 * LSB * 1e3, 0.05 * LSB * 1e3, color="#E7F4EC", zorder=0)
ins.set_ylim(-0.5, 0.5)
ins.tick_params(labelsize=FS_T - 2)
ins.set_title("±0.05 LSB band", fontsize=FS_T - 1)

# (c) the end-of-ramp dump into vrlo_ref and the recovery
c = ax[2]
t0 = ev["trst2"] - 100e-9
m = t >= t0
tc = (t[m] - ev["trst2"]) * 1e9
c.plot(tc, vr[m], color=BLUE, lw=1.2, ls="--", label="$V_{RAMP}$")
c.plot(tc, vl[m], color=ORANGE, lw=1.8, label="$V_{RLO}$")
c.annotate("peak %.3f V" % ev["vrlo_peak_v"], xy=(tc[np.argmax(vl[m])], ev["vrlo_peak_v"]),
           xytext=(250, 1.6), fontsize=FS_T, arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
c.axhline(vtar, color=GREY, lw=0.8, ls=":")
c.set_xlabel("time after $rst$ rises (ns)")
c.set_ylabel("V")
c.legend(loc="upper right", fontsize=FS_T, frameon=False)
c.set_title("(c) reset after count 259: 4.06 pF from %.2f V" % np.interp(ev["trst2"] - 2e-9, t, vr),
            fontsize=FS_S, loc="left")
save_fig(fig, "vrlo_ref_02_waveform")
