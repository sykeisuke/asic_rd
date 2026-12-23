"""bias_gen_02_startup -- typical start-up waveforms (typical / 27 C / res_typical).

Waveforms: data/wave_*.csv <- waves.py (the bench deck of verify_bg.py's startup phase
re-simulated with wrdata). t90 and the final core current of the same cell: the record
runs/bias-gen/20261222T015024Z (data/startup.csv <- bias_gen/data/verify_startup.csv).
"""
import csv
import os

import matplotlib.pyplot as plt
import numpy as np

import style
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
W = {c: np.loadtxt(os.path.join(DATA, f"wave_{c}.csv"), delimiter=",", skiprows=1)
     for c in ("ramp100n", "ramp10u", "dead", "dead_nokick")}
REC = {r["case"]: r for r in csv.DictReader(open(os.path.join(DATA, "startup.csv")))
       if r["corner"] == "typical" and r["temp"] == "27" and r["rcorner"] == "res_typical"}

# (case, t0 of the x axis, window, x label, title)
COLS = [("ramp100n", 0.0, (0, 1.0), "time [µs]", "$V_{DD}$ ramp 0→3.3 V in 100 ns"),
        ("ramp10u", 0.0, (0, 14.0), "time [µs]", "$V_{DD}$ ramp 0→3.3 V in 10 µs"),
        ("dead", 10e-6, (-0.2, 1.0), "time after release [µs]", "forced dead state ($pb$ = $V_{DD}$, $nb$ = 0), released")]
IMAX = 14.0

fig, axs = plt.subplots(2, 3, figsize=(15, 6.6), sharex="col", gridspec_kw=dict(hspace=0.12, wspace=0.22))
for j, (case, t0, win, xl, title) in enumerate(COLS):
    a = W[case]
    t = (a[:, 0] - t0) * 1e6
    av, ai = axs[0, j], axs[1, j]
    av.plot(t, a[:, 1], color=GREY, lw=2.0, label="$V_{DD}$")
    av.plot(t, a[:, 3], color=PURPLE, lw=2.0, label="$pb$")
    av.plot(t, a[:, 2], color=BLUE, lw=2.0, label="$nb$")
    av.plot(t, a[:, 4], color=ORANGE, lw=2.0, label="$su$")
    av.set_title(title, fontsize=FS_S, loc="left")
    av.set_ylim(-0.1, 3.5)
    ic = np.abs(a[:, 5]) * 1e6
    ai.plot(t, ic, color=INK, lw=2.0, label="$I_{core}$ (XMN1)")
    ai.plot(t, np.abs(a[:, 6]) * 1e6, color=PURPLE, lw=2.0, label="$I_{CMP0}$")
    ai.plot(t, np.abs(a[:, 8]) * 1e6, color=BLUE, lw=2.0, label="$I_{REF}$")
    ai.set_ylim(0, IMAX)
    inwin = (t >= win[0]) & (t <= win[1])
    if np.max(np.abs(a[inwin, 8])) * 1e6 > IMAX:
        k = int(np.argmax(np.where(inwin, np.abs(a[:, 8]), 0)))
        ai.annotate("$I_{REF}$ peak %.0f µA" % (np.abs(a[k, 8]) * 1e6), xy=(t[k], IMAX), xytext=(t[k] + 0.3 * (win[1] - win[0]), IMAX * 0.72),
                    fontsize=FS_T, color=GREY, va="top", arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
    r = REC[case]
    t90 = float(r["t90_us"])
    ai.text(0.98, 0.42, "$t_{90}$ = %+.3f µs\nend: %.4f µA (%+.3f %%)" % (t90, float(r["icore_ua"]), float(r["dev_pct"])),
            transform=ai.transAxes, ha="right", va="center", fontsize=FS_T, color=INK)
    if case == "dead":
        b = W["dead_nokick"]
        tb = (b[:, 0] - t0) * 1e6
        ai.plot(tb, np.abs(b[:, 5]) * 1e6, color=RED, lw=1.6, ls="--", label="$I_{core}$, kick device removed")
        av.plot(tb, b[:, 2], color=RED, lw=1.6, ls="--", label="$nb$, kick device removed")
        for ax in (av, ai):
            ax.axvline(0, color=GREY, lw=0.8, ls=":")
    ai.set_xlim(*win)
    ai.set_xlabel(xl, fontsize=FS_S)
    for ax in (av, ai):
        ax.grid(True, color="#E6E6E6", lw=0.6)
        ax.tick_params(labelsize=FS_T)
axs[0, 0].set_ylabel("node voltage [V]", fontsize=FS_S)
axs[1, 0].set_ylabel("current [µA]", fontsize=FS_S)
axs[0, 2].legend(fontsize=FS_T, loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False)
axs[1, 2].legend(fontsize=FS_T, loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False)
fig.text(0.125, -0.02, "typical / 27 °C / res_typical; $t_{90}$: core current reaches 90 % of its final value, from the end of "
         "the supply ramp or the release; end: core current at the end of the run vs the operating point (gate ±1 %).\n"
         "Output currents ($I_{CMP0}$, $I_{REF}$) shown as the mean of two consecutive time steps (the bench's ammeters ring step to step).",
         fontsize=FS_T, color=GREY)
save_fig(fig, "bias_gen_02_startup")
