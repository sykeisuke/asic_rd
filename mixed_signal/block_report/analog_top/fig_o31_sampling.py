"""fig_o31_sampling -- the four samples on the macro schematic, typical: input, driven plates, the 12 switch
signals, and the switch order of one cell. Waveforms: data/wave_sch.npz; numbers: data/cases.json."""
import ok

K = ok.K
C = ok.C["sch"]
ap, g20, g01, t4 = (C[k][0] * 1e9 for k in ("seq_ap", "seq_g20", "seq_g01", "seq_t4"))
fig = K.slide("Four samples 50 ns apart, each taken by three switches in order")
p1 = K.panel(fig, 0.025, 0.605, 1, "Input, stored values and the 12 switch signals")
p2 = K.panel(fig, 0.620, 0.975, 2, "The order inside one cell")
K.arrow(fig, 0.6125)
ok.plot(fig, ok.plots.fig_sampling, p1.xl, p1.y0 + 0.015, p1.xr, 0.775)
ok.plot(fig, ok.plots.fig_switch_order, p2.xl, 0.475, p2.xr, 0.775)
ok.steps(fig, p2, [
    ("1", "The reference switch opens %.2f ns after the\nclock edge: this moment is the sample" % ap),
    ("2", "The input switch opens %.2f ns later. Its charge\nerror lands on the driven plate and drops out" % g20),
    ("3", "The ramp switch closes %.2f ns after that and\nconnects the cell to the waiting ramp" % g01),
], y=0.46, dy=0.072, size=11.5, num_w=0.07)
K.bottom_takeaway(fig, p2, "Smallest gap: %.2f times the delay of four\ninverters in the same conditions (at least 1)." % (g01 / t4), h=0.095, size=12.5)
K.footnote(fig, "Macro schematic at 27 °C and 3.3 V. The input is a test staircase that moves 20 ns after each sample; "
           "a high level closes the switch.")
ok.save(fig, 31, "sampling")
