"""fig_s2_model -- slide 2: the circuit, its unknowns, the gm/Id device law and the performance
equations. Schematic from data/design.json (same drawing as fig01_circuit, no currents); fitted
W/I_D posynomials from data/fits_kept.json; fit errors from data/fit_errors.csv."""
import csv
import json
import os

import numpy as np

import style

style.set_block(__file__)
import schemdraw  # noqa: E402

import slide_kit as K  # noqa: E402
from parts import DOT, PIN, T, W, finish, gate_xy, new, nfet, pfet  # noqa: E402

D = json.load(open(os.path.join("data", "design.json")))
F = json.load(open(os.path.join("data", "fits_kept.json")))
ERR = list(csv.DictReader(open(os.path.join("data", "fit_errors.csv"))))
devs = {d["name"]: d for d in D["devices"]}
assert len(devs) == 10 and devs["XINP"]["d"] == "left" and devs["XINN"]["d"] == "outa"
core = [float(r["max_rel_err"]) for r in ERR if r["qty"] in ("winv", "winv_tail", "winv_st", "winv_ref", "gmgds", "vsg", "vgs")]
core_max = max(core) * 100

fig = K.slide("Model the comparator in gm/Id")
p1 = K.panel(fig, 0.025, 0.475, 1, "The circuit and its unknowns")
p2 = K.panel(fig, 0.490, 0.725, 2, "gm/Id device law")
p3 = K.panel(fig, 0.740, 0.975, 3, "Specs as equations")
K.arrow(fig, 0.4825)
K.arrow(fig, 0.7325)

