"""fig08_pareto -- result. Left: power x area. Lines: the GP's own front (continuous widths, GP model;
area weight swept 0.1..10 at the five best length sets of the last step-4 pass, data/gp_pareto.csv).
Points: the kept continuous optimum (loop 3, GP model), the whole-finger GP pick and f003 (both in the
sizer's table model), and the earlier random-search front at sigma <= 2 LSB that f003 was picked from
(data/old_front_s2.csv, table model). Right: the sizes, f003 vs GP, with ngspice currents and gm/Id at
the trip (data/design.json). Record: runs/comparator-gp/20261117T000531Z."""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FS, FS_S, FS_T, GREY, INK, LIGHT, ORANGE, RED, save_fig  # noqa: E402

D = json.load(open(os.path.join("data", "design.json")))
P = list(csv.DictReader(open(os.path.join("data", "gp_pareto.csv"))))
old = list(csv.DictReader(open(os.path.join("data", "old_front_s2.csv")))) \
    if os.path.exists(os.path.join("data", "old_front_s2.csv")) else []
opt, tab, f3m = D["gp_opt"], D["table"], D["f003_model"]
f003_P, f003_A = f3m["power"] * 1e6, f3m["area"]
gp_P, gp_A = tab["power"] * 1e6, tab["area"]
gn_st = D["gp_net"]["XBST"]["nf"]

fig = plt.figure(figsize=(16.5, 7.0))
ax = fig.add_axes([0.06, 0.12, 0.42, 0.80])
sets = {}
for r in P:
    sets.setdefault((r["l_in"], r["l_ld"], r["l_b"]), []).append(r)
kept_L = ("%.2f" % opt["l_in"]).rstrip("0"), ("%.2f" % opt["l_ld"]).rstrip("0"), ("%.2f" % opt["l_b"]).rstrip("0")
for k, rows in sets.items():
    rows = sorted(rows, key=lambda r: float(r["w_area"]))
    xs = [float(r["area_um2"]) for r in rows]
    ys = [float(r["power_uw"]) for r in rows]
    is_k = tuple(x.rstrip("0") for x in k) == kept_L
    ax.plot(xs, ys, "-", color=BLUE if is_k else LIGHT, lw=2.0 if is_k else 1.4, zorder=2 if is_k else 1,
            label=("GP front, GP model, L %s / %s / %s µm" % k) if is_k else None)
ax.plot([], [], "-", color=LIGHT, lw=1.4, label="GP front, other length sets")
if old:
    xo = [float(r["area_um2"]) for r in old]
    yo = [float(r["power_uw"]) for r in old]
    ax.plot(xo, yo, "D", color=GREY, mfc="white", ms=7, label="earlier random-search front, σ ≤ 2 LSB (table)")
    n_off = sum(x > 75 for x in xo)
    if n_off:
        ax.text(74.5, min(y for x, y in zip(xo, yo) if x > 75), "%d more at %.0f µm² →" % (n_off, max(xo)),
                ha="right", va="center", fontsize=FS_T, color=GREY)
ax.plot(opt["area"], opt["power"] * 1e6, "o", color=BLUE, mfc="white", ms=10, mew=2,
        label="GP optimum, continuous (GP model)")
ax.plot(gp_A, gp_P, "o", color=BLUE, ms=11, label="GP pick, whole fingers (table)")
ax.plot(f003_A, f003_P, "s", color=ORANGE, ms=11, label="f003, drawn (table)")
ax.annotate("", xy=(gp_A + 0.4, gp_P + 0.5), xytext=(f003_A - 0.5, f003_P - 0.4),
            arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.6))
ax.text((gp_A + f003_A) / 2 + 1.2, (gp_P + f003_P) / 2 - 1.0,
        "−%.0f %% power\n−%.0f %% area" % ((1 - gp_P / f003_P) * 100, (1 - gp_A / f003_A) * 100),
        color=RED, fontsize=FS_S, ha="left", va="top")
ax.annotate("", xy=(gp_A, gp_P - 0.6), xytext=(opt["area"], opt["power"] * 1e6 + 0.6),
            arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.0, ls="--"))
ax.text(opt["area"] + 1.6, (gp_P + opt["power"] * 1e6) / 2, "rounding: XBST %.2f µm → %d fingers"
        % (opt["W_st"] * 1e6, gn_st), fontsize=FS_T, color=GREY, ha="left", va="center")
