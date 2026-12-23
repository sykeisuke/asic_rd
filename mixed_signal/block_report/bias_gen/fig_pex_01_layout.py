"""bias_gen_pex_01_layout -- 2D common-centroid layout renders and extracted parasitic C breakdown.

Shows (a) full 5LM layout with XCP/XCN MIM capacitors, (b) active devices & M1-M3 routing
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
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ASSETS = os.path.join(ROOT, "mixed_signal", "analog_layout", "bias_gen", "assets")
S = json.load(open(os.path.join(HERE, "data", "summary_pex.json")))
px = S["pex_extraction"]

fig = plt.figure(figsize=(17.5, 8.8))

# Top row: two layout renders
ax1 = fig.add_axes([0.02, 0.50, 0.45, 0.44])
ax1.imshow(mpimg.imread(os.path.join(ASSETS, "bias_gen.png")))
ax1.axis("off")
ax1.set_title("(a) Full 5LM layout: 87.24 × 51.20 µm = 4,466.7 µm² (1.70:1, DRC 0, LVS match)",
              fontsize=FS_S, loc="left", pad=6)

ax2 = fig.add_axes([0.51, 0.50, 0.45, 0.44])
ax2.imshow(mpimg.imread(os.path.join(ASSETS, "bias_gen_nomim.png")))
ax2.axis("off")
ax2.set_title("(b) Active 4P+4N common-centroid array & M1–M3 routing (MIM / M4–M5 hidden; centroid error 0.0000 µm)",
              fontsize=FS_S, loc="left", pad=6)

# Bottom left: total C per net (Magic CC vs kpex 2.5D CC)
ax3 = fig.add_axes([0.05, 0.09, 0.45, 0.34])
nets = ["pb", "nb", "ns", "ivref", "ivref2", "icmp0", "icmp1", "icmp2", "icmp3", "iramp", "su"]
cm = [px["ctot_magic_ff"][n] for n in nets]
ck = [px["ctot_kpex_ff"][n] for n in nets]
x = np.arange(len(nets))
w = 0.38
ax3.bar(x - w / 2, cm, width=w, color=BLUE, label="Magic CC (.ext, N-well + field-poly, primary)")
ax3.bar(x + w / 2, ck, width=w, color=ORANGE, alpha=0.85, label="kpex 2.5D CC (5LM cross-check)")
for i, (vm, vk) in enumerate(zip(cm, ck)):
    ax3.text(i - w / 2, vm + 2.0, f"{vm:.1f}", ha="center", va="bottom", fontsize=FS_T - 2.5, color=BLUE)
ax3.set_xticks(x)
ax3.set_xticklabels(nets, fontsize=FS_T - 0.5)
ax3.set_ylabel("total wiring C [fF]", fontsize=FS_S)
ax3.set_ylim(0, max(cm) * 1.18)
ax3.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax3.legend(fontsize=FS_T - 0.5, frameon=False, loc="upper right")
ax3.tick_params(labelsize=FS_T - 0.5)
ax3.set_title("(c) Total extracted wiring C per net (outputs & ns agree 0.998–1.024× across extractors)",
              fontsize=FS_S, loc="left")

# Bottom right: critical coupling pairs (horizontal bars)
ax4 = fig.add_axes([0.58, 0.09, 0.39, 0.34])
pair_spec = [
    ("pb_vdd", "pb – vdd (excl. MIM)"),
    ("nb_vss", "nb – vss (excl. MIM)"),
    ("ns_pb", "ns – pb"),
    ("nb_pb", "nb – pb"),
    ("nb_ns", "nb – ns"),
    ("ivref_pb", "ivref – pb"),
    ("ivref2_pb", "ivref2 – pb"),
    ("icmp0_nb", "icmp0 – nb (worst out)"),
    ("ivref_ivref2", "ivref – ivref2"),
    ("icmp1_nb", "icmp1..3 – nb (mean)"),
    ("icmp0_icmp2", "icmp0 – icmp2 (max ch)"),
    ("icmp0_icmp1", "icmp0 – icmp1 (adj ch)"),
]
labels, vals = [], []
kp = px["key_pairs"]
for key, lab in pair_spec:
    labels.append(lab)
    if key == "icmp1_nb":
        vals.append(np.mean([kp["icmp1_nb"]["magic_ff"], kp["icmp2_nb"]["magic_ff"], kp["icmp3_nb"]["magic_ff"]]))
    else:
        vals.append(kp[key]["magic_ff"])
y = np.arange(len(labels))[::-1]
cols = [PURPLE if "nb" in l or "pb" in l else GREEN for l in labels]
ax4.barh(y, vals, height=0.68, color=cols, alpha=0.88)
for yi, v in zip(y, vals):
    ax4.text(v + 0.6, yi, f"{v:.2f} fF", va="center", ha="left", fontsize=FS_T - 1.8, color=INK)
ax4.set_yticks(y)
ax4.set_yticklabels(labels, fontsize=FS_T - 1.2)
ax4.set_xlabel("coupling capacitance (Magic CC) [fF]", fontsize=FS_S)
ax4.set_xlim(0, max(vals) * 1.22)
ax4.grid(True, axis="x", color="#E6E6E6", lw=0.6)
ax4.tick_params(labelsize=FS_T - 1)
ax4.set_title("(d) Dominant coupling pairs (18.50 fF M4–M5 MIM overlap deduplicated)",
              fontsize=FS_S, loc="left")

fig.text(0.02, 0.005,
         "298 MOS fingers (252 active + 46 dummies, 0.000 pA off), 5 + 2 ppolyf_u strips in vss guard ring, "
         "2 × 22.36 µm MIM (1.016 pF). Magic extresist: 0 signal nets split; geometric RC bound τ_out ≤ 7.80 ps, "
         "R_ns ≈ 69.2 Ω (0.34 % of 20.41 kΩ).",
         fontsize=FS_T - 0.5, color=GREY)
save_fig(fig, "bias_gen_pex_01_layout")
