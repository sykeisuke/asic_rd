"""fig_o27_controller -- slide 27: the controller's sequence over real waveforms of the macro schematic
simulation (data/wave_sch.npz), and the wait before the ramp, 10 clock periods.
Facts: the controller's source and self-check, and
mixed_signal/Analog_top/tb_params.inc (claims.py, slide 27)."""
import ok

K = ok.K
fig = K.slide("Ramp reset follows a clock count: 10 periods, as the macro needs")
p = K.panel(fig, 0.025, 0.975, "", "The controller's sequence (waveforms: macro schematic simulation)")
r = ok.plot(fig, ok.plots.fig_ctrl, p.xl, 0.36, p.xr, 0.79)
assert abs(r["wait_periods_simulated"] - 10) < 1e-6
ok.cols(fig, p, 0.35, [
    [("Sampling", ok.B), "Idle: cells follow the input, ramp reset high.",
     "On start the sampling level drops: cell 0\nsamples at the next clock edge, cells 1 to 3\none period apart."],
    [("Wait, then convert", ok.B), "The controller counts clock periods, then drops\nramp reset and starts the counter on one edge.",
     "The wait covers the 4 samples and 300 ns of\nsettling: 1 + 3 + 6 = 10 periods."],
    [("Capture", ok.B), "Each clock edge looks at Q0 to Q3; a line seen low for the\nfirst time stores the counter value for its cell.",
     "A cell that never decides reads 255 and sets its timeout flag.",
     ("The controller's self-check passes on this sequence.", ok.OKC)],
], size=11.5, gap=0.008, widths=[0.31, 0.34, 0.35])
ok.strip(fig, p, "The controller and the macro simulations use the same wait. Not run: the controller driven by "
         "the macro's own decision times.", h=0.058, size=12.5)
K.footnote(fig, "Ramp reset goes high one period after the counter reads 255, or earlier once all four results are stored: in the chip the ramp runs at most\n256 periods. The simulations and the specification run it 259 periods. A cell that decides in the last period still gets its result (255).")
ok.save(fig, 27, "controller")
