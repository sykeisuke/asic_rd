"""fig_s7_iterate -- slide 7: flow B steered to the delay budget. Each layout's own layout + PEX run:
comparator_d  runs/comparator-pex/20261113T094422Z      comparator_opt  runs/comparator-pex/20261115T011534Z
comparator_opt12 runs/comparator-pex/20261120T195807Z   comparator_sk   runs/comparator-pex/20261217T050211Z
Step descriptions: misc/REPORT_OPT.md, REPORT_OPT12.md, REPORT_SK.md."""
import numpy as np
from matplotlib.patches import Patch

import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import lc  # noqa: E402

fig = K.slide("Only the generator flow was steered to the budget")
p1 = K.panel(fig, 0.025, 0.560, 1, "Delay: schematic vs extracted layout (typical, 3.25 µA)")
p2 = K.panel(fig, 0.575, 0.975, 2, "What a person changed, run by run")
K.arrow(fig, 0.5675)

pts = [  # name, circuit, pex run key, metric prefix, layout run key, area key
    ("comparator_d", "11 dev.", "bc_pex", "hand", "bc_layout", "comparator_d_area_um2"),
    ("comparator_opt", "11 dev.", "opt_pex", "opt", "opt_layout", "comparator_opt_area_um2"),
    ("comparator_opt12", "12 dev.*", "opt12_pex", "opt12", "opt12_layout", "comparator_opt12_area_um2"),
    ("comparator_sk", "macro cell**", "sk_pex", "sk", "sk_layout", "comparator_sk_area_um2"),
]
pre = [lc.m(r, "pex_pre_tt_delay_max_ns") for _, _, r, _, _, _ in pts]
ext = [lc.m(r, "pex_%s_tt_delay_max_ns" % k) for _, _, r, k, _, _ in pts]
area = [lc.m(lr, ak) for *_, lr, ak in pts]
x = np.arange(len(pts))
ax = K.inset(fig, p1.xl + 0.04, 0.275, p1.xr - 0.01, 0.73)
ax.bar(x - 0.19, pre, width=0.36, color=K.REFC, label="schematic")
bb = ax.bar(x + 0.19, ext, width=0.36, color=[K.RED if v > 12.5 else lc.CB for v in ext], label="extracted")
for i in range(len(pts)):
    ax.text(x[i] - 0.19, pre[i], "%.2f" % pre[i], ha="center", va="bottom", fontsize=11, color=K.MUTED)
    ax.text(x[i] + 0.19, ext[i], "%.2f" % ext[i], ha="center", va="bottom", fontsize=11.5, weight="bold")
    ax.text(x[i], -2.9, "+%.2f ns by layout\n%.0f µm²" % (ext[i] - pre[i], area[i]), ha="center", va="top",
            fontsize=11, color=K.INK)
ax.axhline(12.5, color=K.RED, lw=1.5, ls="--")
ax.text(3.55, 12.7, "budget 12.5 ns", color=K.RED, ha="right", va="bottom", fontsize=11.5)
ax.set_xticks(x)
ax.set_xticklabels(["%s\n%s" % (n, c) for n, c, *_ in pts], fontsize=11.5)
ax.set_ylabel("delay from the trip, ns", fontsize=12)
ax.set_ylim(0, 17.5)
ax.legend(handles=[Patch(color=K.REFC, label="schematic"), Patch(color=lc.CB, label="extracted, within"),
                   Patch(color=K.RED, label="extracted, over")],
          frameon=False, fontsize=11.5, loc="upper right", bbox_to_anchor=(1.0, 1.08), ncol=3)
K.txt(fig, p1.xl, 0.112, "* the 12-device cell (ADR 0032).   ** the cell in the macro today (ADR 0033).",
      size=11.5, color=K.MUTED)

y = p2.yc
for head, body, col in [
    ("comparator_d → opt", "pair in two rows; outa the only track over\nthe pair; a grounded M3 wire between the\n"
     "outa and outb verticals (step 7)", lc.CB),
    ("opt12", "per-pair sensitivity found 0.055 fF plate–bst\ncosting 0.95 ns; the plate pin moved to the\n"
     "bottom edge: 14.63 → 13.84 ns", lc.CB),
    ("sk", "shields across INV1 and INV2; plate strap\nnext to the diffusion: kick 2.20 → 1.21 mV;\nthen two cuts per connection: 1.29 mV", lc.CB),
    ("C, by contrast", "only the floorplan could be changed (channel,\nedge, bands); no knob for one net's neighbours",
     lc.CC),
]:
    K.txt(fig, p2.xl, y, head, size=13.5, weight="bold", color=col)
    K.txt(fig, p2.xl, y - 0.033, body, size=12)
    y -= 0.033 + 0.031 * (body.count("\n") + 1) + 0.012
K.bottom_takeaway(fig, p2, "One rule change, one layout run, one PEX run\nper step. The layout's own cost fell from\n"
                  "+7.4 to +3.2 ns as the rules were learnt.", h=0.12, size=13)
K.save(fig, "layout_compare_s7_iterate")
