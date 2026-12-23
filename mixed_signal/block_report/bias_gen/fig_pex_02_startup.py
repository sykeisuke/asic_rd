"""bias_gen_pex_02_startup -- typical start-up waveforms: PEX (solid) vs Pre-layout (dashed).

Compares ramp100n, ramp10u, and dead-state release (+ dead_nokick control) at
typical / 27 C / res_typical / 3.3 V.
"""
import csv
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

DATA = os.path.join(HERE, "data")
W_PEX = {c: np.loadtxt(os.path.join(DATA, f"wave_pex_{c}.csv"), delimiter=",", skiprows=1)
         for c in ("ramp100n", "ramp10u", "dead", "dead_nokick")}
W_PRE = {c: np.loadtxt(os.path.join(DATA, f"wave_pre_{c}.csv"), delimiter=",", skiprows=1)
         for c in ("ramp100n", "ramp10u", "dead", "dead_nokick")}
REC_PEX = {r["case"]: r for r in csv.DictReader(open(os.path.join(DATA, "startup_pex.csv")))
           if r["corner"] == "typical" and float(r["temp"]) == 27 and r["rcorner"] == "res_typical"}
REC_PRE = {r["case"]: r for r in csv.DictReader(open(os.path.join(DATA, "startup_pre.csv")))
           if r["corner"] == "typical" and float(r["temp"]) == 27 and r["rcorner"] == "res_typical"}

COLS = [
    ("ramp100n", 0.0, (0, 1.0), "time [µs]", "$V_{DD}$ ramp 0→3.3 V in 100 ns"),
    ("ramp10u", 0.0, (0, 14.0), "time [µs]", "$V_{DD}$ ramp 0→3.3 V in 10 µs"),
    ("dead", 10e-6, (-0.2, 1.0), "time after release [µs]", "forced dead state ($pb=V_{DD}, nb=0$), released"),
]
IMAX = 14.0

fig, axs = plt.subplots(2, 3, figsize=(15.5, 6.8), sharex="col", gridspec_kw=dict(hspace=0.14, wspace=0.22))
for j, (case, t0, win, xl, title) in enumerate(COLS):
    a = W_PEX[case]
    ap = W_PRE[case]
    t = (a[:, 0] - t0) * 1e6
    tp = (ap[:, 0] - t0) * 1e6
    av, ai = axs[0, j], axs[1, j]

    # Pre-layout dashed underneath, PEX solid on top
    av.plot(tp, ap[:, 3], color=PURPLE, lw=1.2, ls="--", alpha=0.55)
    av.plot(tp, ap[:, 2], color=BLUE, lw=1.2, ls="--", alpha=0.55)
    av.plot(tp, ap[:, 4], color=ORANGE, lw=1.2, ls="--", alpha=0.55)
    av.plot(t, a[:, 1], color=GREY, lw=2.0, label="$V_{DD}$")
    av.plot(t, a[:, 3], color=PURPLE, lw=2.0, label="$pb$ (PEX)")
    av.plot(t, a[:, 2], color=BLUE, lw=2.0, label="$nb$ (PEX)")
    av.plot(t, a[:, 4], color=ORANGE, lw=2.0, label="$su$ (PEX)")
    if j == 2:
        av.plot([], [], color=INK, lw=1.2, ls="--", alpha=0.6, label="Pre-layout (dashed)")
    av.set_title(title, fontsize=FS_S, loc="left")
    av.set_ylim(-0.1, 3.5)

    ai.plot(tp, np.abs(ap[:, 5]) * 1e6, color=INK, lw=1.2, ls="--", alpha=0.55)
    ai.plot(tp, np.abs(ap[:, 6]) * 1e6, color=PURPLE, lw=1.2, ls="--", alpha=0.55)
    ai.plot(tp, np.abs(ap[:, 8]) * 1e6, color=BLUE, lw=1.2, ls="--", alpha=0.55)
    ai.plot(t, np.abs(a[:, 5]) * 1e6, color=INK, lw=2.0, label="$I_{core}$ (PEX)")
    ai.plot(t, np.abs(a[:, 6]) * 1e6, color=PURPLE, lw=2.0, label="$I_{CMP0}$ (PEX)")
    ai.plot(t, np.abs(a[:, 8]) * 1e6, color=BLUE, lw=2.0, label="$I_{REF}$ (PEX)")
    ai.set_ylim(0, IMAX)

    inwin = (t >= win[0]) & (t <= win[1])
    if np.max(np.abs(a[inwin, 8])) * 1e6 > IMAX:
        k = int(np.argmax(np.where(inwin, np.abs(a[:, 8]), 0)))
        ai.annotate("$I_{REF}$ peak %.0f µA" % (np.abs(a[k, 8]) * 1e6),
                    xy=(t[k], IMAX), xytext=(t[k] + 0.30 * (win[1] - win[0]), IMAX * 0.72),
                    fontsize=FS_T, color=GREY, va="top", arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))

    r, rp = REC_PEX[case], REC_PRE[case]
    ai.text(0.98, 0.44,
            "PEX $t_{90}$ = %+.3f µs (Pre %+.3f)\nPEX end: %.4f µA (%+.3f %%)"
            % (float(r["t90_us"]), float(rp["t90_us"]), float(r["icore_ua"]), float(r["dev_pct"])),
            transform=ai.transAxes, ha="right", va="center", fontsize=FS_T - 0.5, color=INK)

    if case == "dead":
        b = W_PEX["dead_nokick"]
        tb = (b[:, 0] - t0) * 1e6
        ai.plot(tb, np.abs(b[:, 5]) * 1e6, color=RED, lw=1.6, ls=":", label="$I_{core}$, kick removed (PEX)")
        av.plot(tb, b[:, 2], color=RED, lw=1.6, ls=":", label="$nb$, kick removed (PEX)")
        for ax in (av, ai):
            ax.axvline(0, color=GREY, lw=0.8, ls=":")
    ai.set_xlim(*win)
    ai.set_xlabel(xl, fontsize=FS_S)
    for ax in (av, ai):
        ax.grid(True, color="#E6E6E6", lw=0.6)
        ax.tick_params(labelsize=FS_T)

axs[0, 0].set_ylabel("node voltage [V]", fontsize=FS_S)
axs[1, 0].set_ylabel("current [µA]", fontsize=FS_S)
axs[0, 2].legend(fontsize=FS_T - 0.5, loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False)
axs[1, 2].legend(fontsize=FS_T - 0.5, loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False)
fig.text(0.125, -0.025,
         "typical / 27 °C / res_typical; solid = PEX (Magic CC + drawn S/D + dummies), dashed = Pre-layout. "
         "PEX dead-state $t_{90}$ shifts by +2.8 ns (+20 → +22 ns); ramp100n and ramp10u closely track Pre-layout.",
         fontsize=FS_T, color=GREY)
save_fig(fig, "bias_gen_pex_02_startup")
