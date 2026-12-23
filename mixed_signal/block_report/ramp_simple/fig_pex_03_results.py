"""ramp_simple_pex_03_results -- Pre-layout vs Standalone PEX vs Full Co-PEX against SPEC gates,
plus 4-cell macro trip-kick crosstalk vs aggressor distance.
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
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, LIGHT, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
xt_pre = np.loadtxt(os.path.join(D, "adc4_xt_pre.csv"), delimiter=",", skiprows=1)
xt_pex = np.loadtxt(os.path.join(D, "adc4_xt_pex.csv"), delimiter=",", skiprows=1)

rp_pre = S["ramp"]["pre"]
rp_pex = S["ramp"]["pex"]
a_pre = S["adc4"]["pre"]
a_pex = S["adc4"]["pex"]
s_pre = S["copex"]["pre_src"]
s_pex = S["copex"]["pex_src"]
v_need = S["grid"]["v_need"]
lim_kick_mv = 0.05 * S["grid"]["lsb"] * 1e3

# (label, pre_val, pex_val, limit, op, unit, fmt)
ITEMS = [
    ("Standalone slope dev (R1, ideal I)", abs(rp_pre["nom"]["slope_dev_pct"]), abs(rp_pex["nom"]["slope_dev_pct"]), 0.50, "<=", "%", "%.2f"),
    ("Standalone INL end-pt (R6)", rp_pre["level"]["inl_end_lsb"], rp_pex["level"]["inl_end_lsb"], 0.20, "<=", "LSB", "%.4f"),
    ("Macro adc4 gain err (R1/R7, ideal I)", abs(a_pre["ramp_gain_err_pct"]), abs(a_pex["ramp_gain_err_pct"]), 1.80, "<=", "%", "%.2f"),
    ("Macro adc4 INL (R6, ideal I)", a_pre["ramp_inl_lsb"], a_pex["ramp_inl_lsb"], 0.30, "<=", "LSB", "%.3f"),
    ("Co-PEX macro INL (R6, interm. IC)", s_pre["src_inl_lsb"], s_pex["src_inl_lsb"], 0.30, "<=", "LSB", "%.3f"),
    ("Macro XT 24 LSB (R9, ideal I)", abs(a_pre["xt_ramp_share_lsb"]["24"]), abs(a_pex["xt_ramp_share_lsb"]["24"]), 0.30, "<=", "LSB", "%.3f"),
    ("Co-PEX XT 24 LSB (R9, interm. IC)", abs(s_pre["xts_d24_lsb"]), abs(s_pex["xts_d24_lsb"]), 0.30, "<=", "LSB", "%.3f"),
    ("S1-connection XT code 20 (R8b/R9)", abs(a_pre["xc_v20_lsb"]), abs(a_pex["xc_v20_lsb"]), 0.10, "<=", "LSB", "%.3f"),
    ("3 decision kicks on ramp (R9)", abs(rp_pre["kick"]["kick3_lsb"]), abs(rp_pex["kick"]["kick3_lsb"]), 0.10, "<=", "LSB", "%.4f"),
    ("Drop at TR, 1.1× I (R8a)", abs(rp_pre["ifast"]["drop_tr_lsb"]), abs(rp_pex["ifast"]["drop_tr_lsb"]), 0.50, "<=", "LSB", "%.3f"),
    ("S1 charge left at TR (R8b)", abs(rp_pre["nom"]["kick_res_tr_mv"]), abs(rp_pex["nom"]["kick_res_tr_mv"]), lim_kick_mv, "<=", "mV", "%.3f"),
    ("Reset recovery into vrlo (R11)", rp_pre["nom"]["rec_ns"], rp_pex["nom"]["rec_ns"], 1000.0, "<=", "ns", "%.0f"),
    ("V_RAMP(255), design I (R4)", rp_pre["level"]["vr_255_v"], rp_pex["level"]["vr_255_v"], v_need, ">=", "V", "%.3f"),
    ("V_RAMP(255), 0.98× I (R4)", rp_pre["islow"]["vr_255_v"], rp_pex["islow"]["vr_255_v"], v_need, ">=", "V", "%.3f"),
]

fig = plt.figure(figsize=(17.2, 7.0))
ax = fig.add_axes([0.23, 0.11, 0.24, 0.77])
n = len(ITEMS)
h = 0.34
for i, (lab, vp, vx, lim, op, u, fmt) in enumerate(ITEMS):
    y = n - 1 - i
    fp = (vp / lim) if op == "<=" else (lim / vp)
    fx = (vx / lim) if op == "<=" else (lim / vx)
    ok_x = (vx <= lim) if op == "<=" else (vx >= lim)
    ax.barh(y, 1.0, color=LIGHT, height=0.76, zorder=0)
    ax.barh(y + h / 2, min(fp, 1.16), height=h, color=GREY, alpha=0.75, zorder=2,
            label="Pre-layout" if i == 0 else None)
    ax.barh(y - h / 2, min(fx, 1.16), height=h, color=(BLUE if ok_x else RED), alpha=0.92, zorder=2,
            label="PEX / co-PEX (PASS)" if i == 1 else ("PEX at fixed I (FAIL)" if i == 0 else None))
    ax.text(-0.03, y, lab, ha="right", va="center", fontsize=FS_T - 0.8)
    sym = "≤" if op == "<=" else "≥"
    col_t = INK if ok_x else RED
    ax.text(1.20, y, f"{fmt % vp} → {fmt % vx} {u} ({sym} {fmt % lim})",
            ha="left", va="center", fontsize=FS_T - 1.3, color=col_t)

ax.axvline(1.0, color=INK, lw=1.1, zorder=3)
ax.set_xlim(0, 1.18)
ax.set_ylim(-0.6, n - 0.4)
ax.set_yticks([])
ax.set_xticks([0, 0.5, 1.0])
ax.set_xticklabels(["0", "½", "gate"], fontsize=FS_T)
ax.spines["left"].set_visible(False)
ax.set_xlabel("fraction of gate used (capped at 1.16×)", fontsize=FS_S)
ax.legend(loc="lower left", fontsize=FS_T - 1.2, frameon=False, ncol=3,
          bbox_to_anchor=(-0.02, 1.005), columnspacing=1.0, handlelength=1.6)
ax.set_title("(a) SPEC gates: Pre → PEX / co-PEX",
             fontsize=FS_S - 0.3, loc="left", pad=26)

# (b) Trip-kick crosstalk vs aggressor distance
b = fig.add_axes([0.71, 0.13, 0.27, 0.75])
b.semilogx(xt_pre[:, 0], xt_pre[:, 1], "s--", color=GREY, lw=1.4, ms=5.5, label="Pre-layout (adc4, ideal I)")
b.semilogx(xt_pex[:, 0], xt_pex[:, 1], "o-", color=ORANGE, lw=1.8, ms=5.5, label="PEX (adc4, ideal I)")
b.semilogx(xt_pex[:, 0], xt_pex[:, 2], "^:", color="#888888", lw=1.0, ms=4.5, label="Ideal ramp (cells + refs only)")
b.plot([24], [s_pre["xts_d24_lsb"]], "D", color=GREEN, ms=7.5, zorder=5,
       label=f"Pre src (real ic_source): {s_pre['xts_d24_lsb']:.3f} LSB")
b.plot([24], [s_pex["xts_d24_lsb"]], "*", color=BLUE, ms=11, zorder=6,
       label=f"Co-PEX (intermediate ic_source_pex): {s_pex['xts_d24_lsb']:.3f} LSB")
b.axhline(0.30, color=RED, lw=1.1, ls="--")
b.text(0.27, 0.308, "ADR 0025 gate: 0.30 LSB (R9)", color=RED, fontsize=FS_T - 0.8, va="bottom")
b.set_xticks(xt_pex[:, 0])
b.set_xticklabels([f"{v:g}" for v in xt_pex[:, 0]], fontsize=FS_T - 0.5)
b.minorticks_off()
b.set_xlabel("aggressors decide this many LSB before victim", fontsize=FS_S)
b.set_ylabel("victim shift [LSB]", fontsize=FS_S)
b.set_ylim(-0.025, 0.56)
b.grid(True, color="#EAEAEA", lw=0.6)
b.legend(loc="upper left", fontsize=FS_T - 1.5, frameon=True, framealpha=0.92, edgecolor="none",
         bbox_to_anchor=(0.01, 0.99))
b.set_title(f"(b) Trip-kick crosstalk (co-PEX {s_pex['xts_d24_lsb']:.3f} LSB)", fontsize=FS_S - 0.3, loc="left", pad=10)

fig.text(0.24, 0.02,
         "Stand-alone PEX at a fixed current: 12 PASS / 3 FAIL (slope −1.56 % in two cases, V255 2.075 V with a 2 % slow current). "
         "Macro adc4 16 / 16 PASS; co-PEX src 9 / 9 PASS with an intermediate ic_source extraction.",
         fontsize=FS_T - 1.0, color=GREY)
save_fig(fig, "ramp_simple_pex_03_results")
