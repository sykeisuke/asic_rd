"""fig07_pex -- the layout comparator_sk (comparator_d: 11 devices + XREFP) and its extracted
delay against the pre-layout netlist on the comparator-pex bench (dout 10 fF, ADR 0025 grid):
tt / ss 85 C 3.0 V / ff 0 C 3.6 V at the macro's constant 3.25 uA, tti = typical at the ideal
1.931 uA. Right: dout at 40.5 LSB, typical, t = 0 at the plate's static-trip crossing.
Data: data/layout_sk.png, data/pex_compare.csv, data/pex_meta.json, data/wave_*_40p5.npz
(runs/comparator-layout/20261217T050124Z, runs/comparator-pex/20261217T050211Z)."""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.image as mpimg  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS_S, FS_T, GREY, INK, RED, save_fig  # noqa: E402

P = {(r["corner"], r["metric"]): r for r in csv.DictReader(open(os.path.join("data", "pex_compare.csv")))}
meta = json.load(open(os.path.join("data", "pex_meta.json")))
COL = dict(pre=INK, sk=BLUE)
NAME = dict(pre="pre-layout", sk="comparator_sk extracted")

fig = plt.figure(figsize=(18, 6.0))
gs = fig.add_gridspec(1, 3, width_ratios=[1.5, 1, 1.1], wspace=0.24, left=0.01, right=0.99, top=0.9, bottom=0.14)

a_l = fig.add_subplot(gs[0, 0])
img = mpimg.imread(os.path.join("data", "layout_sk.png"))
lit = np.argwhere(img[:, :, :3].max(axis=2) > 0.05)        # the drawing, without KLayout's black margin
(r0, c0), (r1, c1) = lit.min(axis=0), lit.max(axis=0)
img = img[max(r0 - 6, 0):r1 + 7, max(c0 - 6, 0):c1 + 7]
a_l.imshow(img)
a_l.axis("off")
a_l.set_title("comparator_sk  %.2f × %.2f µm = %.1f µm², %d fingers (%d dummies); DRC %d, LVS match"
              % (meta["w_um"], meta["h_um"], meta["area_um2"], meta["fingers"], meta["dummies"], meta["drc"]),
              fontsize=FS_S, loc="left")

a_d = fig.add_subplot(gs[0, 1])
CORN = [("tt", "tt\n3.25 µA"), ("ss", "ss 85 °C 3.0 V\n3.25 µA"), ("ff", "ff 0 °C 3.6 V\n3.25 µA"),
        ("tti", "tt\n1.931 µA")]
x = np.arange(len(CORN))
for k, dut in enumerate(("pre", "sk")):
    vals = [float(P[(c, "delay_max_ns")][dut]) for c, _ in CORN]
    a_d.bar(x + (k - 0.5) * 0.38, vals, 0.36, color=COL[dut], alpha=0.85, label=NAME[dut])
    for i, v in enumerate(vals):
        a_d.text(x[i] + (k - 0.5) * 0.38, v + 0.2, "%.2f" % v, ha="center", va="bottom", fontsize=FS_T,
                 color=RED if v > 12.5 else INK)
a_d.axhline(12.5, color=RED, ls="--", lw=1.2)
a_d.text(-0.45, 12.7, "12.5 ns", color=RED, ha="left", va="bottom", fontsize=FS_T)
a_d.set_xticks(x)
a_d.set_xticklabels([s for _, s in CORN], fontsize=FS_T)
a_d.set_ylabel("delay from the static trip (ns)")
a_d.set_ylim(0, 15)
a_d.legend(fontsize=FS_T, frameon=False, loc="upper left")
a_d.set_title("gated: tt at 3.25 µA (others reported)", fontsize=FS_S, loc="left")

a_w = fig.add_subplot(gs[0, 2])
for dut in ("pre", "sk"):
    for c, ls in (("tt", "-"), ("tti", "--")):
        w = np.load(os.path.join("data", "wave_%s_%s_40p5.npz" % (dut, c)))
        a_w.plot(w["t_ns"], w["dout"], color=COL[dut], lw=1.8, ls=ls)
        a_w.plot(float(w["delay_ns"]), 1.65, "o", color=COL[dut], ms=4)
a_w.axvline(0, color=GREY, lw=0.8)
a_w.axhline(1.65, color=GREY, lw=0.6, ls=":")
a_w.axvline(12.5, color=RED, lw=1.0, ls="--")
a_w.annotate("12.5 ns budget", xy=(12.5, 2.6), xytext=(17, 2.6), color=RED, fontsize=FS_T, va="center",
             arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
a_w.set_xlim(-6, 30)
a_w.set_ylim(-0.15, 3.5)
a_w.set_xlabel("time from the static-trip crossing of inp (ns)")
a_w.set_ylabel("dout (V)")
for dut in ("pre", "sk"):
    a_w.plot([], [], color=COL[dut], label=NAME[dut])
a_w.plot([], [], color=GREY, ls="-", label="3.25 µA")
a_w.plot([], [], color=GREY, ls="--", label="1.931 µA")
a_w.legend(fontsize=FS_T, frameon=False, loc="center right", bbox_to_anchor=(1.0, 0.38))
a_w.set_title("one decision at 40.5 LSB, typical", fontsize=FS_S, loc="left")
save_fig(fig, "comparator_07_pex")
