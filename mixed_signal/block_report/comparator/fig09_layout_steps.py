"""fig09_layout_steps -- how comparator_sk got to its final form: each step is one
STAGE=sk comparator-layout run and one comparator-pex run (2026-11-30; the last, with two cuts per
connection, 2026-12-17). Left: area and the
extracted typical delay at 3.25 uA per step (failed layout steps marked); right: the coupling
capacitances each step aimed at and the plate kick after the decision.
Data: data/layout_steps.json (extract.py; step labels from analog_layout/misc/REPORT_SK.md)."""
import json
import os
import textwrap

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

S = json.load(open(os.path.join("data", "layout_steps.json")))
x = np.arange(len(S))
lab = ["%s\n%s" % (s["step"], textwrap.fill(s["what"], 13)) for s in S]

fig, (a0, a1) = plt.subplots(1, 2, figsize=(18, 6.4), gridspec_kw=dict(wspace=0.28))
ok = [i for i, s in enumerate(S) if "delay_ns" in s]
a0.plot([x[i] for i in ok], [S[i]["delay_ns"] for i in ok], "o-", color=BLUE, lw=1.8, label="typical delay, 3.25 µA")
for i in ok:
    a0.text(x[i], S[i]["delay_ns"] + 0.04, "%.2f" % S[i]["delay_ns"], ha="center", va="bottom", fontsize=FS_T,
            color=BLUE, bbox=dict(facecolor="white", edgecolor="none", pad=0.6, alpha=0.85), zorder=5)
for i, s in enumerate(S):
    if not s["layout_pass"]:
        a0.axvspan(i - 0.4, i + 0.4, color=RED, alpha=0.08)
        a0.text(i, 8.27, "layout\nFAIL", color=RED, ha="center", va="top", fontsize=FS_T)
a0.set_ylim(7.55, 8.3)
a0.set_ylabel("extracted delay from the static trip (ns)", color=BLUE)
a0.set_xticks(x)
a0.set_xticklabels(lab, fontsize=FS_T - 1.5)
b0 = a0.twinx()
ar = [(i, s["area_um2"]) for i, s in enumerate(S) if s.get("area_um2")]
b0.bar([i for i, _ in ar], [a for _, a in ar], 0.5, color=GREY, alpha=0.25, zorder=0)
for i, a in ar:
    b0.text(i, 505, "%.1f" % a, ha="center", va="bottom", fontsize=FS_T, color=INK, rotation=90)
b0.set_ylim(500, 620)
b0.set_ylabel("area (µm², bars)", color=GREY)
a0.set_zorder(b0.get_zorder() + 1)
a0.patch.set_visible(False)
a0.set_title("area and delay per step", fontsize=FS_S, loc="left")

for key, col, name in (("c_outa_outb_ff", BLUE, "outa – outb (across INV1)"),
                       ("c_outb_outc_ff", ORANGE, "outb – outc (across INV2)"),
                       ("c_inp_outa_ff", PURPLE, "inp – outa (plate to OTA output)")):
    a1.plot([x[i] for i in ok], [S[i][key] for i in ok], "o-", color=col, lw=1.6, label=name)
a1.set_ylabel("coupling capacitance (fF)")
a1.set_ylim(0, 0.75)
b1 = a1.twinx()
b1.plot([x[i] for i in ok], [S[i]["kick_mv"] for i in ok], "s--", color=GREEN, lw=1.4, label="plate kick")
for i in ok:
    b1.text(x[i], S[i]["kick_mv"] + 0.09, "%.2f" % S[i]["kick_mv"], fontsize=FS_T, color=GREEN, va="bottom",
            ha="center", bbox=dict(facecolor="white", edgecolor="none", pad=0.6, alpha=0.85), zorder=5)
b1.set_ylim(0, 2.6)
b1.set_ylabel("plate kick after the decision (mV)", color=GREEN)
a1.set_xticks(x)
a1.set_xticklabels(lab, fontsize=FS_T - 1.5)
h0, l0 = a1.get_legend_handles_labels()
h1, l1 = b1.get_legend_handles_labels()
a1.legend(h0 + h1, l0 + l1, fontsize=FS_T, frameon=False, loc="upper right")
a1.set_title("what each step aimed at (typical, extracted)", fontsize=FS_S, loc="left")
save_fig(fig, "comparator_09_layout_steps")
