"""fig_f01_where -- where each open item of the analog macro sits: block diagram, one pin per item, the page that explains it.
The item numbers are those of the open list (slide o28); blocks: mixed_signal/Analog_top/README.md; values on the pages named."""
import fk
import pages
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402


def pp(a, b=None):
    return "%d" % pages.page(a) if b is None else "%d–%d" % (pages.page(a), pages.page(b))


fig = K.slide("Where each open item sits, and the page that explains it")
p1 = K.panel(fig, 0.025, 0.590, 1, "The analog macro and its controller")
p2 = K.panel(fig, 0.605, 0.975, 2, "The items (numbers of page %s)" % pp("o28"))
K.arrow(fig, 0.5975)

ax = fk.canvas(fig, p1.xl, 0.135, p1.xr, 0.765, w=120, h=100)
ax.add_patch(fk.Rectangle((1, 2), 84, 94, fill=False, ec=K.MUTED, lw=1.2, ls=(0, (5, 3))))
fk.lab(ax, 1, 98.5, "analog macro", size=10.5, color=K.MUTED, ha="left")
fk.blk(ax, 7, 76, 22, 14, "ramp current\nsource", size=11)
fk.blk(ax, 35, 76, 20, 14, "ramp\ncapacitors", size=11)
fk.blk(ax, 61, 76, 21, 14, "ramp start\nlevel", size=11)
fk.blk(ax, 35, 36, 30, 28, "four sampling cells\n\nswitches, 54.5 fF,\ncomparator, latch", size=11)
fk.blk(ax, 7, 43, 22, 14, "switch\nsequencer", size=11)
fk.blk(ax, 35, 9, 30, 14, "half-supply\nreference", size=11)
fk.blk(ax, 7, 9, 22, 14, "bias\ngenerator", size=11)
fk.blk(ax, 95, 34, 24, 30, "digital\ncontroller\n\ncounter,\nreadout", fc="white", size=11)
fk.arr(ax, (29, 83), (35, 83))
fk.arr(ax, (61, 83), (55, 83))
fk.arr(ax, (45, 76), (45, 64))
fk.lab(ax, 47, 70, "ramp", size=10.5, ha="left")
fk.arr(ax, (29, 50), (35, 50))
fk.arr(ax, (49, 23), (49, 36))
fk.lab(ax, 51, 30, "V$_{DD}$/2", size=10.5, ha="left")
fk.arr(ax, (29, 16), (35, 16))
fk.arr(ax, (65, 50), (95, 50))
fk.lab(ax, 75, 53, "4 decisions", size=10.5)
fk.wire(ax, [(107, 64), (107, 93), (45, 93)])
fk.arr(ax, (45, 93), (45, 90))
fk.lab(ax, 96, 96, "ramp reset", size=10.5)
fk.wire(ax, [(107, 34), (107, 5), (4, 5), (4, 50)], lw=1.2)
fk.arr(ax, (4, 50), (7, 50))
fk.lab(ax, 96, 8, "clock, acquire", size=10.5)
fk.arr(ax, (31, 68), (36, 64))
fk.lab(ax, 25, 70, "input", size=10.5, weight="bold")
AMB, OK = "#9A6A00", K.LOAD
for x, y, s, c in [(65, 22, "1", K.RED), (9, 92, "2", K.RED), (77, 14, "3", AMB), (85, 40, "5", AMB), (62, 65.5, "6", AMB), (37, 36, "A", OK)]:
    fk.tag(ax, x, y, s, size=12, color=c)

A, G = {"weight": "bold", "color": AMB}, {"weight": "bold", "color": OK}
K.table(fig, p2.xl, p2.xr, p2.yc + 0.012, [
    [("1", fk.R), "A moving input disturbs the shared\nreference: the four cells differ", (pp("f02", "f08"), fk.B)],
    [("2", fk.R), "Ramp current 4.8 % high; loop margin\n57.5° against 60°", (pp("f10", "f12"), fk.B)],
    [("3", A), "Test access and supply decoupling:\nnothing built inside the macro", ("next steps\n%s" % pp("f90"), fk.B)],
    [("5", A), "Controller and macro never simulated\ntogether; chip wires not simulated", ("digital_top\ndeck", fk.B)],
    [("6", A), "Comparator check: one mismatch sample\nundecided at a level below the input range", (pp("f13"), fk.B)],
    [("A", G), "Accepted by the owner: floating plate\nabove 3.3 V at a 3.6 V supply", (pp("f15", "f16"), fk.B)],
], cols=[(0.0, "left"), (0.065, "left"), (1.0, "right")], dy=0.072, size=11.5, header=["", "What is open", "Pages"])
K.bottom_takeaway(fig, p2, "Item 4 is coverage: 11 of 45 cases after layout.\nFailing records without a fault: page %s." % pp("f17"), h=0.095, size=12.5)
K.footnote(fig, "Red: a result outside its limit. Amber: work not done, or a check to change. Green: outside its limit and accepted. "
           "No failing check in the sequencer, start level or bias generator.")
fk.save(fig, "f01", "where")
