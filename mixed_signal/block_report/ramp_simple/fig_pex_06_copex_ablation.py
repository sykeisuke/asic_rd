"""ramp_simple_pex_06_copex_ablation -- Progressive 6-stage physical ablation, MIM-corner tracking
in Full 3-block Co-PEX (ic_source_pex + ramp_simple_pex + vrlo_ref_pex), and Full Co-PEX macro transfer.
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
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
abl = S["ablation"]
ch = S["copex"]["standalone_chain"]
rp_pex = S["ramp"]["pex"]
L_pre = np.genfromtxt(os.path.join(D, "src_levels_pre.csv"), delimiter=",", names=True)
L_pex = np.genfromtxt(os.path.join(D, "src_levels_pex.csv"), delimiter=",", names=True)
s_pre = S["copex"]["pre_src"]
s_pex = S["copex"]["pex_src"]

fig = plt.figure(figsize=(17.2, 5.6))
gs = fig.add_gridspec(1, 3, width_ratios=[1.18, 1.05, 1.0], wspace=0.30,
                      left=0.05, right=0.98, top=0.86, bottom=0.22)

# (a) 6-stage physical ablation of ramp slope vs ADR 0025 grid
a = fig.add_subplot(gs[0])
short_labs = ["1. Pre\n(sch)", "2. +Drawn\nXRST S/D", "3. +2 Hard-\noff Dum.",
              "4. +Magic\nCC (id. I)", "5. +kpex\n2.5D (id. I)", "6. Co-PEX\n(interm. IC)"]
vals = [r["slope_err_pct"] for r in abl]
cols = [GREY, "#7C9BB5", "#5B84B1", ORANGE, PURPLE, BLUE]
x = np.arange(len(vals))
bars = a.bar(x, vals, width=0.58, color=cols, alpha=0.90)
a.axhline(0.0, color=INK, lw=0.8)
a.axhline(S["sizing"]["slope_err_design_pct"], color=GREEN, lw=1.0, ls=":", label="Design slope (+0.28%)")
for xi, r in zip(x, abl):
    v = r["slope_err_pct"]
    va = "bottom" if v >= 0 else "top"
    dy = 0.14 if v >= 0 else -0.14
    a.text(xi, v + dy, f"{v:+.2f}%\n({r['vr_255_v']:.3f}V)", ha="center", va=va,
           fontsize=FS_T - 1.8, color=INK, fontweight="bold" if xi in (3, 5) else "normal")
a.set_xticks(x)
a.set_xticklabels(short_labs, fontsize=FS_T - 1.2)
a.set_ylim(-2.75, 6.3)
a.set_ylabel("ramp slope error vs ADR 0025 grid [%]", fontsize=FS_S)
a.grid(True, axis="y", color="#EAEAEA", lw=0.6)
a.legend(loc="upper left", fontsize=FS_T - 1.3, frameon=False)
a.set_title("(a) Slope from schematic to layout",
            fontsize=FS_S - 0.4, loc="left", pad=10)

# (b) MIM corner tracking: Fixed-I PEX vs Pre-All vs Full Co-PEX (Magic & kpex)
b = fig.add_subplot(gs[1])
corners = ["MIM ss\n(+10% C)", "MIM typ\n(nom C)", "MIM ff\n(−10% C)"]
xc = np.arange(3)
fix_i = [rp_pex["mimss"]["slope_err_pct"], rp_pex["level"]["slope_err_pct"], rp_pex["mimff"]["slope_err_pct"]]
pre_ch = [ch["pre_chain_ss"]["slope_err_pct"], ch["pre_chain_typical"]["slope_err_pct"], ch["pre_chain_ff"]["slope_err_pct"]]
pex_ch_m = [ch["pex_chain_magic_ss"]["slope_err_pct"], ch["pex_chain_magic_typical"]["slope_err_pct"], ch["pex_chain_magic_ff"]["slope_err_pct"]]

b.plot(xc, fix_i, "s--", color=RED, lw=1.6, ms=6, label=f"Fixed-I PEX ({max(fix_i) - min(fix_i):.2f}% p-p)")
b.plot(xc, pre_ch, "d:", color=GREY, lw=1.6, ms=6, label=f"Pre chain ({max(pre_ch) - min(pre_ch):.2f}% p-p)")
b.plot(xc, pex_ch_m, "o-", color=BLUE, lw=2.0, ms=6.5, label=f"Co-PEX ({max(pex_ch_m) - min(pex_ch_m):.2f}% p-p)")
for xi, vm in zip(xc, pex_ch_m):
    b.text(xi, vm + 0.55, f"{vm:+.2f}%", ha="center", va="bottom", fontsize=FS_T - 1.5, color=BLUE, fontweight="bold")
b.axhline(0.0, color=INK, lw=0.7, alpha=0.5)
b.set_xlim(-0.3, 2.3)
b.set_xticks(xc)
b.set_xticklabels(corners, fontsize=FS_T - 0.8)
b.set_ylim(-12.0, 12.0)
b.set_ylabel("ramp slope error vs grid [%]", fontsize=FS_S)
b.grid(True, color="#EAEAEA", lw=0.6)
b.legend(loc="lower right", fontsize=FS_T - 1.5, frameon=True, framealpha=0.92, edgecolor="none")
b.set_title("(b) Slope at the ±10% MIM corners",
            fontsize=FS_S - 0.4, loc="left", pad=10)

# (c) Full Co-PEX 4-cell macro code transfer (src phase, T0 = 60 us)
c = fig.add_subplot(gs[2])
VRL = S["grid"]["vr_lo"]
LSB = S["grid"]["lsb"]
vin_pre = VRL + L_pre["pos"] * LSB
vin_pex = VRL + L_pex["pos"] * LSB
vv = np.linspace(0.40, 2.12, 50)
c.plot(vv, (vv - VRL) / LSB, color=GREY, lw=1.0, ls="--", label="ADR 0025 ideal grid")
c.plot(vin_pre, L_pre["code_src"], "s", color=GREEN, ms=4.2, alpha=0.75,
       label=f"Pre src (0.5–2.0 V: {s_pre['showp_s']['codes'][0]}..{s_pre['showp_s']['codes'][3]})")
c.plot(vin_pex, L_pex["code_src"], "o", color=BLUE, ms=4.5,
       label=f"Co-PEX (0.5–2.0 V: {s_pex['showp_s']['codes'][0]}..{s_pex['showp_s']['codes'][3]})")
for v in (0.5, 2.0):
    c.axvline(v, color=ORANGE, lw=0.8, ls=":")
c.axhline(254, color=RED, lw=0.9, ls="--")
c.text(0.43, 248, "254 = last valid code (26 codes room)", color=RED, fontsize=FS_T - 1.5, va="top")
c.text(1.25, 22, f"Co-PEX src: 9/9 PASS\nINL {s_pex['src_inl_lsb']:.3f} LSB | XT {s_pex['xts_d24_lsb']:.3f} LSB",
       ha="center", fontsize=FS_T - 1.3, color=BLUE, fontweight="bold",
       bbox=dict(boxstyle="round,pad=0.35", fc="#EEF4FB", ec=BLUE, lw=0.9))
c.set_xlim(0.38, 2.15)
c.set_ylim(-5, 265)
c.set_xlabel("$V_{IN}$ [V]", fontsize=FS_S)
c.set_ylabel("ADC output code", fontsize=FS_S)
c.grid(True, color="#EAEAEA", lw=0.6)
c.legend(loc="upper left", fontsize=FS_T - 1.6, frameon=True, framealpha=0.92, edgecolor="none",
         bbox_to_anchor=(0.01, 0.90))
c.set_title("(c) 4-cell macro transfer, co-PEX with interm. ic_source",
            fontsize=FS_S - 0.4, loc="left", pad=10)

save_fig(fig, "ramp_simple_pex_06_copex_ablation")
