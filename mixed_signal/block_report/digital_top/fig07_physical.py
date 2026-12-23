"""fig07 -- timing slack per corner of the routed digital block (and of the chip once data/chip.json is filled); cell counts."""
import matplotlib.pyplot as plt
import numpy as np

import style

style.set_block(__file__)
import dg  # noqa: E402
from style import BLUE, FS_S, FS_T, GREEN, GREY, ORANGE, PURPLE, RED  # noqa: E402

P, C = dg.load("phys.json"), dg.load("chip.json")
chip = len(C.get("setup", [])) == 9 and len(C.get("hold", [])) == 9
x = np.arange(9)
w = 0.38 if chip else 0.6
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8))
for ax, kind, lim in ((a1, "setup", 56), (a2, "hold", 0.8 if not chip else 1.25 * max(P["hold"] + C["hold"]))):
    for s, vals, col, lab in ((-1, P[kind], GREEN, "digital block alone"), (1, C.get(kind), BLUE, "inside the chip")):
        if s == 1 and not chip:
            continue
        xx = x + (s * w / 2 if chip else 0)
        ax.bar(xx, vals, w, color=col, label=lab)
        for i in (0, 3, 6) if chip else range(9):
            ax.text(xx[i], vals[i], ("%.1f" if kind == "setup" else "%.2f") % vals[i], ha="center", va="bottom", fontsize=FS_T, color=col, zorder=5, bbox=dict(fc="white", ec="none", pad=0.4))
    ax.set_xticks(x)
    ax.set_xticklabels(["min", "nom", "max"] * 3, fontsize=FS_T)
    for g, lab in enumerate(["slow, 125 °C\n3.0 V", "typical, 25 °C\n3.3 V", "fast, −40 °C\n3.6 V"]):
        ax.text(3 * g + 1, -0.12, lab, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=FS_S)
    ax.set_ylabel("worst %s slack (ns)" % kind, fontsize=FS_S)
    ax.set_ylim(0, lim)
    ax.tick_params(axis="y", labelsize=FS_S)
a1.axhline(50, color=GREY, lw=0.9, ls=":")
a1.text(8.4, 50.6, "clock period 50 ns", fontsize=FS_T, color=GREY, ha="right", va="bottom")
if chip:
    a2.legend(fontsize=FS_T, frameon=False, loc="upper right")
fig.tight_layout()
dg.save(fig, "digital_07a_timing")

fig, ax = plt.subplots(figsize=(8, 3.4))
names = ["flip-flops", "logic gates", "clock buffers", "timing-repair buffers", "tie cells", "well taps"]
vals = [P[k] for k in ("flops", "logic", "clock", "timing_buf", "tie", "tap")]
ax.barh(names[::-1], vals[::-1], color=[GREEN, BLUE, PURPLE, ORANGE, GREY, "#C8C8C8"][::-1])
for i, v in enumerate(vals[::-1]):
    ax.text(v + 5, i, str(v), va="center", fontsize=FS_S)
ax.set_xlabel("cells in the routed block", fontsize=FS_S)
ax.set_xlim(0, 490)
ax.tick_params(labelsize=FS_S)
fig.tight_layout()
dg.save(fig, "digital_07b_cells")
