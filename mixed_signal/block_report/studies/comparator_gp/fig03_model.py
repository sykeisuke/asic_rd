"""fig03_model -- the performance expressions the constraints are built from, as in
comparator_gp/generated/gp_comparator.py build() (constants from SPEC, data/problem.json).
Left: OTA, plate attenuation, delay chain. Right: noise, offset (Pelgrom), what is condensed."""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402

from style import BLUE, FS, FS_S, GREY, INK, ORANGE, save_fig  # noqa: E402

S = json.load(open(os.path.join("data", "problem.json")))["spec"]
mm = S["mm"]
fig = plt.figure(figsize=(16, 8.2))


def line(x, y, s, size=FS + 1, color=INK, **kw):
    fig.text(x, y, s, fontsize=size, color=color, va="top", **kw)


X0, X1 = 0.01, 0.53
y = 0.98
line(X0, y, "OTA and plate", FS_S, GREY)
L = [
    r"$1/A_{ota} = \left(g_{ds}/I_D|_{in} + g_{ds}/I_D|_{ld}\right)/\,g_{in}$",
    r"$g_{out} = I_b\left(g_{ds}/I_D|_{in} + g_{ds}/I_D|_{ld}\right)$",
    r"$C_{outa} = W_{in}c_{dd,in}(g_{in}) + W_{ld}c_{dd,ld}(g_{ld}) + W_{ld}c_{in,inv} + %g\ \mathrm{fF}$" % (S["c_wa"] * 1e15),
    r"$1/\alpha = 1 + \left(W_{in}c_{gg}(g_{in}) + %.2f\ \mathrm{fF}\right)/\,%.2f\ \mathrm{fF}$" % (S["c_top_extra"] * 1e15,
                                                                                         S["c_s"] * 1e15),
]
for s in L:
    y -= 0.068
    line(X0, y, s)
y -= 0.09
line(X0, y, "delay chain  (outa ramps at $A_{ota}\\,\\alpha\\,S$ after the trip, S = %.1f kV/s = 1 LSB / 50 ns)"
     % (S["slope"] / 1e3), FS_S, GREY)
L = [
    (r"$\tau = C_{outa}\,/\,g_{out}$", "OTA lag"),
    (r"$T = C_{outb}V_m/I_{st}, \quad 1/k = (1/A_{ota})(1/\alpha)\,/\,((g_m/I_D)_{n1} S)$", ""),
    (r"$u_{st} = T + \sqrt{2T/k}$", "starved edge"),
    (r"$f_{in} = \dfrac{0.8\,V_{DD}}{A_{inv}}\sqrt{\dfrac{C_{outb}}{2kV_mI_{st}}}, \qquad "
     r"f_{out} = \dfrac{0.8\,V_{DD}\,C_d}{I_{on}}$", "dout swing"),
]
for s, tag in L:
    y -= 0.075 if "dfrac" not in s else 0.08
    line(X0, y, s)
    if tag:
        line(X1 - 0.03, y, tag, FS_S, GREY, ha="right")
y -= 0.13
line(X0, y, r"$C_{outb} = W_{ld}(c_{in,inv}+c_{dd,inv}) + %g\ \mathrm{fF}, \quad C_d = %g\ \mathrm{fF} + W_{ld}c_{out}, "
     r"\quad I_{on} = W_{ld}\,i_{on}$" % (S["c_wb"] * 1e15, S["c_load"] * 1e15), FS_S + 1)

y = 0.98
line(X1, y, "noise at the pins", FS_S, GREY)
y -= 0.07
line(X1, y, r"$v_{th}^2 = 8kT\left[\dfrac{\gamma_{in}}{g_{m,in}} + \left(\dfrac{g_{ld}}{g_{in}}\right)^2"
     r"\dfrac{\gamma_{ld}}{g_{m,ld}}\right]\dfrac{\pi}{2}\,\dfrac{g_{out}}{2\pi C_{outa}}$")
y -= 0.12
line(X1, y, r"$v_{fl}^2 \propto \ln\dfrac{%s}{%s}\left[\dfrac{AWL_{in}(g_{in})}{W_{in}L_{in}} + "
     r"\left(\dfrac{g_{ld}}{g_{in}}\right)^2\dfrac{AWL_{ld}(g_{ld})}{W_{ld}L_{ld}}\right]$"
     % ("1\\,\\mathrm{GHz}" if S["f_hi"] == 1e9 else "f_{hi}", "1\\,\\mathrm{kHz}" if S["f_lo"] == 1e3 else "f_{lo}"))
y -= 0.15
line(X1, y, "offset (Pelgrom), referred to the pins", FS_S, GREY)
y -= 0.07
line(X1, y, r"$\sigma_{V_{os}}^2 = \dfrac{A_{VTp}^2 + (A_{kp}/g_{in})^2}{L_{eff,in}W_{eff,in}} + "
     r"\dfrac{(A_{VTn}\,g_{ld}/g_{in})^2 + (A_{kn}/g_{in})^2}{L_{eff,ld}W_{eff,ld}}$")
y -= 0.11
line(X1, y, r"$W_{eff} = W + %.1f\ \mu\mathrm{m}, \quad L_{eff} = L - %.2f\ \mu\mathrm{m}$"
     % (S["par_w"] * 1e6, mm["par_l"] * 1e6), FS_S + 1)
y -= 0.05
line(X1, y, r"$A_{VTp} = %.2f,\ A_{VTn} = %.2f\ \mathrm{mV\,\mu m};\ \ A_{kp} = %.2f,\ A_{kn} = %.2f\ \%%\,\mu\mathrm{m}$"
     % (mm["pfet"]["par_vth"] * 1e3, mm["nfet"]["par_vth"] * 1e3, mm["pfet"]["par_k"] * 1e2, mm["nfet"]["par_k"] * 1e2),
     FS_S + 1)
y -= 0.10
line(X1, y, "posynomials that land in a denominator (made GP on slide 5)", FS_S, ORANGE)
y -= 0.05
line(X1, y, r"$g_{out}$ in $\tau$,   $C_{outa}$ in the noise band,   $W + %.1f\ \mu\mathrm{m}$ in Pelgrom"
     % (S["par_w"] * 1e6), FS + 1, ORANGE)
y -= 0.08
line(X1, y, "everything else: monomials, posynomials, or posynomial$^{1/2}$ ($u_{st}$, $f_{in}$)", FS_S, BLUE)
save_fig(fig, "comparator_gp_03_model")
