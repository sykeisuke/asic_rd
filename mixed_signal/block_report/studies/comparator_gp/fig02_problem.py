"""fig02_problem -- the optimisation problem as the generated CVXPY program states it
(comparator_gp/generated/gp_comparator.py, build()): objective, variables and all 30 constraints,
with the numbers of the kept problem (SPEC and the kept delay / fall coefficients, data/problem.json)."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FS, FS_S, GREEN, GREY, INK, PURPLE, RED, save_fig  # noqa: E402

Pb = json.load(open(os.path.join("data", "problem.json")))
S, cd, cf = Pb["spec"], Pb["cd"], Pb["cf"]
assert Pb["n_constraints"] == 30
assert abs(cd[0] - cd[1]) < 1e-12 and abs(cd[2] - cd[3]) < 1e-12 and abs(cf[0] - cf[1]) < 1e-12
p_ref, a_ref = S["p_ref"] * 1e6, S["a_ref"]
lsb_mv = S["lsb"] * 1e3
hr1 = S["vdd"] - S["vcm"] - S["margin"]
hr2 = S["vdd_min"] / 2 - S["margin"]
fp = 2 * S["sd_end"] - S["sd_shared"]
rg = S["ranges"]

fig = plt.figure(figsize=(16, 9.0))
X0, X1 = 0.01, 0.50


def line(x, y, s, size=FS, color=INK, **kw):
    fig.text(x, y, s, fontsize=size, color=color, va="top", **kw)


# ---------------------------------------------------------------- left: objective and variables
y = 0.98
line(X0, y, "objective (both terms normalised to f003, so f003 scores 2.00)", FS_S, GREY)
y -= 0.05
line(X0, y, r"$\min\ J \;=\; \dfrac{P}{%.2f\ \mu\mathrm{W}} \;+\; \dfrac{A}{%.2f\ \mu\mathrm{m}^2}$" % (p_ref, a_ref),
     FS + 5, BLUE)
y -= 0.10
line(X0, y, r"$P = V_{DD}\,(2 I_b + I_{st})$", FS + 1)
y -= 0.055
line(X0, y, r"$A = \sum_{\mathrm{devices}} \left[\,W\,(L + %.2f\ \mu\mathrm{m}) + %.2f\ \mu\mathrm{m}\cdot w_f\,\right]$"
     % (S["sd_shared"], fp), FS + 1)
y -= 0.075
line(X0, y, "variables", FS_S, GREY)
y -= 0.045
line(X0, y, r"$g_{in},\ g_{ld},\ g_b$", FS + 1, PURPLE)
line(X0 + 0.20, y, "gm/Id of pair, load, bias mirror", FS_S, GREY)
y -= 0.05
line(X0, y, r"$I_b,\ I_{st}$", FS + 1, PURPLE)
line(X0 + 0.20, y, r"branch current ($I_{tail}=2I_b$), starve", FS_S, GREY)
y -= 0.05
line(X0, y, r"$W_{in},\ W_{ld},\ W_{tail},\ W_{st}$", FS + 1, PURPLE)
line(X0 + 0.20, y, "widths", FS_S, GREY)
y -= 0.05
line(X0, y, r"$(L_{in}, L_{ld}, L_b) \in \{0.28, \dots, 0.36\}^3\ \mu\mathrm{m}$", FS + 1, PURPLE)
line(X0 + 0.29, y, "125 GPs", FS_S, GREY)
y -= 0.085
line(X0, y, "device law, gm/Id form  (fits: slide 4)", FS_S, GREY)
y -= 0.045
line(X0, y, r"$g_m = g\,I_D \qquad g_{ds} = \dfrac{g\,I_D}{(g_m/g_{ds})(g)} \qquad C = W\,c(g)$", FS + 1)
y -= 0.08
line(X0, y, r"$\dfrac{W}{I_D} = p(g) = \sum_k c_k\, g^{e_k} \qquad V_{GS} = v(g) = c\,g^{e}$", FS + 1)
y -= 0.10
line(X0, y, "every term is a monomial or a posynomial in the variables", FS_S, GREY)

# ---------------------------------------------------------------- right: the 30 constraints
y = 0.98
line(X1, y, "subject to  (30 constraints)", FS_S, GREY)
y -= 0.05
line(X1, y, "1-8  width law", FS_S, GREEN)
y -= 0.04
line(X1, y, r"$I_D\,p_k(g_k) \;\leq\; W_k \;\leq\; (1+\delta)\,I_D\,\hat p_k(g_k)$", FS + 1)
y -= 0.05
line(X1 + 0.02, y, r"$k \in \{\mathrm{pair}, \mathrm{load}, \mathrm{tail}, \mathrm{starve}\},\ "
     r"I_D = I_b, I_b, 2I_b, I_{st};\ \delta: %g \to %g$" % (Pb["deltas"][0], Pb["deltas"][-1]), FS_S)
y -= 0.06
line(X1, y, "9-16  the specification f003 was sized to", FS_S, GREEN)
SPECL = [
    (r"$%.3f\,(\tau + u_{st}) + %.3f\,(f_{in} + f_{out}) \leq %.1f\ \mathrm{ns}$" % (cd[0], cd[2], S["delay_max"] * 1e9),
     "delay"),
    (r"$%.2f\,(f_{in} + f_{out}) \leq %g\ \mathrm{ns}$" % (cf[0], S["fall_max"] * 1e9), "fall"),
    (r"$v_{th}^2 + v_{fl}^2 \leq (%.1f\ \mathrm{mV})^2$" % (S["noise_max"] * 1e3), "noise"),
    (r"$\sigma_{V_{os}}^2/\alpha^2 \leq (%.1f \times %.3f\ \mathrm{mV})^2$" % (S["sigma_cap_lsb"], lsb_mv), "offset"),
    (r"$4\,V_{DD}\,/\,(A_{ota}A_{st}A_{inv}\,\alpha\,\mathrm{LSB}) \leq 1$", "gain"),
    (r"$(V_{SG,in}(g_{in}) + 2/g_b)\,/\,%.2f\ \mathrm{V} \leq 1$" % hr1, "headroom"),
    (r"$(V_{SG,in}^{hi}(g_{in}) + V_{dsat}^{hi}(g_b))\,/\,%.2f\ \mathrm{V} \leq 1$" % hr2, "1.77x, 3.0 V"),
    (r"$V_{GS,n1}(I_{st}/W_{ld})\,/\,V_{GS,ld}(g_{ld}) \leq 1.05$", "dead zone"),
]
for s, tag in SPECL:
    y -= 0.052
    line(X1, y, s, FS + 1)
    line(0.995, y, tag, FS_S, GREY, ha="right")
y -= 0.07
line(X1, y, "17-30  fit validity and drawable sizes", FS_S, GREEN)
y -= 0.045
line(X1, y, r"$%g \leq g_{in} \leq %g,\ \ %g \leq g_{ld} \leq %g,\ \ %g \leq g_b \leq %g,\ \ %g \leq I_{st}/W_{ld} \leq %g\ \mathrm{A/m}$"
     % (rg["pair"][0], rg["pair"][1], rg["load"][0], rg["load"][1], rg["bias"][0], rg["bias"][1],
        rg["jn1"][0], rg["jn1"][1]), FS_S + 1)
y -= 0.05
line(X1, y, r"$W_{in}, W_{tail}, W_{st} \geq %g\ \mu\mathrm{m},\ \ W_{ld} \geq %g\ \mu\mathrm{m},\ \ W_{in}, W_{tail} \leq 100\ \mu\mathrm{m}$"
     % (S["w_fp"] * 1e6, S["w_fn"] * 1e6), FS_S + 1)
y -= 0.075
line(X1, y, "delay / fall coefficients: model-to-ngspice calibration of the kept loop (slide 6), not physics",
     FS_S - 0.5, RED)
save_fig(fig, "comparator_gp_02_problem")
