"""fig_s1_task -- slide 1: what a comparator layout must deliver, why it is hard here, the three flows.
Gates: comparator-layout / comparator-pex check lines (data/records.json). Text only, no data plot."""
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import lc  # noqa: E402

fig = K.slide("The task: turn the comparator netlist into a layout")
p1 = K.panel(fig, 0.025, 0.345, 1, "What the layout must pass")
p2 = K.panel(fig, 0.360, 0.640, 2, "Why it is hard here")
p3 = K.panel(fig, 0.655, 0.975, 3, "Three ways it was drawn")
K.arrow(fig, 0.3525)
K.arrow(fig, 0.6475)

# ---- 1: gates, in the order the flow runs them
K.table(fig, p1.xl, p1.xr, p1.yc, [
    ["DRC: PDK deck gf180mcu.drc", ("0 errors", {"weight": "bold"})],
    ["LVS: run_lvs.py --combine", ("match", {"weight": "bold"})],
    ["Every device on its nets, by name", ("all", {"weight": "bold"})],
    ["Input pair, mirror: matched", ("by rule", {"weight": "bold"})],
    ["Delay after extraction, typical", ("≤ 12.5 ns", {"weight": "bold"})],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.066, size=13.2,
    header=["Gate", "Must be"])
K.txt(fig, p1.xl, 0.36, "DRC and LVS prove the shapes and the\nconnections. Only the extracted delay\n"
      "shows what the wires cost.", size=12.5, color=K.MUTED)
K.bottom_takeaway(fig, p1, "12.5 ns = a quarter of one\n50 ns count at 20 MHz.", h=0.12, size=13.5)

# ---- 2: the constraints of this project
y = p2.yc
for head, body in [
    ("GDS is binary", "Claude cannot look at a layout\nand move a shape by hand."),
    ("No GUI", "Magic, KLayout and xschem windows\nare out of reach."),
    ("So: a script draws the cell", "The layout is code in git. A change\nis a re-run, never a GDS edit."),
    ("KLayout signs off", "The PDK's own decks give every\nverdict. Magic's DRC never does."),
]:
    K.txt(fig, p2.xl, y, head, size=14, weight="bold", color=K.INK)
    K.txt(fig, p2.xl, y - 0.036, body, size=12.5, color=K.INK)
    y -= 0.142

# ---- 3: the three flows
y = p3.yc + 0.005
for tag, col, name, when, what in [
    ("A", lc.CA, "cicpy, chosen by Claude", "Sep 2026, ADR 0006",
     "a schematic-driven placer and router;\nno gdsfactory asked for"),
    ("B", lc.CB, "gdsfactory alone", "Sep-Nov 2026, ADR 0008/0010/0030",
     "Python draws every shape and\nevery wire"),
    ("C", lc.CC, "gdsfactory + LibreLane", "Nov 2026, ADR 0030",
     "gdsfactory draws the rows,\nOpenROAD routes between them"),
]:
    K.box(fig, p3.xl, y - 0.165, p3.xl + 0.045, y + 0.005, fc=col)
    K.txt(fig, p3.xl + 0.0225, y - 0.08, tag, size=26, weight="bold", color="white", ha="center", va="center")
    K.txt(fig, p3.xl + 0.057, y, name, size=14, weight="bold", color=col)
    K.txt(fig, p3.xl + 0.057, y - 0.035, when, size=11.5, color=K.MUTED)
    K.txt(fig, p3.xl + 0.057, y - 0.068, what, size=12.5)
    y -= 0.205
K.txt(fig, p3.xl, 0.17, "All three are code written by Claude.\nThe difference is which tool decides\n"
      "where devices and wires go.", size=12.5, color=K.GD, weight="bold")
K.footnote(fig, "Every verdict on these slides is from a run record (metrics.json); runs are named on each slide "
           "and in SLIDES.md.")
K.save(fig, "layout_compare_s1_task")
