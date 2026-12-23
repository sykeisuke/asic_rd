"""fig_s4_result -- slide 4: whole-finger sizes, reference vs GP; transistor footprint per device
group (A = sum W (L + 0.52 um) + 0.36 um * w_f, the objective's area); power and area.
Data: data/design.json (f003_net = reference, gp_net, f003_model / table power and area,
f003_spice / spice operating points)."""
import json
import os

import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

D = json.load(open(os.path.join("data", "design.json")))
RN, GN = D["f003_net"], D["gp_net"]
P_REF, A_REF = D["f003_model"]["power"] * 1e6, D["f003_model"]["area"]
P_GP, A_GP = D["table"]["power"] * 1e6, D["table"]["area"]
op_r, op_g = D["f003_spice"]["op"], D["spice"]["op"]


def fp(n):
    wf = n["W_um"] / n["nf"]
    return n["W_um"] * (n["L_um"] + 0.52) + 0.36 * wf


GROUPS = [("Input pair", ("XINP", "XINN"), K.PAIR), ("Mirror load", ("XLOADD", "XLOADM"), K.LOAD),
          ("Tail", ("XTAIL",), K.BIAS), ("Starve", ("XBST",), "#B48CC8"),
          ("Inverters", ("XBUF1", "XBUF2", "XBUF3", "XBUF4"), "#8FB9A0")]
area = {k: [sum(fp(net[d]) for d in devs) for _, devs, _ in GROUPS] for k, net in (("ref", RN), ("gp", GN))}
assert abs(sum(area["ref"]) - A_REF) < 0.01 and abs(sum(area["gp"]) - A_GP) < 0.01


def size(n):
    return "%d × %g µm, L %.2f" % (n["nf"], n["W_um"] / n["nf"], n["L_um"])


fig = K.slide("Result: 10 % less power, 20 % less area")
p1 = K.panel(fig, 0.025, 0.460, 1, "Sizes, whole fingers")
p2 = K.panel(fig, 0.475, 0.745, 2, "Where the area goes")
p3 = K.panel(fig, 0.760, 0.975, 3, "Power and area")
K.arrow(fig, 0.4675)
K.arrow(fig, 0.7525)

# ---- 1: sizes
CH = {"color": K.RED, "weight": "bold"}
rows = []
for lab, key in (("Input pair", "XINP"), ("Mirror load", "XLOADD"), ("Tail", "XTAIL"), ("Starve", "XBST"),
                 ("Inverters", None)):
    if key is None:
        r = g = "N 1 × 0.5, P 1 × 1"
        assert (RN["XBUF1"], RN["XBUF2"]) == (GN["XBUF1"], GN["XBUF2"])
    else:
        r, g = size(RN[key]), size(GN[key])
    rows.append([lab, (r, {"color": K.MUTED}), (g, CH if g != r else {})])
rows.append(["Bias current $I_{REF}$", ("%.2f µA" % (op_r["i_xrefp"] * 1e6), {"color": K.MUTED}),
             ("%.2f µA" % (op_g["i_xrefp"] * 1e6), CH)])
rows.append(["Bias mirror gm/Id", ("%.1f S/A" % op_r["gmid_xtail"], {"color": K.MUTED}),
             ("%.1f S/A" % op_g["gmid_xtail"], CH)])
y = K.table(fig, p1.xl, p1.xr, p1.yc, rows, cols=[(0.0, "left"), (0.63, "right"), (1.0, "right")],
            header=["", "REFERENCE", "GP"], dy=0.06, size=13)
K.txt(fig, p1.xl, y - 0.025, "Red: changed by the optimizer. gm/Id of the tail, from SPICE.", size=12,
      color=K.MUTED)
K.bottom_takeaway(fig, p1, "Same circuit and load. Pair L 0.32 → 0.30 µm;\n"
                  "bias: 11 → 5 tail and 5 → 2 starve fingers.", h=0.11, size=13.5)

# ---- 2: footprint stacked bars
ax = K.inset(fig, p2.xl + 0.06, 0.36, p2.xr - 0.01, p2.yc - 0.02)
for yy, key, lab in ((1, "ref", "Reference"), (0, "gp", "GP")):
    x0 = 0.0
    for (name, _, col), a in zip(GROUPS, area[key]):
        ax.barh(yy, a, left=x0, height=0.55, color=col, edgecolor="white", lw=1.2)
        if a > 5.0:
            ax.text(x0 + a / 2, yy, "%.1f" % a, ha="center", va="center", color="white", fontsize=12,
                    weight="bold")
        x0 += a
    ax.text(x0 + 0.6, yy, "%.1f µm²" % x0, va="center", fontsize=13, weight="bold")
ax.set_yticks([1, 0])
ax.set_yticklabels(["Reference", "GP"], fontsize=13)
ax.set_xlim(0, 52)
ax.set_ylim(-0.5, 1.5)
ax.set_xticks([])
ax.spines["left"].set_visible(False)
ax.spines["bottom"].set_visible(False)
ax.tick_params(axis="y", length=0)
yl = 0.32
for i, (name, _, col) in enumerate(GROUPS):
    xx = p2.xl + 0.01 + (i % 3) * 0.08
    yy = yl - (i // 3) * 0.035
    fig.add_artist(__import__("matplotlib").patches.Rectangle((xx, yy - 0.009), 0.012, 0.018,
                   transform=fig.transFigure, fc=col, ec="none"))
    K.txt(fig, xx + 0.016, yy, name, size=11.5, va="center")
K.bottom_takeaway(fig, p2, "The tail and starve sources\nshrink to less than half.", h=0.1, size=13.5)

# ---- 3: big numbers
for yy, lab, r, g, unit in ((p3.yc, "POWER", P_REF, P_GP, "µW"), (p3.yc - 0.25, "AREA", A_REF, A_GP, "µm²")):
    K.txt(fig, p3.xl, yy, lab, size=11.5, color="#555555", weight="bold")
    K.txt(fig, p3.xl, yy - 0.045, "%.1f → %.1f %s" % (r, g, unit), size=17, weight="bold")
    K.txt(fig, p3.xl, yy - 0.115, ("%+.0f %%" % ((g / r - 1) * 100)).replace("-", "−"), size=30, weight="bold", color=K.GD)
K.bottom_takeaway(fig, p3, "Specs unchanged;\nsee the SPICE check.", h=0.1, size=13.5)
K.footnote(fig, "Power: worst static state, $V_{DD}(2I_b + I_{st})$. Average over a conversion in SPICE: "
           "%.1f → %.1f µW." % (D["f003_spice"]["p_avg"] * 1e6, D["spice"]["p_avg"] * 1e6))
K.save(fig, "comparator_gp_s4_result")
