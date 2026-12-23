"""fig_s2_who -- slide 2: what each flow decides (sources: ADR 0006, 0008, 0010, 0030;
analog_layout/README.md, misc/REPORT.md 'What is scripted and what OpenROAD decides'). Text only."""
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import lc  # noqa: E402

fig = K.slide("How each flow draws: who decides what")
p = K.panel(fig, 0.025, 0.975, None, "Netlist in, GDS out; the tool that makes each decision differs")

x0, x1 = p.xl, p.xr
cols = [0.0, 0.205, 0.475, 0.745]        # fractions of the span: label, A, B, C
span = x1 - x0
y = p.yc + 0.005
for fx, (s, c) in zip(cols[1:], [("A  cicpy", lc.CA), ("B  gdsfactory alone", lc.CB),
                                 ("C  gdsfactory + LibreLane", lc.CC)]):
    K.box(fig, x0 + fx * span - 0.004, y - 0.040, x0 + fx * span + 0.25 * span, y + 0.004, fc=c)
    K.txt(fig, x0 + fx * span + 0.004, y - 0.018, s, size=14.5, weight="bold", color="white", va="center")
y -= 0.055

rows = [
    ("Transistor shapes",
     "Magic's PDK device generator;\nClaude's provider adds the straps",
     "B1: plugin FETs, gate pads cut off\nB2: each finger from DRC values",
     "as B2: each row is one macro"),
    ("Placement",
     "cicpy: one guard-ringed device\nper instance, all in one row",
     "the script, from a written row\ndescription (ROWS)",
     "rows drawn by the script;\npositions given to LibreLane"),
    ("Matching",
     "none: no shared diffusion",
     "B2: ABBA common centroid, dummies,\nmirror ratio by finger count",
     "inside each row: as B2"),
    ("Wires inside a row",
     "cicpy's straight routes",
     "the script: straps and tracks\nby interval colouring",
     "the script (inside the macro)"),
    ("Wires between rows",
     "cicpy's straight routes: shorts,\nso left unrouted",
     "the script: one M3 vertical per net",
     "OpenROAD global + detailed\nrouting, supplies included"),
    ("Sensitive nets (plate, outa)",
     "no control",
     "a person pins wire levels,\nadds grounded shields",
     "router's choice; no spacing\nor shield rules given"),
]
for k, row in enumerate(rows):
    K.txt(fig, x0, y - 0.004, row[0], size=13.5, weight="bold")
    for fx, s, c in zip(cols[1:], row[1:], [lc.CA, lc.CB, lc.CC]):
        K.txt(fig, x0 + fx * span, y - 0.004, s, size=12.3, color=K.INK)
    y -= 0.073
    K.rule(fig, x0, x1, y + 0.012)

K.txt(fig, x0, y - 0.004, "Verdict", size=13.5, weight="bold")
K.txt(fig, x0 + cols[1] * span, y - 0.004,
      "All three: KLayout gf180mcu.drc and run_lvs.py --combine (the PDK's own decks).\n"
      "B and C also check every device's nets by name, and must reject a copy with inp / inn swapped.", size=12.3)
K.bottom_takeaway(fig, p, "A lets a tool place and route from the schematic. B writes every decision into code.\n"
                  "C keeps B's devices but hands the wires between them to a digital router.",
                  h=0.08, size=13)
K.save(fig, "layout_compare_s2_who")
