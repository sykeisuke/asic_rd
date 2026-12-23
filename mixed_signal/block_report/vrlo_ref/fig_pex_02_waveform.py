"""vrlo_ref_pex_02_waveform -- Pre-layout vs PEX overlay of typical cold-start, S1 kick & dump."""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
wp = np.loadtxt(os.path.join(D, "wave_pre.csv"), delimiter=",", skiprows=1)
wx = np.loadtxt(os.path.join(D, "wave_pex.csv"), delimiter=",", skiprows=1)
ep = S["wave_pre"]
ex = S["wave_pex"]

tp, vrp, vlp = wp[:, 0], wp[:, 1], wp[:, 2]
tx, vrx, vlx = wx[:, 0], wx[:, 1], wx[:, 2]
us = 1e6
LSB = S["lsb_alloc_mv"] / 1e3
vtar = 7 / 55 * ep["vdd"]

fig, ax = plt.subplots(1, 3, figsize=(17.0, 4.9), gridspec_kw=dict(wspace=0.30))

# (a) Start-up from cold supply
a = ax[0]
mp = tp <= ep["tconn"] - 20e-9
mx = tx <= ex["tconn"] - 20e-9
a.plot(tp[mp] * us, vlp[mp], color=GREY, lw=2.4, alpha=0.75, label="Pre $V_{RLO}$")
a.plot(tx[mx] * us, vlx[mx], color=ORANGE, lw=1.7, ls="-", label="PEX $V_{RLO}$")
a.plot(tx[mx] * us, vrx[mx], color=BLUE, lw=1.2, ls="--", label="PEX $V_{RAMP}$ (reset)")
a.axhline(vtar, color=GREY, lw=0.8, ls=":")
a.text(0.12, vtar + 0.03, "7/55 $AV_{DD}$ = %.3f V" % vtar, color=GREY, fontsize=FS_T - 0.5)
a.axvline(ex["vrlo_start_us"], color=INK, lw=0.8, ls=":")
a.text(ex["vrlo_start_us"] - 0.08, 0.14,
       "within 0.05 LSB:\nPre %.2f µs\nPEX %.2f µs" % (ep["vrlo_start_us"], ex["vrlo_start_us"]),
       ha="right", fontsize=FS_T - 0.5, color=INK)
a.set_xlabel("time [µs]", fontsize=FS_S)
a.set_ylabel("voltage [V]", fontsize=FS_S)
a.set_ylim(0, 0.60)
a.legend(loc="lower right", fontsize=FS_T - 0.5, frameon=False)
a.set_title("(a) cold start-up ($AV_{DD}$ 0 → 3.3 V in 100 ns)", fontsize=FS_S, loc="left")

# (b) S1 charge of 4 full-scale cells at TCONN
b = ax[1]
t0, t1 = ex["tconn"] - 30e-9, ex["tr"] + 60e-9
mp = (tp >= t0) & (tp <= t1)
mx = (tx >= t0) & (tx <= t1)
vrp0 = np.interp(ep["tconn"] - 2e-9, tp, vrp)
vlp0 = np.interp(ep["tconn"] - 2e-9, tp, vlp)
vrx0 = np.interp(ex["tconn"] - 2e-9, tx, vrx)
vlx0 = np.interp(ex["tconn"] - 2e-9, tx, vlx)
b.plot((tp[mp] - ep["tconn"]) * 1e9, 1e3 * (vrp[mp] - vrp0), color=GREY, lw=2.3, alpha=0.7, label="Pre Δ$V_{RAMP}$")
b.plot((tx[mx] - ex["tconn"]) * 1e9, 1e3 * (vrx[mx] - vrx0), color=BLUE, lw=1.6, label="PEX Δ$V_{RAMP}$")
b.plot((tx[mx] - ex["tconn"]) * 1e9, 1e3 * (vlx[mx] - vlx0), color=ORANGE, lw=1.6, label="PEX Δ$V_{RLO}$")
trn = (ex["tr"] - ex["tconn"]) * 1e9
b.axvline(trn, color=INK, lw=0.8, ls=":")
b.text(trn + 5, 29, "TR", ha="left", fontsize=FS_T)
b.set_xlabel("time after S1 connection [ns]", fontsize=FS_S)
b.set_ylabel("excursion [mV]", fontsize=FS_S)
b.legend(loc="center left", bbox_to_anchor=(0.38, 0.24), fontsize=FS_T - 0.8, frameon=False)
b.set_title("(b) 4-cell S1 kick (TR = +300 ns; Pre/PEX overlay)", fontsize=FS_S, loc="left")

