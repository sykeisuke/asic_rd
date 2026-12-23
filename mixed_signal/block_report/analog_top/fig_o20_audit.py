"""fig_o20_audit -- slide 20: the robustness audit of the macro layout. Counts:
mixed_signal/analog_layout/Analog_top/AUDIT.md and the audit run (claims.py, slide 20)."""
import ok

K = ok.K
fig = K.slide("Robustness audit: no wire depends on a single contact")
p1 = K.panel(fig, 0.025, 0.43, 1, "The risk no simulation shows")
p2 = K.panel(fig, 0.445, 0.975, 2, "What the audit counted")
K.arrow(fig, 0.4375)
y = ok.steps(fig, p1, [
    ("1", "Metal layers are joined by small contacts (vias).\nSome come out of the factory open or weak"),
    ("2", "A connection made by one contact is then a\nbroken wire on some chips"),
    ("3", "Checks and extraction see a connection whether\nit has one contact or twenty"),
], dy=0.085, size=12, num_w=0.08)
ok.label(fig, p1.xl, y - 0.025, "What was required")
ok.lines(fig, p1.xl, y - 0.06, [
    "Two contacts or more on every connection;\nevery gate reachable through more than one;\nno gate unconnected; every well tied to its\nsupply; guard rings closed."], size=12)
K.table(fig, p2.xl, p2.xr, p2.yc + 0.02, [
    ["Single vias in the wiring between blocks", ("0", ok.OKC)],
    ["Single vias in the generated blocks", ("0", ok.OKC)],
    ["Single vias a critical net depends on, auto-routed part", ("0", ok.OKC)],
    ["Transistor gates of our own devices on one contact", ("0", ok.OKC)],
    ["Gates without a connection / wells without a tie", ("0 / 0", ok.OKC)],
    ["Closed guard rings", "7"],
    ["Exception: transistor fingers too narrow for a second contact\n(0.22 to 0.5 µm wide; a second one needs 0.83 µm)", ("154", ok.OPEN)],
    ["Exception: single contacts inside library cells (fixed layout)", ("721", ok.OPEN)],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.056, size=11.5)
K.bottom_takeaway(fig, p2, "All 22 audit checks pass. What remains are counted\nexceptions, each with its reason.", h=0.1, size=13)
K.footnote(fig, "One of the 154 sits on the unit capacitor of the ramp current source, which sets the ramp current of the "
           "whole chip:\nthe one single contact worth changing. It has not been changed.")
ok.save(fig, 20, "audit")
