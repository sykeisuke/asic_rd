"""fig06_chain -- the ramp chain: ic_source's current -> ramp_simple's slope -> codes on the ADR 0025 grid.

Four cells (the frozen v5 Analog_top bench) converting on ramp_simple fed by the REAL ic_source
(T0 = 60 us), against the same bench on an ideal ramp at the pre-roll level: the `src` phase of
ramp-simple. Data: data/src_levels.csv (work/adc4/c*_s, c*_pi of the src run named in
data/record.json), data/record.json (ramp-simple and ic-source records).
"""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FILL_BLUE, FILL_ORANGE, FS, FS_S, FS_T, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
R = json.load(open(os.path.join(D, "record.json")))
L = np.genfromtxt(os.path.join(D, "src_levels.csv"), delimiter=",", names=True)
new = "new_adc4_src_inl_lsb" in R
g = (lambda k: R["new_" + k]) if new else (lambda k: R[k])
LSB = R["size_lsb_mv"] * 1e-3
VRL = float(L["vr_lo"][0])
vin = L["vr_lo"] + L["pos"] * L["lsb"]

fig = plt.figure(figsize=(17, 5.4))
# ---------------------------------------------------------------- (a) the chain, as numbers
a = fig.add_axes([0.0, 0.05, 0.30, 0.9])
a.axis("off")
a.set_xlim(0, 10)
a.set_ylim(0, 10)


def box(y, title, lines, col, fill):
    a.add_patch(plt.Rectangle((0.3, y), 9.2, 2.3, fc=fill, ec=col, lw=1.6))
    a.text(0.55, y + 1.95, title, fontsize=FS, color=col, va="top")
    a.text(0.55, y + 1.25, lines, fontsize=FS_T, color=INK, va="top", linespacing=1.35)


box(7.5, "ic_source", "I = %.4f µA, %+.2f %% vs $C_U V_{REF} f_{CLK}$ = %.4f µA\nPVT %+.2f..%+.2f %%, mismatch 3σ %.2f %%"
    % (R["ic_nom_i_out_ua"], R["ic_nom_i_err_pct"], R["ic_nom_i_ideal_ua"], R["ic_pvt_i_err_min_pct"],
       R["ic_pvt_i_err_max_pct"], R["ic_mc_i_3sigma_pct"]), BLUE, FILL_BLUE)
box(4.4, "ramp_simple", "73 × 54.52 fF, %.2f pF with the cells; design slope %.2f mV/µs\n(+%.2f %% vs the grid)"
    % (R["size_c_total_pf"], R["size_slope_mv_us"], R["size_slope_err_design_pct"]), ORANGE, FILL_ORANGE)
box(1.3, "codes, ADR 0025 grid", "LSB %.3f mV, reset %.3f V, count 0 at TR\nslope in the frozen v5 macro %+.2f %% vs grid; INL %.3f LSB"
    % (R["size_lsb_mv"], VRL, g("adc4_showp_s_ramp_slope_err_pct"), g("adc4_src_inl_lsb")), INK, "#F2F2F2")
for y in (7.5, 4.4):
    a.annotate("", xy=(4.9, y - 0.8), xytext=(4.9, y), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.6))

# ---------------------------------------------------------------- (b) transfer on the real source
b = fig.add_axes([0.37, 0.14, 0.28, 0.76])
vv = np.linspace(0.40, 2.12, 50)
b.plot(vv, (vv - VRL) / LSB, color=GREY, lw=1.0, ls="--", label="grid: (V$_{IN}$ − %.3f V) / %.3f mV"
       % (VRL, 1e3 * LSB))
b.plot(vin, L["code_src"], "o", color=BLUE, ms=4.5, label="code, real ic_source (%d levels)" % len(vin))
for v in (0.5, 2.0):
    b.axvline(v, color=ORANGE, lw=0.8, ls=":")
b.axhline(254, color=RED, lw=0.8, ls=":")
b.text(0.42, 246, "254 = last valid code", fontsize=FS_T, color=RED, va="top")
pts = [(0.503, 13), (1.0, 87), (1.5, 161), (1.995, 234)]
b.set_xlabel("$V_{IN}$ (V)")
b.set_ylabel("code")
b.set_xlim(0.38, 2.15)
b.set_ylim(-5, 262)
b.legend(loc="upper left", fontsize=FS_T, frameon=False, bbox_to_anchor=(0.0, 0.93))
b.text(1.25, 15, "window 0.5–2.0 V: codes %d..%d" % (g("adc4_showp_s_code0"), g("adc4_showp_s_code3")),
       fontsize=FS_T, color=ORANGE, ha="center")

# ---------------------------------------------------------------- (c) real source minus ideal ramp
c = fig.add_axes([0.72, 0.14, 0.27, 0.76])
dl = L["err_src_lsb"] - L["err_ideal_lsb"]
p = np.polyfit(L["pos"], dl, 1)
c.plot(L["pos"], dl - np.polyval(p, L["pos"]), "o-", color=BLUE, ms=4, lw=1.3)
for s in (-1, 1):
    c.axhline(0.30 * s, color=RED, lw=1.0, ls="--")
c.text(5, 0.31, "gate ±0.30 LSB (R6, ADR 0025)", color=RED, fontsize=FS_T, va="bottom")
c.set_ylim(-0.4, 0.4)
c.set_xlabel("input position (LSB above the reset level)")
c.set_ylabel("real source − ideal ramp, after line (LSB)")
c.set_title("gain %+.2f %% (codes/V), offset %+.2f LSB, INL %.3f LSB"
            % (g("adc4_src_gain_err_pct"), g("adc4_src_offset_lsb"), g("adc4_src_inl_lsb")), fontsize=FS_S,
            loc="left")
save_fig(fig, "ramp_simple_06_chain")