# ---- 1: schematic, device classes coloured
schemdraw.config(fontsize=12, lw=1.4, font="Liberation Sans", color=K.INK, bgcolor="white", unit=2.5)
ax = K.inset(fig, p1.xl - 0.005, 0.385, p1.xr, 0.765)
d = new(ax)
C_PAIR, C_LD, C_B, NET = K.PAIR, K.LOAD, K.BIAS, K.MUTED
YV, YS = 0.0, -8.4
XREF, XP, XN, XT, XSI, XI3 = -5.6, 0.0, 4.0, 2.0, 9.4, 13.0
YPAIR, YLOAD, YOUT = -2.2, -6.1, -4.75
FSS = 11.5
W(d, (-7.4, YV), (XI3 + 0.4, YV))
W(d, (-7.4, YS), (XI3 + 0.4, YS))
T(d, (-7.55, YV), "$V_{DD}$", ha="right", size=FSS)
T(d, (-7.55, YS), "$V_{SS}$", ha="right", size=FSS)
pfet(d, XREF, YV, gate="R", color=C_B)
g = gate_xy(XREF, YV, "R")
W(d, (XREF, YV - 1.5), (XREF, -2.4), (g[0], -2.4), g, color=C_B)
DOT(d, g, C_B)
DOT(d, (XREF, -2.4), C_B)
W(d, (XREF, -2.4), (XREF, -3.4), color=C_B, arrow="end")
T(d, (XREF, -3.6), "$I_{REF}$", color=C_B, va="top", size=FSS)
W(d, g, gate_xy(XT, YV, "L"), color=C_B)
T(d, (-2.0, -0.45), "pbias", size=FSS, color=C_B)
pfet(d, XT, YV, gate="L", color=C_B)
W(d, (XT, YV - 1.5), (XT, YPAIR))
W(d, (XP, YPAIR), (XN, YPAIR))
DOT(d, (XT, YPAIR))
pfet(d, XP, YPAIR, gate="L", color=C_PAIR)
pfet(d, XN, YPAIR, gate="R", color=C_PAIR)
gp = gate_xy(XP, YPAIR, "L")
W(d, gp, (gp[0] - 0.9, gp[1]), color=C_PAIR)
PIN(d, (gp[0] - 1.0, gp[1]), C_PAIR)
T(d, (gp[0] - 1.25, gp[1]), "$V_{DD}/2$", color=C_PAIR, ha="right", size=FSS)
gn = gate_xy(XN, YPAIR, "R")
W(d, gn, (gn[0] + 0.9, gn[1]), color=C_PAIR)
PIN(d, (gn[0] + 1.0, gn[1]), C_PAIR)
T(d, (gn[0] + 1.0, gn[1] + 0.4), "plate", color=C_PAIR, va="bottom", size=FSS)
W(d, (XP, YPAIR - 1.5), (XP, YLOAD))
W(d, (XN, YPAIR - 1.5), (XN, YLOAD))
nfet(d, XP, YLOAD, gate="R", color=C_LD)
nfet(d, XN, YLOAD, gate="L", color=C_LD)
gl, gm = gate_xy(XP, YLOAD, "R"), gate_xy(XN, YLOAD, "L")
W(d, gl, gm, color=C_LD)
W(d, (XT, gl[1]), (XT, -5.35), (XP, -5.35), color=C_LD)
DOT(d, (XT, gl[1]), C_LD)
DOT(d, (XP, -5.35))
W(d, (XP, YLOAD - 1.5), (XP, YS))
W(d, (XN, YLOAD - 1.5), (XN, YS))
W(d, (XN, YOUT), (XSI - 1.37, YOUT))
DOT(d, (XN, YOUT))
pfet(d, XSI, YV, gate="L", color=C_B)
gb = gate_xy(XSI, YV, "L")
W(d, gb, (gb[0] - 0.6, gb[1]), color=C_B)
T(d, (gb[0] - 0.85, gb[1]), "pbias", size=FSS, color=C_B, ha="right")
W(d, (XSI, YV - 1.5), (XSI, -2.2))
pfet(d, XSI, -2.2, gate="L", color=C_LD)
nfet(d, XSI, YLOAD, gate="L", color=C_LD)
g2, g1 = gate_xy(XSI, -2.2, "L"), gate_xy(XSI, YLOAD, "L")
W(d, g2, g1, color=C_LD)
DOT(d, (g2[0], YOUT), C_LD)
W(d, (XSI, -3.7), (XSI, YLOAD), color=C_LD)
W(d, (XSI, YLOAD - 1.5), (XSI, YS))
W(d, (XSI, YOUT), (XI3 - 1.37, YOUT))
DOT(d, (XSI, YOUT), C_LD)
W(d, (XI3, YV), (XI3, -2.2))
pfet(d, XI3, -2.2, gate="L", color=C_LD)
nfet(d, XI3, YLOAD, gate="L", color=C_LD)
g4, g3 = gate_xy(XI3, -2.2, "L"), gate_xy(XI3, YLOAD, "L")
W(d, g4, g3, color=C_LD)
DOT(d, (g4[0], YOUT), C_LD)
W(d, (XI3, -3.7), (XI3, YLOAD), color=C_LD)
W(d, (XI3, YLOAD - 1.5), (XI3, YS))
W(d, (XI3, YOUT), (XI3 + 1.2, YOUT), color=C_LD)
DOT(d, (XI3, YOUT), C_LD)
PIN(d, (XI3 + 1.3, YOUT), C_LD)
T(d, (XI3 + 1.3, YOUT - 0.45), "dout", color=C_LD, va="top", size=FSS)
for (x, y, s, ha) in ((XT + 0.3, -0.75, "tail", "left"), (XSI + 0.3, -0.75, "starve", "left")):
    T(d, (x, y), s, size=FSS, color=C_B, ha=ha)
for x, s in ((XT, "OTA"), (XSI, "starved inv."), (XI3, "inverter")):
    T(d, (x, YS - 0.35), s, size=FSS, color=K.INK, va="top")
finish(ax, d)

