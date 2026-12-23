"""fig04_results -- typical results against their gates (left) and the reported, ungated
figures beside the previous 12-device comparator through the same benches (right). Block
bench: typical 27 C 3.3 V, ideal 1.931 uA bias into one tail finger, dout 10 fF, ADR 0025
grid, unless marked. Data: data/typical.json (extract.py; runs/comparator/20261130T034438Z,
runs/comparator-schematic/20261130T083601Z)."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, LIGHT, RED, save_fig  # noqa: E402

R = json.load(open(os.path.join("data", "typical.json")))
dmax = max(R["sw_delay_dyn"].values())
bmax = max(R["base_delay_dyn"].values())
lin = max(R["lin_spread_lsb"].values())
spread = R["delay_spread_ns"]

rows = [
    ("delay from the static trip", "%.2f ns" % dmax, "≤ 12.5 ns", dmax / 12.5),
    ("delay spread over 4 levels", "%.3f ns" % spread, "≤ 5 ns", spread / 5),
    ("noise at the pins (own band)", "%.3f mV" % R["noise_pins_mv"], "< 1.2 mV", R["noise_pins_mv"] / 1.2),
    ("offset spread over 4 levels, 3 cells", "%.4f LSB" % lin, "≤ 0.1 LSB", lin / 0.1),
    ("MC samples that cross", "%d / %d" % (R["mc_crossed"], R["mc_samples"]), "all", 0.0),
]

fig = plt.figure(figsize=(15.5, 5.8))
ax = fig.add_axes([0.20, 0.16, 0.30, 0.77])
n = len(rows)
for i, (lab, val, gate, frac) in enumerate(rows):
    y = n - 1 - i
    ax.barh(y, max(frac, 0.004), height=0.55, color=GREEN if frac <= 1 else RED, alpha=0.85)
    ax.text(-0.03, y, lab, ha="right", va="center", fontsize=FS)
    ax.text(1.09, y, "%s   (%s)" % (val, gate), ha="left", va="center", fontsize=FS_S,
            color=RED if frac > 1 else INK)
ax.axvline(1.0, color=INK, lw=1.2, ls="--")
ax.text(1.0, n - 0.45, "gate", ha="center", va="bottom", fontsize=FS_S)
ax.set_xlim(0, 1.85)
ax.set_ylim(-0.6, n - 0.2)
ax.set_yticks([])
ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_xlabel("fraction of the gate used (value / limit)")
ax.spines["left"].set_visible(False)
fig.text(0.01, 0.005, "also PASS: size, armed, polarity (one dout fall), harness, faster, bias table  —  "
         "%d / %d checks" % (R["n_pass"], R["n_pass"] + R["n_fail"]), fontsize=FS_T, color=GREY)

tx = fig.add_axes([0.61, 0.06, 0.38, 0.90])
tx.axis("off")
st = R["gain_macro_stages_vv"]
rep = [
    ("reported, not gated", "this cell", "12-device", True),
    ("delay from the static trip, 1.931 µA", "%.2f ns" % dmax, "%.2f ns" % bmax, False),
    ("delay at the macro's 3.25 µA", "%.2f ns" % R["delay_macro_ns"], "%.2f ns" % R["base_delay_macro_ns"], False),
    ("latency from the ideal ramp crossing", "%.2f ns" % R["latency_ns"], "%.2f ns" % R["base_latency_ns"], False),
    ("dout fall 10–90 % (6 ns waived)", "%.2f ns" % R["edge_ns"], "%.2f ns" % R["base_edge_ns"], False),
    ("plate slope α at the trip", "%.3f" % R["alpha"], "%.3f" % R["base_alpha"], False),
    ("σ($V_{OS}$), %d MC samples" % R["mc_samples"], "%.2f LSB" % R["sigma_vos_lsb"],
     "%.2f LSB" % R["base_sigma_vos_lsb"], False),
    ("noise at the pins", "%.3f mV" % R["noise_pins_mv"], "%.3f mV" % R["base_noise_pins_mv"], False),
    ("mean power over the conversion", "%.1f µW" % R["p_avg_uw"], "%.1f µW" % R["base_p_avg_uw"], False),
    ("static power at 3.25 µA: converting / tracking", "%.0f / %.0f µW" % (R["p_macro_conv_uw"],
                                                                          R["p_macro_trip_uw"]), "", False),
    ("gain at 3.25 µA, OTA · INV1 · INV2 · INV3", "", "", False),
    ("   V/V per stage", "%.1f · %.1f · %.1f · %.1f" % tuple(st), "", False),
    ("   inp → dout", "%.1f dB" % R["gain_macro_db"], "", False),
]
y = 0.97
for a, b, c, head in rep:
    if head:
        tx.text(0, y, a, fontsize=FS, va="top", color=BLUE)
        tx.text(0.80, y, b, fontsize=FS_S, va="top", ha="right", color=BLUE)
        tx.text(1.0, y, c, fontsize=FS_S, va="top", ha="right", color=GREY)
        y -= 0.075
        tx.plot([0, 1], [y + 0.02] * 2, color=INK, lw=1.0)
        continue
    tx.text(0, y, a, fontsize=FS_S, va="top")
    tx.text(0.80, y, b, fontsize=FS_S, va="top", ha="right")
    tx.text(1.0, y, c, fontsize=FS_S, va="top", ha="right", color=GREY)
    y -= 0.068
    tx.plot([0, 1], [y + 0.02] * 2, color=LIGHT, lw=0.8)
tx.text(0, y - 0.005, "σ at the ADC input: pins / (α × LSB %.3f mV); gain: peak DC slope, V/V; "
        "12-device = ref/comparator_12dev through the same bench" % R["lsb_mv"], fontsize=FS_T - 1, color=GREY,
        va="top")
tx.set_xlim(0, 1)
tx.set_ylim(0, 1)
save_fig(fig, "comparator_04_results")
