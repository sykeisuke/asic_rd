"""latch_04_pvt -- the latch at 45 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V; slow d
10.4 ns, clock edge 0.5 ns, q into 50 fF), the opt-in `pvt` phase of the latch target
(bench_pvt.py: bench.py's drive and aperture benches at every cell, check-pvt.awk).

Heat maps (rows = corner, columns = temperature x supply), worst cell boxed:
(a) clock-to-q (fall), gate <= 20 ns; (b) q 90-10 % fall into 50 fF, gate <= 2.15 ns;
(c) slowest clock-to-q of the aperture runs (at the decision boundary, 1 fs), gate < 75 ns,
    with every run's single-fall verdict; (d) clocked DVDD power (the larger of d high / low).
Data: data/pvt.csv, data/record_pvt.json.
"""
import csv
import json

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from style import FS, FS_S, FS_T, GREEN, INK, RED, save_fig  # noqa: E402

P = list(csv.DictReader(open("data/pvt.csv")))
REC = json.load(open("data/record_pvt.json"))
assert len(P) == 45
CORN = ["ff", "fs", "typical", "sf", "ss"]
TEMPS, VDDS = ["0", "27", "85"], ["3", "3.3", "3.6"]
COLS = [(t, v) for t in TEMPS for v in VDDS]


def grid(fn):
    a = np.full((5, 9), np.nan)
    for r in P:
        a[CORN.index(r["corner"]), COLS.index((r["temp"], r["vdd"]))] = fn(r)
    return a


fl = lambda r, k: float(r[k])
PANELS = [
    ("(a) clock-to-q, fall (ns);  gate ≤ 20 ns", lambda r: max(fl(r, "tcq_f1_ns"), fl(r, "tcq_f0_ns")), "%.2f", "Blues"),
    ("(b) q 90-10 % fall into 50 fF (ns);  gate ≤ 2.15 ns",
     lambda r: max(fl(r, "q_edge_f1_ns"), fl(r, "q_edge_f0_ns")), "%.2f", "Blues"),
    ("(c) clock-to-q at the aperture boundary (ns);  gate < 75 ns", lambda r: fl(r, "ap_tcq_max_ns"), "%.2f", "Blues"),
    ("(d) clocked DVDD power (µW), reported", lambda r: max(fl(r, "p_dhigh_uw"), fl(r, "p_dlow_uw")), "%.1f", "Greens"),
]
fig, axs = plt.subplots(2, 2, figsize=(16, 8.4))
plt.subplots_adjust(hspace=0.5, wspace=0.14)
for ax, (title, fn, fmt, cmap) in zip(axs.flat, PANELS):
    a = grid(fn)
    ax.imshow(a, cmap=cmap, aspect="auto", vmin=np.nanmin(a) * 0.8, vmax=np.nanmax(a) * 1.15)
    for i in range(5):
        for j in range(9):
            ax.text(j, i, fmt % a[i, j], ha="center", va="center", fontsize=FS_T, color=INK)
    i, j = np.unravel_index(np.nanargmax(a), a.shape)
    ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, ec=RED, lw=2.0))
    ax.set_yticks(range(5))
    ax.set_yticklabels(["ff", "fs", "tt", "sf", "ss"], fontsize=FS_S)
    ax.set_xticks(range(9))
    ax.set_xticklabels(["%.1f" % float(v) for _, v in COLS], fontsize=FS_T)
    for k, t in enumerate(TEMPS):
        ax.text(3 * k + 1, -0.75, "%s °C" % t, ha="center", va="bottom", fontsize=FS_T)
        if k:
            ax.axvline(3 * k - 0.5, color="white", lw=3)
    ax.set_xlabel("supply (V)", fontsize=FS_T)
    ax.set_title(title, fontsize=FS_S, loc="left", pad=34)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
# the per-run S7 verdict under (c)
nrun = sum(int(r["ap_n_runs"]) for r in P)
nbad = sum(int(r["ap_n_not_one_fall"]) + int(r["ap_n_runt"]) + int(r["ap_n_back_high"]) + int(r["ap_n_late"])
           for r in P)
axs[1, 0].text(0, 1.0, "", transform=axs[1, 0].transAxes)
fig.text(0.125, 0.02, "S7: q falls exactly once, never rises, no runt, stays low in %d of %d aperture runs "
         "(bisected to 1 fs at every cell);  %s, %d PASS / %d FAIL" % (
             nrun - nbad if nbad == 0 else nrun - nbad, nrun, REC["run"], REC["n_pass"], REC["n_fail"]),
         fontsize=FS_S, color=GREEN if nbad == 0 and REC["n_fail"] == 0 else RED)
save_fig(fig, "latch_04_pvt")
