"""fig02_waveform -- ic_source, typical 27 C 3.3 V, ramp node held at 1.2 V: start-up from a cold supply
and the 20 MHz switching in the settled state (node a, gate node, output current).

Data: data/wave_start.csv, data/wave_zoom.csv (extract.py) from work/cases/nom/wave.csv of
runs/ic-source/20261106T052524Z (ngspice, linearised on a 2 ns grid). The clock is the bench's
source (tb_ic.py: PULSE 0 -> 3.3 V from 150 ns, 50 ns period, 50 % duty), redrawn here; phi1 joins
C_UNIT to node a while clk is high, phi2 empties it while clk is low.
"""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
R = json.load(open(os.path.join(D, "record.json")))
s = np.loadtxt(os.path.join(D, "wave_start.csv"), delimiter=",", skiprows=1)
z = np.loadtxt(os.path.join(D, "wave_zoom.csv"), delimiter=",", skiprows=1)
i_ideal = R["nom_i_ideal_ua"]
i_fin = R["nom_i_out_ua"]

fig = plt.figure(figsize=(16, 5.2))
gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.3)
a = fig.add_subplot(gs[0])
t = s[:, 0] * 1e6
a.plot(t, s[:, 2] * 1e6, color=PURPLE, lw=1.8, label="$I_{OUT}$ (one-period average)")
a.axhspan(i_fin * 0.99, i_fin * 1.01, color="#E7F4EC", zorder=0)
a.axhline(i_ideal, color=GREY, lw=0.8, ls="--")
a.text(30, i_ideal - 0.05, "$C_U V_{REF} f_{CLK}$ = %.4f µA" % i_ideal, fontsize=FS_T, color=GREY, va="top")
a.axvline(R["nom_t_start_us"], color=INK, lw=0.8, ls=":")
a.text(R["nom_t_start_us"] + 0.8, 0.12, "within 1 %% at %.1f µs\n(gate ≤ 60 µs, R7)" % R["nom_t_start_us"],
       fontsize=FS_T)
a.set_xlabel("time from the cold supply (µs)")
a.set_ylabel("µA")
a.set_ylim(0, 1.7)
a2 = a.twinx()
a2.plot(t, s[:, 4], color=BLUE, lw=1.0, ls="--", label="vg")
a2.set_ylabel("vg (V)", color=BLUE)
a2.tick_params(axis="y", colors=BLUE)
a2.spines["right"].set_visible(True)
a2.set_ylim(0, 3.3)
h1, l1 = a.get_legend_handles_labels()
h2, l2 = a2.get_legend_handles_labels()
a.legend(h1 + h2, l1 + l2, loc="lower right", fontsize=FS_T, frameon=False)

# settled: the last 300 ns
tz = (z[:, 0] - z[0, 0]) * 1e9
t0 = z[0, 0]
gsz = gs[1].subgridspec(3, 1, height_ratios=[0.45, 1.0, 1.0], hspace=0.28)
c0 = fig.add_subplot(gsz[0])
tc = np.linspace(t0, z[-1, 0], 3000)
ph = ((tc - 150e-9) % 50e-9)
clk = np.where(ph < 25e-9, 1.0, 0.0)
c0.plot((tc - t0) * 1e9, clk, color=GREEN, lw=1.2, drawstyle="steps-post")
c0.set_yticks([])
c0.set_ylabel("clk", color=GREEN, fontsize=FS_T)
for k in range(6):
    tk = 150e-9 + (np.ceil((t0 - 150e-9) / 50e-9) + k) * 50e-9
    if tk + 12e-9 < z[-1, 0]:
        c0.text((tk + 12.5e-9 - t0) * 1e9, 0.45, "$φ_1$", ha="center", fontsize=FS_T - 1, color=GREEN)
    if tk + 37e-9 < z[-1, 0]:
        c0.text((tk + 37.5e-9 - t0) * 1e9, 0.45, "$φ_2$", ha="center", fontsize=FS_T - 1, color=GREEN)
c0.set_ylim(-0.1, 1.3)
plt.setp(c0.get_xticklabels(), visible=False)
c1 = fig.add_subplot(gsz[1], sharex=c0)
c1.plot(tz, 1e3 * (z[:, 2] - 0.5), color=BLUE, lw=1.4)
c1.set_ylabel("a − 0.5 V\n(mV)", fontsize=FS_T)
c1.text(0.99, 1.0, "node a %.1f mV p-p, mean %+.2f mV" % (R["nom_va_pp_mv"], R["nom_va_err_mv"]),
        transform=c1.transAxes, ha="right", va="bottom", fontsize=FS_T)
plt.setp(c1.get_xticklabels(), visible=False)
c2 = fig.add_subplot(gsz[2], sharex=c0)
c2.plot(tz, 1e9 * z[:, 1], color=PURPLE, lw=1.4)
c2.axhline(1e3 * i_fin, color=GREY, lw=0.8, ls=":")
c2.set_ylabel("$I_{OUT}$ (nA)", fontsize=FS_T)
c2.set_xlabel("time (ns), settled (last 300 ns of 70 µs)")
c2.text(0.99, 1.0, "mean %.1f nA (%+.2f %% vs $C_U V_{REF} f_{CLK}$)" % (1e3 * i_fin, R["nom_i_err_pct"]),
        transform=c2.transAxes, ha="right", va="bottom", fontsize=FS_T)
save_fig(fig, "ic_source_02_waveform")
