"""fig_f12_ic_loop -- failure 3: stability margin of the current source's control loop, 57.5 degrees against 60 at the
fast / 85 C / 3.6 V case after layout. Numbers: data/f_ic.json (loop.json before / after layout, loop_bode.csv of the
typical case, extracted capacitances pex_summary.json). Fix of record: 79 -> 83 compensation units (REPORT.md
section 6: predicted >= 60.5 degrees, not built)."""
import fk
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

D = fk.load("f_ic.json")
A, Bf = D["pre_loop"], D["pex_loop"]
C = D["c_ff"]

fig = K.slide("Ramp current source: loop margin 57.5°, not 60°")
p1, p2, p3 = fk.form(fig)

fk.steps(fig, p1, [
    ("What", "A control loop inside the source\nholds the switched node at 0.5 V.\nA loop must not ring or oscillate."),
    ("How", "Phase margin: how far the loop is\nfrom oscillating, in degrees.\n0° oscillates; 60° or more settles\nwithout ringing."),
    ("Limit", "At least 60° at typical and at\nthree extreme cases (the block's\nown design rule)."),
    ("From", "A design rule of the block, not\nthe specification: the chip only\nneeds a stable, settled current."),
], dy=0.118, size=11.5, num_w=0.17)
K.bottom_takeaway(fig, p1, "A margin rule: missing it by\na little is thinner safety,\nnot a malfunction.", h=0.135, size=13)

K.section(fig, p2.xl, p2.yc + 0.012, "Phase margin (degrees)")
y = K.table(fig, p2.xl, p2.xr, p2.yc - 0.022, [
    ["Typical", "%.1f" % A["loop"]["pm"], ("%.1f" % Bf["loop"]["pm"], fk.B)],
    ["Slow, 85 °C, 3.0 V", "%.1f" % A["loopss"]["pm"], ("%.1f" % Bf["loopss"]["pm"], fk.B)],
    ["Fast, 85 °C, 3.6 V", "%.1f" % A["loopff"]["pm"], ("%.1f" % Bf["loopff"]["pm"], fk.R)],
], cols=[(0.0, "left"), (0.72, "right"), (1.0, "right")], dy=0.042, size=11.5, header=["", "schematic", "after layout"])
bd = D["pex_bode"]
ax = fk.plot_axes(fig, p2.xl + 0.045, 0.285, p2.xr - 0.05, 0.475, xlabel="frequency (Hz), typical case after layout",
                  ylabel="loop gain (dB)")
ax.semilogx(bd["f"], bd["mag"], color=K.GD, lw=1.6)
ax.axhline(0, color=K.INK, lw=0.8, ls=(0, (4, 3)))
ax.set_xlim(1e2, 1e8)
ax.set_ylim(-80, 80)
ax2 = ax.twinx()
ax2.semilogx(bd["f"], bd["ph"], color=K.BIAS, lw=1.3)
ax2.tick_params(labelsize=10.5, length=3, colors=K.BIAS)
ax2.spines["right"].set_visible(True)
ax2.spines["right"].set_color(K.BIAS)
ax2.set_ylabel("phase (°)", fontsize=10.5, color=K.BIAS, labelpad=2)
fu = Bf["loop"]["fu_khz"] * 1e3
ax.axvline(fu, color="#999999", lw=0.9)
ax.text(fu * 1.4, 52, "gain = 1 at\n%.0f kHz" % (fu / 1e3), fontsize=10, color=K.INK, va="center")
K.bottom_takeaway(fig, p2, "57.5° against 60° at one case;\n63.8° at typical.", h=0.095, size=13)

fk.steps(fig, p3, [
    ("Cause", "Shown by the record: the loop's\ninternal nodes carry %.0f to %.0f fF\nafter layout; the sizing assumed 5 fF." % (C["fh1"], C["a"])),
    ("Effect", "Harmless today: the loop is stable\nin all cases checked. The current\nsettles in 25 µs at typical, limit 60."),
    ("Fix", "4 more compensation capacitors\n(79 to 83 units). They fit in free\nspace: no area, about 1 µs more\nstart-up. Predicted 60.5°, not built."),
    ("Test", "The block's loop bench after\nlayout, three extreme cases."),
], dy=0.118, size=11.5, num_w=0.19)
K.bottom_takeaway(fig, p3, "Fails a margin rule by 2.5°;\nsmall, known fix.", h=0.105, size=13)
K.footnote(fig, "The frequency response shown is the typical case (the only one stored as a curve); the other values are the "
           "bench's own readings. Ringing at the failing case itself has not been simulated in time.")
fk.save(fig, "f12", "ic_loop")
