"""fig_f07_tests_sine -- failure 1, test C: a 10 MHz sine of the bench's range on the laid-out macro at the slow
case, four phases (16 sampled values). Waveforms: data/f_tests_wave.npz (phase 0: the samples fall on the steepest
part; phase 90: on the peaks). Fit results: data/f_tests.json (stim_summary.py: one sine for all cells, then
amplitude and phase free per cell). The impedance and the frequency estimate are arithmetic on those numbers,
computed here; they are not simulated."""
import math

import fk
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import fk_tests as X  # noqa: E402

M, W = X.M, X.wave()
lsb = X.T["wave"]["s0"]["lsb_mv"]                       # mV per step at this case
slope = math.pi * 10e6 * 224 * lsb * 1e-3               # V/s, steepest point of the sine
z_kohm = M["c_low_slope0_mv"] * 1e-3 / (4 * X.C_HOLD * slope) / 1e3
skew = M["c_delay_spread_ns"]
f_ok = 0.25 * lsb * 1e-3 / (skew * 1e-9) / (math.pi * 224 * lsb * 1e-3) / 1e6      # MHz, full range, 0.25 step between cells
have_cs = "cs_res_pp_lsb" in M

fig = K.slide("Test C: at 10 MHz each cell samples at its own instant")
p1 = K.panel(fig, 0.025, 0.375, 1, "Input and reference")
p2 = K.panel(fig, 0.390, 0.690, 2, "16 samples against a sine")
p3 = K.panel(fig, 0.705, 0.975, 3, "Why: who still follows")
K.arrow(fig, 0.3825)
K.arrow(fig, 0.6975)

x0, x1 = p1.xl + 0.050, p1.xr - 0.004
a1 = fk.plot_axes(fig, x0, 0.595, x1, 0.745, ylabel="input (V)")
a2 = fk.plot_axes(fig, x0, 0.270, x1, 0.575, xlabel="time after cell 0 samples (ns)", ylabel="reference − settled (mV)")
a1.plot(W["s0_t"], W["s0_vin"], color=K.INK, lw=1.5)
a2.plot(W["s0_t"], W["s0_vref"], color=K.RED, lw=1.6)
a2.axhline(0, color=K.INK, lw=0.8, ls=(0, (4, 3)))
for a in (a1, a2):
    a.set_xlim(-60, 200)
    for k in range(4):
        a.axvline(50 * k, color="#BBBBBB", lw=0.8, zorder=0)
a1.set_xticklabels([])
a1.set_ylim(0.2, 2.0)
for k in range(4):
    a1.text(50 * k, 2.03, "cell %d" % k, ha="center", va="bottom", fontsize=10.5)
    v = -M["c_low_sine_0_c%d_mv" % k]
    a2.plot([50 * k], [v], "o", ms=6.5, mfc="white", mec=K.RED, mew=1.7, zorder=5)
    a2.text(50 * k + 5, v + (4 if v > 0 else -4), "%+.0f" % v, fontsize=10.5, color=K.RED, weight="bold", ha="left", va="center")
a2.set_ylim(-52, 52)
K.txt(fig, p1.xl, 0.200, "After layout, slow case, samples on the\nsteepest part of the sine. The reference\nswings with the input and gets "
      "quieter as\ncells stop following: 40, 29, 20, 10 mV.", size=11)

ax = fk.plot_axes(fig, p2.xl + 0.045, 0.420, p2.xr - 0.004, 0.700, xlabel="phase of the sine at the sample (degrees)",
                  ylabel="sample − best-fit sine (steps)")
ax.axhspan(-0.125, 0.125, color=K.FILL, zorder=0)
ax.axhline(0, color=K.INK, lw=0.8, ls=(0, (4, 3)))
for ph, k, r, low in X.sine_points("c"):
    ax.plot([ph], [r], "o", ms=7, mfc=X.CELL[k], mec="white", mew=0.8, zorder=4)
for k in range(4):
    ax.plot([], [], "o", ms=7, mfc=X.CELL[k], mec="white", label="cell %d" % k)
ax.legend(loc="upper center", ncol=4, frameon=False, fontsize=10, handletextpad=0.1, columnspacing=0.8, borderaxespad=0.0,
          bbox_to_anchor=(0.5, 1.16))
ax.set_xlim(-15, 345)
ax.set_xticks(range(0, 360, 90))
ax.set_ylim(-4, 4)
rows = [
    ["One sine for all cells", ("%.1f" % M["c_res_pp_lsb"], fk.R), "0.25"],
    ["Plus one offset per cell", ("%.1f" % M["c_res_pp_cal_lsb"], fk.R), "0.25"],
    ["Own instant per cell", ("%.2f" % M["c_res_pp_percell_lsb"], fk.R if M["c_res_pp_percell_lsb"] > 0.25 else fk.G), "0.25"],
]
if have_cs:
    rows.append([("Schematic, one sine", fk.M), ("%.1f" % M["cs_res_pp_lsb"], fk.R if M["cs_res_pp_lsb"] > 0.25 else fk.G), "0.25"])
yt = K.table(fig, p2.xl, p2.xr, 0.345, rows, cols=[(0.0, "left"), (0.80, "right"), (1.0, "right")], dy=0.036, size=11,
        header=["samples off the fit, peak to peak", "steps", "limit"])
if not have_cs:
    K.txt(fig, p2.xl, yt - 0.012, "The same on the schematic netlist: runs not finished.", size=10.5, color=K.MUTED)

n = (4, 3, 2, 1)
y = K.table(fig, p3.xl, p3.xr, p3.yc + 0.012, [
    [str(k), str(n[k]), "%.0f" % M["c_low_slope%d_mv" % k], ("%.2f" % -M["c_delay%d_ns" % k], fk.B)] for k in range(4)
], cols=[(0.0, "left"), (0.36, "right"), (0.68, "right"), (1.0, "right")], dy=0.038, size=11.5,
    header=["cell", "following", "ref. off", "early"])
K.txt(fig, p3.xl, y - 0.008, "following: cells on the input at that sample.\nref. off: mV, on the steepest part.\n"
      "early: the cell holds the input of so many\nns before its clock edge.", size=10, color=K.MUTED)
fk.steps(fig, p3, [
    ("1", "Each following cell pushes its\ncapacitor current into the\nreference: about 10 mV per cell."),
    ("2", "That acts like a shift of the\nsampling instant: %.1f ns between\ncell 0 and cell 3." % skew),
    ("3", "The reference is about %.0f k\u03a9\nat 10 MHz here (computed)." % z_kohm),
], y=y - 0.100, dy=0.080, size=11, num_w=0.075)
K.bottom_takeaway(fig, p3, "Grows with input speed and\nwith the number of cells.", h=0.085, size=12.5)
K.footnote(fig, "Band in panel 2: the 0.25 step limit. Estimate from the %.1f ns: cells agree within 0.25 step up to about %.1f MHz at full range "
           "(linear scaling, not simulated)." % (skew, f_ok))
fk.save(fig, "f07", "tests_sine")
