"""fig_o06_timeline -- slide 6: one whole acquisition, macro schematic, typical conditions.
Waveforms: data/wave_sch.npz; settling times and codes: data/cases.json (extract.py)."""
import ok

K = ok.K
c = ok.C["sch"]
r = c["reduce"]
fig = K.slide("One acquisition: power-up, four samples, one ramp, four decisions")
p = K.panel(fig, 0.025, 0.975, "", "The whole sequence, simulated on the macro schematic")
ok.plot(fig, ok.plots.fig_timeline, p.xl, 0.335, p.xr, 0.79)
ok.cols(fig, p, 0.325, [
    [("1  Power-up", ok.B), "Levels settle: reference %.2f µs, bias %.2f µs,\nramp start level %.1f µs."
     % (r["settle_vref_ns"] / 1e3, r["settle_pbias0_ns"] / 1e3, r["settle_vramp_ns"] / 1e3),
     "First conversion after 60 µs: the ramp\ncurrent source needs up to 49 µs to start."],
    [("2  Four samples", ok.B), "One clock period apart.",
     "The test input steps between samples,\nso each cell holds a different value."],
    [("3  One ramp, four decisions", ok.B), "Released 300 ns after the last sample,\n10 clock periods after the start signal falls.",
     "Each floating plate reaches the\nreference at its own time."],
], size=11.5, gap=0.008)
ok.strip(fig, p, "Codes %d, %d, %d, %d for inputs placed at 16.5, 80.5, 160.5 and 240.5 steps."
         % tuple(c["codes"]), h=0.058, size=13)
K.footnote(fig, "Ideal codes: 16, 80, 160, 240. The results are 0 to 3 lower: the ramp is 1.56 % steep, which grows with the "
           "code, and the comparator switches about 2 mV early.")
ok.save(fig, 6, "timeline")
