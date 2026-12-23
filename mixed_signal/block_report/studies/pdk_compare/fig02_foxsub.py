"""fig02_foxsub -- the one ngspice model change between the PDK commits, and who sees it.

(a) data/foxsub_models.csv, data/model_files.csv: sm141064.ngspice / .spice differ only in the
    nine `.model fox_sub` cards (poly-resistor substrate capacitance); MOS, MIM and design files
    byte-identical.
(b) data/coxtest.json (cox/run_cox.sh, this session): an ngspice C model with cox= and one with
    cj= both give 8.85 fF for 100 um^2; a model with neither gives 0 (so cox is honoured, not
    ignored). The poly resistors under each commit: R and the driven-end substrate C identical.
(c) data/foxsub_use.csv, data/bench_dependencies.csv: poly-resistor instances per netlist.
"""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from pc_common import jload, rows  # noqa: E402
from style import BLUE, FS_S, FS_T, GREY, INK, LIGHT, ORANGE, save_fig  # noqa: E402

M = rows("foxsub_models.csv")
F = rows("model_files.csv")
C = jload("coxtest.json")
U = rows("foxsub_use.csv")
D = {r["block"]: r["loads"] for r in rows("bench_dependencies.csv")}

fig = plt.figure(figsize=(15, 5.6))
gs = fig.add_gridspec(1, 3, width_ratios=[1.2, 1.15, 1.0], wspace=0.42)
a, b, c = (fig.add_subplot(gs[0, i]) for i in range(3))

# (a) the diff
a.axis("off")
subs = sorted({m["subckt"] for m in M if m["file"] == "sm141064.ngspice"})
ident = [f["file"] for f in F if f["identical"] == "True"]
y = 0.97
a.text(0, y, "sm141064.ngspice / .spice, 9 cards each", fontsize=FS_S, va="top", color=INK)
y -= 0.11
a.text(0.02, y, "f6eeac7d:", fontsize=FS_T, va="top", color=GREY)
a.text(0.25, y, ".model fox_sub c\n+ cox=8.85e-05", fontsize=FS_T, va="top", family="monospace")
y -= 0.16
a.text(0.02, y, "792ef670:", fontsize=FS_T, va="top", color=GREY)
a.text(0.25, y, ".model fox_sub c cj=8.85e-05", fontsize=FS_T, va="top", family="monospace",
       color=BLUE)
y -= 0.11
a.text(0, y, "inside the poly-resistor subcircuits:", fontsize=FS_T, va="top", color=GREY)
y -= 0.07
for i in range(0, len(subs), 3):
    a.text(0.02, y, ", ".join(subs[i:i + 3]), fontsize=FS_T, va="top", family="monospace")
    y -= 0.065
y -= 0.03
a.text(0, y, "c1 1 3 fox_sub l='r_l/2' w=r_w\nc2 2 3 fox_sub l='r_l/2' w=r_w", fontsize=FS_T,
       va="top", family="monospace", color=GREY)
y -= 0.17
a.text(0, y, "byte-identical: " + ", ".join(sorted({s.split('.')[0] for s in ident})) +
       "\n(MOS corners, MIM, design parameters)", fontsize=FS_T, va="top", color=INK)
a.text(0.0, -0.06, "(a) the ngspice model difference", transform=a.transAxes, fontsize=FS_S,
       color=GREY)

# (b) coxtest + resistors
labs = ["cox=", "cj=", "neither"]
vals = [C["cox_cj:c_cox_F"] * 1e15, C["cox_cj:c_cj_F"] * 1e15, C["cox_cj:c_nomodelcoef_F"] * 1e15]
xs = np.arange(3)
b.bar(xs, vals, width=0.55, color=[GREY, BLUE, LIGHT])
for x, v in zip(xs, vals):
    b.text(x, v + 0.2, f"{v:.2f}", ha="center", fontsize=FS_T)
geo = [("ppolyf_u_3k_1x20", "3k\n1×20"), ("ppolyf_u_3k_1x64.98", "3k\n1×65"),
       ("ppolyf_u_1x10.73", "u\n1×10.7")]
xr = np.arange(3) + 4
for i, (k, lab) in enumerate(geo):
    co, cn = C[f"res_old:csub_{k}_F"] * 1e15, C[f"res_new:csub_{k}_F"] * 1e15
    b.bar(xr[i] - 0.15, co, width=0.3, color=GREY)
    b.bar(xr[i] + 0.15, cn, width=0.3, color=BLUE)
    ro, rn = C[f"res_old:r_{k}_ohm"], C[f"res_new:r_{k}_ohm"]
    b.text(xr[i], max(co, cn) + 0.2, f"{cn:.3f}\n{rn / 1e3:.4g} kΩ\n{'equal' if (co == cn and ro == rn) else 'differ'}",
           ha="center", fontsize=FS_T - 1.5)
b.set_xticks(list(xs) + list(xr))
b.set_xticklabels(labs + [g[1] for g in geo], fontsize=FS_T - 1)
b.text(1, -1.9, "C model, 100 µm²", ha="center", fontsize=FS_T - 1, color=GREY)
b.text(5, -1.9, "poly resistor (µm)", ha="center", fontsize=FS_T - 1, color=GREY)
b.set_ylabel("capacitance (fF)", fontsize=FS_S)
b.set_ylim(0, 10.5)
b.tick_params(labelsize=FS_T)
from matplotlib.patches import Patch  # noqa: E402
b.legend(handles=[Patch(color=GREY, label="f6eeac7d"), Patch(color=BLUE, label="792ef670")],
         fontsize=FS_T, frameon=False, loc="upper right")
b.text(0.0, -0.26, "(b) ngspice-46: test C model; resistor substrate C\n(driven half, fF) and R, both commits",
       transform=b.transAxes, fontsize=FS_S, color=GREY, va="top")

# (c) who uses it
order = ["bias_gen", "midrail_ref", "vrlo_ref", "ic_source", "analog_top", "ramp_simple", "comparator",
         "latch", "sample_seq"]
byb = {r["block"]: r for r in U}
yy = np.arange(len(order))[::-1]
for yv, blk in zip(yy, order):
    nI = int(byb[blk]["poly_instances"])
    c.barh(yv, nI, color=BLUE if nI else LIGHT, height=0.55)
    s = byb[blk]["by_model"].replace(";", ", ") if nI else "none"
    if blk == "analog_top":
        s = "bias_gen_s 5, midref_div 2,\nvrlo_ref 55, ic_source 49"
    if blk == "ramp_simple":
        s = "none; benches load vrlo_ref, ic_source"
    c.text(max(nI, 0) + 2, yv, s, va="center", fontsize=FS_T - 1, color=INK if nI else GREY)
c.set_yticks(yy)
c.set_yticklabels(order, fontsize=FS_T)
c.set_xlim(0, 230)
c.set_xlabel("poly-resistor instances in the netlist", fontsize=FS_S)
c.tick_params(labelsize=FS_T)
c.text(0.0, -0.26, "(c) blocks whose devices use fox_sub", transform=c.transAxes, fontsize=FS_S,
       color=GREY, va="top")
save_fig(fig, "pdk_02_foxsub")
