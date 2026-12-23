"""fig08_pex_sens -- where the layout's delay comes from: comparator_sk, typical, 3.25 uA,
128.5 LSB, delay change when one part of the extraction is removed. (a) all wiring C, pre-layout
junction areas, no dummies, and the wiring C of one net at a time; (b) one coupling-capacitor
pair at a time (the 12 largest by |change|). The removals are not additive.
Data: data/pex_meta.json (REPORT lines of runs/comparator-pex/20261217T050211Z)."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FS_S, FS_T, GREY, INK, ORANGE, save_fig  # noqa: E402

M = json.load(open(os.path.join("data", "pex_meta.json")))
fig, (a0, a1) = plt.subplots(1, 2, figsize=(16, 6.0), gridspec_kw=dict(wspace=0.38))

items = [("all wiring C", M["sens_nowire_ns"], ORANGE), ("pre-layout junctions", M["sens_prejunction_ns"], ORANGE),
         ("no dummies", M["sens_nodummies_ns"], ORANGE)]
items += [("wiring C of " + k, v, BLUE) for k, v in sorted(M["sens_net_ns"].items(), key=lambda kv: kv[1])]
for i, (lab, v, c) in enumerate(items):
    y = len(items) - 1 - i
    a0.barh(y, v, 0.62, color=c, alpha=0.85)
    a0.text(v - 0.04 if v < 0 else v + 0.04, y, "%+.2f" % v, ha="right" if v < 0 else "left", va="center",
            fontsize=FS_T)
a0.set_yticks(range(len(items)))
a0.set_yticklabels([s for s, _, _ in items][::-1], fontsize=FS_S)
a0.axvline(0, color=INK, lw=0.8)
a0.set_xlim(-3.2, 0.4)
a0.set_xlabel("delay change when removed (ns), from %.2f ns" % M["sens_delay_ns"])

pairs = sorted(M["sens_pair_ns"].items(), key=lambda kv: -abs(kv[1]))[:12]
for i, (k, v) in enumerate(pairs):
    y = len(pairs) - 1 - i
    a1.barh(y, v, 0.62, color=BLUE if v < 0 else GREY, alpha=0.85)
    a1.text(v - 0.01 if v < 0 else v + 0.01, y, "%+.2f" % v, ha="right" if v < 0 else "left", va="center",
            fontsize=FS_T)
a1.set_yticks(range(len(pairs)))
a1.set_yticklabels([k.replace("-", " – ") for k, _ in pairs][::-1], fontsize=FS_S)
a1.axvline(0, color=INK, lw=0.8)
a1.set_xlim(-0.95, 0.2)
a1.set_xlabel("delay change without one capacitor pair (ns)")
c = M["caps"]
a1.text(0.0, -0.17, "extracted C (fF): outa %.2f, outb %.2f, outc %.2f, dout %.2f, tail %.2f, plate (inp) %.2f"
        % (c["outa"], c["outb"], c["outc"], c["dout"], c["tail"], c["inp"]), transform=a1.transAxes,
        fontsize=FS_T, color=GREY, va="top")
save_fig(fig, "comparator_08_pex_sens")
