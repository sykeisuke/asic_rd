"""fig_o21_overlay -- slide 21: schematic and post-layout waveforms on the same axes (cell 1, typical).
Waveforms: data/wave_sch.npz, data/wave_lay_tt.npz (extract.py). Numbers: claims.py, slide 21."""
import ok

K = ok.K
fig = K.slide("With the real wires the circuit behaves the same, slightly later")
p = K.panel(fig, 0.025, 0.975, "", "The same test on the schematic and on the layout with extracted parasitics")
ok.plot(fig, ok.plots.fig_overlay, p.xl, 0.185, p.xr, 0.79)
ok.strip(fig, p, "Same order of events. The plate reaches the reference about 65 ns later, a little over one clock "
         "period: code 81 instead of 79.", h=0.058, size=13)
K.footnote(fig, "Orange adds the 2639 capacitors extracted from the layout; wire resistance is not extracted. Switch "
           "edges are 0.2 to 0.4 ns later.\nThe shift grows from 53 to 73 ns with the input: mostly pedestal, plus a 0.2 % gain change.")
ok.save(fig, 21, "overlay")
