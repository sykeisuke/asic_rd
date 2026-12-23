"""fig_o29_item1 -- slide 29: open item 1 in short: the reference while the four cells sample (real
waveforms, data/wave_*.npz) and the plate error of cells 1 to 3 against cell 0. Numbers: the post-layout
runs through data/cases.json; the "expected" bars are computed in plots.fig_vref_sampling (claims.py, slide 29)."""
import ok
import pages

K = ok.K
fig = K.slide("Open item 1: a moving input disturbs the shared reference")
p = K.panel(fig, 0.025, 0.975, "", "The shared reference while the four cells sample, and what it does to each cell")
r = ok.plot(fig, ok.plots.fig_vref_sampling, p.xl, 0.430, p.xr, 0.772)
ss, tt = ok.C["lay_ss"], ok.C["lay_tt"]
low, pred, meas = r["lay_ss"]["low_mv"], r["lay_ss"]["pred"], r["lay_ss"]["meas"]
lo, hi = min(pred[k] / meas[k] for k in (1, 2, 3)), max(pred[k] / meas[k] for k in (1, 2, 3))
assert 0.52 < lo < 0.57 and 0.77 < hi < 0.81, (lo, hi)
ok.cols(fig, p, 0.425, [
    [("What is compared", ok.B), "Plate error: ramp minus sampled input at the\ndecision, per cell. The four cells must agree\nwithin 0.25 step.",
     "Slow corner after layout: %.2f / %.2f / %.2f / %.2f,\nspread 0.45. Typical layout %.2f; schematic at\nthe slow corner 0.14."
     % (tuple(ss["bps_err"]) + (tt["bps_spread"],))],
    [("What the waveform shows", ok.B), "Each sample itself dips the reference by only\n2 to 12 mV, gone in about 15 ns.",
     "20 ns later the test steps the input to the next\nlevel (0.39 / 0.49 / 0.49 V in 0.1 ns): the reference\nswings 59 / 51 / 27 mV, coupled in through the\ncapacitors of the cells still following the input.",
     "Cells 1 to 3 sample %.1f / %.1f / %.1f mV low (circles):\n55 to 80 %% of the differences." % (low[1], low[2], low[3])],
    [("What the follow-up runs show", ok.B), "Four equal, steady inputs: the cells agree within\n0.008 step. The spread comes from the moving input.",
     "One full-range step 20 ns after a sample: the next\ncell is 1.2 to 1.35 steps off, the later ones within 0.03.",
     ("10 MHz full-range sine: 5.9 steps peak to peak off a\npure sine after layout, 4.9 on the schematic. Input-\ndependent: it does not calibrate out. No fix designed.", ok.BAD)],
], size=11.5, gap=0.007)
F = pages.failures()
y1 = ok.strip(fig, p, "The cause is in the design and the layout adds to it: it limits accuracy for fast inputs."
              + (" Details: from page %d on." % pages.page(F[0]) if F else ""), h=0.055, size=12.5)
K.footnote(fig, "Slow corner: slow transistors, 85 °C, 3.0 V supply. Circles: the reference at each cell's sampling "
           "moment.\nHatched bars: the shift expected from the low reference alone. Follow-up runs: 21 December, same corner, extracted macro.")
ok.save(fig, 29, "item1", links=[(p.xl, p.y0 + 0.022, p.xr, y1, "page:" + F[0])] if F else [])
