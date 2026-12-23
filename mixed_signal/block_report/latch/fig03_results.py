"""latch_03_results -- typical (27 C, 3.3 V) against the latch's SPEC.md gates S3-S12.

Data: data/record.json and the tables of runs/latch/20261119T003808Z (drive.csv, slew.csv,
aperture.csv, kick.csv). Each bar is value / gate (<= gates) or gate / value (>= gates),
so 1.0 is the gate on every row; the row text gives the number and the gate's label.
"""
import csv
import json

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import FS, FS_S, FS_T, GREEN, GREY, RED, save_fig  # noqa: E402

R = json.load(open("data/record.json"))
M = R["metrics"]
dr = next(r for r in csv.DictReader(open("data/drive.csv")) if r["tag"] == "drive_typ")
ap = [r for r in csv.DictReader(open("data/aperture.csv")) if r["tag"].startswith("ap_typ_")]
kick = list(csv.DictReader(open("data/kick.csv")))
f = lambda k: float(dr[k])
tcq = max(f("tcq_f1_ns"), f("tcq_f0_ns"))
qf = max(f("q_edge_f1_ns"), f("q_edge_f0_ns"))
lvl = max(3.3 - f("q_min_high"), f("q_max_low"))
ap_tcq = max(float(r["tcq_ns"]) for r in ap)
ROWS = [  # label, value, gate, sense, value text, gate text
    ("S3  load on dout", f("cin_max_ff"), 10.0, "<=", "%.2f fF" % f("cin_max_ff"), "≤ 10 fF"),
    ("S4  clock-to-q (fall), 50 fF", tcq, 20.0, "<=", "%.2f ns" % tcq, "≤ 20 ns"),
    ("S4  q 90-10 % fall, 50 fF", qf, 2.15, "<=", "%.2f ns" % qf, "≤ 2.15 ns"),
    ("S5  q static level from its rail", lvl, 1.0, "<=", "%.2f mV" % (lvl * 1e3), "≤ 1.0 V [U]"),
    ("S6  slowest clock edge passing", M["meas_slew_limit_typical_27C_3p3V_ns"], 1.0, ">=",
     "≥ %g ns (largest tested)" % M["meas_slew_limit_typical_27C_3p3V_ns"], "≥ 1 ns [A]"),
    ("S7  clock-to-q at the boundary (1 fs)", ap_tcq, 75.0, "<=", "%.2f ns" % ap_tcq, "< 75 ns"),
    ("S10  kick, code-dependent part", abs(M["meas_kick_spread_lsb"]), 0.01, "<=",
     "%.1e LSB" % abs(M["meas_kick_spread_lsb"]), "≤ 0.01 LSB"),
]
n_ap = len(ap)
n_one = sum(1 for r in ap if r["n_fall"] == "1" and r["n_rise"] == "0")
n_latch = sum(int(r["n_latch_ok"]) for r in kick)
n_ph = sum(int(r["n_phases"]) for r in kick)
FLAGS = [
    ("S2  q moves once at each of 4 sampling edges", dr["edges_ok"] == "1"),
    ("S7  q falls exactly once, never rises (%d typical runs)" % n_ap, n_one == n_ap),
    ("S12  with comparator: q at the first edge after dout (%d/%d)" % (n_latch, n_ph), n_latch == n_ph),
]

fig = plt.figure(figsize=(14, 6.2))
ax = fig.add_axes([0.32, 0.38, 0.40, 0.58])
n = len(ROWS)
for i, (lab, v, g, sense, vt, gt) in enumerate(ROWS):
    y = n - 1 - i
    frac = v / g if sense == "<=" else g / v
    ax.barh(y, max(frac, 0.004), height=0.55, color=GREEN if frac <= 1 else RED, alpha=0.85)
    ax.text(-0.012, y, lab, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=FS_S)
    ax.text(1.04, y, vt + "   " + gt, va="center", fontsize=FS_S)
ax.axvline(1.0, color=RED, lw=1.5)
ax.text(1.0, n - 0.35, "gate", color=RED, ha="center", va="bottom", fontsize=FS_T)
ax.set_xlim(0, 1.0)
ax.set_ylim(-0.6, n - 0.3)
ax.set_yticks([])
ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
ax.tick_params(labelsize=FS_T)
ax.set_xlabel("value / gate  (≤ gates);   gate / value  (≥ gates)", fontsize=FS_S)
ax.spines[["left"]].set_visible(False)
y0 = 0.21
for lab, ok in FLAGS:
    fig.text(0.315, y0, lab, ha="right", va="center", fontsize=FS_S)
    fig.text(0.33, y0, "pass" if ok else "FAIL", ha="left", va="center", fontsize=FS_S, color=GREEN if ok else RED)
    y0 -= 0.055
fig.text(0.42, 0.21, "Reported: DVDD %.2f µW clocked (d high) / %.2f µW (d low);\nleakage %.2f nA; 26 devices, 59.27 µm² [P]" % (
    f("p_dhigh_uw"), f("p_dlow_uw"), f("i_leak_na")), ha="left", va="top", fontsize=FS_S, color=GREY)
save_fig(fig, "latch_03_results")
