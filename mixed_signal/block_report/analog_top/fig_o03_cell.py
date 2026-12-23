"""fig_o03_cell -- slide 3: how one cell stores and measures a sample. Drawing: fig/analog_top_01b_cell.png (the cell of mixed_signal/Analog_top/atop_cell.sch). Values: specification 5.1."""
import ok

K = ok.K
fig = K.slide("One cell: a capacitor stores the sample, a ramp measures it")
p1 = K.panel(fig, 0.025, 0.415, 1, "The cell")
p2 = K.panel(fig, 0.430, 0.715, 2, "Four steps")
p3 = K.panel(fig, 0.730, 0.975, 3, "Words used here")
K.arrow(fig, 0.4225)
K.arrow(fig, 0.7225)
ok.img(fig, "analog_top_01b_cell", p1.xl, p1.y0 + 0.03, p1.xr, p1.yc + 0.02)
ok.steps(fig, p2, [
    ("1", "Track: the input switch ties one\nplate to the input; the reference\nswitch holds the other at 1.65 V"),
    ("2", "Freeze: the reference switch\nopens first. The far plate floats;\nits charge cannot change"),
    ("3", "Connect: the input switch opens,\nthe ramp switch puts the first\nplate on the ramp, at 0.42 V"),
    ("4", "Measure: the ramp rises and the\nfloating plate with it. It is back at\n1.65 V when ramp = stored input"),
], dy=0.118, size=12, num_w=0.1)
ok.lines(fig, p3.xl, p3.yc + 0.012, [
    ("Bottom-plate sampling", ok.B), "the reference switch opens\nfirst; its small error is the\nsame for every input",
    ("Pedestal", ok.B), "a constant error like that:\nmeasured once per cell\nand subtracted",
    ("Step (1 LSB)", ok.B), "one count of the counter\n= 6.70 mV",
], size=12, gap=0.011)
K.bottom_takeaway(fig, p3, "Each cell has its own\ncomparator: one ramp\nmeasures all four at once.", h=0.145, size=13)
K.footnote(fig, "The capacitor is 54.5 fF. The comparator signals the moment the floating plate is back at 1.65 V; "
           "the latch passes it on at the next clock edge.")
ok.save(fig, 3, "cell")
