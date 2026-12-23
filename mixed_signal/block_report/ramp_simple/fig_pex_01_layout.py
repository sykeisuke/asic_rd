"""ramp_simple_pex_01_layout -- 73-unit MIM array + guarded XRST layout renders & dual-extractor PEX breakdown.

Shows:
  (a) Full 5LM layout (99.8 x 38.4 um, 73 unit MIMs, 0 DRC, LVS match, 0.0000 um X-centroid error)
  (b) Active silicon & M1-M3 view (guarded XRST + 2 hard-off dummies, orthogonal pins, N+ antenna tie-downs)
  (c) vramp-vss parasitic C physical decomposition (Magic CC vs kpex 2.5D CC RDB)
  (d) All 6 extracted inter-net coupling pairs (log scale, Magic CC vs kpex 2.5D CC)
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
ASSETS = os.path.join(ROOT, "mixed_signal", "analog_layout", "ramp_simple", "assets")
S = json.load(open(os.path.join(HERE, "data", "summary_pex.json")))
lay = S["layout"]
px = S["pex_extraction"]

fig = plt.figure(figsize=(17.5, 9.0))

# Top row: two layout renders
ax1 = fig.add_axes([0.02, 0.51, 0.46, 0.43])
ax1.imshow(mpimg.imread(os.path.join(ASSETS, "ramp_simple.png")))
ax1.axis("off")
ax1.set_title(
    f"(a) Full 5LM layout: {lay['width_um']:.1f} × {lay['height_um']:.1f} µm = {lay['area_um2']:,.1f} µm² "
    f"({lay['aspect']:.2f}:1, 73× 5×5 µm MIM, DRC 0, LVS match)",
    fontsize=FS_S - 0.3, loc="left", pad=6,
)

ax2 = fig.add_axes([0.51, 0.51, 0.46, 0.43])
ax2.imshow(mpimg.imread(os.path.join(ASSETS, "ramp_simple_nomim.png")))
ax2.axis("off")
ax2.set_title(
    "(b) Active view (MIM/M4–M5 hidden): guarded D|XRST|D, orthogonal vramp/rst/vrlo pins & N+ antenna tie-downs",
    fontsize=FS_S - 0.3, loc="left", pad=6,
)

# Bottom left: vramp-vss physical decomposition (Magic vs kpex RDB)
ax3 = fig.add_axes([0.06, 0.10, 0.41, 0.34])
rdb = px["vramp_vss_rdb_breakdown_ff"]
m5_m4_fr = rdb.get("fringe:metal5_metal4", 0.0)
m5_sw = rdb.get("sidewall:metal5", 0.0)
m5_sub = rdb.get("fringe:metal5_vsubs", 0.0)
br_ov = px["mim_bridge_tap_overlap_ff"]
other_k = max(0.0, px["key_pairs"]["vramp_vss"]["kpex_ff"] - (m5_m4_fr + m5_sw + m5_sub + br_ov))
magic_v = px["key_pairs"]["vramp_vss"]["magic_ff"]

cats = ["Magic CC\n(primary .ext)", "kpex 2.5D CC\n(dedup in FuseTop)"]
x = np.array([0, 1])
w = 0.46
# Magic bar (single solid bar)
ax3.bar(x[0], magic_v, width=w, color=BLUE, label=f"Magic CC total ({magic_v:.2f} fF = {px['c_vramp_per_unit_magic_ff']:.3f} fF/unit)")
# kpex stacked bar by physical origin
segs = [
    (m5_m4_fr, ORANGE, f"M5–M4 unit fringe ({m5_m4_fr:.1f} fF)"),
    (m5_sw, PURPLE, f"M5 sidewall to vss arms ({m5_sw:.1f} fF)"),
    (m5_sub, GREEN, f"M5–sub fringe ({m5_sub:.1f} fF)"),
    (br_ov, RED, f"M5 bridge/tap ovlp ({br_ov:.1f} fF)"),
    (other_k, GREY, f"M1–M4 switch routing ({other_k:.1f} fF)"),
]
bot = 0.0
for val, col, lab in segs:
    ax3.bar(x[1], val, bottom=bot, width=w, color=col, alpha=0.88, label=lab)
    bot += val
ax3.text(x[0], magic_v + 1.6, f"{magic_v:.2f} fF\n(1.53% of 4.06 pF)", ha="center", va="bottom",
         fontsize=FS_T - 0.8, color=BLUE, fontweight="bold")
ax3.text(x[1], bot + 1.6, f"{bot:.2f} fF\n(1.81% of 4.06 pF)", ha="center", va="bottom",
         fontsize=FS_T - 0.8, color=INK, fontweight="bold")
ax3.set_xticks(x)
ax3.set_xticklabels(cats, fontsize=FS_T)
ax3.set_xlim(-0.55, 2.95)
ax3.set_ylim(0, 92)
ax3.set_ylabel("vramp – vss parasitic C [fF]", fontsize=FS_S)
ax3.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax3.legend(fontsize=FS_T - 1.3, frameon=False, loc="upper right")
ax3.tick_params(labelsize=FS_T - 0.5)
ax3.set_title("(c) vramp – vss C breakdown (mostly M5–M4 fringe of the 73 MIMs)",
              fontsize=FS_S - 0.4, loc="left")

# Bottom right: all 6 extracted coupling pairs (log scale)
ax4 = fig.add_axes([0.58, 0.10, 0.39, 0.34])
pair_spec = [
    ("vramp_vss", "vramp – vss (73-unit fringe)"),
    ("vrlo_vss",  "vrlo – vss (switch source)"),
    ("rst_vss",   "rst – vss (gate + M3 pin)"),
    ("vramp_vrlo", "vramp – vrlo (XRST D–S)"),
    ("rst_vramp", "rst – vramp"),
    ("rst_vrlo",  "rst – vrlo"),
]
kp = px["key_pairs"]
y = np.arange(len(pair_spec))[::-1]
vm = [kp[k]["magic_ff"] for k, _ in pair_spec]
vk = [kp[k]["kpex_ff"] for k, _ in pair_spec]
h = 0.35
ax4.barh(y + h / 2, vm, height=h, color=BLUE, label="Magic CC (primary)")
ax4.barh(y - h / 2, vk, height=h, color=ORANGE, alpha=0.88, label="kpex 2.5D CC (dedup)")
for yi, m_v, k_v in zip(y, vm, vk):
    ax4.text(max(m_v, k_v) * 1.25, yi, f"{m_v:.4f} / {k_v:.4f} fF", va="center", ha="left",
             fontsize=FS_T - 1.5, color=INK)
ax4.set_xscale("log")
ax4.set_xlim(0.015, 1800)
ax4.set_yticks(y)
ax4.set_yticklabels([lab for _, lab in pair_spec], fontsize=FS_T - 0.8)
ax4.set_xlabel("extracted coupling C [fF] (log scale)", fontsize=FS_S)
ax4.grid(True, axis="x", which="both", color="#E6E6E6", lw=0.6)
ax4.legend(fontsize=FS_T - 1.0, frameon=False, loc="lower right")
ax4.tick_params(labelsize=FS_T - 0.5)
ax4.set_title("(d) All 6 extracted net pairs (0.000% XRST S/D dev; 0 signal nets RC-split)",
              fontsize=FS_S - 0.4, loc="left")

save_fig(fig, "ramp_simple_pex_01_layout")
