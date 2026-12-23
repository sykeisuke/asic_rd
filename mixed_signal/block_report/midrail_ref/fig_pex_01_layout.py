"""midref_pex_01_layout -- 2D common-centroid layout renders and extracted parasitic C breakdown.

Shows (a) full 5LM layout with XCD/XCT MIM capacitors, (b) active devices & M1-M3 routing
underneath the MIM caps, (c) total parasitic capacitance per net (Magic CC vs kpex 2.5D CC),
and (d) critical inter-net coupling pairs.
"""
import json
import os
import sys

import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FS_S, FS_T, GREEN, INK, ORANGE, PURPLE, save_fig  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ASSETS = os.path.join(ROOT, "mixed_signal", "analog_layout", "midrail_ref", "assets")
S = json.load(open(os.path.join(HERE, "data", "summary_pex.json")))
lay = S["layout"]
px = S["pex_extraction"]

fig = plt.figure(figsize=(17.5, 8.8))

# Top row: two layout renders
ax1 = fig.add_axes([0.02, 0.50, 0.46, 0.44])
ax1.imshow(mpimg.imread(os.path.join(ASSETS, "midref.png")))
ax1.axis("off")
ax1.set_title(
    f"(a) Full 5LM layout: {lay['width_um']:.1f} × {lay['height_um']:.1f} µm = {lay['area_um2']:,.1f} µm² "
    f"(2.17:1, DRC 0, LVS match, XCT 5×5 µm)",
    fontsize=FS_S, loc="left", pad=6,
)

ax2 = fig.add_axes([0.51, 0.50, 0.46, 0.44])
ax2.imshow(mpimg.imread(os.path.join(ASSETS, "midref_nomim.png")))
ax2.axis("off")
ax2.set_title(
    "(b) Active 2D common-centroid FVF quads & Order-2 Thue–Morse divider (MIM/M4–M5 hidden; centroid 0.0000 µm)",
    fontsize=FS_S, loc="left", pad=6,
)

# Bottom left: total C per net (Magic CC vs kpex 2.5D CC)
ax3 = fig.add_axes([0.05, 0.09, 0.44, 0.34])
nets = ["out", "vin", "p", "n", "b", "a", "ib", "pb"]
cm = [px["by_net_magic_ff"][n] for n in nets]
ck = [px["by_net_kpex_ff"][n] for n in nets]
x = np.arange(len(nets))
w = 0.38
ax3.bar(x - w / 2, cm, width=w, color=BLUE, label="Magic CC (.ext, N-well + field-poly, primary)")
ax3.bar(x + w / 2, ck, width=w, color=ORANGE, alpha=0.85, label="kpex 2.5D CC (5LM cross-check, MIM overlap dedup)")
for i, (vm, vk) in enumerate(zip(cm, ck)):
    ax3.text(i - w / 2, vm + 0.7, f"{vm:.1f}", ha="center", va="bottom", fontsize=FS_T - 2.0, color=BLUE)
    ax3.text(i + w / 2, vk + 0.7, f"{vk:.1f}", ha="center", va="bottom", fontsize=FS_T - 2.0, color=ORANGE)
ax3.set_xticks(x)
ax3.set_xticklabels(nets, fontsize=FS_T)
ax3.set_ylabel("total wiring C [fF]", fontsize=FS_S)
ax3.set_ylim(0, max(cm) * 1.22)
ax3.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax3.legend(fontsize=FS_T - 0.8, frameon=False, loc="upper right")
ax3.tick_params(labelsize=FS_T - 0.5)
ax3.set_title(
    f"(c) Total extracted wiring C per net (Magic {px['total_wiring_c_magic_ff']:.1f} fF vs kpex {px['total_wiring_c_kpex_ff']:.1f} fF; a/b/p/n 0.98–1.02×)",
    fontsize=FS_S - 0.4, loc="left",
)

# Bottom right: critical coupling pairs (horizontal bars)
ax4 = fig.add_axes([0.58, 0.09, 0.39, 0.34])
pair_spec = [
    ("out_vss", "out – vss (excl. XCD)"),
    ("vin_vss", "vin – vss (excl. XCT)"),
    ("out_p",   "out – p (PMOS FVF)"),
    ("n_out",   "out – n (NMOS FVF)"),
    ("b_p",     "b – p (XM1/XM3)"),
    ("vdd_vin", "vin – vdd (N-well)"),
    ("a_n",     "a – n (XM4/XM6)"),
    ("out_vdd", "out – vdd (N-well)"),
    ("out_vin", "out – vin (isolated gates)"),
    ("a_vss",   "a – vss"),
    ("a_vin",   "a – vin"),
    ("b_vin",   "b – vin"),
]
kp = px["key_pairs"]
labels = [lab for _, lab in pair_spec]
vals = [kp[k]["magic_ff"] for k, _ in pair_spec]
vals_k = [kp[k]["kpex_ff"] for k, _ in pair_spec]
y = np.arange(len(labels))[::-1]
cols = [PURPLE if ("vin" in k and "out" in k) else (BLUE if "out" in k else GREEN) for k, _ in pair_spec]
ax4.barh(y, vals, height=0.68, color=cols, alpha=0.88)
for yi, v, vk in zip(y, vals, vals_k):
    ax4.text(v + 0.25, yi, f"{v:.2f} fF (kpex {vk:.2f})", va="center", ha="left", fontsize=FS_T - 2.2, color=INK)
ax4.set_yticks(y)
ax4.set_yticklabels(labels, fontsize=FS_T - 1.2)
ax4.set_xlabel("extracted coupling C [fF] (Magic CC primary)", fontsize=FS_S)
ax4.set_xlim(0, max(vals) * 1.48)
ax4.grid(True, axis="x", color="#E6E6E6", lw=0.6)
ax4.tick_params(labelsize=FS_T - 0.5)
ax4.set_title("(d) Dominant inter-net couplings (0.000% MOS S/D dev; 0 signal nets RC-split)",
              fontsize=FS_S - 0.4, loc="left")

save_fig(fig, "midref_pex_01_layout")
