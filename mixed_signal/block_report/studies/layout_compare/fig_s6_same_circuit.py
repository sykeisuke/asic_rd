"""fig_s6_same_circuit -- slide 6: B against C on the same circuit (comparator_d, 11 devices), the same
rows, one layout run and one PEX run: runs/comparator-layout/20261113T094127Z,
runs/comparator-pex/20261113T094422Z (typical, 3.25 uA)."""
import numpy as np

import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import lc  # noqa: E402

fig = K.slide("Same circuit, same rows: B against C")
p1 = K.panel(fig, 0.025, 0.330, 1, "Area")
p2 = K.panel(fig, 0.345, 0.650, 2, "Delay after extraction")
p3 = K.panel(fig, 0.665, 0.975, 3, "What the router did to the plate")

keys = ["hand", "pnr", "pnrc", "pnr2", "pnr1"]
labels = ["B\nd", "C\npnr", "C\npnrc", "C\npnr2", "C\npnr1"]
cols = [lc.CB] + [lc.CC] * 4
area = [lc.m("bc_layout", "comparator_d_area_um2")] + [lc.m("bc_layout", "%s_die_area_um2" % k) for k in keys[1:]]
delay = [lc.m("bc_pex", "pex_%s_tt_delay_max_ns" % k) for k in keys]
pre = lc.m("bc_pex", "pex_pre_tt_delay_max_ns")
kick = [lc.m("bc_pex", "pex_%s_tt_kick_mv" % k) for k in keys]
pre_kick = lc.m("bc_pex", "pex_pre_tt_kick_mv")
c_io = [lc.m("bc_pex", "pex_%s_c_inn_outa_ff" % k) for k in keys]
broken = [lc.m("bc_pex", "pex_%s_tt_single_fall" % k) != 4 for k in keys]
x = np.arange(len(keys))


def bars(ax, v, fmt, hatch_broken=False):
    b = ax.bar(x, v, color=cols, width=0.62)
    for i, r in enumerate(b):
        if hatch_broken and broken[i]:
            r.set_hatch("///")
            r.set_edgecolor("white")
        ax.text(r.get_x() + r.get_width() / 2, r.get_height(), fmt % v[i], ha="center", va="bottom", fontsize=11.5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=11.5)


ax = K.inset(fig, p1.xl + 0.035, 0.30, p1.xr, 0.73)
bars(ax, area, "%.0f")
ax.set_ylabel("µm²", fontsize=12)
ax.set_ylim(0, max(area) * 1.12)
K.bottom_takeaway(fig, p1, "The router's floorplans cost\n%.2f–%.2f× the generator's cell." %
                  (min(area[1:]) / area[0], max(area[1:]) / area[0]), h=0.11, size=13)

ax = K.inset(fig, p2.xl + 0.035, 0.30, p2.xr, 0.73)
bars(ax, delay, "%.2f", hatch_broken=True)
ax.axhline(12.5, color=K.RED, lw=1.5, ls="--")
ax.text(4.45, 21.3, "-- budget 12.5", color=K.RED, ha="right", va="top", fontsize=11.5)
ax.axhline(pre, color=K.MUTED, lw=1.2, ls=":")
ax.text(4.45, 19.9, "·· pre-layout %.2f" % pre, color=K.MUTED, ha="right", va="top", fontsize=11.5)
ax.set_ylabel("ns, typical", fontsize=12)
ax.set_ylim(0, 21.5)
ax.set_xlim(-0.5, 4.5)
K.txt(fig, p2.xl, 0.765, "hatched: dout falls more than once (broken)", size=11, color=K.MUTED, italic=True)
K.bottom_takeaway(fig, p2, "None meets 12.5 ns. Common cause:\n~10 fF on outa, in the pair row.",
                  h=0.11, size=13)

ax = K.inset(fig, p3.xl + 0.035, 0.52, p3.xr, 0.73)
bars(ax, c_io, "%.2f")
ax.set_ylabel("plate–outa, fF", fontsize=11.5)
ax.set_ylim(0, max(c_io) * 1.3)
ax.set_xticklabels([])
ax = K.inset(fig, p3.xl + 0.035, 0.30, p3.xr, 0.49)
bars(ax, kick, "%.2f")
ax.axhline(pre_kick, color=K.MUTED, lw=1.2, ls=":")
ax.set_ylabel("plate kick, mV", fontsize=11.5)
ax.set_ylim(0, max(kick) * 1.3)
K.bottom_takeaway(fig, p3, "C's fastest (pnr) put outb beside the\nplate: positive feedback, %.1f× B's kick.\n"
                  "Nobody asked for it; a re-route moves it." % (kick[1] / kick[0]), h=0.13, size=12.5)
K.footnote(fig, "runs/comparator-layout/20261113T094127Z (37/37 PASS), runs/comparator-pex/20261113T094422Z; "
           "B = comparator_d (generator-routed), C = the same three row macros routed by OpenROAD.")
K.save(fig, "layout_compare_s6_same_circuit")
