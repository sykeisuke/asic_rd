"""fig_f08_tests_slow_options -- failure 1, test D and the consequence: the plate-error spread with the bench's own
input at the nine slow cases, schematic (data/f_pvt45.json, the 45-case record) against after layout
(data/f_tests.json: eight cases of test D and the earlier failing record), and the options for a fix after the four tests. The fix options are proposals; their figures are arithmetic, not simulation."""
import math

import fk
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import fk_tests as X  # noqa: E402

M = X.M
D = X.d_cases()
have = [d for d in D if d[2] is not None]
n_over = sum(1 for d in have if d[2] > 0.25)
rc = M.get("d_spread_lsb_rc_ss_85_3_0")
lsb = X.T["wave"]["s0"]["lsb_mv"]
slope = math.pi * 10e6 * 224 * lsb * 1e-3
z_kohm = M["c_low_slope0_mv"] * 1e-3 / (4 * X.C_HOLD * slope) / 1e3
factor = M["c_res_pp_lsb"] / 0.25
c_pf = 1 / (2 * math.pi * 10e6 * z_kohm * 1e3 / factor) * 1e12        # capacitor whose impedance is z / factor at 10 MHz
skew = M["c_delay_spread_ns"]
f_ok = 0.25 * lsb * 1e-3 / (skew * 1e-9) / (math.pi * 224 * lsb * 1e-3) / 1e6

fig = K.slide("Test D: every slow case fails; options for a fix")
p1 = K.panel(fig, 0.025, 0.400, 1, "D: the nine slow cases")
p2 = K.panel(fig, 0.415, 0.975, 2, "What could fix it: nothing is designed yet")
K.arrow(fig, 0.4075)

ax = fk.plot_axes(fig, p1.xl + 0.045, 0.410, p1.xr - 0.004, 0.735, ylabel="cells differ by (steps)")
xs = range(len(D))
ax.bar([x - 0.2 for x in xs], [d[3] for d in D], width=0.38, color=fk.SCH, label="schematic")
ax.bar([x + 0.2 for x in xs if D[x][2] is not None], [d[2] for d in have], width=0.38,
       color=[K.RED if d[2] > 0.25 else fk.LAY for d in have], label="after layout")
ax.axhline(0.25, color=K.INK, lw=1.0, ls=(0, (4, 3)))
ax.text(len(D) - 0.45, 0.50, "dashed: limit 0.25", fontsize=10.5, ha="right", va="center")
ax.set_xticks(list(xs))
ax.set_xticklabels(["%s V" % d[1] for d in D], fontsize=9.5, rotation=0)
for i, temp in enumerate((0, 27, 85)):
    ax.text(3 * i + 1, -0.105, "%d °C" % temp, ha="center", va="top", fontsize=10.5, color=K.MUTED)
    if i:
        ax.axvline(3 * i - 0.5, color="#BBBBBB", lw=0.8)
for x, d in enumerate(D):
    if d[2] is None:
        ax.text(x + 0.2, 0.01, "not\nfinished", fontsize=8, ha="center", va="bottom", color=K.MUTED)
ax.set_ylim(0, max(0.55, 1.2 * max(d[2] for d in have)))
ax.set_xlim(-0.6, len(D) - 0.4)
ax.legend(loc="upper left", frameon=False, fontsize=10.5, borderaxespad=0.1, ncol=1, labelspacing=0.2)
worst = max(have, key=lambda d: d[2])
K.txt(fig, p1.xl, 0.292, "Slow transistors, usual test input. After layout %d of %d\ncases are over the limit (worst %.2f at %d °C, %s V);\n"
      "the schematic stays below 0.14 at all nine.%s" % (
          n_over, len(have), worst[2], worst[0], worst[1],
          "" if rc is None else "\nWith wire resistance at the failing case: %.2f." % rc), size=11)
K.bottom_takeaway(fig, p1, "Not one unlucky case." if n_over > len(have) / 2 else "Limited to part of the\nslow cases.", h=0.07, size=12.5)

B, R, G = fk.B, fk.R, fk.G
rows = [
    [("1", R), ("State the accepted\ninput speed", B), "possible only far below the 10 MHz target:\nabout %.1f MHz at full range (estimate)" % f_ok, ("a limit of use,\nnot a fix", R)],
    [("2", R), ("Decouple the\nreference", B), "the reference must be %.0f × stiffer at\n10 MHz: about %.0f pF by capacitance\nalone (computed)" % (factor, round(c_pf, -1)),
     ("not designed", R)],
    [("3", B), ("Faster or stronger\nbuffer", B), "today about %.0f k\u03a9 at 10 MHz at the slow\ncase; target about %.0f \u03a9" % (z_kohm, round(z_kohm * 1e3 / factor, -1)), ("not designed", B)],
    [("4", B), ("A reference buffer\nper cell", B), "each buffer would carry one cell's current, the\nsame for all four: a common shift (expected)", ("4 × power and\narea; not designed", B)],
    [("5", B), ("Separate line for the\nfollowing cells", B), "the cells that follow the input use a second\nhalf-supply line; the comparators a quiet one", ("not designed", B)],
    [("6", B), ("Correct per cell", B), "a sampling instant per cell leaves %.2f step;\nstill over 0.25, and it depends on the input" % M["c_res_pp_percell_lsb"], ("not enough\nalone", B)],
]
K.table(fig, p2.xl, p2.xr, p2.yc + 0.012, rows, cols=[(0.0, "left"), (0.035, "left"), (0.285, "left"), (0.79, "left")],
        dy=0.0835, size=11, header=["", "Option", "What the tests say about it", "Status"])
K.takeaway(fig, p2.xl, p2.y0 + 0.022, p2.xr, p2.y0 + 0.105,
           "Test C becomes the acceptance test of any fix:\na 10 MHz sine, 16 samples within 0.25 step of a pure sine.", size=12.5)
K.footnote(fig, "Requirement today: DC and low frequency must work, 10 MHz is a measurement target. Figures marked estimate or computed "
           "scale the measured numbers linearly; none is simulated.")
fk.save(fig, "f08", "tests_slow_options")
