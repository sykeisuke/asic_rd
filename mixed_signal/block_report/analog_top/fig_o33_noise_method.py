"""fig_o33_noise_method -- how the noise of one cell was simulated. Waveforms: data/noise_waves.npz (schematic run),
numbers: data/noise.json (extract.py)."""
import json
import os

import ok

K = ok.K
n = json.load(open(os.path.join(ok.DATA, "noise.json")))["pex"]
fig = K.slide("Cell noise: repeated conversions with every transistor noisy")
p1 = K.panel(fig, 0.025, 0.40, 1, "How it was simulated")
p2 = K.panel(fig, 0.415, 0.975, 2, "48 conversions of one input")
K.arrow(fig, 0.4075)
y = ok.steps(fig, p1, [
    ("1", "One cell of the macro: switches, capacitor,\ncomparator, latch, and the real ramp"),
    ("2", "Every transistor makes its own random noise in\ntime, 1 kHz to 2 GHz"),
    ("3", "The input is placed where the decision falls on\na clock edge: noise alone picks the code"),
    ("4", "%d conversions at code 16, %d at code 240.\nThe spread of the decision time is the noise" % (n["c16"]["n"], n["c240"]["n"])),
    ("5", "Repeated with one block noisy at a time, to\nshare the noise out"),
], y=p1.yc + 0.02, dy=0.078, size=11.5, num_w=0.075)
ok.lines(fig, p1.xl, y - 0.03, [
    ("Not included", ok.OPEN),
    "Noise of the bias, the references and the ramp\ncurrent (ideal here); other temperatures, supplies\nand process corners."], size=11.5, gap=0.008)
ok.plot(fig, ok.plots.fig_noise_waves, p2.xl, p2.y0 + 0.02, p2.xr, 0.775)
K.footnote(fig, "Simulator: VACASK, checked against ngspice without noise (decision within 0.05 step). Waveforms: the schematic "
           "run. The result on the next page uses the comparator extracted from its layout.")
ok.save(fig, 33, "noise_method")
