"""fig03_results -- ramp_simple: the gated results against their gates (typical), and the
comparator-ramp trip-kick crosstalk against the distance between aggressors and victim.

Data: data/checks.csv, data/record.json, data/crosstalk.csv (extract.py; the record
runs/ramp-simple/20261118T211331Z and, if present, the src re-run).
Bar = fraction of the gate used (value / limit; for a minimum, limit / value).
"""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, LIGHT, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
R = json.load(open(os.path.join(D, "record.json")))
CK = {}
for r in csv.DictReader(open(os.path.join(D, "checks.csv"))):
    CK[r["metric"]] = r          # the src re-run (listed last) wins for the src metrics
X = np.loadtxt(os.path.join(D, "crosstalk.csv"), delimiter=",", skiprows=1)

SEL = [  # metric, label, unit, format
    ("nom_slope_dev_pct", "slope vs design slope (R1)", "%", "%.3f"),
    ("nom_inl_end_lsb", "ramp INL end-point, alone (R6)", "LSB", "%.4f"),
    ("adc4_ramp_inl_lsb", "ramp INL in the conversion (R6)", "LSB", "%.3f"),
    ("adc4_src_inl_lsb", "  … on the real ic_source (R6)", "LSB", "%.3f"),
    ("adc4_xtr_d24_lsb", "trip-kick crosstalk, 3 aggr. 24 LSB (R9)", "LSB", "%.3f"),
    ("adc4_xts_d24_lsb", "  … on the real ic_source (R9)", "LSB", "%.3f"),
    ("adc4_xc_v20_lsb", "S1-connection crosstalk (R8b/R9)", "LSB", "%.3f"),
    ("kick_kick3_lsb", "3 decision kicks on the ramp (R9)", "LSB", "%.4f"),
    ("size_rst_drop_worst_lsb", "drop at TR, ss/85/3.0, 1.1× I (R8a)", "LSB", "%.3f"),
    ("size_rst_tau_worst_ns", "reset τ, ss/85/3.0 (R8b)", "ns", "%.1f"),
    ("nom_kick_res_tr_mv", "S1 charge left at TR (R8b)", "mV", "%.4f"),
    ("nom_rec_ns", "recovery after the reset (R11)", "ns", "%.0f"),
    ("islow_vr_255_v", "$V_{RAMP}$ at count 255, 0.98× I (R4)", "V", "%.3f"),
    ("adc4_ramp_gain_err_pct", "gain error in the conversion (R1/R7)", "%", "%.3f"),
]
fig = plt.figure(figsize=(16, 6.6))
ax = fig.add_axes([0.25, 0.10, 0.25, 0.86])
n = len(SEL)
for i, (k, lab, u, fmt) in enumerate(SEL):
    y = n - 1 - i
    c = CK[k]
    v, lim = float(c["value"]), float(c["limit"])
    fr = abs(v) / lim if c["op"] == "<=" else lim / v
    col = GREEN if c["verdict"] == "PASS" else RED
    ax.barh(y, 1.0, color=LIGHT, height=0.62, zorder=0)
    ax.barh(y, max(fr, 0.004), color=col, height=0.62, zorder=1)
    ax.text(-0.02, y, lab, ha="right", va="center", fontsize=FS_S - 1)
    ax.text(1.03, y, "%s %s   %s %s %s" % (fmt % v, u, "≤" if c["op"] == "<=" else "≥", fmt % lim, u),
            ha="left", va="center", fontsize=FS_S - 1)
ax.axvline(1.0, color=INK, lw=1.0)
ax.set_xlim(0, 1.0)
ax.set_ylim(-0.6, n - 0.4)
ax.set_yticks([])
ax.set_xticks([0, 0.5, 1.0])
ax.set_xticklabels(["0", "½", "gate"])
ax.spines["left"].set_visible(False)
ax.set_xlabel("fraction of the gate used", fontsize=FS_S)

b = fig.add_axes([0.71, 0.16, 0.27, 0.74])
b.semilogx(X[:, 0], X[:, 1], "o-", color=ORANGE, lw=1.6, label="ramp's share (real − ideal ramp)")
b.semilogx(X[:, 0], X[:, 2], "s--", color=GREY, lw=1.0, ms=4, label="cells and references alone")
b.axhline(0.30, color=RED, lw=1.0, ls="--")
b.text(0.27, 0.31, "accepted 0.30 LSB (ADR 0025)", color=RED, fontsize=FS_T, va="bottom")
if "adc4_xts_d24_lsb" in CK:
    b.plot([24], [float(CK["adc4_xts_d24_lsb"]["value"])], "D", color=BLUE, ms=7, label="real ic_source")
b.set_xticks(X[:, 0])
b.set_xticklabels(["%g" % v for v in X[:, 0]], fontsize=FS_T)
b.minorticks_off()
b.set_xlabel("aggressors decide this many LSB before the victim")
b.set_ylabel("victim shift (LSB)")
b.set_ylim(-0.02, 0.36)
b.legend(loc="center left", fontsize=FS_T, frameon=False, bbox_to_anchor=(0.0, 0.55))
fig.text(0.25, -0.02, "Typical, 27 °C, 3.3 V; macro bench = the frozen v5 Analog_top with this ramp substituted. "
         "Slow margin left to the cell (R3): %+.2f %%.  %d / %d checks PASS."
         % (R["size_slow_margin_cell_pct"], R["n_checks"] - R["n_fail"], R["n_checks"]),
         fontsize=FS_T, color=GREY)
save_fig(fig, "ramp_simple_03_results")
