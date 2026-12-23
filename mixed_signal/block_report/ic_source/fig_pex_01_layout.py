"""fig_pex_01_layout -- ic_source layout renders, dual-extractor C breakdown, and Rev 1 -> Rev 2 coupling reductions."""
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
ASSETS = os.path.join(ROOT, "mixed_signal", "analog_layout", "ic_source", "assets")
S = json.load(open(os.path.join(HERE, "data", "summary_pex.json")))
lay = S["layout"]
px = S["pex_extraction"]

fig = plt.figure(figsize=(17.8, 9.4))

# Top row: two layout renders
ax1 = fig.add_axes([0.02, 0.50, 0.46, 0.44])
ax1.imshow(mpimg.imread(os.path.join(ASSETS, "ic_source.png")))
ax1.axis("off")
ax1.set_title("(a) Full 5LM layout: %.1f × %.1f µm = %.1f µm² (DRC 0, LVS match, DNWELL isolated)"
              % (lay["width_um"], lay["height_um"], lay["area_um2"]), fontsize=FS_S, loc="left", pad=6)

ax2 = fig.add_axes([0.51, 0.50, 0.46, 0.44])
ax2.imshow(mpimg.imread(os.path.join(ASSETS, "ic_source_nomim.png")))
ax2.axis("off")
ax2.set_title("(b) 56-strip 3kΩ array (Order-3 Thue–Morse), 2D common-centroid MOS (0.0000 µm) & DNWELL stdcells",
              fontsize=FS_S, loc="left", pad=6)

# Bottom left: total extracted wiring C per critical net (Magic CC vs kpex 2.5D CC)
ax3 = fig.add_axes([0.05, 0.09, 0.45, 0.34])
nets = ["vg", "nb", "vref", "a", "vcasp", "ts", "fh1", "fh2", "s1", "s2", "d1", "d2", "dl", "phi1", "iout", "ct"]
cm = [px["ctot_magic_ff"][n] for n in nets]
ck = [px["ctot_kpex_ff"][n] for n in nets]
x = np.arange(len(nets))
w = 0.40
ax3.bar(x - w / 2, cm, width=w, color=BLUE, label="Magic CC (.ext, N-well + field-poly, primary)")
ax3.bar(x + w / 2, ck, width=w, color=ORANGE, alpha=0.85, label="kpex 2.5D CC (5LM, MIM M4–M5 dedup)")
for i, (vm, vk) in enumerate(zip(cm, ck)):
    if vm >= 10:
        ax3.text(i - w / 2, vm + 1.4, f"{vm:.0f}", ha="center", va="bottom", fontsize=FS_T - 3.2, color=BLUE)
    else:
        ax3.text(i - w / 2, vm + 1.4, f"{vm:.1f}", ha="center", va="bottom", fontsize=FS_T - 3.2, color=BLUE)
    if vk >= 10:
        ax3.text(i + w / 2, vk + 1.4, f"{vk:.0f}", ha="center", va="bottom", fontsize=FS_T - 3.2, color=ORANGE)
    else:
        ax3.text(i + w / 2, vk + 1.4, f"{vk:.1f}", ha="center", va="bottom", fontsize=FS_T - 3.2, color=ORANGE)
ax3.set_xticks(x)
ax3.set_xticklabels(nets, fontsize=FS_T - 1.5, rotation=28, ha="right")
ax3.set_ylabel("extracted wiring C [fF]", fontsize=FS_S)
ax3.set_ylim(0, max(cm) * 1.22)
ax3.grid(True, axis="y", color="#E6E6E6", lw=0.6)
ax3.legend(fontsize=FS_T - 1.0, frameon=False, loc="upper right")
ax3.tick_params(labelsize=FS_T - 1.0)
ax3.set_title("(c) Total extracted wiring C per net (total %.0f fF Magic vs %.0f fF kpex; 0.000 %% MOS S/D diff)"
              % (px["total_wiring_c_magic_ff"], px["total_wiring_c_kpex_ff"]), fontsize=FS_S, loc="left")

