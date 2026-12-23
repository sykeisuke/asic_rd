"""fig07_checks -- the gates every layout passes through, with comparator_opt12's results
(runs/comparator-layout/20261120T195710Z, runs/comparator-pex/20261120T195807Z) and what
each gate cannot see. Data: data/records.json (extract.py)."""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

import lf  # noqa: E402
from style import FILL_GREEN, FS_S, FS_T, GREEN, GREY, INK, RED, save_fig  # noqa: E402

rec = lf.load("records.json")
m = rec["opt12_layout"]["metrics"]
pex = rec["opt12_pex"]["checks"]
delay_fail = [c for c in pex if c.startswith("FAIL")]
other = [c for c in pex if c.startswith("PASS") and "opt12" in c]
p = "comparator_opt12_"
GATES = [
    ("finger check", f"{m[p + 'devices']} fingers = {m[p + 'ref_devices']} devices + "
     f"{m[p + 'ref_dummies']} dummies; mismatches {m[p + 'finger_mismatches']}",
     "drawing vs netlist, before any tool", m[p + "finger_mismatches"] == 0),
    ("KLayout DRC  gf180mcu.drc", f"{m[p + 'drc_violations']} violations "
     f"({m[p + 'density_violations']} die-density rules reported, not judged)",
     "blind to: function, speed", m[p + "drc_violations"] == 0),
    ("KLayout LVS  run_lvs.py", "match" if m[p + "lvs_match"] == 1 else "mismatch",
     "blind to: which pin is which (pairs nets by topology)", m[p + "lvs_match"] == 1),
    ("net names", f"{m[p + 'names_devices']} extracted devices on their reference nets, "
     f"{m[p + 'names_unmatched']} off", "every device read back by net name",
     m[p + "names_unmatched"] == 0),
    ("swapped-pin control", f"inp/inn labels swapped: {m[p + 'ctl_names_unmatched']} devices off "
     "→ rejected", "proves the name check can fail", m[p + "ctl_names_unmatched"] > 0),
    ("PEX  kpex 2.5D + ngspice", f"{len(other)} other gates PASS (one dout fall, noise, offset);\n"
     + delay_fail[0].replace("FAIL: opt12 tt (3.25 uA): ", "typical, 3.25 µA: ")
     .replace("FAIL: ", ""),
     "the only gate that sees performance", not delay_fail),
]
fig, ax = plt.subplots(figsize=(17, 7.2))
ax.set_xlim(0, 17)
ax.set_ylim(0, 7.2)
ax.axis("off")
for i, (name, result, note, ok) in enumerate(GATES):
    y = 6.2 - i * 1.15
    col = GREEN if ok else RED
    ax.add_patch(FancyBboxPatch((0.1, y), 4.2, 0.85, boxstyle="round,pad=0.02,rounding_size=0.1",
                                facecolor=FILL_GREEN if ok else "#FBE9E9", edgecolor=col, lw=1.4))
    ax.text(0.3, y + 0.42, name, va="center", fontsize=FS_S, fontweight="bold")
    ax.text(4.6, y + 0.42, ("PASS" if ok else "FAIL"), va="center", fontsize=FS_S,
            fontweight="bold", color=col)
    ax.text(5.6, y + 0.42, result, va="center", fontsize=FS_T + 1, color=INK, linespacing=1.15)
    ax.text(16.9, y + 0.42, note, va="center", ha="right", fontsize=FS_T, color=GREY,
            style="italic")
    if i:
        ax.annotate("", xy=(2.2, y + 0.85), xytext=(2.2, y + 1.15),
                    arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.0, mutation_scale=10))
save_fig(fig, "layout_flow_07_checks")
