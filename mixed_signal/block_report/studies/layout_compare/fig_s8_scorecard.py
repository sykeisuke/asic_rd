"""fig_s8_scorecard -- slide 8: the three flows side by side. Every number from data/records.json
(runs named in SLIDES.md) or data DOC (ADR 0006 / 0010 sizes)."""
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import lc  # noqa: E402

fig = K.slide("Scorecard: A vs B vs C")
p = K.panel(fig, 0.025, 0.975, None, "Best result of each flow; red = misses a gate or not done")

ok = {"color": K.GD, "weight": "bold", "size": 12.5}
bad = {"color": K.RED, "weight": "bold", "size": 12.5}
n = {"size": 12.5}
cw, ch = lc.DOC["cmp_size_um"]
sk_d = lc.m("sk_pex", "pex_sk_tt_delay_max_ns")
c_d = [lc.m("bc_pex", "pex_%s_tt_delay_max_ns" % k) for k in ("pnr", "pnrc", "pnr2", "pnr1")]
rows = [
    ["Circuit drawn", ("6-bit CMP, 9 dev.", n), ("CMP_LP, 13 dev.", n), ("comparator_d → sk", n),
     ("comparator_d, 11 dev.", n)],
    ["Placement / routing by", ("cicpy / cicpy", n), ("script / script", n), ("script / script", n),
     ("script / OpenROAD", n)],
    ["Smallest area", ("%.0f µm²" % (cw * ch), n), ("%d µm²" % lc.DOC["cmp_lp_area_um2"], n),
     ("%.1f µm² (sk %.1f)" % (lc.m("opt_layout", "comparator_opt_area_um2"),
                               lc.m("sk_layout", "comparator_sk_area_um2")), ok),
     ("%.1f µm² (pnr2)" % lc.m("bc_layout", "pnr2_die_area_um2"), n)],
    ["KLayout DRC", ("0", ok), ("0", ok), ("0", ok), ("0", ok)],
    ["KLayout LVS", ("FAIL, unrouted", bad), ("match", ok), ("match", ok), ("match", ok)],
    ["Input-pair matching", ("none", bad), ("side by side", bad), ("2-D common centroid", ok),
     ("as B2, inside rows", ok)],
    ["Extracted delay, tt (≤ 12.5 ns)", ("not possible", bad), ("never simulated", bad),
     ("%.2f (sk), %.2f ns (opt)" % (sk_d, lc.m("opt_pex", "pex_opt_tt_delay_max_ns")), ok), ("%.2f–%.2f ns; 1 broken" % (min(c_d), max(c_d)), bad)],
    ["Control of the plate / outa", ("none", bad), ("by rule", n), ("rules + shields", ok),
     ("router's choice", bad)],
    ["Where it ended", ("dropped", n), ("superseded", n), ("in the Analog_top layout", ok), ("study only", n)],
]
cols = [(0.0, "left"), (0.25, "left"), (0.43, "left"), (0.61, "left"), (0.81, "left")]
span = p.xr - p.xl
y = p.yc + 0.005
for (fx, _), (s, c) in zip(cols[1:], [("A  cicpy", lc.CA), ("B1  plugin FETs", lc.CB),
                                      ("B2  own rows", lc.CB), ("C  + LibreLane", lc.CC)]):
    K.box(fig, p.xl + fx * span - 0.004, y - 0.040, p.xl + fx * span + 0.17 * span, y + 0.004, fc=c)
    K.txt(fig, p.xl + fx * span + 0.004, y - 0.018, s, size=13.5, weight="bold", color="white", va="center")
y = K.table(fig, p.xl, p.xr, y - 0.05, rows, cols=cols, dy=0.051, size=12.5)
K.bottom_takeaway(fig, p, "B2 is the flow that delivered: the only one with layouts inside the delay budget; "
                  "its comparator_sk is wired in Analog_top.\nC proved the gdsfactory → LEF → OpenROAD hand-off "
                  "(clean DRC/LVS), but with no spacing or shield rules it cannot be\ntrusted with the plate. "
                  "A never produced a working circuit.", h=0.115, size=13)
K.save(fig, "layout_compare_s8_scorecard")
