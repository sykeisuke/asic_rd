"""fig_f13_cmp_offset -- failure 4: the comparator's offset check over process / temperature / supply with mismatch
fails because one mismatch sample is undecided at the lowest test level at two slow cases. Data: data/f_cmp.json
(comparator/data/pvt_offset_lin.csv and the comparator-pvt record). Pre-roll: specification, 78 mV below 0.5 V."""
import fk
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

D = fk.load("f_cmp.json")
cells = D["cells"]
NAMES = {"typical_27_3.3": "typical", "ss_85_3": "slow\nhot", "ss_0_3": "slow\ncold",
         "ff_0_3.6": "fast\ncold", "ff_85_3.6": "fast\nhot", "sf_27_3.3": "mixed\nA",
         "fs_27_3.3": "mixed\nB"}
PRE = 78.2 / 6.70                # pre-roll below the input range, in steps (specification: 78 mV, 6.70 mV per step)
worst = min(min(c["offsets"]) for c in cells)

fig = K.slide("Comparator: one mismatch sample decides before the ramp starts")
p1, p2, p3 = fk.form(fig, xs=(0.025, 0.285, 0.300, 0.680, 0.695, 0.975))

fk.steps(fig, p1, [
    ("What", "Each comparator has its own\noffset from device mismatch.\nIt must be the same at every\ninput level: then it is a fixed\noffset, removed by calibration."),
    ("How", "30 mismatch samples at each\nof 7 conditions, each at 4 input\nlevels: 4.5, 40.5, 128.5 and\n250.5 steps above ramp start."),
    ("Limit", "Offset moves by at most 0.1\nstep between levels, and every\nsample decides at every level\n(the comparator's contract)."),
], dy=0.152, size=11.5, num_w=0.20)
K.bottom_takeaway(fig, p1, "Two conditions in one\ncheck: level-independent,\nand always decided.", h=0.135, size=13)

ax = fk.plot_axes(fig, p2.xl + 0.045, 0.420, p2.xr - 0.004, 0.745, ylabel="offset of each sample (steps)")
for i, c in enumerate(cells):
    und = set(c["off_of_undecided"])
    for j, v in enumerate(sorted(c["offsets"])):
        bad = v in und
        ax.plot(i + ((j % 5) - 2) * 0.05, v, "o", ms=6.5 if bad else 4.5, color=K.RED if bad else K.PAIR, alpha=1 if bad else 0.7, mew=0)
ax.axhline(-4.5, color=K.RED, lw=1.2, ls=(0, (4, 3)))
ax.text(3.0, -5.05, "lowest test level: −4.5", ha="left", va="top", fontsize=10.5, color=K.RED)
ax.axhline(-PRE, color=K.GD, lw=1.2, ls=(0, (4, 3)))
ax.text(6.45, -PRE + 0.08, "bottom of the input range: −%.1f" % PRE, ha="right", va="bottom", fontsize=10.5, color=K.GD)
ax.axhline(0, color="#999999", lw=0.8)
ax.set_xticks(range(len(cells)))
ax.set_xticklabels([NAMES[c["cell"]] for c in cells], fontsize=10, linespacing=1.0)
ax.set_ylim(-13, 4)
ax.set_xlim(-0.5, 6.5)
ax.tick_params(axis="x", length=0)
y = K.table(fig, p2.xl, p2.xr, 0.338, [
    ["Offset change between levels, worst", ("%.4f step" % D["worst_level_spread_lsb"], fk.G), "0.1"],
    ["Samples undecided, slow / 85 °C / 3.0 V", ("1 of 30", fk.R), "0"],
    ["Samples undecided, slow / 0 °C / 3.0 V", ("1 of 30", fk.R), "0"],
    ["Samples undecided, other 5 conditions", ("0 of 150", fk.G), "0"],
], cols=[(0.0, "left"), (0.86, "right"), (1.0, "right")], dy=0.034, size=11, last_rule=False)
K.bottom_takeaway(fig, p2, "The same sample at both slow cases:\noffset −4.83 and −4.65 steps.", h=0.088, size=12.5)

fk.steps(fig, p3, [
    ("Cause", "Shown by the record: its offset\n(−%.1f steps) is larger than the\nlowest test level (4.5). It has\ndecided before the ramp starts." % -worst),
    ("Effect", "None for real inputs. The input\nrange starts %.1f steps above\nramp start; this sample still\nhas %.1f steps of room there." % (PRE, PRE + worst)),
    ("Fix", "No circuit change. Move the\nlowest test level to the bottom\nof the input range, or accept\nthe line. A check change: needs\nthe owner's agreement."),
    ("Test", "The comparator's process run\nagain (some hours)."),
], dy=0.122, size=11.5, num_w=0.19)
K.bottom_takeaway(fig, p3, "Fails as a check, harmless for\nthe chip: test level below range.", h=0.105, size=13)
K.footnote(fig, "Hot 85 °C, cold 0 °C; slow at 3.0 V, fast at 3.6 V, the others 27 °C and 3.3 V. The ramp starts 78 mV below the "
           "input range to absorb such offsets (spread 1.5 to 1.7 steps, one sigma).")
fk.save(fig, "f13", "cmp_offset")
