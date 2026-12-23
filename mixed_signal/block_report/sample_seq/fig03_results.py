"""sample_seq_03_results -- typical (27 C, 3.3 V, 50 % duty) against SPEC.md Q1-Q8 (ADR 0031 gates),
with the same quantities measured inside the macro (Analog_top v9, typical) where the macro has them.

Data: data/typ.csv (runs/sample-seq/20261115T105738Z), data/macro.json
(runs/analog-top/20261217T014027Z). Gates and labels: SPEC.md (Q2 [U] user 2026-11-15, ADR 0031:
every gap >= 1.0 x the run's own four-inverter delay n1 -> a1; Q2b [D]; Q3, Q4 tolerance, Q5 [A];
Q4 spacing [C] ADR 0024). Each bar: the value as a fraction of its gate (<= gates) or the gate as a
fraction of the value (>= gates), so 1.0 is the gate for every row.
"""
import csv
import json

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import FS_S, FS_T, GREEN, GREY, INK, RED, save_fig  # noqa: E402

r = next(csv.DictReader(open("data/typ.csv")))
M = json.load(open("data/macro.json"))
f = lambda k: float(r[k])
ratio = lambda g: min(f("%s_%d_ns" % (g, k)) / f("t4inv_%d_ns" % k) for k in range(4))
t4 = f("t4inv_max_ns")
mc = M["cells"]
m_ratio = lambda g: min(c[g] / c["t4"] for c in mc)
m_g = lambda g: min(c[g] for c in mc)
ROWS = [  # label, value text, normalised, macro text or None, macro normalised, spec
    ("Q2  $S_0$′ open → $S_0$ open", "%.3f ns = %.2f × $t_4$" % (f("g20_min_ns"), ratio("g20")), 1 / ratio("g20"),
     "%.3f ns = %.2f ×" % (m_g("g20"), m_ratio("g20")), 1 / m_ratio("g20"), "≥ 1.0 × $t_4$ [U]"),
    ("Q2  $S_0$ open → $S_1$ closed", "%.3f ns = %.2f × $t_4$" % (f("g01_min_ns"), ratio("g01")), 1 / ratio("g01"),
     "%.3f ns = %.2f ×" % (m_g("g01"), m_ratio("g01")), 1 / m_ratio("g01"), "≥ 1.0 × $t_4$ [U]"),
    ("Q2  re-entry: $S_1$ open → $S_0$ closed", "%.3f ns = %.2f × $t_4$" % (f("gre_min_ns"), ratio("gre")),
     1 / ratio("gre"), None, None, "≥ 1.0 × $t_4$ [U]"),
    ("Q3  $S_0$ open after the clock edge", "%.2f ns" % f("s0open_max_ns"), f("s0open_max_ns") / 15.0,
     None, None, "≤ 15 ns [A]"),
    ("Q3  $S_0$′ open → $S_1$ closed", "%.2f ns" % f("s2s1_max_ns"), f("s2s1_max_ns") / 25.0, None, None,
     "≤ 25 ns [A]"),
    ("Q4  cell spacing error (50 ns)", "%.4f ns" % f("spacing_err_max_ns"), f("spacing_err_max_ns") / 0.05,
     "%.4f ns" % M["spacing_err_max_ns"], M["spacing_err_max_ns"] / 0.05, "≤ 0.05 ns [A]"),
    ("Q5  $S_0$′ open after the clock edge", "%.3f ns" % f("aperture_max_ns"), f("aperture_max_ns") / 2.0,
     "%.3f ns" % max(c["ap"] for c in mc), max(c["ap"] for c in mc) / 2.0, "≤ 2 ns [A]"),
]
OK_FLAGS = [
    ("Q2b  10 / 90 clearance $S_0$′→$S_0$ / $S_0$→$S_1$ / re-entry",
     min(f("clr20_min_ns"), f("clr01_min_ns"), f("clrre_min_ns")) > 0,
     "%.3f / %.3f / %.3f ns  (> 0)   macro %.3f / %.3f / –" % (
         f("clr20_min_ns"), f("clr01_min_ns"), f("clrre_min_ns"), M["clr20_min_ns"], M["clr01_min_ns"])),
    ("Q1  order, every cell (entry and re-entry)", int(r["order_ok"]) == 1, ""),
    ("Q6  tracking from a cold supply; one edge per control",
     int(r["static_ok"]) == 1 and int(r["n_glitch"]) == 0, ""),
    ("Q7  no delay-stage edge while tracking / holding",
     int(r["chain_edges_track"]) == 0 and int(r["chain_edges_hold"]) == 0, ""),
]

fig = plt.figure(figsize=(15, 6.6))
ax = fig.add_axes([0.27, 0.40, 0.30, 0.52])
n = len(ROWS)
for i, (lab, vt, frac, mt, mfrac, spec) in enumerate(ROWS):
    y = n - 1 - i
    ax.barh(y, frac, height=0.5, color=GREEN if frac <= 1.0 else RED, alpha=0.85)
    if mfrac is not None:
        ax.plot(mfrac, y, "D", color=INK, ms=6, zorder=4)
    ax.text(-0.012, y, lab, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=FS_S)
    ax.text(1.04, y, vt, transform=ax.get_yaxis_transform(), va="center", fontsize=FS_S)
    ax.text(1.62, y, mt if mt else "–", transform=ax.get_yaxis_transform(), va="center", fontsize=FS_S,
            color=INK if mt else GREY)
    ax.text(2.18, y, spec, transform=ax.get_yaxis_transform(), va="center", fontsize=FS_S, color=RED)
for x, h in ((1.04, "block, typical"), (1.62, "◆ in the macro (v9)"), (2.18, "gate")):
    ax.text(x, n - 0.2, h, transform=ax.get_yaxis_transform(), va="bottom", fontsize=FS_S, color=GREY)
ax.axvline(1.0, color=RED, lw=1.5)
ax.set_xlim(0, 1.0)
ax.set_ylim(-0.6, n - 0.3)
ax.set_yticks([])
ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
ax.tick_params(labelsize=FS_T)
ax.set_xlabel("value / gate  (≤ gates);   gate / value  (≥ gates)", fontsize=FS_S)
ax.spines[["left", "top", "right"]].set_visible(False)

y0 = 0.26
for lab, ok, extra in OK_FLAGS:
    fig.text(0.265, y0, lab, ha="right", va="center", fontsize=FS_S)
    fig.text(0.275, y0, "pass" if ok else "FAIL", ha="left", va="center", fontsize=FS_S,
             color=GREEN if ok else RED)
    if extra:
        fig.text(0.315, y0, extra, ha="left", va="center", fontsize=FS_S)
    y0 -= 0.05
fig.text(0.575, 0.21,
         "$t_4$ = the run's four-inverter delay ($n_1$ → $a_1$): %.3f ns (macro %.3f ns)\n"
         "Q8 (reported): DVDD %.1f µW tracking, %.1f µW holding;\n%.1f pJ per entry, %.1f pJ per re-entry" % (
             t4, max(c["t4"] for c in mc), f("p_track_uw"), f("p_hold_uw"), f("e_entry_pj"), f("e_reentry_pj")),
         ha="left", va="top", fontsize=FS_S, color=GREY)
save_fig(fig, "sample_seq_03_results")
