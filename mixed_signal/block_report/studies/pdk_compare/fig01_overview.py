"""fig01_overview -- old PDK f6eeac7d vs new 792ef670: every paired target at a glance.

Data: data/pairs.csv (extract.py from /root/pdk_diff_792ef670/compare.json and the run records
of both trees). Per target: result metrics compared (run times excluded), how many differ, the
largest |new - old| / max(|old|, |new|), and the verdict of each side. bias-gen: the second pair
of 2026-11-05 (the first read a ramp_gen data file while ramp-gen rewrote it); analog-top: the
like-with-like PHASES=func pair; ic-source: the full-phase pair when the old run exists.
"""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from pc_common import FOX_TARGETS, rows, tf  # noqa: E402
from style import (BLUE, FILL_BLUE, FS_S, FS_T, GREEN, GREY, INK, LIGHT, ORANGE, RED,  # noqa: E402
                   save_fig)

P = rows("pairs.csv")
pick = {}
for r in P:
    t, lab = r["target"], r["pair"]
    if t == "bias-gen" and not lab.startswith("pair 2"):
        continue
    if t == "analog-top" and lab != "func":
        continue
    if t == "ic-source" and t in pick and not lab.startswith("full"):
        continue
    pick[t] = r

order = ["bias-gen", "midrail-ref", "vrlo-ref", "ic-source", "ramp-simple", "ramp-gen", "analog-top",
         "comparator", "comparator-schematic", "latch", "sample-seq", "cell-trannoise", "nmos-dc",
         "nmos-width", "chip-floorplan", "drc", "lvs", "gf-inverter", "layout", "top-placement"]
order = [t for t in order if t in pick]
n = len(order)
fig, ax = plt.subplots(figsize=(13.5, 0.42 * n + 1.6))
ax.set_xlim(0, 100)
ax.set_ylim(-1.3, n + 0.2)
ax.axis("off")
X_NAME, X_BAR, BAR_W, X_DIFF, X_REL, X_OLD, X_NEW, X_NOTE = 0, 20, 17, 46, 56, 68, 74, 80
mx = max(int(pick[t]["result_compared"]) for t in order)
hdr = n - 0.15
for x, s, ha in ((X_NAME, "target", "left"), (X_BAR, "result metrics compared", "left"),
                 (X_DIFF, "differ", "center"), (X_REL, "max |Δ| / |x|", "center"),
                 (X_OLD, "old", "center"), (X_NEW, "new", "center"), (X_NOTE, "note", "left")):
    ax.text(x, hdr, s, fontsize=FS_S, ha=ha, va="bottom", color=GREY)
ax.plot([0, 103.5], [hdr - 0.1, hdr - 0.1], color=LIGHT, lw=1)
NOTES = {
    "bias-gen": "135-cell op/cmp, MC 201, startup 180",
    "midrail-ref": "45 PVT + MC 200 + 2 MC corners",
    "vrlo-ref": "49 cells + MC 200 + macro",
    "ramp-simple": "PVT 45, adc4 on vrlo_ref + ic_source",
    "ic-source": "",
    "comparator": "10-device cell (now comparator_bkp)",
    "comparator-schematic": "10-device cell (now comparator_bkp)",
    "analog-top": "PHASES=func, typical; macro v7 (not v9)",
    "cell-trannoise": "v7 cell; new FAIL: par=1 (ADR 0028)",
    "layout": "new FAIL: CMP.gds not writable",
    "drc": "MOMU/MOMU2 density 0 → 4 (DCF.1a)",
    "top-placement": "FAIL both: placeholder macro DRC",
    "chip-floorplan": "FAIL both: macro fill 42.6 %",
    "lvs": "FAIL both: CMP (ADR 0006)",
    "sample-seq": "39 lines equal; ADR 0027 design (not 0031)",
    "nmos-dc": "exit status only",
    "nmos-width": "exit status only",
}
for i, t in enumerate(order):
    r = pick[t]
    y = n - 1 - i
    if t in FOX_TARGETS:
        ax.add_patch(Rectangle((-0.5, y - 0.42), 108, 0.84, color=FILL_BLUE, lw=0, zorder=0, clip_on=False))
    ax.text(X_NAME, y, t, fontsize=FS_S, va="center", color=INK)
    nc = int(r["result_compared"])
    w = BAR_W * nc / mx
    ax.add_patch(Rectangle((X_BAR, y - 0.25), max(w, 0.15), 0.5, color=BLUE if nc else LIGHT, lw=0))
    ax.text(X_BAR + max(w, 0.15) + 0.4, y, str(nc), fontsize=FS_T, va="center")
    nd = int(r["result_differing"])
    ax.text(X_DIFF, y, str(nd), fontsize=FS_S, ha="center", va="center", color=RED if nd else GREEN)
    mr = tf(r["result_max_rel"])
    ax.text(X_REL, y, "0" if mr == 0 else f"{mr:.3g}", fontsize=FS_S, ha="center", va="center",
            color=GREEN if mr == 0 else ORANGE)
    for x, k in ((X_OLD, "old_pass"), (X_NEW, "new_pass")):
        ok = r[k] == "True"
        ax.text(x, y, "PASS" if ok else "FAIL", fontsize=FS_T, ha="center", va="center",
                color=GREEN if ok else RED, fontweight="bold")
    note = NOTES.get(t, "")
    if t == "ic-source":
        note = ("full phases incl. PVT 45 + MC 100" if r["pair"].startswith("full")
                else "pair: no PVT/MC; PVT 45 rerun 11-13: equal")
    ax.text(X_NOTE, y, note, fontsize=FS_T, va="center", color=GREY)
ax.add_patch(Rectangle((0, -1.15), 2.2, 0.4, color=FILL_BLUE, lw=0))
ax.text(2.8, -0.95, "netlist or bench contains poly resistors (fox_sub)", fontsize=FS_T, va="center",
        color=GREY)
ax.text(56, -0.95, "design of 2026-11-05; run times excluded; Δ over the result metrics both records carry", fontsize=FS_T,
        va="center", color=GREY)
save_fig(fig, "pdk_01_overview")
