"""fig_f16_ov_wave -- failing check 6, waveform: the four floating plates to the end of the ramp, and why the ramp does
not stop at a decision. Waveform: data/f_wave.npz (schematic macro, typical, 3.3 V: the only schematic waveform kept;
no waveform of a 3.6 V schematic case is stored). Ramp end at count 259: specification."""
import fk
import pages
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

R = fk.load("f_ref.json")
W = fk.wave()
CELL = [K.PAIR, K.LOAD, "#C77700", K.BIAS]
s = R["sch"]

fig = K.slide("Accepted exception: the plates keep rising after the decision")
p1 = K.panel(fig, 0.025, 0.600, 1, "One conversion, schematic, typical, 3.3 V supply")
p2 = K.panel(fig, 0.615, 0.975, 2, "Why the ramp does not stop")
K.arrow(fig, 0.6075)

t = W["sch_rt"]
end = [float(W["sch_r_bot%d" % k][t > 0].max()) for k in range(4)]      # highest after the ramp starts
assert abs(end[3] - 1.786) < 0.003 and abs(end[0] - s["bot_max_each"][0]) < 0.003
ax = fk.plot_axes(fig, p1.xl + 0.045, 0.215, p1.xr - 0.075, 0.745, xlabel="time after the ramp starts (µs)", ylabel="voltage (V)")
ax.plot(t, W["sch_r_vramp"], color=K.INK, lw=1.6)
for k in range(4):
    ax.plot(t, W["sch_r_bot%d" % k], color=CELL[k], lw=1.5)
    ax.text(13.25, end[k], "cell %d\n%.2f V" % (k, end[k]), fontsize=10, color=CELL[k], va="center",
            weight="bold", linespacing=1.0)
ax.axhline(3.3, color=K.RED, lw=1.2, ls=(0, (4, 3)))
ax.text(0.1, 3.33, "3.3 V: limit, and the supply here", fontsize=10.5, color=K.RED, va="bottom")
ax.axhline(1.65, color="#999999", lw=0.8, ls=(0, (2, 2)))
ax.text(4.6, 1.62, "V$_{DD}$/2", fontsize=10, color=K.MUTED, va="top", ha="left")
ax.text(7.0, 1.28, "ramp", fontsize=11, color=K.INK, weight="bold", rotation=17)
ax.set_xlim(-0.4, 13.2)
ax.set_ylim(0, 3.6)
ax.annotate("cell 0 decides here\nand keeps rising", xy=(0.82, 1.65), xytext=(1.9, 2.75), fontsize=10.5, color=CELL[0],
            arrowprops=dict(arrowstyle="-", color=CELL[0], lw=1.0, shrinkB=4))
ax.annotate("ramp ends at\ncount 259", xy=(12.95, 2.16), xytext=(10.3, 0.55), fontsize=10.5, color=K.INK,
            arrowprops=dict(arrowstyle="-", color=K.INK, lw=1.0, shrinkB=4))
K.txt(fig, p1.xl, 0.145, "Each plate starts below V$_{DD}$/2 by its sample and rises with the ramp. The cell with the lowest input\n"
      "decides first and has the longest way left: it ends highest.", size=11)

fk.steps(fig, p2, [
    ("1", "One ramp serves all four cells. It\nmust go on until the cell with the\nhighest input has decided."),
    ("2", "A cell that has decided stays\nconnected to the ramp: its switch S1\nis not opened again. Its plate\nfollows the ramp upward."),
    ("3", "In these tests the ramp ends 259\nclock periods after its start. The\nchip's controller stops it after 256:\nslightly lower."),
    ("4", "The ramp and its end level scale with\nthe supply. So the highest plate does\ntoo: 3.04 V at 3.3 V, 3.32 V at 3.6 V."),
], dy=0.100, size=11, num_w=0.07)
K.section(fig, p2.xl, 0.330, "If it ever had to be removed")
K.txt(fig, p2.xl, 0.300, "End the ramp a few counts earlier (a controller\nsetting; costs codes at the top), or open S1\nafter each decision (new logic in every cell).\nNeither is planned.", size=11, color=K.INK)
K.bottom_takeaway(fig, p2, "A property of the shared ramp,\nnot a fault of one block.", h=0.085, size=12.5)
K.footnote(fig, "No waveform of a 3.6 V schematic case is stored; this is the typical 3.3 V run, where the highest plate "
           "reaches %.2f V. Values at 3.6 V: page %d." % (max(s["bot_max_each"]), pages.page("f15")))
fk.save(fig, "f16", "ov_wave")
