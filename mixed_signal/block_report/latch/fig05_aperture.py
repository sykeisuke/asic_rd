"""latch_05_aperture -- dout's edge moved across the sampling edge and bisected onto the
decision boundary to 1 fs.

(a) q at typical for dout 1e-11 / 1e-13 / 1e-15 s before the boundary (decided at the
    125 ns edge, later the closer it is: the master latch resolves) and after it (decided
    cleanly at the next edge, 175 ns): one fall in every case. Waveforms of the pvt phase
    (data/wave_aperture.npz, work/pvt_apwave_*).
(b) clock-to-q against the distance from the boundary, the decided-early side, at the three
    corner cells of the record (data/aperture.csv, runs/latch/20261119T003808Z) and at the
    45 PVT cells (data/pvt_aperture.csv, grey); slope = resolution time constant tau.
"""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

AP = list(csv.DictReader(open("data/aperture.csv")))
M = json.load(open("data/record.json"))["metrics"]
HAVE_PVT = os.path.exists("data/wave_aperture.npz") and os.path.exists("data/pvt_aperture.csv")

fig = plt.figure(figsize=(16, 6.0))
axa = fig.add_axes([0.06, 0.13, 0.48, 0.80])
axb = fig.add_axes([0.63, 0.13, 0.35, 0.80])

# ---------------- (a)
if HAVE_PVT:
    W = np.load("data/wave_aperture.npz")
    offs = [("-1e-11", BLUE, "−10 ps"), ("-1e-13", ORANGE, "−0.1 ps"), ("-1e-15", RED, "−1 fs"),
            ("+1e-15", GREEN, "+1 fs (next edge)")]
    # broken time axis: the 125 ns edge and the 175 ns edge side by side
    for key, col, lab in offs:
        t = W["t_" + key] * 1e9
        q = W["q_" + key]
        for (x0, x1), dx in (((124.8, 126.6), 0.0), ((174.8, 176.6), -48.0)):
            m = (t >= x0) & (t <= x1)
            axa.plot(t[m] + dx, q[m], color=col, lw=1.6, label=lab if dx == 0 else None)
    t = W["t_-1e-15"] * 1e9
    clk = W["clk_-1e-15"]
    for (x0, x1), dx in (((124.8, 126.6), 0.0), ((174.8, 176.6), -48.0)):
        m = (t >= x0) & (t <= x1)
        axa.plot(t[m] + dx, clk[m], color=GREY, lw=1.0, ls="--", label="clk" if dx == 0 else None)
    axa.axvline(126.7, color=INK, lw=0.8)
    axa.set_xticks([125, 125.5, 126, 126.5, 127, 127.5, 128, 128.5])
    axa.set_xticklabels(["125", "125.5", "126", "126.5", "175", "175.5", "176", "176.5"])
    axa.set_xlim(124.8, 128.6)
    axa.text(125.0, 3.55, "sampling edge 125 ns", fontsize=FS_T)
    axa.text(127.0, 3.55, "next edge 175 ns", fontsize=FS_T)
    # in the empty area right of the 175 ns edge, clear of the clk ramp and the q curves
    axa.legend(fontsize=FS_T, frameon=False, loc="center left", bbox_to_anchor=(0.77, 0.45),
               title="dout edge vs boundary", title_fontsize=FS_T)
else:
    axa.text(0.5, 0.5, "pvt phase not run", ha="center", transform=axa.transAxes)
    axa.set_xlim(124.8, 128.6)
axa.set_ylim(-0.2, 3.8)
axa.set_xlabel("time (ns)", fontsize=FS_S)
axa.set_ylabel("q (V), typical", fontsize=FS_S)
axa.tick_params(labelsize=FS_T)
axa.text(124.8, 3.95, "(a)", fontsize=FS, va="bottom")

# ---------------- (b)
CELLS = [("ap_typ_slow", "tt 27 °C 3.3 V", BLUE, "typ_slow"), ("ap_ss0_slow", "ss 0 °C 3.0 V", RED, "ss0_slow"),
         ("ap_ff85_slow", "ff 85 °C 3.6 V", GREEN, "ff85_slow")]
if HAVE_PVT:
    PA = list(csv.DictReader(open("data/pvt_aperture.csv")))
    xs = [abs(float(r["offset_s"])) for r in PA if r["offset_s"] != "nan" and float(r["offset_s"]) < 0]
    ys = [float(r["tcq_ns"]) for r in PA if r["offset_s"] != "nan" and float(r["offset_s"]) < 0]
    axb.scatter(xs, ys, s=10, color=GREY, alpha=0.5, label="45 PVT cells", zorder=2)
for pre, lab, col, mk in CELLS:
    rr = [r for r in AP if r["tag"].startswith(pre + "_n") and float(r["offset_s"]) < 0]
    x = np.array([abs(float(r["offset_s"])) for r in rr])
    y = np.array([float(r["tcq_ns"]) for r in rr])
    o = np.argsort(x)
    axb.plot(x[o], y[o], "o-", color=col, ms=5, lw=1.2,
             label="%s  τ = %.1f ps" % (lab, M["aperture_%s_tau_ps" % mk]), zorder=3)
axb.set_xscale("log")
axb.invert_xaxis()
axb.set_xlabel("dout edge before the boundary (s)", fontsize=FS_S)
axb.set_ylabel("clock-to-q (ns)", fontsize=FS_S)
axb.tick_params(labelsize=FS_T)
axb.legend(fontsize=FS_T, frameon=False, loc="upper left")
axb.text(0.0, 1.02, "(b)", transform=axb.transAxes, fontsize=FS, va="bottom")
save_fig(fig, "latch_05_aperture")
