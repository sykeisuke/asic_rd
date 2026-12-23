"""fig02_sizing -- how size.py sized the three inverters (the OTA is the 12-device comparator's
sized core f003, kept device for device). (a) stage A: every n-type (strong NMOS) and p-type
(strong PMOS) inverter candidate, worst |DC trip - target| over five PVT cells against its gate
area; the n-type target is V_GS of the OTA load at balance. (b) stage B: all 128 INV1 x INV2 x
INV3 shortlist combinations through the charge-path bench, worst delay from the static trip
(4.5 / 40.5 LSB, typical and ss/85/3.0, ideal 1.931 uA) against the inverters' gate area.
Data: data/sizing_stage_a.csv, data/sizing_stage_b.csv, data/sizing_meta.json."""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

A = list(csv.DictReader(open(os.path.join("data", "sizing_stage_a.csv"))))
B = list(csv.DictReader(open(os.path.join("data", "sizing_stage_b.csv"))))
S = json.load(open(os.path.join("data", "sizing_meta.json")))
short_n = sorted({r["inv1"] for r in B} | {r["inv3"] for r in B})
short_p = sorted({r["inv2"] for r in B})

fig, (a0, a1) = plt.subplots(1, 2, figsize=(16, 5.9), gridspec_kw=dict(wspace=0.24))
for kind, col, short, chosen, lab in (("n", BLUE, short_n, S["inv1"], "n-type (strong NMOS): INV1 / INV3"),
                                      ("p", ORANGE, short_p, S["inv2"], "p-type (strong PMOS): INV2")):
    rs = [r for r in A if r["kind"] == kind]
    x = [float(r["area"]) for r in rs]
    y = [float(r["err_max"]) * 1e3 for r in rs]
    a0.scatter(x, y, s=16, color=col, alpha=0.45, label=lab, lw=0)
    for r in rs:
        if r["name"] in short:
            a0.scatter(float(r["area"]), float(r["err_max"]) * 1e3, s=46, facecolor="none", edgecolor=col, lw=1.4)
        if r["name"] == chosen:
            a0.scatter(float(r["area"]), float(r["err_max"]) * 1e3, s=120, marker="*", color=GREEN, zorder=5)
            a0.annotate(r["name"], (float(r["area"]), float(r["err_max"]) * 1e3), xytext=(-10, 12),
                        textcoords="offset points", fontsize=FS_T, color=GREEN)
a0.axhline(S["trip_tol_v"] * 1e3, color=RED, ls="--", lw=1.0)
a0.text(max(float(r["area"]) for r in A), S["trip_tol_v"] * 1e3 - 12, "trip tolerance %.0f mV"
        % (S["trip_tol_v"] * 1e3), color=RED, fontsize=FS_T, ha="right", va="top")
a0.set_ylim(0, None)
a0.set_xscale("log")
a0.set_xlabel("inverter gate area (µm²)")
a0.set_ylabel("worst |DC trip − target| over 5 PVT cells (mV)")
a0.legend(fontsize=FS_T, frameon=False, loc="upper right")
a0.set_title("stage A: n target V$_{GS}$(load) = %.3f V; p target %.3f V (out of reach)"
             % (S["target_inv1_inv3_v"], S["target_inv2_v"]), fontsize=FS_S, loc="left")

x = [float(r["area"]) for r in B]
y = [float(r["delay_worst"]) * 1e9 for r in B]
yt = [float(r["delay_typical_27_3p3_plat"]) * 1e9 for r in B]
a1.scatter(x, y, s=22, color=BLUE, alpha=0.6, lw=0, label="worst (tt and ss/85 °C/3.0 V)")
a1.scatter(x, yt, s=14, color=GREY, alpha=0.5, lw=0, label="typical, 40.5 LSB")
pk = next(r for r in B if (r["inv1"], r["inv2"], r["inv3"]) == (S["inv1"], S["inv2"], S["inv3"]))
a1.scatter(float(pk["area"]), float(pk["delay_worst"]) * 1e9, s=180, marker="*", color=GREEN, zorder=5)
a1.annotate("chosen: %s / %s / %s\nworst %.2f ns, %.2f µm²" % (S["inv1"], S["inv2"], S["inv3"],
                                                             float(pk["delay_worst"]) * 1e9, float(pk["area"])),
            (float(pk["area"]), float(pk["delay_worst"]) * 1e9), xytext=(3.2, 3.6), textcoords="data",
            fontsize=FS_T, color=GREEN, arrowprops=dict(arrowstyle="->", color=GREEN, lw=0.8))
a1.axhline(12.5, color=RED, ls="--", lw=1.0)
a1.text(min(x), 12.2, "12.5 ns", color=RED, fontsize=FS_T, va="top")
a1.set_ylim(0, 14)
a1.set_xlabel("gate area of the three inverters (µm²)")
a1.set_ylabel("delay from the static trip (ns)")
a1.legend(fontsize=FS_T, frameon=False, loc="lower right")
a1.set_title("stage B: %d combinations, all keep one dout fall" % S["n_combos"], fontsize=FS_S, loc="left")
_ = INK
save_fig(fig, "comparator_02_sizing")
