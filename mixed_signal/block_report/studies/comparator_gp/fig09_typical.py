"""fig09_typical -- verification in ngspice at typical (27 C, 3.3 V, ideal bias), f003 vs GP on the
same benches in the same session (data/design.json <- comparator_gp/data/verify.json,
runs/comparator-gp/20261117T000531Z), and paired Monte Carlo (data/compare*.json/csv,
runs/comparator-gp/20261117T003434Z). Left: each gate as value / limit. Right: the same 200 seeded
mismatch draws on both designs, offset at the pins."""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

D = json.load(open(os.path.join("data", "design.json")))
C = json.load(open(os.path.join("data", "compare.json")))
Pb = json.load(open(os.path.join("data", "problem.json")))
S = Pb["spec"]
old = {round(float(r["area_um2"]), 2): r for r in csv.DictReader(open(os.path.join("data", "old_front_s2.csv")))} \
    if os.path.exists(os.path.join("data", "old_front_s2.csv")) else {}
g, f = D["spice"], D["f003_spice"]
sig_f003 = float(old[39.36]["sigma_in_lsb"]) if 39.36 in old else None
sig_gp = D["table"]["sigma_in_lsb"]
ROWS = [  # label, f003, gp, limit, unit, fmt, note
    ("delay from the static trip", f["delay"] * 1e9, g["delay"] * 1e9, S["delay_max"] * 1e9, "ns", "%.2f", "[U]"),
    ("dout fall 10-90 %", f["fall"] * 1e9, g["fall"] * 1e9, S["fall_max"] * 1e9, "ns", "%.2f", "waived, ADR 0015"),
    ("noise at the pins", f["noise"] * 1e3, g["noise"] * 1e3, S["noise_max"] * 1e3, "mV", "%.3f", "[U]"),
    (r"$\sigma(V_{os})$ at the ADC input, table model", sig_f003, sig_gp, S["sigma_cap_lsb"], "LSB", "%.3f", "f003's cap [U]"),
]
lin = C["lin"]
fig = plt.figure(figsize=(16.5, 6.6))
ax = fig.add_axes([0.20, 0.30, 0.30, 0.62])
n = len(ROWS)
for i, (lab, a, b, lim, u, fmt, note) in enumerate(ROWS):
    y = n - 1 - i
    if a is not None:
        ax.barh(y + 0.18, a / lim, height=0.32, color=ORANGE, alpha=0.85)
        ax.text(1.03, y + 0.18, (fmt + " %s") % (a, u), va="center", fontsize=FS_T)
    ax.barh(y - 0.18, b / lim, height=0.32, color=BLUE, alpha=0.85)
    ax.text(1.03, y - 0.18, (fmt + " %s") % (b, u), va="center", fontsize=FS_T)
    ax.text(-0.02, y, lab, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=FS_S)
    ax.text(-0.02, y - 0.32, "limit %g %s, %s" % (lim, u, note), transform=ax.get_yaxis_transform(), ha="right",
            va="center", fontsize=FS_T, color=GREY)
ax.axvline(1.0, color=RED, lw=1.5)
ax.set_xlim(0, 1.25)
ax.set_ylim(-0.7, n - 0.4)
ax.set_yticks([])
ax.set_xlabel("value / limit", fontsize=FS_S)
ax.tick_params(labelsize=FS_T)
ax.spines[["left", "top", "right"]].set_visible(False)
from matplotlib.patches import Patch  # noqa: E402
ax.legend(handles=[Patch(color=ORANGE, label="f003 (drawn)"), Patch(color=BLUE, label="GP pick")],
          fontsize=FS_T, frameon=False, loc="upper right", bbox_to_anchor=(1.05, 1.08), ncol=2)
lw = max(lin[d][c]["worst"] for d in lin for c in lin[d])
txt = ("offset signal-independence (ADR 0015), 30 seeded samples x 4 levels, typical and ss/85/3.0: "
       "worst %.4f LSB, gate 0.1 LSB, both designs pass\n"
       "reported: mean power over a conversion %.1f / %.1f µW;  static power at the trip %.1f / %.1f µW;  "
       "OTA gain %.1f / %.1f V/V, pole %.1f / %.1f MHz  (f003 / GP)"
       % (lw, f["p_avg"] * 1e6, g["p_avg"] * 1e6, f["p_trip"] * 1e6, g["p_trip"] * 1e6, f["ota_gain"], g["ota_gain"],
          f["ota_pole"] / 1e6, g["ota_pole"] / 1e6))
fig.text(0.01, 0.17, txt, fontsize=FS_T, va="top", linespacing=1.6)

# ---- paired MC
rows = list(csv.DictReader(open(os.path.join("data", "compare_mc_samples.csv"))))
cell = "typical_27_3.3"
a = {int(r["sample"]): float(r["vos_v"]) * 1e3 for r in rows if r["design"] == "f003" and r["cell"] == cell}
b = {int(r["sample"]): float(r["vos_v"]) * 1e3 for r in rows if r["design"] == "gp" and r["cell"] == cell}
ks = sorted(set(a) & set(b))
ax2 = fig.add_axes([0.62, 0.30, 0.22, 0.62])
ax2.plot([a[k] for k in ks], [b[k] for k in ks], "o", color=BLUE, ms=3.5, alpha=0.7)
lim = max(abs(v) for v in list(a.values()) + list(b.values())) * 1.08
ax2.plot([-lim, lim], [-lim, lim], color=GREY, lw=1, ls="--")
ax2.set_xlim(-lim, lim)
ax2.set_ylim(-lim, lim)
ax2.set_aspect("equal")
ax2.set_xlabel("f003  $V_{os}$ at the pins (mV)", fontsize=FS_S)
ax2.set_ylabel("GP  $V_{os}$ (mV)", fontsize=FS_S)
ax2.tick_params(labelsize=FS_T)
ax2.set_title("same %d seeded draws, typical" % len(ks), fontsize=FS_S)
tx = fig.add_axes([0.86, 0.30, 0.14, 0.62])
tx.axis("off")
y = 0.98
tx.text(0, y, "σ at the ADC input (LSB)", fontsize=FS_T, color=GREY, va="top")
for c in ("typical_27_3.3", "ss_85_3", "fs_27_3.3"):
    p = C["mc"]["paired"][c]
    y -= 0.12
    tx.text(0, y, c.replace("_", " / "), fontsize=FS_T, va="top")
    y -= 0.07
    tx.text(0, y, "%.3f → %.3f" % (C["mc"]["f003"][c]["sigma_lsb"], C["mc"]["gp"][c]["sigma_lsb"]), fontsize=FS_S, va="top")
    y -= 0.075
    tx.text(0, y, "× %.3f (%.3f-%.3f), n %d" % (p["ratio"], p["ratio_lo"], p["ratio_hi"], p["n"]), fontsize=FS_T - 1,
            va="top", color=GREY)
y -= 0.12
tx.text(0, y, "ratio GP / f003,\n95 % bootstrap", fontsize=FS_T - 1, va="top", color=GREY)
save_fig(fig, "comparator_gp_09_typical")
