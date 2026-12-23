"""fig_pex_02_waveform -- ic_source typical 27 C / 3.3 V start-up & settled 20 MHz switching (Pre vs PEX)."""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
op_pre = S["pre"]["op"]["nom"]
op_pex = S["pex"]["op"]["nom"]
r1_nom = S["rev1"]["op_nom"]

sp = np.loadtxt(os.path.join(D, "pre_wave_start.csv"), delimiter=",", skiprows=1)
sx = np.loadtxt(os.path.join(D, "pex_wave_start.csv"), delimiter=",", skiprows=1)
zp = np.loadtxt(os.path.join(D, "pre_wave_zoom.csv"), delimiter=",", skiprows=1)
zx = np.loadtxt(os.path.join(D, "pex_wave_zoom.csv"), delimiter=",", skiprows=1)

# Mask initial 0..0.15 us cold-supply ramp transient before clock begins
mp = sp[:, 0] >= 0.15
mx = sx[:, 0] >= 0.15

i_ideal = op_pre["i_ideal_ua"]

fig = plt.figure(figsize=(16.8, 5.6))
gs = fig.add_gridspec(1, 2, width_ratios=[1.22, 1.0], wspace=0.32)

# (a) Cold start-up 0..70 us (Pre vs PEX overlay)
a = fig.add_subplot(gs[0])
a.plot(sp[mp, 0], sp[mp, 1], color=GREY, lw=2.2, alpha=0.80,
       label=f"Pre $I_{{OUT}}$ ({op_pre['i_out_ua']*1e3:.1f} nA, {op_pre['i_err_pct']:+.2f} %)")
a.plot(sx[mx, 0], sx[mx, 1], color=PURPLE, lw=1.7,
       label=f"PEX $I_{{OUT}}$ ({op_pex['i_out_ua']*1e3:.1f} nA, {op_pex['i_err_pct']:+.2f} %)")
a.axhspan(op_pex["i_out_ua"] * 0.99, op_pex["i_out_ua"] * 1.01, color="#F1EAF7", zorder=0)
a.axhline(i_ideal, color=GREY, lw=0.9, ls="--")
a.text(44.5, i_ideal - 0.045, f"$C_U V_{{REF}} f_{{CLK}}$ = {i_ideal:.4f} µA",
       fontsize=FS_T - 0.5, color=GREY, va="top")
a.axvline(op_pre["t_start_us"], color=GREY, lw=0.9, ls=":")
a.axvline(op_pex["t_start_us"], color=PURPLE, lw=1.0, ls=":")
a.text(op_pex["t_start_us"] + 1.2, 0.16,
       f"settled to 1 %:\n  Pre {op_pre['t_start_us']:.1f} µs\n  PEX {op_pex['t_start_us']:.1f} µs\n(gate ≤ 60 µs, R7)",
       fontsize=FS_T - 0.8, color=INK)
a.set_xlabel("time from cold supply [µs]", fontsize=FS_S)
a.set_ylabel("one-period avg $I_{OUT}$ [µA]", fontsize=FS_S)
a.set_xlim(0, 70)
a.set_ylim(0, 1.70)
a.grid(True, color="#E6E6E6", lw=0.6)

a2 = a.twinx()
a2.plot(sp[mp, 0], sp[mp, 3], color=GREY, lw=1.1, ls="--", alpha=0.65, label="Pre $v_g$")
a2.plot(sx[mx, 0], sx[mx, 3], color=BLUE, lw=1.2, ls="--", label="PEX $v_g$")
a2.set_ylabel("$v_g$ [V]", color=BLUE, fontsize=FS_S)
a2.tick_params(axis="y", colors=BLUE, labelsize=FS_T - 0.5)
a2.spines["right"].set_visible(True)
a2.spines["top"].set_visible(False)
a2.set_ylim(0, 3.3)

h1, l1 = a.get_legend_handles_labels()
h2, l2 = a2.get_legend_handles_labels()
a.legend(h1 + h2, l1 + l2, loc="center right", bbox_to_anchor=(0.99, 0.44),
         fontsize=FS_T - 1.2, frameon=True, facecolor="white", framealpha=0.90, edgecolor="none")
a.tick_params(labelsize=FS_T - 0.5)
a.set_title("(a) Cold start-up from AV$_{DD}$ 0 → 3.3 V (typical 27 °C, ramp held at 1.2 V)",
            fontsize=FS_S, loc="left")

