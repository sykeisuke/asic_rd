"""fig01b_pareto -- midref (ADR 0016 sizing kept device-for-device in midref, ADR 0021)
Pareto frontier and binding constraint from size_v2.py:
  (a) Area vs Power Pareto front: Run-1 Stage B failures below the feasible boundary,
      Stage A table front, Final Stage B ngspice front peel (16/17 PASS), connected 7-point
      ngspice Pareto front, and the log-normalised utopia-knee optimum r0_161135;
  (b) Binding constraint: worst follower headroom at ff/85 C/3.6 V (hr_f >= 0 mV) vs Power
      across Stage B (Run 1 + Final Run), showing the hard ~230 uW headroom wall at L <= 0.36 um.
Data: data/pareto.json (from extract_pareto.py)."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FILL_GREY, FS_S, FS_T, GREEN, GREY, INK, LIGHT, ORANGE, RED, save_fig  # noqa: E402

D = json.load(open(os.path.join("data", "pareto.json")))
CH = D["chosen"]
SB = D["stage_b"]
FR = D["stage_b_front"]
R1 = D["stage_b_run1"]

fig, (a0, a1) = plt.subplots(1, 2, figsize=(16.2, 5.8), gridspec_kw=dict(wspace=0.26, bottom=0.19, top=0.86))

# ---- (a) Area vs Power Pareto frontier (ngspice single-buffer power vs per-buffer sizer area)
r1_fail = [r for r in R1 if not r["passed"] and 120 <= r["area_um2"] <= 520 and 120 <= r["power_ng_uw"] <= 680]
r1_pass = [r for r in R1 if r["passed"] and 120 <= r["area_um2"] <= 520 and 120 <= r["power_ng_uw"] <= 680]
a0.scatter([r["area_um2"] for r in r1_fail], [r["power_ng_uw"] for r in r1_fail],
           s=18, marker="x", color=LIGHT, lw=0.9, zorder=1, label="run-1 Stage B fail (mostly headroom)")
a0.scatter([r["area_um2"] for r in r1_pass], [r["power_ng_uw"] for r in r1_pass],
           s=20, color=GREY, alpha=0.55, lw=0, zorder=2, label="run-1 Stage B pass (14)")

sb_fail = [r for r in SB if not r["passed"]]
sb_pass = [r for r in SB if r["passed"]]
a0.scatter([r["area_um2"] for r in sb_pass], [r["power_ng_uw"] for r in sb_pass],
           s=38, color=BLUE, alpha=0.55, lw=0, zorder=3, label="final Stage B pass (16 / 17)")
a0.scatter([r["area_um2"] for r in sb_fail], [r["power_ng_uw"] for r in sb_fail],
           s=58, marker="x", color=RED, lw=1.6, zorder=4, label="final Stage B fail (1: hr$_{ib}$)")

# Connected Stage B Pareto front
fx = [r["area_um2"] for r in FR]
fy = [r["power_ng_uw"] for r in FR]
a0.plot(fx, fy, "-", color=BLUE, lw=2.3, zorder=4, label="ngspice Pareto front (%d pts)" % len(FR))
a0.scatter(fx, fy, s=42, color=BLUE, edgecolor="white", lw=0.7, zorder=5)

# Utopia point & dashed line to log-normalised knee
ux, uy = min(fx), min(fy)
a0.scatter([ux], [uy], s=48, marker="+", color=GREY, lw=1.4, zorder=4)
a0.plot([ux, CH["area_per_buf_um2"]], [uy, CH["power_v3_total_uw"]], ":", color=GREEN, lw=1.2, zorder=4)
a0.text(ux + 3, uy - 14, "utopia (%.0f µm², %.0f µW)" % (ux, uy), fontsize=FS_T - 1, color=GREY, va="top")

# Chosen knee star
a0.scatter(CH["area_per_buf_um2"], CH["power_v3_total_uw"], s=210, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
a0.annotate("chosen knee: %s\n%.1f µm²/buf, %.1f µW\nhr$_f$ = +%.1f mV, noise %.4f LSB"
            % (CH["tag"], CH["area_per_buf_um2"], CH["power_v3_total_uw"], CH["hr_f_mv"], CH["nz_lsb"]),
            (CH["area_per_buf_um2"], CH["power_v3_total_uw"]), xytext=(355, 365), textcoords="data",
            fontsize=FS_T - 0.5, color=GREEN, arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))

# Annotate the two Pareto endpoints to show why knee wins
p_hi = FR[0]   # smallest area, highest power
p_lo = FR[-1]  # lowest power, thin headroom
a0.annotate("min area: %.0f µm²\nbut %.0f µW (+95 %%)" % (p_hi["area_um2"], p_hi["power_ng_uw"]),
            (p_hi["area_um2"], p_hi["power_ng_uw"]), xytext=(145, 560), fontsize=FS_T - 1, color=GREY,
            arrowprops=dict(arrowstyle="->", color=GREY, lw=0.8))
a0.annotate("min power: %.0f µW\n+23 %% area, hr$_f$ +%.0f mV" % (p_lo["power_ng_uw"], p_lo["hr_f_mv"]),
            (p_lo["area_um2"], p_lo["power_ng_uw"]), xytext=(375, 165), fontsize=FS_T - 1, color=ORANGE,
            arrowprops=dict(arrowstyle="->", color=ORANGE, lw=0.8))

a0.set_xlim(130, 505)
a0.set_ylim(130, 640)
a0.set_xlabel("per-buffer footprint area (µm²; 441 µm² with full divider)", fontsize=FS_S)
a0.set_ylabel("ngspice supply power, single buffer (µW)", fontsize=FS_S)
a0.legend(fontsize=FS_T - 1.2, frameon=False, loc="upper right")
a0.set_title("(a) Stage B ngspice Pareto front & log-normalised utopia knee", fontsize=FS_S, loc="left")

# ---- (b) Binding constraint: worst follower headroom hr_f (ff/85 C/3.6 V) vs Power
r1_in = [r for r in R1 if 130 <= r["power_ng_uw"] <= 640 and -160 <= r["hr_f_mv"] <= 230]
r1_f = [r for r in r1_in if not r["passed"]]
r1_p = [r for r in r1_in if r["passed"]]

a1.axhspan(-160, 0.0, color=RED, alpha=0.06, zorder=0)
a1.axhline(0.0, color=RED, ls="--", lw=1.2)
a1.text(630, 5.0, "headroom gate: hr$_f \\geq$ 0 mV (45 PVT + bias span)", color=RED, fontsize=FS_T - 0.5,
        ha="right", va="bottom", bbox=dict(boxstyle="square,pad=0.12", facecolor="white", edgecolor="none", alpha=0.85))

a1.scatter([r["power_ng_uw"] for r in r1_f], [r["hr_f_mv"] for r in r1_f],
           s=18, marker="x", color=RED, alpha=0.42, lw=0.9, zorder=2, label="run-1 fail (%d fail hr$_f$ < 0)" % D["stats"]["run1_fail_hr"])
a1.scatter([r["power_ng_uw"] for r in r1_p], [r["hr_f_mv"] for r in r1_p],
           s=22, color=GREY, alpha=0.6, lw=0, zorder=2, label="run-1 pass")
a1.scatter([r["power_ng_uw"] for r in sb_pass], [r["hr_f_mv"] for r in sb_pass],
           s=42, color=BLUE, alpha=0.8, lw=0, zorder=3, label="final Stage B pass (16)")

# Highlight chosen knee and lowest-power endpoint
a1.scatter(CH["power_v3_total_uw"], CH["hr_f_mv"], s=210, marker="*", color=GREEN, edgecolor=INK, lw=0.6, zorder=6)
a1.annotate("chosen %s\n%.1f µW, +%.1f mV margin" % (CH["tag"], CH["power_v3_total_uw"], CH["hr_f_mv"]),
            (CH["power_v3_total_uw"], CH["hr_f_mv"]), xytext=(335, 115), textcoords="data",
            fontsize=FS_T - 0.5, color=GREEN, arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.0))

a1.scatter(p_lo["power_ng_uw"], p_lo["hr_f_mv"], s=60, facecolor="none", edgecolor=ORANGE, lw=1.6, zorder=5)
a1.annotate("%s: %.0f µW\nonly +%.1f mV" % (p_lo["tag"], p_lo["power_ng_uw"], p_lo["hr_f_mv"]),
            (p_lo["power_ng_uw"], p_lo["hr_f_mv"]), xytext=(150, 88), fontsize=FS_T - 1, color=ORANGE,
            arrowprops=dict(arrowstyle="->", color=ORANGE, lw=0.8))

# Annotate the headroom floor
a1.axvline(225, color=GREY, ls=":", lw=1.0)
a1.text(220, -135, "L $\\leq$ 0.36 µm\nheadroom floor\n(~230 µW)", fontsize=FS_T - 1, color=GREY, ha="right", va="bottom")

a1.set_xlim(130, 640)
a1.set_ylim(-155, 225)
a1.set_xlabel("ngspice supply power, single buffer (µW)", fontsize=FS_S)
a1.set_ylabel("worst follower headroom hr$_f$ at ff/85 °C/3.6 V (mV)", fontsize=FS_S)
a1.legend(fontsize=FS_T - 1, frameon=False, loc="lower right")
a1.set_title("(b) binding constraint: follower headroom sets the minimum power", fontsize=FS_S, loc="left")

fig.text(0.5, 0.03,
         "Objective: minimise (Area, Power) at L $\\in$ [0.28, 0.36] µm; pick utopia knee on log-normalised ngspice front.   "
         "Constraints: hr$_f \\geq$ 0 (45 PVT + 0.69/1.77× bias), |V$_{DD}$/2 err| $\\leq$ 50 mV, S0' kick $\\leq$ 250 ns, noise $\\leq$ 0.080 LSB.",
         ha="center", va="center", fontsize=FS_T, color=INK,
         bbox=dict(boxstyle="round,pad=0.35", facecolor=FILL_GREY, edgecolor=LIGHT, lw=0.8))

save_fig(fig, "midref_01b_pareto")
