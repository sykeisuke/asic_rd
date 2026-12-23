"""fig08_layouts -- seven comparator layouts, every one KLayout DRC 0, LVS match and 0 devices
off their nets, against their extracted typical delay. Area: cell or LibreLane die.
Delay from the static trip after kpex extraction, typical; the 11-device cells on their bench
(runs/comparator-pex/20261113T094422Z, 20261115T011534Z), comparator_opt12 at 3.25 uA
(runs/comparator-pex/20261120T195807Z). comparator_pnr1: dout does not fall exactly once.
Data: data/records.json (extract.py)."""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

import lf  # noqa: E402
from style import BLUE, FS_S, FS_T, GREY, INK, PURPLE, RED, save_fig  # noqa: E402

rec = lf.load("records.json")
L = rec["layouts"]
fig, ax = plt.subplots(figsize=(11, 6.2))
ymax = 18.2
for d in L:
    col = BLUE if d["router"] == "generator" else PURPLE
    mk = "s" if d["cell"] == "12-device" else "o"
    clean = d["drc"] == 0 and d["lvs"] == 1 and d["names_unmatched"] == 0
    assert clean, d
    if d["delay"] is None:
        ax.plot(d["area"], ymax - 0.5, marker="x", color=RED, ms=12, mew=2.5)
        ax.text(d["area"] + 25, ymax - 0.5, d["name"] + "\ndout falls more than once", va="center",
                fontsize=FS_T, color=RED)
        continue
    ax.plot(d["area"], d["delay"], marker=mk, color=col, ms=10, ls="none")
    dx, ha = (25, "left") if d["area"] < 1500 else (-25, "right")
    dy = -0.45 if d["name"] == "comparator_opt" else 0.0
    ax.text(d["area"] + dx, d["delay"] + dy, d["name"] + (f"  {d['delay']:.2f} ns"), va="center",
            ha=ha, fontsize=FS_T)
ax.axhline(12.5, color=RED, lw=1.2, ls="--")
ax.text(2080, 12.35, "budget 12.5 ns", ha="right", va="top", fontsize=FS_T, color=RED)
ax.axhline(rec["pre_delay_11dev"], color=GREY, lw=0.8, ls=":")
ax.text(2080, rec["pre_delay_11dev"] + 0.1, f"pre-layout 11-device {rec['pre_delay_11dev']:.2f} ns",
        ha="right", va="bottom", fontsize=FS_T, color=GREY)
ax.axhline(rec["pre_delay_12dev"], color=GREY, lw=0.8, ls="-.")
ax.text(2080, rec["pre_delay_12dev"] + 0.1, f"pre-layout 12-device {rec['pre_delay_12dev']:.2f} ns",
        ha="right", va="bottom", fontsize=FS_T, color=GREY)
ax.set_xlim(400, 2100)
ax.set_ylim(7.5, ymax)
ax.set_xlabel("area (µm²)")
ax.set_ylabel("delay after extraction, typical (ns)")
h = [plt.Line2D([], [], marker="o", color=BLUE, ls="none", ms=9, label="generator-routed"),
     plt.Line2D([], [], marker="o", color=PURPLE, ls="none", ms=9, label="LibreLane-routed"),
     plt.Line2D([], [], marker="s", color=BLUE, ls="none", ms=9, label="12-device cell (retired)")]
ax.legend(handles=h, loc="upper center", fontsize=FS_T, frameon=False, ncol=3,
          bbox_to_anchor=(0.5, 1.08))
ax.text(410, 7.65, "all seven: KLayout DRC 0, LVS match, every device on its nets by name",
        fontsize=FS_T, color=INK)
save_fig(fig, "layout_flow_08_layouts")
