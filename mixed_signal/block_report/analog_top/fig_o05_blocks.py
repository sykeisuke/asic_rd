"""fig_o05_blocks -- slide 5: the block diagram of the macro (plots.fig_blocks, drawn from
mixed_signal/Analog_top/analog_top.sch) and what each block does."""
import ok

K = ok.K
fig = K.slide("The macro is built from nine kinds of block")
p1 = K.panel(fig, 0.025, 0.635, 1, "How the blocks connect")
p2 = K.panel(fig, 0.650, 0.975, 2, "What each block does")
K.arrow(fig, 0.6425)
ok.plot(fig, ok.plots.fig_blocks, p1.xl, 0.115, p1.xr, 0.775)
K.table(fig, p2.xl, p2.xr, p2.yc + 0.02, [
    [("Sampling cell ×4", ok.B), "3 switches + capacitor:\nstores one sample"],
    [("Comparator ×4", ok.B), "signals when the plate\nreaches 1.65 V"],
    [("Latch ×4", ok.B), "passes the decision on\nat a clock edge"],
    [("Sequencer", ok.B), "makes the 12 switch\nsignals from the clock"],
    [("Ramp", ok.B), "73 capacitors charged\nby a constant current"],
    [("Current source", ok.B), "makes that current,\n0.545 µA"],
    [("V$_{DD}$/2 reference", ok.B), "the 1.65 V level"],
    [("Ramp start level", ok.B), "0.42 V, where the\nramp waits"],
    [("Bias generator", ok.B), "operating currents\nof the other blocks"],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.058, size=11.5)
K.bottom_takeaway(fig, p2, "In: input, clock, start, ramp reset.\nOut: one line per cell, Q0 to Q3.", h=0.095, size=12.5)
K.footnote(fig, "The analog blocks run from the analog supply; the sequencer, the latches and the clock gates of the current source run from the digital supply.")
ok.save(fig, 5, "blocks")
