"""fig_f18_thin -- checks that pass with a thin margin. Sources: data/f_other.json (ramp-simple record: crosstalk on the
real current source 0.2796 of 0.30; margin left for the ramp 0.07 %), analog_layout/ramp_simple/REPORT.md (crosstalk
after layout 0.2832), analog_layout/vrlo_ref/REPORT.md (recovery 0.275 mV of 0.293 mV at slow / 85 C / 3.0 V after
layout), data/f_ic.json (current source before layout: 1.956 of 2.0 %, 62.3 of 60 degrees), data/f_pvt45.json
(schematic plate difference 0.139 of 0.25), Analog_top/pex/README.md (10/90 clearance 0.100 ns after layout)."""
import fk
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

O = fk.load("f_other.json")
D = fk.load("f_ic.json")
P = fk.load("f_pvt45.json")["cells"]
sp = max(c["spread"] for c in P)

fig = K.slide("Checks that pass, but only just")
p1 = K.panel(fig, 0.025, 0.640, 1, "Thin margins today")
p2 = K.panel(fig, 0.655, 0.975, 2, "Failing after layout")
K.arrow(fig, 0.6475)

Bq = fk.B
K.table(fig, p1.xl, p1.xr, p1.yc + 0.005, [
    [("Ramp: one cell's decision\ndisturbs a later cell", Bq), "%.3f step\n(0.283 after layout)" % O["ramp_xtalk"], "0.30 step", ("7 %", Bq)],
    [("Ramp start level: back in\nplace 1 µs after a ramp", Bq), "0.275 mV, slow case,\nafter layout", "0.293 mV", ("6 %", Bq)],
    [("Ramp slope: room left when\nthe current is at its slowest", Bq), "%.2f %%" % O["ramp_slow_margin"], "more than 0", ("0.07 %", Bq)],
    [("Switch signals of a cell must\nnot overlap (after layout)", Bq), "0.10 ns clear", "more than 0", ("0.10 ns", Bq)],
], cols=[(0.0, "left"), (0.44, "left"), (0.72, "left"), (1.0, "right")], dy=0.092, size=11.5,
    header=["Check", "Value", "Limit", "Room left"])
K.txt(fig, p1.xl, 0.270, "None of these fails. Each is close enough that layout parasitics, a process\ncase not yet simulated, or mismatch could move it across its limit.",
      size=11.5, color=K.INK)
K.bottom_takeaway(fig, p1, "Watch these first when the remaining cases are run.", h=0.07, size=13)

K.table(fig, p2.xl, p2.xr, p2.yc + 0.005, [
    [("Cell difference,\nslow case", Bq), "%.2f" % sp, ("0.45", fk.R), "0.25"],
    [("Current, slowest-\ncase sum (%)", Bq), "%.2f" % D["pre"]["slow_total_pct"]["value"], ("%.2f" % D["pex"]["slow_total_pct"]["value"], fk.R), "2.0"],
    [("Loop margin,\nfast case (°)", Bq), "%.1f" % D["pre_loop"]["loopff"]["pm"], ("%.1f" % D["pex_loop"]["loopff"]["pm"], fk.R), "60"],
], cols=[(0.0, "left"), (0.60, "right"), (0.80, "right"), (1.0, "right")], dy=0.092, size=11.5,
    header=["Check", "schematic", "layout", "limit"])
fk.steps(fig, p2, [
    ("1", "Current and loop margin were thin in\nthe schematic (2 % and 4 % of room).\nThe cell difference was not (44 %)."),
    ("2", "The schematic checks had no allowance\nfor what layout adds, and the moving\ninput was not a test of its own."),
], y=0.405, dy=0.088, size=11.5, num_w=0.07)
K.bottom_takeaway(fig, p2, "Under 10 % of room before layout\nis at risk after it.", h=0.095, size=13)
K.footnote(fig, "Room left = distance to the limit as a share of the limit, or in the limit's own unit where the limit is zero.")
fk.save(fig, "f18", "thin")
