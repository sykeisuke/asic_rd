"""fig05_gp_form -- how the circuit problem becomes a GP (comparator_gp/REPORT.md s.4, generated
gp_comparator.py: condense(), the W band, DELTAS). Left: GP standard form, log change of variables,
AM-GM condensation, and the table of transformations. Right: the pair's W/I_D posynomial p(g) and its
monomial condensation p^ at the kept optimum g_in (data/fits_kept.json, data/design.json): the two-sided
width law I_D p <= W <= (1 + delta) I_D p^ only holds near the expansion point, which pins g."""
import json
import os

import numpy as np

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

F = json.load(open(os.path.join("data", "fits_kept.json")))
D = json.load(open(os.path.join("data", "design.json")))
Pb = json.load(open(os.path.join("data", "problem.json")))
g0 = D["gp_opt"]["g_in"]
terms = F["pair"]["winv"]["terms"]

fig = plt.figure(figsize=(16.5, 8.6))


def line(x, y, s, size=FS + 1, color=INK, **kw):
    fig.text(x, y, s, fontsize=size, color=color, va="top", **kw)


y = 0.985
line(0.01, y, "geometric program", FS_S, GREY)
y -= 0.05
line(0.01, y, r"$m(x) = c\,x_1^{a_1}x_2^{a_2}\cdots,\ c>0 \qquad p(x) = \sum_k m_k(x)$")
y -= 0.065
line(0.01, y, r"$\min\ p_0(x)\quad \mathrm{s.t.}\quad p_i(x) \leq 1,\ \ m_j(x) = 1,\ \ x > 0$")
y -= 0.065
line(0.01, y, r"$x = e^{y}:\ \ \ln m = \ln c + a^{T}y\ \mathrm{(linear)},\ \ \ln p = \mathrm{log\!\!-\!\!sum\!\!-\!\!exp}\ \mathrm{(convex)}$")
y -= 0.055
line(0.01, y, "→ convex: global optimum or proof of infeasibility, no start point (CVXPY DGP, prob.is_dgp())",
     FS_S, BLUE)
y -= 0.075
line(0.01, y, "AM-GM condensation (a posynomial in a denominator → its monomial lower bound)", FS_S, GREY)
y -= 0.05
line(0.01, y, r"$\sum_i t_i \;\geq\; \hat p = \prod_i \left(t_i/w_i\right)^{w_i},\qquad "
     r"w_i = t_i/\sum t\ \ \mathrm{at\ the\ last\ solution}$")
y -= 0.08
line(0.01, y, "stricter, so every solution stays feasible; re-condense and re-solve until "
     "ΔJ < 1e-5 (sequential GP)", FS_S, BLUE)

ROWS = [
    ("$W = I_D\\,p(g)$", "equality with a posynomial", "$I_Dp \\leq W \\leq (1+\\delta)I_D\\hat p$", "band δ"),
    ("$\\tau = C_{outa}/g_{out}$", "posynomial in a denominator", "$g_{out} \\to \\hat g_{out}$", "conservative"),
    ("noise band $g_{out}/C_{outa}$", "posynomial in a denominator", "$C_{outa} \\to \\hat C_{outa}$", "conservative"),
    ("Pelgrom $1/(W+0.1\\,\\mu m)$", "posynomial in a denominator", "$W+0.1 \\to$ monomial", "conservative"),
    ("headroom $V_{SG}+V_{dsat} \\leq V$", "a difference", "divide by the constant", "exact"),
    ("gain $\\prod A \\geq A_{min}$", "lower bound on a product", "$\\prod (1/A) \\leq 1/A_{min}$", "exact"),
    ("$u_{st} = T + \\sqrt{2T/k}$", "square root", "posynomial$^{1/2}$ is DGP", "exact"),
    ("$L \\in$ 5 values each", "integer choice", "enumerate 125 GPs", "exact"),
    ("whole fingers", "integer widths", "round, score, ngspice", "checked"),
]
y -= 0.085
for x, h in ((0.01, "relation"), (0.165, "why not GP"), (0.305, "made GP by"), (0.445, "")):
    line(x, y, h, FS_S, GREY)
for rel, why, how, kind in ROWS:
    y -= 0.047
    line(0.01, y, rel, FS_S)
    line(0.165, y, why, FS_S - 0.5, GREY)
    line(0.305, y, how, FS_S)
    line(0.445, y, kind, FS_S - 0.5, GREEN if kind == "exact" else ORANGE)

# ---- right: p(g) and its condensation at g0
ax = fig.add_axes([0.60, 0.13, 0.38, 0.80])
g = np.linspace(7.0, 21.0, 400)
p = sum(c * g ** e for c, e in terms)
w = np.array([c * g0 ** e for c, e in terms])
w = w / w.sum()
ph = np.ones_like(g)
for (c, e), wi in zip(terms, w):
    ph = ph * (c * g ** e / wi) ** wi
ax.plot(g, p, color=BLUE, lw=2.4, label="$p(g)$, pair W/I$_D$ posynomial, L %s µm" % F["L"]["pair"])
ax.plot(g, ph, color=ORANGE, lw=1.8, ls="--", label="$\\hat p(g)$, condensed at $g_{in}$ = %.2f" % g0)
for dl, col in ((Pb["deltas"][0], GREY), (Pb["deltas"][-1], RED)):
    ok = p <= (1 + dl) * ph
    ax.fill_between(g, 0.06, 15, where=ok, color=col, alpha=0.12 if col == GREY else 0.25, lw=0)
    gi = g[ok]
    ax.text(gi.mean(), 0.075 if col == GREY else 0.11,
            "δ = %g: %.1f ≤ g ≤ %.1f" % (dl, gi.min(), gi.max()), color=col, fontsize=FS_T, ha="center",
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
ax.axvline(g0, color=INK, lw=0.8, ls=":")
ax.set_yscale("log")
ax.set_xscale("log")
ax.set_xlim(7, 21)
ax.set_ylim(0.06, 15)
ax.set_xticks([7, 10, 15, 20])
ax.set_xticklabels(["7", "10", "15", "20"])
ax.xaxis.set_minor_formatter(plt.NullFormatter())
ax.set_xlabel("pair gm/Id  $g_{in}$  (S/A)", fontsize=FS)
ax.set_ylabel("µm/µA", fontsize=FS)
ax.tick_params(labelsize=FS_T)
ax.legend(fontsize=FS_T, frameon=False, loc="upper left")
ax.text(7.2, 2.5, "shaded: $p \\leq (1+\\delta)\\hat p$, the g the width law allows", fontsize=FS_T, color=GREY)
save_fig(fig, "comparator_gp_05_gp_form")
