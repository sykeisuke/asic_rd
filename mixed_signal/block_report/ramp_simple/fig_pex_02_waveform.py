"""ramp_simple_pex_02_waveform -- Typical ramp waveform, release zoom at TR, and INL residual:
Pre-layout vs Standalone PEX (ideal I) vs Full 3-block Co-PEX (ic_source_pex + ramp_simple_pex + vrlo_ref_pex).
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
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
w_pre = np.loadtxt(os.path.join(D, "wave_pre.csv"), delimiter=",", skiprows=1)
w_pex = np.loadtxt(os.path.join(D, "wave_pex.csv"), delimiter=",", skiprows=1)
w_co = np.loadtxt(os.path.join(D, "wave_copex.csv"), delimiter=",", skiprows=1)
r_pre = np.loadtxt(os.path.join(D, "res_pre.csv"), delimiter=",", skiprows=1)
r_pex = np.loadtxt(os.path.join(D, "res_pex.csv"), delimiter=",", skiprows=1)
r_co = np.loadtxt(os.path.join(D, "res_copex.csv"), delimiter=",", skiprows=1)

LSB = S["grid"]["lsb"]
T_US = 0.050  # 50 ns count in us
rp_pre = S["ramp"]["pre"]["nom"]
rp_pex = S["ramp"]["pex"]["nom"]
rp_co = S["copex"]["standalone_chain"]["pex_chain_magic_typical"]

fig = plt.figure(figsize=(16.5, 5.4))
gs = fig.add_gridspec(1, 3, width_ratios=[1.85, 1.0, 1.15], wspace=0.30,
                      left=0.05, right=0.98, top=0.84, bottom=0.14)

# (a) Full trajectory vs t - TR (us)
a = fig.add_subplot(gs[0])
for w, col, ls, lw, lab in (
    (w_pre, GREY, "--", 1.5, f"Pre-layout (ideal I, V255={rp_pre['vr_255_v']:.3f} V)"),
    (w_pex, ORANGE, "-", 1.8, f"Standalone PEX (ideal I, V255={rp_pex['vr_255_v']:.3f} V)"),
    (w_co, BLUE, "-", 1.9, f"Co-PEX (interm. IC, V255={rp_co['vr_255_v']:.3f} V)"),
):
    m = (w[:, 0] >= -0.7) & (w[:, 0] <= 14.3)
    a.plot(w[m, 0], w[m, 1], color=col, ls=ls, lw=lw, label=lab)
a.plot(w_pex[(w_pex[:, 0] >= -0.7) & (w_pex[:, 0] <= 14.3), 0],
       w_pex[(w_pex[:, 0] >= -0.7) & (w_pex[:, 0] <= 14.3), 2],
       color=GREEN, ls=":", lw=1.1, label="$V_{RLO}$ (real vrlo_ref)")
for v, s in ((0.5, "0.5 V"), (2.0, "2.0 V"), (S["grid"]["v_need"], "R4 gate 2.100 V")):
    c_l = RED if v > 2.05 else "#4A6FA5"
    a.axhline(v, color=c_l, lw=0.8, ls=":")
    a.text(-0.55, v + 0.03, s, color=c_l, fontsize=FS_T - 1.2)
t255 = 255 * T_US
for vr_v, col in ((rp_pre["vr_255_v"], GREY), (rp_pex["vr_255_v"], ORANGE), (rp_co["vr_255_v"], BLUE)):
    a.plot([t255], [vr_v], "o", color=col, ms=4.5, zorder=5)
a.set_xlim(-0.7, 14.3)
a.set_ylim(0.1, 2.52)
a.set_xlabel("time from release $T_R$ (µs)", fontsize=FS_S)
a.set_ylabel("voltage [V]", fontsize=FS_S)
a.legend(loc="lower right", bbox_to_anchor=(0.88, 0.0), fontsize=FS_T - 1.3, frameon=True, framealpha=0.92, edgecolor="none")
a.grid(True, color="#EAEAEA", lw=0.6)
sec = a.secondary_xaxis("top", functions=(lambda x: x / T_US, lambda k: k * T_US))
sec.set_xticks([0, 50, 100, 150, 200, 255])
sec.set_xlabel("count $k$", fontsize=FS_T)
sec.tick_params(labelsize=FS_T - 0.5)
a.set_title("(a) Full ramp cycle: Pre vs stand-alone PEX vs co-PEX", fontsize=FS_S - 0.3, loc="left", pad=28)

# (b) Release zoom around TR (-150..+200 ns)
b = fig.add_subplot(gs[1])
for w, col, ls, lw, lab in (
    (w_pre, GREY, "--", 1.5, f"Pre ({rp_pre['drop_tr_lsb']:.3f} LSB)"),
    (w_pex, ORANGE, "-", 1.9, f"PEX ({rp_pex['drop_tr_lsb']:.3f} LSB)"),
    (w_co, BLUE, "-", 1.8, f"Co-PEX ({rp_co['drop_tr_lsb']:.3f} LSB)"),
):
    t_ns = w[:, 0] * 1e3
    m = (t_ns >= -150) & (t_ns <= 200)
    vl0 = np.interp(-0.5, t_ns, w[:, 2])
    b.plot(t_ns[m], (w[m, 1] - vl0) / LSB, color=col, ls=ls, lw=lw, label=lab)
b.axhline(0.50, color=RED, lw=0.9, ls="--")
b.text(-145, 0.56, "R8a gate ≤ 0.50 LSB", color=RED, fontsize=FS_T - 1.2)
b.axvline(0.0, color=GREY, lw=0.7, ls=":")
b.set_xlim(-150, 200)
b.set_ylim(-0.1, 4.6)
b.set_xticks([-100, 0, 100, 200])
b.set_xlabel("time from $T_R$ (ns)", fontsize=FS_S)
b.set_ylabel("$V_{RAMP} - V_{RLO}$ [LSB]", fontsize=FS_S)
b.grid(True, color="#EAEAEA", lw=0.6)
b.legend(loc="upper left", fontsize=FS_T - 1.4, frameon=True, framealpha=0.92, edgecolor="none")
b.set_title("(b) Release at $T_R$ (+0.0006 LSB PEX Δ)", fontsize=FS_S - 0.3, loc="left", pad=10)

# (c) Best-fit residual over counts 11..259 (mLSB)
c = fig.add_subplot(gs[2])
c.axvspan(S["sizing"]["k_lo"], 255, color="#F4F4F4", zorder=0)
c.plot(r_pre[1:, 0], r_pre[1:, 2] * 1e3, "--", color=GREY, lw=1.4,
       label=f"Pre (INL {rp_pre['inl_end_lsb']*1e3:.2f} mLSB)")
c.plot(r_pex[1:, 0], r_pex[1:, 2] * 1e3, "-", color=ORANGE, lw=1.7,
       label=f"PEX (INL {rp_pex['inl_end_lsb']*1e3:.2f} mLSB)")
c.plot(r_co[1:, 0], r_co[1:, 2] * 1e3, "-", color=BLUE, lw=1.7,
       label=f"Co-PEX (INL {rp_co['inl_end_lsb']*1e3:.2f} mLSB)")
c.axhline(0.0, color=INK, lw=0.6, alpha=0.5)
c.set_xlim(0, 260)
c.set_ylim(-7.5, 8.5)
c.set_xlabel("count $k$ (k ≥ 1)", fontsize=FS_S)
c.set_ylabel("residual from line [mLSB]", fontsize=FS_S)
c.text(133, 6.8, "R6 gate: ±200 mLSB (29×–84× margin)", ha="center", fontsize=FS_T - 1.2, color=GREEN, fontweight="bold")
c.grid(True, color="#EAEAEA", lw=0.6)
c.legend(loc="lower center", fontsize=FS_T - 1.4, frameon=True, framealpha=0.92, edgecolor="none")
c.set_title("(c) Ramp linearity residual (k=0 start +34..+39 mLSB)", fontsize=FS_S - 0.3, loc="left", pad=10)

save_fig(fig, "ramp_simple_pex_02_waveform")
