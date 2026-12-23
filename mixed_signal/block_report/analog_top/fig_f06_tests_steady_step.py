"""fig_f06_tests_steady_step -- failure 1, tests A and B: the reference with a steady input, with one step and with
the usual test input (waveforms of the runs, data/f_tests_wave.npz), the plate error of every cell at every level
with a steady input, and what one step leaves in the following samples (data/f_tests.json)."""
import fk
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import fk_tests as X  # noqa: E402

M, W = X.M, X.wave()

fig = K.slide("Tests A and B: fine at rest; one step spoils one sample")
p1 = K.panel(fig, 0.025, 0.455, 1, "The reference in three runs")
p2 = K.panel(fig, 0.470, 0.730, 2, "A: steady input")
p3 = K.panel(fig, 0.745, 0.975, 3, "B: one step")
K.arrow(fig, 0.4625)
K.arrow(fig, 0.7375)

x0, x1 = p1.xl + 0.052, p1.xr - 0.004
a1 = fk.plot_axes(fig, x0, 0.575, x1, 0.745, ylabel="input (V)")
a2 = fk.plot_axes(fig, x0, 0.270, x1, 0.555, xlabel="time after cell 0 samples (ns)", ylabel="reference − settled (mV)")
RUNS = (("base", "usual test input", K.RED, 1.2), ("up", "B: one step", fk.LAY, 1.7), ("eq", "A: steady", fk.SCH, 1.9))
for key, name, col, lw in RUNS:
    a1.plot(W[key + "_t"], W[key + "_vin"], color=col, lw=lw)
    a2.plot(W[key + "_t"], W[key + "_vref"], color=col, lw=lw, label=name)
a2.axhline(0, color=K.INK, lw=0.8, ls=(0, (4, 3)))
for a in (a1, a2):
    a.set_xlim(-30, 200)
    for k in range(4):
        a.axvline(50 * k, color="#BBBBBB", lw=0.8, zorder=0)
a1.set_ylim(0.3, 2.0)
a1.set_xticklabels([])
for k in range(4):
    a1.text(50 * k, 2.03, "cell %d" % k, ha="center", va="bottom", fontsize=10.5)
a2.set_ylim(-18, 1.12 * float(W["up_vref"].max()))
a2.legend(loc="upper right", frameon=False, fontsize=10.5, borderaxespad=0.1, labelspacing=0.2)
K.txt(fig, p1.xl, 0.200, "After layout, slow case. With a steady input only the small dip of each\nsample is left. One full-range step moves "
      "the reference by %.0f mV; it is\nstill %.1f mV off when cell 1 samples, 30 ns later." % (float(W["up_vref"].max()), abs(M["b_up_low1_mv"])),
      size=11)

K.section(fig, p2.xl, p2.yc + 0.012, "Error of each cell, in steps")
rows = []
for name, key in zip(("16", "80", "160", "240"), X.LEVELS):
    rows.append([name] + ["%.3f" % M["a_err%d_lsb_pos%s" % (k, key)] for k in range(4)] + [("%.3f" % M["a_spread_lsb_pos%s" % key], fk.G)])
y = K.table(fig, p2.xl, p2.xr, p2.yc - 0.022, rows,
            cols=[(0.0, "left"), (0.33, "right"), (0.50, "right"), (0.67, "right"), (0.84, "right"), (1.0, "right")], dy=0.040, size=10.5,
            header=["level", "cell 0", "1", "2", "3", "differ"])
K.section(fig, p2.xl, y - 0.022, "Usual test input, and minus A")
y = K.table(fig, p2.xl, p2.xr, y - 0.054, [
    ["as is"] + ["%.3f" % M["base_err%d_lsb" % k] for k in range(4)] + [("%.2f" % M["base_spread_lsb"], fk.R)],
    ["added"] + [("%+.3f" % M["dyn%d_lsb" % k], fk.R if abs(M["dyn%d_lsb" % k]) > 0.1 else fk.B) for k in range(4)] + [("%.2f" % M["dyn_spread_lsb"], fk.R)],
], cols=[(0.0, "left"), (0.33, "right"), (0.50, "right"), (0.67, "right"), (0.84, "right"), (1.0, "right")], dy=0.040, size=10.5)
K.txt(fig, p2.xl, y - 0.014, "The error of 1.93 steps is the same for\nevery cell and level: a fixed offset, taken\nout by calibration. What the moving input\n"
      "adds (row 'added') is the whole failure.", size=11)
K.bottom_takeaway(fig, p2, "At rest: %.3f step between\ncells. Limit 0.25." % M["a_spread_max_lsb"], h=0.095, size=12.5)

K.section(fig, p3.xl, p3.yc + 0.012, "Added by the step, in steps")
y = K.table(fig, p3.xl, p3.xr, p3.yc - 0.022, [
    ["0", "before", "%+.2f" % M["b_up_leak0_lsb"], "%+.2f" % M["b_down_leak0_lsb"]],
    ["1", "30 ns", ("%+.2f" % M["b_up_leak1_lsb"], fk.R), ("%+.2f" % M["b_down_leak1_lsb"], fk.R)],
    ["2", "80 ns", "%+.2f" % M["b_up_leak2_lsb"], "%+.2f" % M["b_down_leak2_lsb"]],
    ["3", "130 ns", "%+.2f" % M["b_up_leak3_lsb"], "%+.2f" % M["b_down_leak3_lsb"]],
], cols=[(0.0, "left"), (0.42, "right"), (0.72, "right"), (1.0, "right")], dy=0.040, size=11, header=["cell", "after step", "up", "down"])
fk.steps(fig, p3, [
    ("1", "Step: 224 steps of the\nrange in 0.1 ns, 20 ns\nafter cell 0 samples."),
    ("2", "Cell 1 keeps %.1f %% of it:\nits code is off by one." % M["b_up_leak1_pct_of_step"]),
    ("3", "Cells 2 and 3 are clean:\nthe reference needs\nbetween 30 and 80 ns."),
], y=y - 0.012, dy=0.092, size=11, num_w=0.11)
K.bottom_takeaway(fig, p3, "Memory of the input:\none sample deep.", h=0.095, size=12.5)
K.footnote(fig, "Error = ramp voltage at the cell's decision minus the input it was given, in code steps (6.09 mV at this case). "
           "B is compared with the same cell at the same level in A.")
fk.save(fig, "f06", "tests_steady_step")
