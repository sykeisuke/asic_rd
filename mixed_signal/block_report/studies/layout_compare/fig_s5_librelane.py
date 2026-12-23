"""fig_s5_librelane -- slide 5: flow C, gdsfactory row macros routed by LibreLane / OpenROAD.
Renders misc/assets/comparator_pnr*.png; numbers runs/comparator-layout/20261113T094127Z and
runs/comparator-pex/20261113T094422Z; step list and LEF content from misc/REPORT.md / ADR 0030."""
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import lc  # noqa: E402

fig = K.slide("C. gdsfactory + LibreLane: the router wires the rows")
p1 = K.panel(fig, 0.025, 0.655, 1, "Same three row macros, four floorplans, OpenROAD routes")
p2 = K.panel(fig, 0.670, 0.975, 2, "What crosses the boundary")
K.arrow(fig, 0.6625)

pex = lambda k: lc.m("bc_pex", "pex_%s_tt_delay_max_ns" % k)  # noqa: E731
tiles = [
    ("pnr", "comparator_pnr: wide channels", "pnr_die_area_um2"),
    ("pnrc", "comparator_pnrc: compact", "pnrc_die_area_um2"),
    ("pnr2", "comparator_pnr2: two bands", "pnr2_die_area_um2"),
    ("pnr1", "comparator_pnr1: one N + one P row", "pnr1_die_area_um2"),
]
pos = [(p1.xl, 0.49), (p1.xl + 0.31, 0.49), (p1.xl, 0.175), (p1.xl + 0.31, 0.175)]
for (k, name, akey), (x, y) in zip(tiles, pos):
    lc.render(fig, "comparator_" + k, x, y + 0.04, x + 0.28, y + 0.255)
    a = lc.m("bc_layout", akey)
    fails = lc.m("bc_pex", "pex_%s_tt_single_fall" % k) != 4
    K.txt(fig, x, y + 0.03, name, size=12.5, weight="bold", color=lc.CC)
    note = ("%.0f µm²,  %.2f ns, dout falls more than once" % (a, pex(k)) if fails
            else "%.0f µm²,  extracted delay %.2f ns" % (a, pex(k)))
    K.txt(fig, x, y - 0.002, note, size=12, color=K.RED)
K.txt(fig, p1.xl, 0.118, "All four: KLayout DRC 0, LVS match, 19 / 19 devices on their nets, route DRC 0; "
      "all miss 12.5 ns.", size=12, color=K.MUTED)

y = p2.yc
for head, body in [
    ("Into LibreLane", "per row: GDS + a LEF (size, Metal3 pins\non the 0.56 µm grid, metal blocked\n"
     "except at the pins); black-box Verilog;\nthe top netlist; macro positions"),
    ("8 steps", "elaborate, floorplan, manual macro\nplacement, I/O pins, global route,\n"
     "detailed route, route DRC, stream out"),
    ("Out of LibreLane", "routed GDS, flattened, then the same\nKLayout DRC / LVS / name check"),
]:
    K.txt(fig, p2.xl, y, head, size=13.5, weight="bold")
    K.txt(fig, p2.xl, y - 0.034, body, size=12)
    y -= 0.034 + 0.034 * (body.count("\n") + 1) + 0.03
K.bottom_takeaway(fig, p2, "OpenROAD sees boxes with pins.\nIt cannot see a device, a plate\n"
                  "or which net is sensitive.", h=0.13, size=13)
K.footnote(fig, "LibreLane 3.1.0.dev2; its own KLayout.DRC step stopped without an error line and was left out "
           "(runs/comparator-layout/20261112T023147Z).")
K.save(fig, "layout_compare_s5_librelane")