ax.text(74.5, 63.0, "lines: last step-4 pass (loop-4 delay / fall coefficients);\n"
        "the kept optimum is loop 3's, so it sits off them", fontsize=FS_T, color=GREY, ha="right", va="bottom")
ax.set_xlim(25, 75)
ax.set_ylim(62, 112)
ax.set_xlabel("footprint (µm²), sizer metric", fontsize=FS_S)
ax.set_ylabel("power (µW), worst static state, sizer metric", fontsize=FS_S)
ax.tick_params(labelsize=FS_T)
ax.legend(fontsize=FS_T, frameon=False, loc="upper right")

# ---- sizes
tx = fig.add_axes([0.53, 0.06, 0.46, 0.88])
tx.axis("off")
gn, fn, op, op3 = D["gp_net"], D["f003_net"], D["spice"]["op"], D["f003_spice"]["op"]
fing = lambda n: "%d × %g, L %.2f" % (n["nf"], n["W_um"] / n["nf"], n["L_um"])
ROWS = [("XINP / XINN", "XINP", "xinp"), ("XLOADD / XLOADM", "XLOADD", "xloadm"), ("XTAIL", "XTAIL", "xtail"),
        ("XBST", "XBST", "xbst"), ("XBUF1 / XBUF3", "XBUF1", None), ("XBUF2 / XBUF4", "XBUF2", None)]
xs = (0.0, 0.25, 0.50, 0.76, 0.90)
y = 0.97
for x, h in zip(xs, ("device", "f003 (µm)", "GP (µm)", "$I_D$ (µA)", "gm/Id")):
    tx.text(x, y, h, fontsize=FS_S, color=GREY, va="top")
tx.text(0.76, y - 0.05, "f003 / GP, ngspice at the trip", fontsize=FS_T - 1, color=GREY, va="top")
y -= 0.12
for lab, k, o in ROWS:
    changed = (gn[k]["nf"], gn[k]["L_um"]) != (fn[k]["nf"], fn[k]["L_um"])
    tx.text(xs[0], y, lab, fontsize=FS_S, va="top")
    tx.text(xs[1], y, fing(fn[k]), fontsize=FS_S, va="top")
    tx.text(xs[2], y, fing(gn[k]), fontsize=FS_S, va="top", color=RED if changed else INK)
    if o:
        tx.text(xs[3], y, "%.1f / %.1f" % (op3["i_" + o] * 1e6, op["i_" + o] * 1e6), fontsize=FS_S, va="top")
        tx.text(xs[4], y, "%.1f / %.1f" % (op3["gmid_" + o], op["gmid_" + o]), fontsize=FS_S, va="top",
                color=RED if abs(op3["gmid_" + o] - op["gmid_" + o]) > 1 else INK)
    y -= 0.085
tx.text(xs[0], y, "$I_{REF}$, bench (XREFP)", fontsize=FS_S, va="top")
tx.text(xs[1], y, "%.3f µA" % (op3["i_xrefp"] * 1e6), fontsize=FS_S, va="top")
tx.text(xs[2], y, "%.3f µA" % (op["i_xrefp"] * 1e6), fontsize=FS_S, va="top", color=RED)
tx.text(xs[4], y, "%.1f / %.1f" % (op3["gmid_xrefp"], op["gmid_xrefp"]), fontsize=FS_S, va="top", color=RED)
y -= 0.12
tx.text(0.0, y, "continuous GP optimum (before rounding, GP model):", fontsize=FS_S, va="top", color=GREY)
y -= 0.06
tx.text(0.0, y, "$g_{in}$ = %.2f,  $g_{ld}$ = %.2f,  $g_b$ = %.2f S/A;   $I_b$ = %.2f µA,  $I_{st}$ = %.2f µA"
        % (opt["g_in"], opt["g_ld"], opt["g_b"], opt["I_b"] * 1e6, opt["I_st"] * 1e6), fontsize=FS_S, va="top")
y -= 0.06
tx.text(0.0, y, "$W_{in}$ = %.2f,  $W_{ld}$ = %.2f,  $W_{tail}$ = %.2f,  $W_{st}$ = %.2f µm;   J = %.4f"
        % (opt["W_in"] * 1e6, opt["W_ld"] * 1e6, opt["W_tail"] * 1e6, opt["W_st"] * 1e6, opt["objective"]),
        fontsize=FS_S, va="top")
y -= 0.08
tx.text(0.0, y, "red: changed by the GP", fontsize=FS_T, va="top", color=RED)
save_fig(fig, "comparator_gp_08_pareto")
