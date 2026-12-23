"""midref_03_results -- typical results against the gates, and the noise at three corners.

Numbers: data/summary.json <- runs/midrail-ref/20261217T013936Z/metrics.json (44/44 PASS);
worst cells from data/pvt_op.csv / pvt_kick.csv (same run). Noise: V_REF at the decision minus
V_REF at the sample on the one node, referred to the ADC input (LSB 1.5 V / 256), against the
0.080 LSB allocation; 'two buffers' = midref_v2's wiring from the same spectra. Area: midref.spice
header (v2 README area rules) [P], not a run figure.
"""
import csv
import json
import os

import matplotlib.pyplot as plt
import numpy as np

import style
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "data", "summary.json")))
m = S["metrics"]
op = list(csv.DictReader(open(os.path.join(HERE, "data", "pvt_op.csv"))))
kk = list(csv.DictReader(open(os.path.join(HERE, "data", "pvt_kick.csv"))))
cell = lambda r: f"{r['corner'].replace('typical', 'tt')}/{r['temp']} °C/{r['vdd']} V" + (
    "" if float(r["bias"]) == 1 else f"/{r['bias']}× bias")
hf = min(op, key=lambda r: float(r["hr_f_mv"]))
hib = min(op, key=lambda r: float(r["hr_ib_mv"]))
hd = min(op, key=lambda r: float(r["hr_diode_mv"]))
ks = max(kk, key=lambda r: float(r["ts_ns"]))

fig = plt.figure(figsize=(16, 7.0))
ax = fig.add_axes([0.05, 0.14, 0.24, 0.74])
lab = ["tt 27 °C\n3.3 V", "ss 85 °C\n3.0 V", "ff 0 °C\n3.6 V"]
one = [m["noise_typical_27_3p3_lsb"], m["noise_ss_85_3_lsb"], m["noise_ff_0_3p6_lsb"]]
two = [m["noise_typical_27_3p3_two_lsb"], m["noise_ss_85_3_two_lsb"], m["noise_ff_0_3p6_two_lsb"]]
x = np.arange(3)
ax.bar(x - 0.18, one, 0.34, color=ORANGE, label="one buffer (this cell)")
ax.bar(x + 0.18, two, 0.34, color=GREY, label="two buffers on one tap (v2)")
for i in range(3):
    ax.text(x[i] - 0.18, one[i] + 0.002, "%.4f" % one[i], ha="center", va="bottom", fontsize=FS_T - 1.5)
ax.axhline(0.080, color=RED, lw=1.6, ls="--")
ax.text(2.45, 0.081, "allocation 0.080 LSB", color=RED, fontsize=FS_T, ha="right", va="bottom")
ax.set_xticks(x)
ax.set_xticklabels(lab, fontsize=FS_T)
ax.set_ylim(0, 0.095)
ax.set_ylabel("noise, decision − sample [LSB rms]", fontsize=FS_S)
ax.legend(fontsize=FS_T, frameon=False, loc="upper left", bbox_to_anchor=(0.0, 0.8))
ax.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax.tick_params(labelsize=FS_T)

tx = fig.add_axes([0.35, 0.0, 0.65, 0.97])
tx.axis("off")
G, R = GREEN, INK
rows = [
    ("", "gate", "typical / worst cell", INK),
    ("$V_{REF}$ − $V_{DD}$/2", "≤ 50 mV", "%+.2f mV / worst %+.2f mV (%s)" % (m["op_err_typ_mv"], S["worst_err"]["value"],
                                                                      S["worst_err"]["cell"].replace("typical", "tt")), G),
    ("Supply, whole reference incl. $I_B$", "—", "%.2f µA = %.1f µW (max %.1f µA)" % (m["op_isup_typ_ua"], m["op_power_typ_uw"], m["op_isup_max_ua"]), R),
    ("Follower headroom XM1 / XM4", "≥ 0", "worst %+.0f mV (%s)" % (float(hf["hr_f_mv"]), cell(hf)), G),
    ("Bias sources XMIB / XMIT, diodes XM2 / XM5", "≥ 0", "worst %+.0f mV / %+.0f mV" % (float(hib["hr_ib_mv"]), float(hd["hr_diode_mv"])), G),
    ("$S_0$′ kick: back within ½ LSB", "≤ 250 ns", "typ %.1f ns / worst %.1f ns (%s)" % (m["kick_typ_c1_ts_ns"], float(ks["ts_ns"]), cell(ks)), G),
    ("$S_0$′ kick: peak; residual at 250 / 300 ns", "residual ≤ 2.93 mV", "peak ≤ %.1f mV; residual ≤ %.3f mV" % (m["kick_pk_worst_mv"], max(float(r["rr_mv"]) for r in kk)), G),
    ("Noise, decision − sample (typ)", "≤ 0.080 LSB", "%.4f LSB; %.1f µV rms at the output" % (m["noise_typical_27_3p3_lsb"], m["noise_typical_27_3p3_out_uv"]), G),
    ("Comparator (11 dev., $V_{REF}$ on inn): trip shift", "≤ 0.05 LSB", "%+.4f LSB vs an ideal node" % m["cmp_dt_lsb"], G),
    ("Node in the 200 ns before the trip", "≤ ¼ LSB", "within %.1f µV (%.0f µV over the conversion)" % (m["cmp_pkpre_uv"], m["cmp_pkall_uv"]), G),
    ("A neighbour's $S_0$′ closing in a hold", "≤ 0.25 LSB", "trip moves ≤ %.1e LSB" % max(abs(m[k]) for k in m if k.startswith("cmp_hold") and k.endswith("shift_lsb")), G),
    ("  ... dout during that hold, 2 LSB code", "reported", "falls falsely (sourcing case): timeline rule", RED),
    ("Offset, Monte Carlo 200 draws (typ)", "|μ| + 3σ ≤ 50 mV", "σ %.2f mV, μ %+.2f mV → %.1f mV" % (m["mc_sigma_out_mv"], m["mc_mean_out_mv"], abs(m["mc_mean_out_mv"]) + 3 * m["mc_sigma_out_mv"]), G),
    ("Area (MOS + poly + MIM)", "—", "441 µm² [P]", R),
]
y = 0.97
for i, (a, b, c, col) in enumerate(rows):
    w = "bold" if i == 0 else None
    tx.text(0.0, y, a, fontsize=FS_S, va="top", fontweight=w)
    tx.text(0.40, y, b, fontsize=FS_S, va="top", fontweight=w)
    tx.text(0.57, y, c, fontsize=FS_S, va="top", color=col, fontweight=w)
    y -= 0.066
    tx.plot([0, 1], [y + 0.014] * 2, color=INK if i == 0 else "#D9D9D9", lw=0.9)
tx.text(0.0, y - 0.01, "Typical / 27 °C / 3.3 V, ideal $I_B$ 12.36 µA unless a worst cell is named (45 PVT cells + 0.69× / 1.77× bias); "
        "green = gated and passing.\nLSB 1.5 V / 256 = 5.86 mV. runs/midrail-ref/20261217T013936Z, %d / %d PASS." % (S["n_pass"], S["n_checks"]),
        fontsize=FS_T, color=GREY, va="top")
tx.set_xlim(0, 1)
tx.set_ylim(0, 1)
save_fig(fig, "midref_03_results")
