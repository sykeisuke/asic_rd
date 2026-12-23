"""vrlo_ref_pex_01_layout -- Layout renders, dual-extractor C breakdown, and Rev 1 -> Rev 2 coupling fix."""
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
ASSETS = os.path.join(ROOT, "mixed_signal", "analog_layout", "vrlo_ref", "assets")
S = json.load(open(os.path.join(HERE, "data", "summary_pex.json")))
px = S["pex_extraction"]
lay = S["layout"]
rev1 = S["rev1_before_fix"]

fig = plt.figure(figsize=(17.5, 9.0))

# Top row: two layout renders
ax1 = fig.add_axes([0.02, 0.50, 0.46, 0.44])
ax1.imshow(mpimg.imread(os.path.join(ASSETS, "vrlo_ref.png")))
ax1.axis("off")
ax1.set_title("(a) Full 5LM layout: %.1f × %.1f µm = %.1f µm² (1.14× raw device area, DRC 0, LVS match)"
              % (lay["width_um"], lay["height_um"], lay["area_um2"]), fontsize=FS_S, loc="left", pad=6)

ax2 = fig.add_axes([0.51, 0.50, 0.46, 0.44])
ax2.imshow(mpimg.imread(os.path.join(ASSETS, "vrlo_ref_nomim.png")))
ax2.axis("off")
ax2.set_title("(b) 60-strip 3kΩ divider, matched MOS & M1–M3 (MIM hidden; dual-sided P0 gates + M3 tap shield)",
              fontsize=FS_S, loc="left", pad=6)

# Bottom left: total C per net (Magic CC vs kpex 2.5D CC)
ax3 = fig.add_axes([0.05, 0.09, 0.45, 0.34])
nets = ["vrlo", "tap", "g", "d1", "ts", "pb", "ib", "r1..r54\n(sum)"]
cm = [px["by_net_magic_ff"][n] for n in nets[:-1]] + [px["rdiv_distributed_c_magic_ff"]]
ck = [px["by_net_kpex_ff"][n] for n in nets[:-1]] + [px["rdiv_distributed_c_kpex_ff"]]
x = np.arange(len(nets))
w = 0.38
ax3.bar(x - w / 2, cm, width=w, color=BLUE, label="Magic CC (.ext, N-well + field-poly, primary)")
ax3.bar(x + w / 2, ck, width=w, color=ORANGE, alpha=0.85, label="kpex 2.5D CC (5LM, MIM M4–M5 dedup)")
for i, (vm, vk) in enumerate(zip(cm, ck)):
    ax3.text(i - w / 2, vm + 0.7, f"{vm:.1f}", ha="center", va="bottom", fontsize=FS_T - 2.2, color=BLUE)
    ax3.text(i + w / 2, vk + 0.7, f"{vk:.1f}", ha="center", va="bottom", fontsize=FS_T - 2.2, color=ORANGE)
ax3.set_xticks(x)
ax3.set_xticklabels(nets, fontsize=FS_T - 0.5)
ax3.set_ylabel("extracted wiring C [fF]", fontsize=FS_S)
ax3.set_ylim(0, max(cm) * 1.24)
ax3.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax3.legend(fontsize=FS_T - 0.5, frameon=False, loc="upper center")
ax3.tick_params(labelsize=FS_T - 0.5)
ax3.set_title("(c) Total extracted wiring C per net (total %.1f fF Magic vs %.1f fF kpex; 0.000 %% MOS S/D diff)"
              % (px["total_wiring_c_magic_ff"], px["total_wiring_c_kpex_ff"]), fontsize=FS_S, loc="left")

# Bottom right: critical coupling pairs (horizontal bars, highlighting Rev 1 -> Rev 2 tap-vrlo drop!)
ax4 = fig.add_axes([0.59, 0.09, 0.38, 0.34])
kp = px["key_pairs"]
pair_spec = [
    ("avss_vrlo", "avss – vrlo (excl. XCD)", BLUE),
    ("avss_tap",  "avss – tap (excl. XCT)",  BLUE),
    ("avss_g",    "avss – g",                BLUE),
    ("avss_d1",   "avss – d1",               BLUE),
    ("avdd_vrlo", "avdd – vrlo",             PURPLE),
    ("avdd_pb",   "avdd – pb",               PURPLE),
    ("avdd_tap",  "avdd – tap",              PURPLE),
    ("g_vrlo",    "g – vrlo (XMS Miller)",   ORANGE),
    ("g_ts",      "g – ts (OTA sym.)",       GREEN),
    ("d1_ts",     "d1 – ts (OTA sym.)",      GREEN),
    ("d1_g",      "d1 – g",                  ORANGE),
    ("tap_vrlo",  "tap – vrlo (Rev 2 fix)",  GREEN),
]
labels = [p[1] for p in pair_spec]
vals = [kp[p[0]]["magic_ff"] for p in pair_spec]
cols = [p[2] for p in pair_spec]
y = np.arange(len(labels))[::-1]
ax4.barh(y, vals, height=0.68, color=cols, alpha=0.88)
# Show Rev 1 tap-vrlo (3.07 fF) as a hollow red outline on the bottom bar!
ax4.barh(y[-1], rev1["tap_vrlo_magic_ff"], height=0.68, fill=False, edgecolor=RED, lw=1.6, ls="--", zorder=4)
for yi, v in zip(y[:-1], vals[:-1]):
    ax4.text(v + 0.35, yi, f"{v:.2f} fF", va="center", ha="left", fontsize=FS_T - 1.8, color=INK)
ax4.text(rev1["tap_vrlo_magic_ff"] + 0.35, y[-1],
         f"{vals[-1]:.2f} fF (was {rev1['tap_vrlo_magic_ff']:.2f} in Rev 1; kpex {kp['tap_vrlo']['kpex_ff']:.2f})",
         va="center", ha="left", fontsize=FS_T - 2.0, color=RED)
ax4.set_yticks(y)
ax4.set_yticklabels(labels, fontsize=FS_T - 1.3)
ax4.set_xlabel("coupling capacitance (Magic CC) [fF]", fontsize=FS_S)
ax4.set_xlim(0, max(vals) * 1.24)
ax4.grid(True, axis="x", color="#E6E6E6", lw=0.6)
ax4.tick_params(labelsize=FS_T - 1)
ax4.set_title("(d) Dominant coupling pairs & Rev 1 → Rev 2 tap–vrlo shielding", fontsize=FS_S, loc="left")

rc = px["rc_geometric_bound"]
fig.text(0.02, 0.005,
         "64 MOS fingers (52 active + 12 dummies, 0.000 pA), 55 + 5 ppolyf_u_3k strips (1×20 µm), XCD 41.5 µm (3.44 pF), XCT 22.4 µm (1.00 pF). "
         "Magic extresist: 0 signal nets split; geometric RC bounds: R_vrlo_dump = %.1f Ω, R_tap = %.1f Ω (%.4f %% of 386 kΩ), τ_g = %.2f ps."
         % (rc["r_vrlo_dump_ohm"], rc["r_tap_ohm"], rc["r_tap_pct"], rc["tau_g_ps"]),
         fontsize=FS_T - 0.5, color=GREY)
save_fig(fig, "vrlo_ref_pex_01_layout")
