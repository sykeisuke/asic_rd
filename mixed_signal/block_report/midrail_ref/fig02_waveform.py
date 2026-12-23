"""midref_02_waveform -- V_REF through one cell's S0' event (netlist S2) and its recovery,
typical / 27 C / 3.3 V, ideal 12.36 uA bias.

data/wave_kick_c*.csv <- waves.py (midrail_ref/tb_kick.spice re-simulated with wrdata; its
measures equal the record's typical row of verify_kick.json). Bench: S0' and S0 close
together at t_K = 1 us; one cell's 54.52 fF MIM + 17.12 fF top-plate parasitic. Case 1: the
plate starts at V_DD/2 + 1.34 V, the other plate goes to 2.0 V (V_REF sinks the charge);
case 2: V_DD/2 + 0.10 V and 0.5 V (V_REF sources it). Peak, return to 1/2 LSB and charge
from runs/midrail-ref/20261217T013936Z (data/pvt_kick.csv); the V_DD/2 error is the op record.
"""
import csv
import json
import os

import matplotlib.pyplot as plt
import numpy as np

import style
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "data", "summary.json")))
LSB = S["lsb_mv"]
VH = 3.3 / 2
K = {int(r["case"]): r for r in csv.DictReader(open(os.path.join(HERE, "data", "pvt_kick.csv")))
     if r["corner"] == "typical" and r["temp"] == "27" and r["vdd"] == "3.3" and r["bias"] == "1"}
TK = 1e-6

fig, axs = plt.subplots(2, 2, figsize=(15, 7.4), sharex=True, gridspec_kw=dict(hspace=0.15, wspace=0.18))
for j, (c, title) in enumerate(((1, "case 1: $V_{REF}$ sinks the plate's charge"),
                                (2, "case 2: $V_{REF}$ sources it"))):
    a = np.loadtxt(os.path.join(HERE, "data", f"wave_kick_c{c}.csv"), delimiter=",", skiprows=1)
    t = (a[:, 0] - TK) * 1e9
    e = (a[:, 1] - VH) * 1e3                       # mV from V_DD/2
    v0 = (S["v0_typ"] - VH) * 1e3
    k = K[c]
    for ax in axs[:, j]:
        ax.axvline(0, color=GREY, lw=0.8, ls=":")
        ax.axhline(0, color=GREY, lw=0.8)
        ax.plot(t, e, color=ORANGE, lw=2.0)
        ax.grid(True, color="#E6E6E6", lw=0.6)
        ax.tick_params(labelsize=FS_T)
    ax = axs[0, j]
    ax.set_title(title, fontsize=FS_S, loc="left")
    ip = int(np.argmax(np.abs(e - v0) * (t >= 0)))
    ax.annotate("peak %.1f mV from the settled level" % float(k["pk_mv"]), xy=(t[ip], e[ip]), xytext=(60, e[ip] * 0.6),
                fontsize=FS_T, arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
    ax.text(0.98, 0.9 if c == 1 else 0.3, "charge through $S_0$′ %+.1f fC" % float(k["q_fc"]), transform=ax.transAxes,
            ha="right", va="top", fontsize=FS_T)
    ax = axs[1, j]
    ax.axhspan(v0 - LSB / 2, v0 + LSB / 2, color="#E7F4EC", zorder=0)
    ax.axhline(v0, color=GREEN, lw=1.0, ls="--")
    ts = float(k["ts_ns"])
    ax.axvline(ts, color=BLUE, lw=1.2, ls="--")
    ax.text(ts + 4, v0 + LSB / 2 + 0.6, "within ½ LSB after %.1f ns" % ts, fontsize=FS_T, color=BLUE)
    ax.text(298, v0 - LSB / 2 - 0.5, "±½ LSB (%.2f mV) around the settled level" % (LSB / 2), fontsize=FS_T,
            color=GREEN, ha="right", va="top")
    ax.text(298, 0.4, "$V_{DD}$/2 = 1.650 V", fontsize=FS_T, color=GREY, ha="right", va="bottom")
    ax.text(298, v0 + 0.35, "settled: %+.2f mV ($V_{DD}$/2 error)" % v0, fontsize=FS_T, color=INK, ha="right",
            va="bottom")
    ax.set_ylim(v0 - 8, v0 + 8)
    ax.set_xlabel("time after $S_0$′ closes [ns]", fontsize=FS_S)
    ax.set_xlim(-20, 300)
    ax.text(298, v0 - 7.4, "residual at 250 / 300 ns ≤ %.4f mV" % float(k["rr_mv"]), fontsize=FS_T, color=INK,
            ha="right")
axs[0, 0].set_ylabel("$V_{REF}$ − $V_{DD}$/2 [mV]", fontsize=FS_S)
axs[1, 0].set_ylabel("zoom [mV]", fontsize=FS_S)
fig.text(0.125, 0.0, "Typical / 27 °C / 3.3 V, ideal $I_B$ 12.36 µA; one cell's 54.52 fF MIM; LSB = 1.5 V / 256 = %.2f mV "
         "(the block's grid). Gate: back within ½ LSB in ≤ 250 ns." % LSB, fontsize=FS_T, color=GREY)
save_fig(fig, "midref_02_waveform")
