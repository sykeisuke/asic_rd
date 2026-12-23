"""fig09_iterations -- the person in the loop, measured: each point is one generator change,
one comparator-layout run (DRC 0, LVS match at every point) and one comparator-pex run.
Hollow red = tried and reverted. Left: comparator_opt (11-device cell, 2026-11-15, from
comparator_d's 15.74 ns). Right: comparator_opt12 (12-device cell, 2026-11-20).
Data: data/records.json steps_opt / steps_opt12 (extract.py; records named in REPORT_OPT.md,
REPORT_OPT12.md)."""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

import lf  # noqa: E402
from style import BLUE, FS_S, FS_T, GREY, RED, save_fig  # noqa: E402

rec = lf.load("records.json")
fig, axes = plt.subplots(1, 2, figsize=(18, 6.0), gridspec_kw=dict(wspace=0.18))
for ax, key, title, start in ((axes[0], "steps_opt", "comparator_opt (11 devices)", 15.74),
                              (axes[1], "steps_opt12", "comparator_opt12 (12 devices, retired)", None)):
    S = rec[key]
    assert all(s["drc"] == 0 and s["lvs"] == 1 for s in S)
    xs, ys = [], []
    if start is not None:
        xs.append(0)
        ys.append(start)
        ax.plot(0, start, "o", color=GREY, ms=8)
    for i, s in enumerate(S, start=1):
        if s["kept"]:
            xs.append(i)
            ys.append(s["delay"])
            ax.plot(i, s["delay"], "o", color=BLUE, ms=9)
        else:
            ax.plot(i, s["delay"], "o", mfc="white", mec=RED, mew=2, ms=9)
    ax.plot(xs, ys, color=BLUE, lw=1.2)
    for i, s in enumerate(S, start=1):
        ax.text(i, s["delay"] + 0.12, f"{s['delay']:.2f}", ha="center", va="bottom", fontsize=FS_T)
    ax.axhline(12.5, color=RED, lw=1.1, ls="--")
    ax.set_xticks(range(0 if start else 1, len(S) + 1))
    labs = ([ "comparator_d" ] if start else []) + [s["label"] for s in S]
    ax.set_xticklabels(labs, rotation=35, ha="right", fontsize=FS_T)
    ax.set_ylabel("typical delay after extraction (ns)")
    ax.set_ylim(12.0, 16.2)
    ax.set_title(title, fontsize=FS_S, loc="left")
axes[0].text(0.02, 0.04, "budget 12.5 ns", transform=axes[0].transAxes, color=RED, fontsize=FS_T)
axes[1].plot([], [], "o", mfc="white", mec=RED, mew=2, label="tried, reverted")
axes[1].plot([], [], "o", color=BLUE, label="kept")
axes[1].legend(fontsize=FS_T, frameon=False, loc="upper right")
save_fig(fig, "layout_flow_09_iterations")
