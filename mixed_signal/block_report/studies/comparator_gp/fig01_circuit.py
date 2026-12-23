"""fig01_circuit -- the circuit the GP sized: the old 10-device comparator f003 (PMOS 5T OTA ->
starved inverter -> output inverter; netlist data/design.json <- comparator_gp/data/netlist.json),
with the bench bias diode XREFP (grey, not in the subckt). Device classes coloured as the GP groups
them; currents = the GP pick in ngspice at the trip (runs/comparator-gp/20261117T000531Z).
Right: the GP variables per class (comparator_gp/generated/gp_comparator.py)."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from parts import DOT, PIN, T, W, finish, gate_xy, new, nfet, pfet  # noqa: E402
from style import BLUE, FS, FS_S, GREEN, GREY, INK, PURPLE, save_fig, sd_config  # noqa: E402

D = json.load(open(os.path.join("data", "design.json")))
op = D["spice"]["op"]
devs = {d["name"]: d for d in D["devices"]}
assert devs["XINP"]["d"] == "left" and devs["XINN"]["d"] == "outa" and devs["XBUF2"]["s"] == "bst"
assert len(devs) == 10
ua = lambda k: "%.1f µA" % (op[k] * 1e6)
C_PAIR, C_LD, C_B = BLUE, GREEN, PURPLE

sd_config()
fig = plt.figure(figsize=(16.5, 6.6))
ax = fig.add_axes([0.0, 0.0, 0.60, 1.0])
d = new(ax)

YV, YS = 0.0, -8.4
XREF, XP, XN, XT = -5.6, 0.0, 4.0, 2.0
XSI, XI3 = 9.4, 13.0
YPAIR, YLOAD, YOUT = -2.2, -6.1, -4.75
NET = GREY

W(d, (-7.4, YV), (XI3 + 0.4, YV))
W(d, (-7.4, YS), (XI3 + 0.4, YS))
T(d, (-7.55, YV), "$V_{DD}$", ha="right", size=FS_S)
T(d, (-7.55, YS), "$V_{SS}$", ha="right", size=FS_S)

# bench reference diode XREFP (not part of the sized subckt)
pfet(d, XREF, YV, gate="R", color=GREY)
g = gate_xy(XREF, YV, "R")
W(d, (XREF, YV - 1.5), (XREF, -2.4), (g[0], -2.4), g, color=GREY)
DOT(d, g, GREY)
DOT(d, (XREF, -2.4), GREY)
W(d, (XREF, -2.4), (XREF, -3.4), color=GREY, arrow="end")
T(d, (XREF, -3.6), "$I_{REF}$ = " + ua("i_xrefp"), color=GREY, va="top", size=FS_S)
T(d, (XREF - 0.3, -0.75), "XREFP", color=GREY, ha="right", size=FS_S)
W(d, g, gate_xy(XT, YV, "L"), color=C_B)
T(d, (-2.0, -0.45), "pbias", size=FS_S, color=C_B)

# tail and pair
pfet(d, XT, YV, gate="L", color=C_B)
T(d, (XT + 0.3, -0.75), ua("i_xtail"), size=FS_S, ha="left", color=C_B)
W(d, (XT, YV - 1.5), (XT, YPAIR))
W(d, (XP, YPAIR), (XN, YPAIR))
DOT(d, (XT, YPAIR))
T(d, (XT + 0.15, YPAIR + 0.3), "tail", size=FS_S, color=NET, ha="left", va="bottom")
pfet(d, XP, YPAIR, gate="L", color=C_PAIR)
pfet(d, XN, YPAIR, gate="R", color=C_PAIR)
T(d, (XP + 0.3, -3.0), ua("i_xinp"), size=FS_S, ha="left", color=C_PAIR)
gp = gate_xy(XP, YPAIR, "L")
W(d, gp, (gp[0] - 0.9, gp[1]), color=C_PAIR)
PIN(d, (gp[0] - 1.0, gp[1]), C_PAIR)
T(d, (gp[0] - 1.25, gp[1] + 0.05), "inp", color=C_PAIR, ha="right")
gn = gate_xy(XN, YPAIR, "R")
W(d, gn, (gn[0] + 0.9, gn[1]), color=C_PAIR)
PIN(d, (gn[0] + 1.0, gn[1]), C_PAIR)
T(d, (gn[0] + 1.0, gn[1] + 0.4), "inn", color=C_PAIR, va="bottom")

# NMOS mirror load
W(d, (XP, YPAIR - 1.5), (XP, YLOAD))
W(d, (XN, YPAIR - 1.5), (XN, YLOAD))
nfet(d, XP, YLOAD, gate="R", color=C_LD)
nfet(d, XN, YLOAD, gate="L", color=C_LD)
gl, gm = gate_xy(XP, YLOAD, "R"), gate_xy(XN, YLOAD, "L")
W(d, gl, gm, color=C_LD)
W(d, (XT, gl[1]), (XT, -5.35), (XP, -5.35), color=C_LD)
DOT(d, (XT, gl[1]), C_LD)
DOT(d, (XP, -5.35))
T(d, (XP - 0.2, -5.0), "left", size=FS_S, color=NET, ha="right")
T(d, (XN + 0.3, -6.85), ua("i_xloadm"), size=FS_S, ha="left", color=C_LD)
W(d, (XP, YLOAD - 1.5), (XP, YS))
W(d, (XN, YLOAD - 1.5), (XN, YS))

# starved inverter: XBST (bias class) feeds XBUF2 / XBUF1 (load class by convention)
W(d, (XN, YOUT), (XSI - 1.37, YOUT))
DOT(d, (XN, YOUT))
T(d, (XN + 1.6, YOUT + 0.15), "outa", size=FS_S, color=NET, va="bottom")
pfet(d, XSI, YV, gate="L", color=C_B)
gb = gate_xy(XSI, YV, "L")
W(d, gb, (gb[0] - 0.6, gb[1]), color=C_B)
T(d, (gb[0] - 0.85, gb[1]), "pbias", size=FS_S, color=C_B, ha="right")
W(d, (XSI, YV - 1.5), (XSI, -2.2))
T(d, (XSI + 0.15, -1.75), "bst", size=FS_S, color=NET, ha="left")
pfet(d, XSI, -2.2, gate="L", color=C_LD)
nfet(d, XSI, YLOAD, gate="L", color=C_LD)
g2, g1 = gate_xy(XSI, -2.2, "L"), gate_xy(XSI, YLOAD, "L")
W(d, g2, g1, color=C_LD)
DOT(d, (g2[0], YOUT), C_LD)
W(d, (XSI, -3.7), (XSI, YLOAD), color=C_LD)
W(d, (XSI, YLOAD - 1.5), (XSI, YS))
T(d, (XSI + 0.3, -0.75), ua("i_xbst"), size=FS_S, ha="left", color=C_B)

# output inverter
W(d, (XSI, YOUT), (XI3 - 1.37, YOUT))
DOT(d, (XSI, YOUT), C_LD)
T(d, (XSI + 1.0, YOUT + 0.15), "outb", size=FS_S, color=NET, va="bottom")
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
T(d, (XI3 + 1.3, YOUT - 0.45), "dout", color=C_LD, va="top")

# device names (small, grey)
for (x, y, s, ha) in ((XT + 0.3, -1.25, "XTAIL", "left"), (XP + 0.3, -3.5, "XINP", "left"),
                      (XN - 0.3, -3.0, "XINN", "right"), (XP - 0.3, -7.0, "XLOADD", "right"),
                      (XN - 0.3, -7.6, "XLOADM", "right"), (XSI + 0.3, -1.25, "XBST", "left"),
                      (XSI + 0.3, -3.05, "XBUF2", "left"), (XSI + 0.3, -6.85, "XBUF1", "left"),
                      (XI3 + 0.3, -3.05, "XBUF4", "left"), (XI3 + 0.3, -6.85, "XBUF3", "left")):
    T(d, (x, y), s, size=FS_S - 1.5, color=GREY, ha=ha)
for x, s in ((XT, "PMOS 5T OTA"), (XSI, "starved inverter"), (XI3, "output inverter")):
    T(d, (x, YS - 0.4), s, size=FS, color=INK, va="top")
finish(ax, d)

# ---- the GP variables per device class
tx = fig.add_axes([0.62, 0.06, 0.37, 0.88])
tx.axis("off")
gn_, fn_ = D["gp_net"], D["f003_net"]
fing = lambda n, k: "%d × %g µm, L %.2f" % (n[k]["nf"], n[k]["W_um"] / n[k]["nf"], n[k]["L_um"])
ROWS = [
    (C_PAIR, "pair", "XINP, XINN", "$g_{in},\\ W_{in},\\ L_{in}$", "XINP"),
    (C_LD, "load + inverters", "XLOADD/M, XBUF1-4", "$g_{ld},\\ W_{ld},\\ L_{ld}$", "XLOADD"),
    (C_B, "bias mirror", "XREFP, XTAIL, XBST", "$g_{b},\\ W_{tail},\\ W_{st},\\ L_b$", "XTAIL"),
]
y = 0.97
tx.text(0.0, y, "class", fontsize=FS_S, color=GREY, va="top")
tx.text(0.36, y, "GP variables", fontsize=FS_S, color=GREY, va="top")
tx.text(0.70, y, "f003 → GP", fontsize=FS_S, color=GREY, va="top")
y -= 0.09
for col, name, devl, var, key in ROWS:
    tx.text(0.0, y, name, fontsize=FS, color=col, va="top")
    tx.text(0.0, y - 0.065, devl, fontsize=FS_S - 1, color=GREY, va="top")
    tx.text(0.36, y, var, fontsize=FS, color=col, va="top")
    if key == "XTAIL":
        tx.text(0.70, y, "XTAIL %d → %d fingers" % (fn_["XTAIL"]["nf"], gn_["XTAIL"]["nf"]), fontsize=FS_S, va="top")
        tx.text(0.70, y - 0.065, "XBST %d → %d fingers" % (fn_["XBST"]["nf"], gn_["XBST"]["nf"]), fontsize=FS_S, va="top")
    else:
        a, b = fn_[key], gn_[key]
        tx.text(0.70, y, "%d × %g µm" % (a["nf"], a["W_um"] / a["nf"]), fontsize=FS_S, va="top")
        tx.text(0.70, y - 0.065, "L %.2f → %.2f µm" % (a["L_um"], b["L_um"]), fontsize=FS_S, va="top")
    y -= 0.19
tx.text(0.0, y, "currents", fontsize=FS, va="top")
tx.text(0.36, y, "$I_b$ (one branch, $I_{tail} = 2I_b$),  $I_{st}$", fontsize=FS, va="top")
y -= 0.12
tx.text(0.0, y, "9 continuous variables > 0;  $L \\in \\{0.28, 0.30, 0.32, 0.34, 0.36\\}$ µm per class,\n"
        "all $5^3 = 125$ length choices enumerated", fontsize=FS_S, va="top")
y -= 0.16
tx.text(0.0, y, "conventions kept: one finger width per flavour (P 1 µm, N 0.5 µm),\n"
        "XBUF1/3 = load, XBUF2/4 = 2 × load, pair matched", fontsize=FS_S, va="top", color=GREY)
save_fig(fig, "comparator_gp_01_circuit")