# (b) Settled 20 MHz switching (first 300 ns = 6 clock periods of 69.5..70.0 us)
m_zp = zp[:, 0] <= 300.0
m_zx = zx[:, 0] <= 300.0
gsz = gs[1].subgridspec(3, 1, height_ratios=[0.42, 1.0, 1.05], hspace=0.30)

c0 = fig.add_subplot(gsz[0])
tc = np.linspace(0.0, 300.0, 3000)
clk = np.where((tc % 50.0) < 25.0, 1.0, 0.0)
c0.plot(tc, clk, color=GREEN, lw=1.2, drawstyle="steps-post")
c0.set_yticks([])
c0.set_ylabel("clk", color=GREEN, fontsize=FS_T)
for k in range(6):
    c0.text(k * 50.0 + 12.5, 0.45, "$φ_1$", ha="center", fontsize=FS_T - 1.5, color=GREEN)
    c0.text(k * 50.0 + 37.5, 0.45, "$φ_2$", ha="center", fontsize=FS_T - 1.5, color=GREEN)
c0.set_xlim(0, 300)
c0.set_ylim(-0.1, 1.35)
plt.setp(c0.get_xticklabels(), visible=False)
c0.set_title("(b) Settled 20 MHz switching (300 ns window at 69.5 µs)", fontsize=FS_S, loc="left")

c1 = fig.add_subplot(gsz[1], sharex=c0)
c1.plot(zp[m_zp, 0], zp[m_zp, 2] - 500.0, color=GREY, lw=1.7, alpha=0.80, label="Pre")
c1.plot(zx[m_zx, 0], zx[m_zx, 2] - 500.0, color=BLUE, lw=1.4, label="PEX")
c1.axhline(0.0, color=GREY, lw=0.7, ls=":")
c1.set_ylabel("a − 0.5 V\n[mV]", fontsize=FS_T)
c1.grid(True, color="#E6E6E6", lw=0.6)
c1.text(0.99, 1.02,
        f"node a p-p: Pre {op_pre['va_pp_mv']:.1f} mV, PEX {op_pex['va_pp_mv']:.1f} mV (mean {op_pex['va_err_mv']:+.2f} mV)",
        transform=c1.transAxes, ha="right", va="bottom", fontsize=FS_T - 1.4, color=INK)
c1.tick_params(labelsize=FS_T - 1.0)
plt.setp(c1.get_xticklabels(), visible=False)

c2 = fig.add_subplot(gsz[2], sharex=c0)
c2.plot(zp[m_zp, 0], zp[m_zp, 1] * 1e3, color=GREY, lw=1.8, alpha=0.80, label="Pre")
c2.plot(zx[m_zx, 0], zx[m_zx, 1] * 1e3, color=PURPLE, lw=1.5, label="PEX (Rev 2)")
c2.axhline(op_pre["i_out_ua"] * 1e3, color=GREY, lw=0.7, ls=":")
c2.axhline(op_pex["i_out_ua"] * 1e3, color=PURPLE, lw=0.7, ls=":")
c2.set_ylabel("$I_{OUT}$ [nA]", fontsize=FS_T)
c2.set_xlabel("time [ns], settled (last 300 ns of 70 µs)", fontsize=FS_S)
c2.set_ylim(528, 602)
c2.grid(True, color="#E6E6E6", lw=0.6)
c2.text(0.99, 1.02,
        f"raw ripple: Pre {op_pre['i_out_pp_na']:.1f} nA ({S['pre']['op']['op_ripple_ramp_lsb']:.4f} LSB) | "
        f"PEX {op_pex['i_out_pp_na']:.1f} nA ({S['pex']['op']['op_ripple_ramp_lsb']:.4f} LSB; Rev 1 {r1_nom['i_out_pp_na']:.0f} nA)",
        transform=c2.transAxes, ha="right", va="bottom", fontsize=FS_T - 1.6, color=INK)
c2.tick_params(labelsize=FS_T - 1.0)

fig.text(0.05, -0.04,
         "Start-up to 1 % is 0.78 µs longer than Pre. Parasitic C on ct (1.81 fF) lifts the settled current by 21.2 nA (+3.86 %) to +4.83 % over ideal: FAIL against ± 1.5 % (R1).\n"
         "C(a, iout) 0.631 → 0.048 fF (13×); 20 MHz ripple 215.1 nA (Rev 1, FAIL) → 43.7 nA = 0.0115 LSB, 4.3× below the 0.05 LSB gate (R4).",
         fontsize=FS_T - 0.8, color=GREY)
save_fig(fig, "ic_source_pex_02_waveform")
