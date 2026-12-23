"""fig_o23_conditions -- slide 23: the macro schematic over 45 process / temperature / supply cases, and the
noise of one cell. Data: data/pvt_cells.csv, data/noise.json (extract.py). Numbers: claims.py, slide 23."""
import json
import os

import ok
import pages

K = ok.K
n = json.load(open(os.path.join(ok.DATA, "noise.json")))
fig = K.slide("Over 45 conditions the function holds; one limit is exceeded at 3.6 V")
p = K.panel(fig, 0.025, 0.975, "", "Macro schematic: 5 process corners × 3 temperatures × 3 supplies; noise of one cell")
ok.plot(fig, ok.plots.fig_pvt_noise, p.xl, 0.335, p.xr, 0.79)
ok.cols(fig, p, 0.325, [
    [("a  Plate voltage", ok.B), "Over 3.3 V only at a 3.6 V supply, 9 %\nabove nominal: 3.306 to 3.335 V.",
     "Always at least 0.23 V under the supply."],
    [("b  Cell-to-cell spread", ok.B), "Under 0.14 step in every case;\nlimit 0.25."],
    [("c  Code shift", ok.B), "At most one code with temperature:\nthe pedestal drifts about one step\nfrom 0 °C to 85 °C."],
    [("d  Noise", ok.B), "%.3f and %.3f step at codes\n16 and 240; 0.25 allowed." % (n["c16"]["sigma"], n["c240"]["sigma"])],
], size=11.5, gap=0.008, widths=[0.31, 0.25, 0.26, 0.18])
ok.strip(fig, p, "Every functional check passes in all 45 cases. The plate voltage at 3.6 V is accepted by the owner. "
         "Calibrate at the operating temperature.", h=0.058, size=12.5)
K.footnote(fig, "Bars: the schematic noise run. Both totals meet the limit, but the run is marked failed: five sub-runs were lost and a "
           "repeat at a tighter\ntolerance gave %.2f times the noise at code 240. The run with the extracted comparator passes: pages %d to %d."
           % (n["tol_ratio"], pages.page("o33"), pages.page("o35")))
ok.save(fig, 23, "conditions")
