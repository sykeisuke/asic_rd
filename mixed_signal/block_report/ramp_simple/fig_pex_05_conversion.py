"""ramp_simple_pex_05_conversion -- 4-cell frozen v5 macro 32-level conversion:
Pre-layout vs Standalone PEX (ideal I) vs Full Co-PEX (ic_source_pex + ramp_simple_pex).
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
A_pre = np.genfromtxt(os.path.join(D, "adc4_levels_pre.csv"), delimiter=",", names=True)
A_pex = np.genfromtxt(os.path.join(D, "adc4_levels_pex.csv"), delimiter=",", names=True)
C_pre = np.genfromtxt(os.path.join(D, "src_levels_pre.csv"), delimiter=",", names=True)
C_pex = np.genfromtxt(os.path.join(D, "src_levels_pex.csv"), delimiter=",", names=True)

ap = S["adc4"]["pre"]
ax_ = S["adc4"]["pex"]
sp = S["copex"]["pre_src"]
sx = S["copex"]["pex_src"]

fig, (a, b) = plt.subplots(1, 2, figsize=(16.0, 5.2),
                           gridspec_kw=dict(wspace=0.26, left=0.06, right=0.98, top=0.88, bottom=0.14))

# (a) Raw input-referred error across 32 levels
a.plot(A_pre["pos"], A_pre["err_ideal_lsb"], "s:", color="#888888", ms=4.0, lw=1.0,
       label="Ideal ramp (cells + refs: 1.03–1.07 LSB)")
a.plot(A_pre["pos"], A_pre["err_real_lsb"], "o--", color=GREY, ms=4.0, lw=1.3,
       label=f"Pre adc4 ideal I (gain {ap['ramp_gain_err_pct']:+.2f}%)")
a.plot(A_pex["pos"], A_pex["err_real_lsb"], "o-", color=ORANGE, ms=4.2, lw=1.7,
       label=f"PEX adc4 ideal I (gain {ax_['ramp_gain_err_pct']:+.2f}%, 16/16 PASS)")
a.plot(C_pre["pos"], C_pre["err_src_lsb"], "d--", color=GREEN, ms=4.0, lw=1.3,
       label=f"Pre src real IC (gain {sp['src_gain_err_pct']:+.2f}%)")
a.plot(C_pex["pos"], C_pex["err_src_lsb"], "^-", color=BLUE, ms=4.5, lw=1.8,
       label=f"Co-PEX src (gain {sx['src_gain_err_pct']:+.2f}%, 9/9 PASS)")
a.axhline(0.0, color=INK, lw=0.6, alpha=0.4)
a.set_xlabel("input position (LSB above reset level)", fontsize=FS_S)
a.set_ylabel("input-referred error [LSB]", fontsize=FS_S)
a.set_ylim(-9.0, 5.6)
a.grid(True, color="#EAEAEA", lw=0.6)
a.legend(loc="lower left", fontsize=FS_T - 1.3, frameon=True, framealpha=0.92, edgecolor="none")
a.set_title("(a) 4-cell macro 32-level conversion error (negative = ramp fast)",
            fontsize=FS_S - 0.3, loc="left", pad=8)

# (b) Residual after gain + offset removal (ramp INL in conversion)
b.plot(A_pre["pos"], A_pre["ramp_resid_lsb"], "o--", color=GREY, ms=4.0, lw=1.3,
       label=f"Pre adc4 ideal I: INL {ap['ramp_inl_lsb']:.4f} LSB")
b.plot(A_pex["pos"], A_pex["ramp_resid_lsb"], "o-", color=ORANGE, ms=4.2, lw=1.7,
       label=f"PEX adc4 ideal I: INL {ax_['ramp_inl_lsb']:.4f} LSB")
b.plot(C_pre["pos"], C_pre["src_resid_lsb"], "d--", color=GREEN, ms=4.0, lw=1.3,
       label=f"Pre src real IC: INL {sp['src_inl_lsb']:.4f} LSB")
b.plot(C_pex["pos"], C_pex["src_resid_lsb"], "^-", color=BLUE, ms=4.5, lw=1.8,
       label=f"Co-PEX src: INL {sx['src_inl_lsb']:.4f} LSB")
for s in (-1, 1):
    b.axhline(0.30 * s, color=RED, lw=1.1, ls="--")
b.text(8, 0.315, "R6 gate: ±0.30 LSB (ADR 0025)", color=RED, fontsize=FS_T - 0.8, va="bottom")
b.set_ylim(-0.62, 0.42)
b.set_xlabel("input position (LSB above reset level)", fontsize=FS_S)
b.set_ylabel("ramp share residual after gain + offset [LSB]", fontsize=FS_S)
b.grid(True, color="#EAEAEA", lw=0.6)
b.legend(loc="lower right", fontsize=FS_T - 1.3, frameon=True, framealpha=0.92, edgecolor="none")
b.set_title("(b) Ramp INL in conversion (co-PEX: intermediate ic_source)",
            fontsize=FS_S - 0.3, loc="left", pad=8)

save_fig(fig, "ramp_simple_pex_05_conversion")
