"""fig_f90_next_steps -- the next steps of the analog macro, in order. Sources: slides f02..f18, docs/VERIFICATION_MATRIX.md
open rows, analog_layout/ic_source/REPORT.md (fix of record), Analog_top/pex/README.md ("Not run")."""
import fk
import pages
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

fig = K.slide("Next steps for the analog macro, in order")
p = K.panel(fig, 0.025, 0.975, "", "What to do, how much work it is, and the result that closes it")
B, R = fk.B, fk.R


def pp(a, b=None):
    return "%d" % pages.page(a) if b is None else "%d–%d" % (pages.page(a), pages.page(b))


rows = [
    [("1", R), ("Reference: design a fix for a moving input.\nNone is designed today", B), "new design work, layout,\nextraction", "at the slow case, a 10 MHz sine: 16\nsamples within 0.25 step of a pure sine", pp("f02", "f08")],
    [("2", R), ("Test access: decide which circuits and pads", B), "owner's decision, then new\ncircuits; the largest item", "the required features, or a written\nreduction of them", pp("o28")],
    [("3", R), ("Current source: put the 2 fF stray into the sizing;\n83 instead of 79 compensation units", B), "one block re-sized and\nlaid out again", "current within 1.5 %, slowest sum\nwithin 2.0 %, margin above 60°", pp("f10", "f12")],
    [("4", B), ("After layout: the other 34 cases, mismatch,\nnoise of the whole macro", B), "computing time;\nno new design", "every macro check at every case,\nor a list of what fails", pp("o28")],
    [("5", B), ("Simulate the real controller together with\nthe macro", B), "a new test bench", "the four codes with the chip's\nown timing", "digital_top"],
    [("6", B), ("Extract wire resistance; design the supply\ndecoupling", B), "extraction setup;\nnew circuit", "the macro bench passes with both", pp("o28")],
    [("7", B), ("Clear the records without a fault; move the\ncomparator's lowest test level", B), "re-runs; the check change\nneeds the owner's agreement", "only real failures are left red", pp("f13") + ", " + pp("f17")],
]
K.table(fig, p.xl, p.xr, p.yc + 0.008, rows,
        cols=[(0.0, "left"), (0.025, "left"), (0.400, "left"), (0.630, "left"), (1.0, "right")],
        dy=0.0715, size=11.5, header=["", "Step", "Work", "Closed when", "Pages"])
K.takeaway(fig, p.xl, p.y0 + 0.022, p.xr, p.y0 + 0.080,
           "The reference is the one open accuracy failure; the test access is the largest decision.", size=13.5)
K.footnote(fig, "11 of the 45 process / temperature / supply cases were simulated after layout: typical, one fast, all nine slow.")
fk.save(fig, "f90", "next_steps")
