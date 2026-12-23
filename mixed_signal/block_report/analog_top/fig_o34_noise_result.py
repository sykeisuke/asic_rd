"""fig_o34_noise_result -- the noise of one cell against its share of the error budget.
Data: data/noise.json, data/noise_waves.npz (extract.py)."""
import json
import os

import ok

K = ok.K
N = json.load(open(os.path.join(ok.DATA, "noise.json")))
x, share = N["pex"], N["share_lsb"]
assert max(x[c]["sigma"] for c in ("c16", "c240")) < 0.25 * share
fig = K.slide("The noise of one cell is less than a quarter of its allowance")
p1 = K.panel(fig, 0.025, 0.565, 1, "Where the decision falls")
p2 = K.panel(fig, 0.58, 0.975, 2, "Result against its limit")
K.arrow(fig, 0.5725)
ok.plot(fig, ok.plots.fig_noise_hist, p1.xl, p1.y0 + 0.02, p1.xr, 0.775)


def r(name, d, col=None):
    return [name] + ["%.3f ± %.3f" % (d[c]["sigma"], d[c]["ci95"]) for c in ("c16", "c240")]


y = K.table(fig, p2.xl, p2.xr, p2.yc + 0.012, [
    [("Comparator from its layout", {"color": ok.LAY, "weight": "bold"})] + [(s, ok.B) for s in r("", x)[1:]],
    [("Schematic", {"color": ok.SCH, "weight": "bold"})] + r("", N)[1:],
    ["Limit", "%.2f" % share, "%.2f" % share],
], cols=[(0.0, "left"), (0.72, "right"), (1.0, "right")], dy=0.052, size=12, header=["noise, code steps (rms)", "code 16", "code 240"])
ok.lines(fig, p2.xl, y - 0.02, [
    ("Run with the extracted comparator: passes, %d of %d checks" % (x["n_pass"], x["n_pass"] + x["n_fail"]), ok.OKC),
    "Repeated with a five times tighter solver tolerance the\nnoise changes by a factor %.2f (up to %.2f allowed)." % (x["tol_ratio"], 1 + x["tol_limit"]),
    ("Schematic run: marked failed", ok.BAD),
    "Its two totals meet the limit, but five runs with a single\nblock noisy were lost, and the tighter tolerance gave\n%.2f times the noise at code 240. With that factor: %.3f step." % (N["tol_ratio"], N["tol_ratio"] * N["c240"]["sigma"]),
], size=11.5, gap=0.01)
K.bottom_takeaway(fig, p2, "0.055 and 0.057 step against 0.25:\nnoise does not limit the 8-bit code.", h=0.1, size=13)
K.footnote(fig, "One step is 6.70 mV at the input and 50 ns on the ramp. ± is the 95 % range from the number of conversions. "
           "Typical transistors, 27 °C, 3.3 V; ideal bias and references. Histograms: schematic run.")
ok.save(fig, 34, "noise_result")
