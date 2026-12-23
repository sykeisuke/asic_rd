"""fig_o22_compare -- slide 22: schematic against layout in numbers, typical and two corners.
Numbers: data/cases.json (extract.py, from the post-layout runs); plot plots.fig_plate_error."""
import ok

K = ok.K
C = ok.C
k = ["sch", "lay_tt", "lay_ss", "lay_ff"]
fig = K.slide("After layout, typical and fast pass; the slow corner fails a check")
p1 = K.panel(fig, 0.025, 0.625, 1, "The same test in four cases")
p2 = K.panel(fig, 0.640, 0.975, 2, "Plate error of the four cells")
K.arrow(fig, 0.6325)


def row(name, f):
    return [name] + [f(C[x]) for x in k]


def spread(c):
    v = c["bps_spread"]
    return ("%.2f" % v, ok.BAD if v > 0.25 else ok.OKC)


cols = [(0.0, "left"), (0.46, "right"), (0.64, "right"), (0.82, "right"), (1.0, "right")]
span = p1.xr - p1.xl
for (fx, ha), s, col in zip(cols[1:], ["Schematic", "Layout", "Layout", "Layout"], [ok.SCH, ok.LAY, ok.LAY, ok.LAY]):
    K.txt(fig, p1.xl + fx * span, p1.yc + 0.022, s, size=12, color=col, weight="bold", ha=ha)
K.table(fig, p1.xl, p1.xr, p1.yc - 0.012, [
    ["Temperature, supply", "27 °C, 3.3 V", "27 °C, 3.3 V", "85 °C, 3.0 V", "0 °C, 3.6 V"],
    row("Codes of the four cells", lambda c: "/".join(str(x) for x in c["codes"])),
    row("Deviation from a line,\nsteps (limit 0.5)", lambda c: "%.3f" % c["reduce"]["xfer_d_res_max_lsb"]),
    row(("Plate error spread,\nsteps (limit 0.25)", ok.B), spread),
    row("Switch-edge gaps, ns", lambda c: "%.2f / %.2f" % (c["seq_g20"][0] * 1e9, min(c["seq_g01"]) * 1e9)),
    row("Ramp slope, V/µs", lambda c: "%.4f" % c["reduce"]["ramp_slope_vpus"]),
    row("Highest plate voltage, V", lambda c: "%.3f" % c["vbot_max"]),
    row("Power in the ramp, µW\n(analog + digital)", lambda c: "%.0f + %.0f" % (c["reduce"]["pw_avdd_uw"], c["reduce"]["pw_dvdd_uw"])),
    ["Checks passed", "13 of 13", ("13 of 13", ok.OKC), ("12 of 13", ok.BAD), ("13 of 13", ok.OKC)],
], cols=cols, dy=0.0515, size=11.5, header=["", "typical", "typical", "slow corner", "fast corner"])
ok.plot(fig, ok.plots.fig_plate_error, p2.xl, 0.385, p2.xr, 0.79)
ok.lines(fig, p2.xl, 0.37, [
    "Plate error: ramp minus input at the moment\nof decision. Its common part is pedestal;\nits spread between cells must stay small."], size=11.5)
K.bottom_takeaway(fig, p2, "Slow corner: spread 0.45 step,\nlimit 0.25. The schematic there\ngives 0.14 (open item 1).", h=0.125, size=13)
K.footnote(fig, "A corner is a worst-case combination of slow or fast transistors, temperature and supply; typical is "
           "27 °C and 3.3 V.\nAfter layout the codes move by 2 at typical and by 1 to 2 at the two corners (pedestal). The eight other slow-corner cases give 0.27 to 0.42 step. \nNot run on the layout: the 34 other cases, mismatch.")
ok.save(fig, 22, "compare")
