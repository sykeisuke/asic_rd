"""fig11_explain -- why the optimum is where it is (comparator_gp/step9_explain.py, data/explain.json;
runs/comparator-gp/20261117T213457Z). Left: sensitivity of J to each active limit, d ln J / d ln(bound)
per 1 % (CVXPY dual; sigma's bound is on sigma^2, so x2) with the finite-difference check (2 % relaxed).
Middle: J against one limit, the others kept. Right: what-if re-solves and the offset split."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FS, FS_S, FS_T, GREEN, GREY, INK, LIGHT, ORANGE, PURPLE, RED, save_fig  # noqa: E402

X = json.load(open(os.path.join("data", "explain.json")))
b = X["base"]
dual, fd, active = b["dual"], X["fd"], b["active"]
SQ = {"sigma", "noise"}            # bounds on the square
LAWS = {"W_pair", "W_load", "W_tail", "W_starve", "W_pair_band", "W_load_band", "W_tail_band", "W_starve_band"}
lim = [k for k in active if k not in LAWS]
law = [k for k in active if k in LAWS]
NAME = {"sigma": r"$\sigma(V_{os})$ ≤ 2.0 LSB", "fall": "fall ≤ 6 ns", "headroom_1p77x_3v0": "headroom, 1.77x / 3.0 V",
        "W_load_min": "$W_{ld}$ ≥ 0.5 µm", "W_pair": "W law, pair", "W_load_band": "W law band, load",
        "W_tail": "W law, tail", "W_starve": "W law, starve"}
assert set(lim) == {"sigma", "fall", "headroom_1p77x_3v0", "W_load_min"}, lim

fig = plt.figure(figsize=(17, 7.2))
ax = fig.add_axes([0.13, 0.17, 0.20, 0.73])
items = sorted(lim, key=lambda k: -dual[k] * (2 if k in SQ else 1)) + sorted(law, key=lambda k: -dual[k])
for i, k in enumerate(items):
    y = len(items) - 1 - i
    d = dual[k] * (2 if k in SQ else 1)
    col = RED if k in lim else LIGHT
    ax.barh(y, d, height=0.6, color=col, alpha=0.85)
    if k in fd:
        ax.plot(fd[k], y, "D", color=INK, ms=6)
    ax.text(d + 0.04, y, "%.2f" % d, va="center", fontsize=FS_T)
    ax.text(-0.04, y, NAME.get(k, k), ha="right", va="center", fontsize=FS_T + 0.5, color=INK if k in lim else GREY)
inactive = [k for k in ("delay", "noise", "gain", "headroom", "dead_zone")]
ax.set_yticks([])
ax.set_xlim(0, 2.7)
ax.set_xlabel("% of J saved per 1 % relaxed", fontsize=FS_S)
ax.tick_params(labelsize=FS_T)
ax.spines[["left", "top", "right"]].set_visible(False)
ax.plot([], [], "D", color=INK, label="finite difference")
ax.legend(fontsize=FS_T, frameon=False, loc="lower right")
ax.set_title("active limits at the optimum", fontsize=FS_S)
fig.text(0.01, 0.005, "inactive (sensitivity 0), LHS / RHS: delay %.2f, noise² %.3f, gain %.3f, 1x headroom %.2f, dead zone %.2f"
        % tuple(b["ratio"][k] for k in inactive), fontsize=FS_T, color=GREY, va="bottom")

# ---- J against one limit
ax2 = fig.add_axes([0.42, 0.17, 0.25, 0.73])
J0 = b["objective"]
KEPT = {"delay": 12.5, "fall": 6.0, "sigma": 2.0}
for key, col, lab in (("delay", BLUE, "delay limit (12.5 ns)"), ("fall", GREEN, "fall limit (6 ns)"),
                      ("sigma", PURPLE, "σ limit (2.0 LSB)")):
    pts = [(p["limit"] / KEPT[key], p["objective"] / J0) for p in X["sweeps"][key] if p.get("objective")]
    ax2.plot([p[0] for p in pts], [p[1] for p in pts], "o-", color=col, ms=5, lw=1.8, label=lab)
ax2.plot(1, 1, "o", color=RED, ms=11, mfc="none", mew=2)
ax2.axhline(1.0, color=GREY, lw=0.8, ls=":")
ax2.axvline(1.0, color=GREY, lw=0.8, ls=":")
inf = [c for c in X["cases"] if c["status"] == "infeasible"]
ax2.text(0.76, 1.42, "σ ≤ 1.5 LSB: infeasible", color=PURPLE, fontsize=FS_T, ha="left")
ax2.set_xlabel("limit / kept limit", fontsize=FS_S)
ax2.set_ylabel("J / J at the kept problem", fontsize=FS_S)
ax2.tick_params(labelsize=FS_T)
ax2.legend(fontsize=FS_T, frameon=False, loc="upper right")
ax2.set_title("re-solve with one limit moved", fontsize=FS_S)

# ---- what-if table
tx = fig.add_axes([0.70, 0.08, 0.30, 0.86])
tx.axis("off")
cases = {c["tag"]: c for c in X["cases"]}
SHOW = [("delay_15", "delay ≤ 15 ns"), ("delay_10", "delay ≤ 10 ns"), ("fall_off", "fall gate removed"),
        ("sigma_2p5", "σ ≤ 2.5 LSB"), ("sigma_off", "σ gate removed"), ("hr_off", "1.77x headroom removed"),
        ("noise_0p17", "noise ≤ 0.17 mV"), ("wld_0p3", "load finger 0.3 µm")]
xs = (0.0, 0.40, 0.56, 0.72, 0.87)
y = 0.98
for x, h in zip(xs, ("what-if", "ΔJ", "$I_b$ µA", "$I_{st}$ µA", "delay ns")):
    tx.text(x, y, h, fontsize=FS_T, color=GREY, va="top")
y -= 0.065
tx.text(xs[0], y, "kept problem", fontsize=FS_T, va="top", color=RED)
tx.text(xs[1], y, "J = %.4f" % J0, fontsize=FS_T, va="top", color=RED)
tx.text(xs[2] + 0.04, y, "%.2f" % (b["I_b"] * 1e6), fontsize=FS_T, va="top", color=RED)
tx.text(xs[3] + 0.04, y, "%.2f" % (b["I_st"] * 1e6), fontsize=FS_T, va="top", color=RED)
tx.text(xs[4], y, "%.2f" % b["delay_ns"], fontsize=FS_T, va="top", color=RED)
for tag, lab in SHOW:
    c = cases[tag]
    y -= 0.058
    tx.text(xs[0], y, lab, fontsize=FS_T, va="top")
    tx.text(xs[1], y, "%+.1f %%" % ((c["objective"] / J0 - 1) * 100), fontsize=FS_T, va="top")
    tx.text(xs[2] + 0.04, y, "%.2f" % (c["I_b"] * 1e6), fontsize=FS_T, va="top")
    tx.text(xs[3] + 0.04, y, "%.2f" % (c["I_st"] * 1e6), fontsize=FS_T, va="top")
    tx.text(xs[4], y, "%.2f" % c["delay_ns"], fontsize=FS_T, va="top")
y -= 0.11
sp = X["sigma_split"]
tx.text(0.0, y, "σ² at the optimum: load $V_T$ %.0f %%, pair $V_T$ %.0f %%, β %.0f %%"
        % (sp["load_vth"] * 100, sp["pair_vth"] * 100, (sp["pair_beta"] + sp["load_beta"]) * 100), fontsize=FS_T,
        va="top")
y -= 0.06
tx.text(0.0, y, "delay chain in the model (ns): τ %.2f, $u_{st}$ %.2f, $f_{in}$ %.2f, $f_{out}$ %.2f (before coefficients)"
        % (b["tau_ns"], b["u_st_ns"], b["f_in_ns"], b["f_out_ns"]), fontsize=FS_T - 0.5, va="top", color=GREY)
y -= 0.06
f3 = X["f003_ratio"]
tx.text(0.0, y, "f003 in the same model, LHS / RHS: σ² %.3f, fall %.3f, 1.77x headroom %.3f, delay %.3f"
        % (f3["sigma"], f3["fall"], f3["headroom_1p77x_3v0"], f3["delay"]), fontsize=FS_T - 0.5, va="top", color=GREY)
save_fig(fig, "comparator_gp_11_explain")