ins = b.inset_axes([0.44, 0.44, 0.36, 0.36])
mip = (tp >= ep["tr"] - 120e-9) & (tp <= ep["tr"])
mix = (tx >= ex["tr"] - 120e-9) & (tx <= ex["tr"])
ins.plot((tp[mip] - ep["tconn"]) * 1e9, 1e3 * (vrp[mip] - vrp0), color=GREY, lw=2.0, alpha=0.75)
ins.plot((tx[mix] - ex["tconn"]) * 1e9, 1e3 * (vrx[mix] - vrx0), color=BLUE, lw=1.3)
ins.plot((tx[mix] - ex["tconn"]) * 1e9, 1e3 * (vlx[mix] - vlx0), color=ORANGE, lw=1.3)
ins.axhspan(-0.05 * LSB * 1e3, 0.05 * LSB * 1e3, color="#E7F4EC", zorder=0)
ins.set_ylim(-0.45, 0.45)
ins.tick_params(labelsize=FS_T - 2.5)
ins.set_title("±0.05 LSB band", fontsize=FS_T - 1.5)

# (c) End-of-ramp dump & recovery
c = ax[2]
t0 = ex["trst2"] - 100e-9
mp = tp >= t0
mx = tx >= t0
tcp = (tp[mp] - ep["trst2"]) * 1e9
tcx = (tx[mx] - ex["trst2"]) * 1e9
c.plot(tcp, vlp[mp], color=GREY, lw=2.4, alpha=0.75, label="Pre $V_{RLO}$")
c.plot(tcx, vlx[mx], color=ORANGE, lw=1.7, label="PEX $V_{RLO}$")
c.plot(tcx, vrx[mx], color=BLUE, lw=1.2, ls="--", label="PEX $V_{RAMP}$")
c.axhline(vtar, color=GREY, lw=0.8, ls=":")
c.annotate("peak %.3f V\n(Pre %.3f V)" % (ex["vrlo_peak_v"], ep["vrlo_peak_v"]),
           xy=(tcx[np.argmax(vlx[mx])], ex["vrlo_peak_v"]),
           xytext=(320, 1.55), fontsize=FS_T - 0.5,
           arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
c.text(1450, 0.62, "back to 0.05 LSB:\nPre %.0f ns\nPEX %.0f ns\n(gate 1000 ns)"
       % (ep["rec_0p05alloc_ns"], ex["rec_0p05alloc_ns"]),
       ha="right", va="bottom", fontsize=FS_T - 0.8, color=INK)
c.set_xlabel("time after $rst$ rises [ns]", fontsize=FS_S)
c.set_ylabel("voltage [V]", fontsize=FS_S)
c.legend(loc="upper right", fontsize=FS_T - 0.5, frameon=False)
c.set_title("(c) end-of-ramp dump (4.06 pF from %.2f V)" % ex["vramp_top_v"], fontsize=FS_S, loc="left")

fig.text(0.125, -0.04,
         "Typical 27 °C / 3.3 V under the 73-unit Ramp (ramp_simple nom bench): Pre and PEX waveforms overlay closely across start-up, "
         "S1 kick (residual %.4f mV PEX vs %.4f mV Pre at TR), and dump recovery."
         % (ex["s1_res_tr_mv"], ep["s1_res_tr_mv"]), fontsize=FS_T - 0.5, color=GREY)
save_fig(fig, "vrlo_ref_pex_02_waveform")