y = K.table(fig, p1.xl, p1.xr, 0.355, [
    [("Input pair", {"color": C_PAIR, "weight": "bold"}), ("$g_{in},\\ W_{in},\\ L_{in}$", {"color": C_PAIR, "size": 15})],
    [("Load + inverters", {"color": C_LD, "weight": "bold"}), ("$g_{ld},\\ W_{ld},\\ L_{ld}$", {"color": C_LD, "size": 15})],
    [("Bias mirror", {"color": C_B, "weight": "bold"}), ("$g_{b},\\ W_{tail},\\ W_{st},\\ L_b$", {"color": C_B, "size": 15})],
    [("Currents", {"weight": "bold"}), ("$I_b$ (each OTA side),  $I_{st}$", {"size": 15})],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.047, size=13.5)
K.txt(fig, p1.xl, y - 0.02, "$g = g_m/I_D$: how strongly each device is turned on.\n"
      "Each L is one of 0.28, 0.30 ... 0.36 µm.", size=12.5, color=K.MUTED)

# ---- 2: gm/Id device law + the fitted W/I_D curve
yy = p2.yc
for s in ("$g_m = g\\,I_D$", "$W = I_D\\;p(g)$", "$V_{GS} = c\\,g^{\\,e},\\quad C = W\\,c_x(g)$"):
    K.txt(fig, p2.xl + 0.005, yy, s, size=17)
    yy -= 0.065
K.txt(fig, p2.xl, yy - 0.005, "$W/I_D$ vs $g$, fitted to the PDK table", size=12, color=K.MUTED)
aw = K.inset(fig, p2.xl + 0.045, 0.255, p2.xr - 0.005, yy - 0.04)


def posy(f, gg):
    return sum(c * gg ** e for c, e in f["terms"])


rg = F["ranges"]
for role, col, lab in (("pair", C_PAIR, "pair"), ("load", C_LD, "load")):
    gg = np.linspace(*rg[role], 200)
    aw.plot(gg, posy(F[role]["winv"], gg), color=col, lw=2.2)
    gx = rg[role][1] if role == "pair" else 9.0
    aw.text(gx * (0.97 if role == "pair" else 1.0), posy(F[role]["winv"], gx) * (1.0 if role == "pair" else 0.55), lab,
            color=col, fontsize=12, ha="right" if role == "pair" else "left", va="bottom" if role == "pair" else "top")
aw.set_xscale("log")
aw.set_yscale("log")
aw.set_xticks([4, 7, 10, 15, 20])
aw.set_xticklabels(["4", "7", "10", "15", "20"])
aw.xaxis.set_minor_formatter(__import__("matplotlib").ticker.NullFormatter())
aw.set_xlabel("$g$  (S/A)", fontsize=12)
aw.set_ylabel("µm / µA", fontsize=12)
K.txt(fig, p2.xl, 0.165, "Fits: a monomial $c\\,g^e$ or a sum of\nthem; core fits within %.1f %%." % core_max,
      size=12.5, color=K.GD, italic=True)

# ---- 3: performance equations
rows = [
    ("Power", "$P = V_{DD}\\,(2I_b + I_{st})$"),
    ("Area", "$A = \\sum\\, W\\,(L + 0.52\\,\\mu\\mathrm{m}) + \\ldots$"),
    ("Delay", "$t_d = \\tau_{OTA} + t_{starve} + t_{out}$"),
    ("Offset", "$\\sigma_{os}^2 = \\frac{A_{VT}^2}{W_{in}L_{in}} + \\left(\\frac{g_{ld}}{g_{in}}\\right)^{2}\\frac{A_{VT}^2}{W_{ld}L_{ld}}$"),
    ("Noise", "$\\overline{v_n^2} =$ thermal + flicker"),
]
yy = p3.yc
for lab, eq in rows:
    K.txt(fig, p3.xl, yy, lab.upper(), size=11, color="#555555", weight="bold")
    K.txt(fig, p3.xl, yy - 0.03, eq, size=16 if lab == "Offset" else 15)
    yy -= 0.108 if lab == "Offset" else 0.093
K.bottom_takeaway(fig, p3, "Every term is a monomial\nor posynomial of the\nunknowns: a geometric\nprogram.", h=0.165, size=13.5)
K.save(fig, "comparator_gp_s2_model")
