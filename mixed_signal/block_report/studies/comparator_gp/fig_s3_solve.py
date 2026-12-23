"""fig_s3_solve -- slide 3: the GP, which specs set its cost (CVXPY duals: % change of the
objective per 1 % change of the bound; sigma and noise bound a variance, so x2), and the
continuous optimum. Data: data/problem.json, data/explain.json (base solve at the kept lengths)."""
import json
import os

import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

PR = json.load(open(os.path.join("data", "problem.json")))
S = PR["spec"]
E = json.load(open(os.path.join("data", "explain.json")))
B = E["base"]
du = B["dual"]
L = E["L"]
sig_mv = S["sigma_cap_lsb"] * S["lsb"] * 1e3
n_con = PR.get("n_constraints", 30)

fig = K.slide("Solve it as a geometric program (CVXPY [1])")
p1 = K.panel(fig, 0.025, 0.365, 1, "The problem")
p2 = K.panel(fig, 0.380, 0.665, 2, "What sets the cost")
p3 = K.panel(fig, 0.680, 0.975, 3, "The optimum")
K.arrow(fig, 0.3725)
K.arrow(fig, 0.6725)

# ---- 1: GP statement
K.box(fig, p1.xl, 0.305, p1.xr, p1.yc + 0.02)
xk, xv = p1.xl + 0.105, p1.xl + 0.118
y = p1.yc - 0.035
K.txt(fig, xk, y, "minimize", size=15, weight="bold", ha="right", va="center")
K.txt(fig, xv, y, "$\\frac{P}{P_{ref}} + \\frac{A}{A_{ref}}$", size=20, va="center")
y -= 0.075
cons = ["$t_d \\leq %.1f$ ns" % (S["delay_max"] * 1e9),
        "$t_f \\leq %.0f$ ns" % (S["fall_max"] * 1e9),
        "$v_n \\leq %.1f$ mV" % (S["noise_max"] * 1e3),
        "$\\sigma_{os} \\leq %.1f$ mV" % sig_mv,
        "$V_{SG} + V_{dsat} \\leq %.2f$ V" % (S["vdd_min"] / 2 - S["margin"]),
        "$W \\geq W_{min}$"]
K.txt(fig, xk, y, "subject to", size=15, weight="bold", ha="right", va="center")
for c in cons:
    K.txt(fig, xv, y, c, size=15, va="center")
    y -= 0.052
K.txt(fig, p1.xl, 0.28, "Log-log convex: every solve returns\nthe global optimum.", size=13, color=K.GD,
      italic=True)
K.txt(fig, p1.xl, 0.18, "$P_{ref}, A_{ref}$: the reference design.\n"
      "9 unknowns, %d constraints, 125 length sets.\n"
      "Delay and fall models calibrated to SPICE." % n_con, size=12, color=K.MUTED)

# ---- 2: sensitivities from the CVXPY duals
items = [("Offset σ", 2 * du["sigma"]), ("Fall time", du["fall"]),
         ("Headroom at 3.0 V", du["headroom_1p77x_3v0"]), ("Min. load width", du["W_load_min"]),
         ("Delay", du["delay"]), ("Noise", 2 * du["noise"])]
K.txt(fig, p2.xl, p2.yc, "Cost drop (%) per 1 % looser spec", size=12.5, color=K.MUTED)
ax = K.inset(fig, p2.xl + 0.105, 0.30, p2.xr - 0.03, p2.yc - 0.04)
ys = list(range(len(items)))[::-1]
for yy, (lab, v) in zip(ys, items):
    v = max(v, 0.0)
    ax.barh(yy, v, height=0.62, color=K.GD if v > 1e-3 else K.REFC)
    ax.text(v + 0.05, yy, "%.2f" % v if v > 1e-3 else "0", va="center", fontsize=13,
            color=K.INK, weight="bold" if v > 1e-3 else "normal")
ax.set_yticks(ys)
ax.set_yticklabels([i[0] for i in items], fontsize=13)
ax.set_xlim(0, 2.7)
ax.set_xticks([0, 1, 2])
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0)
K.bottom_takeaway(fig, p2, "Offset sets the cost. Delay and\nnoise have room to spare.", h=0.12, size=13.5)

# ---- 3: the continuous optimum
K.section(fig, p3.xl, p3.yc + 0.01, "GP solution")
y = K.table(fig, p3.xl, p3.xr, p3.yc - 0.025, [
    ["gm/Id  pair · load · bias", ("%.1f · %.1f · %.1f S/A" % (B["g_in"], B["g_ld"], B["g_b"]), {"weight": "bold"})],
    ["$I_b$ · $I_{st}$", ("%.2f · %.2f µA" % (B["I_b"] * 1e6, B["I_st"] * 1e6), {"weight": "bold"})],
    ["W  pair · tail · starve", ("%.1f · %.1f · %.1f µm" % (B["W_in"] * 1e6, B["W_tail"] * 1e6, B["W_st"] * 1e6), {"weight": "bold"})],
    ["W  load", ("%.2f µm" % (B["W_ld"] * 1e6), {"weight": "bold"})],
    ["L  pair · load · bias", ("%.2f · %.2f · %.2f µm" % tuple(L), {"weight": "bold"})],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.052, size=13)
K.section(fig, p3.xl, y - 0.03, "Model check")
y = K.table(fig, p3.xl, p3.xr, y - 0.06, [
    ["Delay", ("%.1f ns" % B["delay_ns"], {"weight": "bold"})],
    ["Fall time", ("%.1f ns (at limit)" % B["fall_ns"], {"weight": "bold"})],
    ["Power · area", ("%.1f µW · %.1f µm²" % (B["power_uW"], B["area_um2"]), {"weight": "bold"})],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.048, size=13)
K.bottom_takeaway(fig, p3, "The bias mirror moves to strong\ninversion: the same current\nfrom much smaller devices.",
                  h=0.15, size=13.5)
K.footnote(fig, "[1] https://www.cvxpy.org")
K.save(fig, "comparator_gp_s3_solve")
