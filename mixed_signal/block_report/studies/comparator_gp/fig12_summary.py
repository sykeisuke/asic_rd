"""fig12_summary -- GP pick against f003, every headline number as the ratio GP / f003 (lower is better
for all rows). Sources: data/design.json (runs/comparator-gp/20261117T000531Z: table model and ngspice
at typical), data/compare.json (runs/comparator-gp/20261117T003434Z: 45 PVT cells, bias, paired MC)."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import FS, FS_S, FS_T, GREEN, GREY, INK, RED, save_fig  # noqa: E402

D = json.load(open(os.path.join("data", "design.json")))
C = json.load(open(os.path.join("data", "compare.json")))
f, g = D["f003_spice"], D["spice"]
ROWS = [  # label, f003, gp, unit, fmt, source
    ("power, worst static state", D["f003_model"]["power"] * 1e6, D["table"]["power"] * 1e6, "µW", "%.1f", "sizer metric"),
    ("footprint", D["f003_model"]["area"], D["table"]["area"], "µm²", "%.2f", "sizer metric"),
    ("mean power over a conversion", f["p_avg"] * 1e6, g["p_avg"] * 1e6, "µW", "%.1f", "ngspice, typical"),
    ("static power at the trip", f["p_trip"] * 1e6, g["p_trip"] * 1e6, "µW", "%.1f", "ngspice, typical"),
    ("delay from the static trip", f["delay"] * 1e9, g["delay"] * 1e9, "ns", "%.2f", "ngspice, typical"),
    ("delay, worst of 45 PVT cells", C["pvt"]["f003"]["delay_max"] * 1e9, C["pvt"]["gp"]["delay_max"] * 1e9, "ns",
     "%.2f", "ngspice, ss/85/3.6"),
    ("bias for 12.5 ns, slowest cell", C["bias"]["f003"]["worst_scale"], C["bias"]["gp"]["worst_scale"], "x own",
     "%.2f", "ngspice, ss/85/3.6"),
    ("noise at the pins, worst PVT", C["pvt"]["f003"]["noise_max"] * 1e3, C["pvt"]["gp"]["noise_max"] * 1e3, "mV",
     "%.3f", "ngspice, gate 1.2 mV"),
    (r"$\sigma(V_{os})$ at the ADC input", C["mc"]["f003"]["typical_27_3.3"]["sigma_lsb"], C["mc"]["gp"]["typical_27_3.3"]["sigma_lsb"],
     "LSB", "%.3f", "ngspice MC, 200 paired"),
    ("bench reference current $I_{REF}$", f["op"]["i_xrefp"] * 1e6, g["op"]["i_xrefp"] * 1e6, "µA", "%.3f",
     "bias interface"),
]
fig = plt.figure(figsize=(15.5, 6.4))
ax = fig.add_axes([0.25, 0.10, 0.36, 0.84])
n = len(ROWS)
for i, (lab, a, b, u, fmt, src) in enumerate(ROWS):
    y = n - 1 - i
    r = b / a
    col = GREEN if r < 0.995 else (RED if r > 1.005 else GREY)
    ax.plot([1.0, r], [y, y], color=col, lw=5, solid_capstyle="butt")
    ax.plot(r, y, "o", color=col, ms=9)
    ax.text(-0.01, y, lab, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=FS_S)
    ax.text(-0.01, y - 0.36, src, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=FS_T - 1,
            color=GREY)
    ax.text(1.03, y, ("%s → %s %s" % (fmt, fmt, u)) % (a, b), transform=ax.get_yaxis_transform(), va="center",
            fontsize=FS_S)
    ax.text(1.45, y, "%+.1f %%" % ((r - 1) * 100), transform=ax.get_yaxis_transform(), va="center", fontsize=FS_S,
            color=col)
ax.axvline(1.0, color=INK, lw=1.2)
ax.set_xlim(0.7, 1.95)
ax.set_ylim(-0.7, n - 0.4)
ax.set_yticks([])
ax.set_xlabel("GP / f003", fontsize=FS_S)
ax.tick_params(labelsize=FS_T)
ax.spines[["left", "top", "right"]].set_visible(False)
ax.text(1.03, n - 0.35, "f003 → GP", transform=ax.get_yaxis_transform(), va="bottom", fontsize=FS_T, color=GREY)
save_fig(fig, "comparator_gp_12_summary")
