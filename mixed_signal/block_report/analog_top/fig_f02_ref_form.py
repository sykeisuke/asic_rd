"""fig_f02_ref_form -- failure 1, the form slide: the four cells disagree by 0.45 step after layout at the slow case.
Numbers: data/f_ref.json (post-layout macro bench, schematic / layout typical / slow / fast), data/f_pvt45.json
(schematic over 45 cases). Limit 0.25 step: the macro bench's plate check (check-func.awk)."""
import fk
import pages
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

R = fk.load("f_ref.json")
P = fk.load("f_pvt45.json")
ss = R["lay_ss"]
sch_ss = [c for c in P["cells"] if c["cell"] == "ss_85_3.0"][0]["spread"]

fig = K.slide("The four cells disagree after layout at the slow case")
p1, p2, p3 = fk.form(fig)

fk.steps(fig, p1, [
    ("What", "The same input must give the\nsame code in all four cells,\nup to one fixed offset."),
    ("How", "Plate error = ramp voltage when\na cell decides, minus the input it\nsampled, in code steps\n(1 step = 6.7 mV at 3.3 V)."),
    ("Limit", "The four plate errors agree\nwithin 0.25 step. Their common\nvalue is removed by calibration."),
    ("From", "The macro test's own contract:\na quarter step, so that cells\ncannot differ by a visible code."),
], dy=0.118, size=11.5, num_w=0.17)
K.bottom_takeaway(fig, p1, "A difference that depends on\nthe input cannot be\ncalibrated out.", h=0.135, size=13)

K.section(fig, p2.xl, p2.yc + 0.012, "Largest difference between the four cells")
rows = [("Schematic, typical", R["sch"]["spread"], False), ("Schematic, slow case", sch_ss, False),
        ("After layout, typical", R["lay_tt"]["spread"], False), ("After layout, fast case", R["lay_ff"]["spread"], False),
        ("After layout, slow case", ss["spread"], True)]
ax = fk.plot_axes(fig, p2.xl + 0.135, 0.495, p2.xr - 0.012, 0.715, xlabel="code steps")
for i, (name, v, bad) in enumerate(rows):
    y = len(rows) - 1 - i
    ax.barh(y, v, height=0.56, color=K.RED if bad else (fk.SCH if "Schem" in name else fk.LAY))
    ax.text(v + 0.010, y, "%.2f" % v, va="center", fontsize=10, weight="bold", color=K.RED if bad else K.INK)
ax.axvline(R["gate_spread"], color=K.INK, lw=1.2, ls=(0, (4, 3)))
ax.text(R["gate_spread"], len(rows) - 0.42, "limit 0.25  ", ha="right", va="bottom", fontsize=10.5, color=K.INK)
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=11)
ax.set_xlim(0, 0.56)
ax.set_ylim(-0.5, len(rows) - 0.25)
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)

K.section(fig, p2.xl, 0.412, "The failing case, cell by cell (steps)")
K.table(fig, p2.xl, p2.xr, 0.380, [
    ["Cell", "0", "1", "2", "3"],
    ["Plate error"] + [("%.2f" % v, fk.B) for v in ss["bps_err"]],
    ["Above cell 0", "–"] + [("+%.2f" % v, fk.R if v > 0.25 else fk.B) for v in ss["meas"][1:]],
], cols=[(0.0, "left"), (0.46, "right"), (0.64, "right"), (0.82, "right"), (1.0, "right")], dy=0.043, size=11.5)
K.txt(fig, p2.xl, 0.243, "Slow case: slow transistors, 85 °C, 3.0 V supply.", size=10.5, color=K.MUTED)
K.bottom_takeaway(fig, p2, "0.45 step against 0.25: the only\nfailing check of 13 at this case.", h=0.092, size=13)

fk.steps(fig, p3, [
    ("Cause", "Confirmed by tests: the moving\ninput reaches the shared half-supply\nreference through the cells that\nstill follow it."),
    ("Effect", "Accuracy: a 10 MHz sine is 5.9 steps\noff (4.9 on the schematic). Codes at\nthis case equal the typical schematic:\n16 / 79 / 158 / 237."),
    ("Fix", "No fix is designed. Needed: a\nstiffer reference, or a separate one\nfor the cells that still follow."),
    ("Test", "Done: four equal steady inputs\nagree to 0.008 step; the 10 MHz\nsine fails."),
], dy=0.118, size=11.5, num_w=0.19)
K.bottom_takeaway(fig, p3, "Open: fails at all nine slow\ncases; the function is intact.", h=0.12, size=13)
K.footnote(fig, "The eight other slow cases also fail after layout (0.27 to 0.42 step); typical and fast pass. "
           "Simulated after layout: 11 of 45 cases. Details: pages %d to %d." % (pages.page("f03"), pages.page("f08")))
fk.save(fig, "f02", "ref_form")
