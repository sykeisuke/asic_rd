"""midref_pex_03_results -- Pre-layout vs PEX results against all gates & output noise PSD.

Panel (a): normalized gate margin chart comparing Pre-layout and PEX across every gated spec.
Panel (b): typical output & divider-referred noise PSD (10 Hz - 1 GHz), Pre vs PEX.
"""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FILL_GREEN, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
pre, pex = S["pre"], S["pex"]

pre_psd = np.loadtxt(os.path.join(D, "pre_noise_psd.csv"), delimiter=",", skiprows=1)
pex_psd = np.loadtxt(os.path.join(D, "pex_noise_psd.csv"), delimiter=",", skiprows=1)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(17.2, 5.8),
                               gridspec_kw=dict(width_ratios=[1.25, 1.0], wspace=0.26))

# (a) Normalized gate fraction (value / limit; < 1.0 = PASS)
gates = [
    ("VDD/2 error\n(worst 45 PVT)", abs(pre["op"]["err_worst_mv"]), abs(pex["op"]["err_worst_mv"]), 50.0, "mV"),
    ("MC |μ|+3σ\n(typ 200 draws)", pre["mc"]["abs_mean_3sig_mv"], pex["mc"]["abs_mean_3sig_mv"], 50.0, "mV"),
    ("MC |μ|+3σ\n(ff/85/3.6)", pre["mchr"]["ff"]["abs_mean_3sig_mv"], pex["mchr"]["ff"]["abs_mean_3sig_mv"], 50.0, "mV"),
    ("S0′ kick t_s\n(worst 47 cells)", pre["kick"]["ts_worst_ns"], pex["kick"]["ts_worst_ns"], 250.0, "ns"),
    ("Noise one-node\n(tt/27/3.3)", pre["noise"]["typical_27_3p3"]["nz_lsb"], pex["noise"]["typical_27_3p3"]["nz_lsb"], 0.080, "LSB"),
    ("Noise one-node\n(worst corner)", max(v["nz_lsb"] for v in pre["noise"].values()),
     max(v["nz_lsb"] for v in pex["noise"].values()), 0.080, "LSB"),
    ("CMP trip shift\n(ADR 0033)", abs(pre["cmp"]["dt_lsb"]), abs(pex["cmp"]["dt_lsb"]), 0.050, "LSB"),
    ("CMP pre-trip\n(200 ns peak)", pre["cmp"]["pkpre_uv"], pex["cmp"]["pkpre_uv"], 1465.0, "µV"),
]

y = np.arange(len(gates))[::-1]
h = 0.34
ax1.axvspan(0, 1.0, color=FILL_GREEN, alpha=0.45, zorder=0)
ax1.axvline(1.0, color=RED, lw=1.6, ls="--", label="spec gate (100%)")

f_pre = [v0 / lim for _, v0, _, lim, _ in gates]
f_pex = [v1 / lim for _, _, v1, lim, _ in gates]
ax1.barh(y + h / 2, f_pre, height=h, color=GREY, alpha=0.75, label="Pre-layout (20 / 20 PASS)")
ax1.barh(y - h / 2, f_pex, height=h, color=BLUE, alpha=0.92, label="PEX Magic CC (21 / 21 PASS)")

for yi, (lab, v0, v1, lim, unit), fp, fx in zip(y, gates, f_pre, f_pex):
    fmt = "%.4f" if unit == "LSB" and lim < 0.1 else ("%.2f" if v1 < 100 else "%.1f")
    ax1.text(max(fp, fx) + 0.025, yi, f"{fmt % v0} → {fmt % v1} {unit} (lim {lim:g})",
             va="center", ha="left", fontsize=FS_T - 1.5, color=INK)

ax1.set_yticks(y)
ax1.set_yticklabels([g[0] for g in gates], fontsize=FS_T - 0.8)
ax1.set_xlim(0, 1.32)
ax1.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
ax1.set_xticklabels(["0%", "25%", "50%", "75%", "100%\n(gate)"], fontsize=FS_T - 0.5)
ax1.set_xlabel("fraction of specification limit (lower is better)", fontsize=FS_S)
ax1.set_title("(a) All 21/21 PEX gates PASS (headroom +70.9 mV ≥ 0, dummies 0.000 pA)", fontsize=FS_S - 0.2, loc="left")
ax1.legend(fontsize=FS_T - 1.0, frameon=False, loc="lower right", bbox_to_anchor=(0.74, 0.0))
ax1.grid(True, axis="x", color="#E6E6E6", lw=0.6)

NT0, NT1 = pre["noise"]["typical_27_3p3"], pex["noise"]["typical_27_3p3"]
DN = 100 * (NT1["nz_lsb"] / NT0["nz_lsb"] - 1)
DT = 100 * (NT1["nz_tap_out_uv"] / NT0["nz_tap_out_uv"] - 1)
# (b) Noise PSD (10 Hz - 1 GHz, Pre vs PEX)
ax2.loglog(pre_psd[:, 0], pre_psd[:, 1], color=BLUE, lw=1.4, ls="--", alpha=0.85,
           label=f"Pre total ({pre['noise']['typical_27_3p3']['nz_out_uv']:.1f} µV, {pre['noise']['typical_27_3p3']['nz_lsb']:.4f} LSB)")
ax2.loglog(pex_psd[:, 0], pex_psd[:, 1], color=BLUE, lw=2.1,
           label=f"PEX total ({pex['noise']['typical_27_3p3']['nz_out_uv']:.1f} µV, {pex['noise']['typical_27_3p3']['nz_lsb']:.4f} LSB, {DN:+.1f}%)")
ax2.loglog(pre_psd[:, 0], pre_psd[:, 2], color=ORANGE, lw=1.3, ls="--", alpha=0.85,
           label=f"Pre divider share ({pre['noise']['typical_27_3p3']['nz_tap_out_uv']:.1f} µV)")
ax2.loglog(pex_psd[:, 0], pex_psd[:, 2], color=ORANGE, lw=2.0,
           label=f"PEX divider share ({pex['noise']['typical_27_3p3']['nz_tap_out_uv']:.1f} µV, {DT:+.0f}%)")
ax2.axvline(22.337e6, color=GREY, lw=1.0, ls=":")
ax2.text(24e6, 220, "comparator\nOTA pole\n22.3 MHz", fontsize=FS_T - 1.8, color=GREY, va="top")
ax2.set_xlim(10, 1e9)
ax2.set_ylim(0.25, 1.5e3)
ax2.set_xlabel("frequency [Hz]", fontsize=FS_S)
ax2.set_ylabel("output noise PSD [nV/√Hz]", fontsize=FS_S)
ax2.set_title(f"(b) Typical output noise PSD: PEX rolls off earlier ({DN:+.1f}% LSB)", fontsize=FS_S - 0.2, loc="left")
ax2.legend(fontsize=FS_T - 1.6, frameon=True, facecolor="white", edgecolor="#DDDDDD", framealpha=0.92, loc="upper right")
ax2.grid(True, which="both", color="#E6E6E6", lw=0.5)
ax2.tick_params(labelsize=FS_T)

save_fig(fig, "midref_pex_03_results")
