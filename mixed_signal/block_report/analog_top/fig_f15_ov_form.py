"""fig_f15_ov_form -- failing check 6, waived: the floating plate goes above 3.3 V at a 3.6 V supply. Data:
data/f_pvt45.json (schematic macro, 45 cases), data/f_ref.json (after layout, fast / 0 C / 3.6 V). Waiver:
docs/decisions/0034-bottom-plate-overvoltage-waiver.md (owner, 2026-12-17)."""
import fk
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

P = fk.load("f_pvt45.json")["cells"]
R = fk.load("f_ref.json")


def rng(v):
    x = [c["bot_max_v"] for c in P if abs(c["vdd"] - v) < 1e-6]
    return min(x), max(x), len(x)


head = min(c["vdd"] - c["bot_max_v"] for c in P if abs(c["vdd"] - 3.6) < 1e-6)
head45 = min(c["vdd"] - c["bot_max_v"] for c in P)
sch_ff = [c for c in P if c["cell"] == "ff_0_3.6"][0]["bot_max_v"]

fig = K.slide("Accepted exception: a plate reaches 3.34 V at a 3.6 V supply")
p1, p2, p3 = fk.form(fig, heads=("The requirement", "What was measured", "Why it was accepted"))

fk.steps(fig, p1, [
    ("What", "The transistors are 3.3 V\ndevices. No node should sit\nabove 3.3 V."),
    ("Where", "The floating plate of each cell:\nit keeps rising with the ramp\nafter the cell has decided."),
    ("Limit", "Every plate at most 3.3 V, at\nevery supply from 3.0 to 3.6 V."),
    ("From", "The specification (conversion:\nover-voltage)."),
], dy=0.118, size=11.5, num_w=0.19)
K.bottom_takeaway(fig, p1, "A fixed 3.3 V limit, checked\nalso at a supply 9 % above\nnominal.", h=0.135, size=13)

ax = fk.plot_axes(fig, p2.xl + 0.045, 0.420, p2.xr - 0.004, 0.745, xlabel="supply voltage (V), 15 cases each",
                  ylabel="highest plate voltage (V)")
for c in P:
    bad = c["bot_max_v"] > 3.3
    j = {"typical": 0, "ss": -2, "ff": 2, "sf": -1, "fs": 1}[c["corner"]] * 0.022
    ax.plot(c["vdd"] + j, c["bot_max_v"], "o", ms=5.5, color=K.RED if bad else K.PAIR, alpha=0.8, mew=0)
ax.axhline(3.3, color=K.INK, lw=1.2, ls=(0, (4, 3)))
ax.text(2.88, 3.31, "limit 3.3 V", fontsize=10.5, va="bottom")
ax.plot([2.9, 3.7], [2.9, 3.7], color="#AAAAAA", lw=1.0)
ax.text(3.19, 3.25, "supply", fontsize=10, color=K.MUTED, rotation=38, ha="center", va="center")
ax.plot([3.6], [R["lay_ff"]["vbot_max"]], "D", ms=7, mfc="white", mec=fk.LAY, mew=1.8)
ax.annotate("after layout\n%.2f V" % R["lay_ff"]["vbot_max"], xy=(3.6, R["lay_ff"]["vbot_max"]), xytext=(3.46, 2.86), fontsize=10.5,
            color=fk.LAY, weight="bold", ha="center", arrowprops=dict(arrowstyle="-", color=fk.LAY, lw=1.0, shrinkB=5))
ax.set_xticks([3.0, 3.3, 3.6])
ax.set_xlim(2.87, 3.73)
ax.set_ylim(2.65, 3.45)
a, b, n = rng(3.0)
a3, b3, _ = rng(3.3)
a6, b6, _ = rng(3.6)
K.table(fig, p2.xl, p2.xr, 0.345, [
    ["3.0 V", "%.3f to %.3f V" % (a, b), ("pass", fk.G)],
    ["3.3 V", "%.3f to %.3f V" % (a3, b3), ("pass", fk.G)],
    ["3.6 V", ("%.3f to %.3f V" % (a6, b6), fk.R), ("fail, all 15", fk.R)],
], cols=[(0.0, "left"), (0.62, "right"), (1.0, "right")], dy=0.037, size=11.5, last_rule=False)
K.bottom_takeaway(fig, p2, "6 to 35 mV above 3.3 V, only at 3.6 V.", h=0.065, size=12.5)

fk.steps(fig, p3, [
    ("1", "Only at a supply 9 % above nominal. The\nboard supplies 3.3 V; 3.6 V is a tolerance\ncase, not an operating point."),
    ("2", "The excess is at most 35 mV (1 %), for\nthe last part of one 13 µs ramp."),
    ("3", "The plate stays below the supply: by at\nleast %.2f V at 3.6 V, %.2f V over all 45\ncases. Never above the rail." % (head, head45)),
    ("4", "After layout the plate is lower: %.2f V\nat the one 3.6 V case simulated\n(schematic there: %.2f V)." % (R["lay_ff"]["vbot_max"], sch_ff)),
    ("5", "Not looked up: the transistors' rated\nlimit at the upper supply tolerance."),
], dy=0.100, size=11, num_w=0.075)
K.bottom_takeaway(fig, p3, "Fails its check, waived by the owner\non 2026-12-17; no circuit change.", h=0.095, size=12.5)
K.footnote(fig, "Dots: schematic macro, 45 process / temperature / supply cases. Not covered by the waiver: a plate above "
           "the supply, or a failure at 3.3 V or below.")
fk.save(fig, "f15", "ov_form")
