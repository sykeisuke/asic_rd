"""fig05_mc -- ic_source local mismatch, 100 draws at typical (70 us transients from a cold supply):
the current error and the start-up time of every draw. Gates: 3 sigma <= 2.0 % (R13), start-up
<= 60 us (R7); the slow sum (3 sigma + PVT below the mean + 2 % duty x R9) <= the ramp's 2.0 %.

Data: data/mc.csv, data/mc_start.csv, data/record.json (runs/ic-source/20261106T052524Z).
"""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import FS_S, FS_T, GREEN, GREY, INK, PURPLE, RED, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
R = json.load(open(os.path.join(D, "record.json")))
e = np.loadtxt(os.path.join(D, "mc.csv"), skiprows=1)
ts = np.loadtxt(os.path.join(D, "mc_start.csv"), delimiter=",", skiprows=1)[:, 1]
mu, sd = e.mean(), e.std(ddof=1)

fig, ax = plt.subplots(1, 2, figsize=(15, 4.8), gridspec_kw=dict(wspace=0.25))
a = ax[0]
a.hist(e, bins=np.arange(-0.6, 2.41, 0.15), color=PURPLE, alpha=0.75, edgecolor="white")
a.axvline(mu, color=INK, lw=1.0)
for s in (-1, 1):
    a.axvline(mu + 3 * sd * s, color=PURPLE, lw=1.0, ls="--")
a.text(mu + 0.04, a.get_ylim()[1] * 0.95, "mean %+.2f %%" % mu, fontsize=FS_T, va="top")
a.text(mu + 3 * sd + 0.04, a.get_ylim()[1] * 0.80, "+3σ\n%.2f %%" % (3 * sd), fontsize=FS_T, color=PURPLE, va="top")
a.set_xlabel("current vs $C_U V_{REF} f_{CLK}$ (%)")
a.set_ylabel("draws")
a.set_title("(a) 100 draws: σ %.2f %%, 3σ %.2f %% (gate ≤ 2.0 %%); slowest sum %.3f %% ≤ 2.0 %%"
            % (sd, 3 * sd, R["slow_total_pct"]), fontsize=FS_S, loc="left")

b = ax[1]
b.hist(ts, bins=np.arange(20, 62, 2.0), color=GREEN, alpha=0.75, edgecolor="white")
b.axvline(60, color=RED, lw=1.2, ls="--")
b.text(59.3, b.get_ylim()[1] * 0.9, "gate 60 µs (R7)", color=RED, ha="right", fontsize=FS_T)
b.axvline(np.median(ts), color=INK, lw=1.0)
b.text(np.median(ts) + 0.5, b.get_ylim()[1] * 0.6, "median %.1f µs" % np.median(ts), fontsize=FS_T)
b.set_xlabel("start-up to 1 % of the final current (µs)")
b.set_ylabel("draws")
b.set_title("(b) worst %.1f µs; %d of %d draws over 30 µs" % (ts.max(), int((ts > 30).sum()), len(ts)),
            fontsize=FS_S, loc="left")
save_fig(fig, "ic_source_05_mc")