# Bottom right: Rev 1 -> Rev 2 critical coupling pairs (Rev 2 solid bars vs Rev 1 red dashed outline)
ax4 = fig.add_axes([0.60, 0.09, 0.37, 0.34])
rp = px["rev1_vs_rev2_pairs"]
pair_spec = [
    ("fh1_fh2",   "fh1 – fh2 (OTA Miller)",       GREEN),
    ("avss_dvss", "avss – dvss (DNWELL tub)",     PURPLE),
    ("a_vref",    "a – vref (OTA diff. pair)",    GREEN),
    ("avss_ct",   "avss – ct (XCU M5–M4 floor)",  BLUE),
    ("a_phi1",    "a – phi1 (switch clock)",      GREEN),
    ("a_iout",    "a – iout (R4 ripple fix)",     GREEN),
    ("a_ct",      "a – ct (XCF–XCU sidewall)",    ORANGE),
    ("ct_vg",     "ct – vg (XCU–XCG sidewall)",   GREEN),
    ("ct_phi1",   "ct – phi1 (XSA gate–drain)",   ORANGE),
]
labels = [p[1] for p in pair_spec]
v2 = [rp[p[0]]["magic_ff"] for p in pair_spec]
v1 = [rp[p[0]]["rev1_magic_ff"] for p in pair_spec]
cols = [p[2] for p in pair_spec]
y = np.arange(len(labels))[::-1]

ax4.barh(y, v2, height=0.64, color=cols, alpha=0.88, label="Rev 2 Magic CC")
for idx, (yi, a1, a2, key) in enumerate(zip(y, v1, v2, [p[0] for p in pair_spec])):
    if a1 > a2 * 1.15:
        ax4.barh(yi, a1, height=0.64, fill=False, edgecolor=RED, lw=1.5, ls="--", zorder=4,
                 label="Rev 1 Magic CC" if idx == 0 else None)
        pct = 100.0 * (a2 - a1) / a1
        if key == "a_iout":
            txt = f"{a2:.3f} fF (was {a1:.3f}, {pct:+.0f} %, {a1 / a2:.0f}×)"
        elif key == "ct_vg":
            txt = f"0.000 fF (was {a1:.3f}, −100 %)"
        elif key == "fh1_fh2":
            txt = f"{a2:.2f} fF (was {a1:.2f}, {pct:+.0f} %)"
        else:
            txt = f"{a2:.2f} fF (was {a1:.2f}, {pct:+.0f} %)"
        ax4.text(max(a1, a2) + 0.18, yi, txt, va="center", ha="left", fontsize=FS_T - 2.3,
                 color=RED if key in ("a_iout", "fh1_fh2", "ct_vg") else INK)
    else:
        vk = rp[key]["kpex_ff"]
        ax4.text(a2 + 0.18, yi, f"{a2:.2f} fF (kpex {vk:.2f})", va="center", ha="left",
                 fontsize=FS_T - 2.3, color=INK)

ax4.set_yticks(y)
ax4.set_yticklabels(labels, fontsize=FS_T - 1.5)
ax4.set_xlabel("coupling capacitance (Magic CC) [fF]", fontsize=FS_S)
ax4.set_xlim(0, 14.2)
ax4.grid(True, axis="x", color="#E6E6E6", lw=0.6)
ax4.legend(loc="lower right", fontsize=FS_T - 1.5, frameon=True, facecolor="white", edgecolor="none")
ax4.tick_params(labelsize=FS_T - 1.0)
ax4.set_title("(d) Critical coupling pairs & Rev 1 → Rev 2 reductions", fontsize=FS_S, loc="left")

rc = px["rc_bound"]
fig.text(0.02, 0.005,
         "310 analog MOS fingers (258 active + 52 dummies, 0.000 pA) + 7 frozen stdcells (36 MOS in DNWELL+LVPWELL) + 49+7 ppolyf_u_3k strips + 92 × (5×5 µm) MIMs. "
         "Magic extresist: 0 signal nets split; geometric bounds: R_ct=%.1f Ω (τ=%.2f ps), R_vref=%.1f Ω (%.4f %% of 252 kΩ), R_vg=%.1f Ω (τ=%.2f ns), R_s12=%.1f Ω (%.4f %%)."
         % (rc["r_ct_ohm"], rc["tau_ct_ps"], rc["r_vref_ohm"], rc["r_vref_pct"],
            rc["r_vg_ohm"], rc["tau_vg_ns"], rc["r_s12_ohm"], rc["r_s12_pct"]),
         fontsize=FS_T - 0.8, color=GREY)
save_fig(fig, "ic_source_pex_01_layout")
