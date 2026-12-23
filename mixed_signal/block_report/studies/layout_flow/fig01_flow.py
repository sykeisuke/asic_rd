"""fig01_flow -- the layout flow: inputs, the two drawing paths (gdsfactory alone,
gdsfactory rows + LibreLane routing), the machine checks, and where a person decides.
Structure from scripts/run-comparator-layout.sh, misc/librelane/harden.sh,
comparator/pex (make comparator-pex)."""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

from style import (BLUE, FILL_BLUE, FILL_GREEN, FILL_GREY, FILL_ORANGE, FILL_PURPLE, FS_S,  # noqa: E402
                   FS_T, GREEN, GREY, INK, ORANGE, PURPLE, save_fig)

fig, ax = plt.subplots(figsize=(17, 7.6))
ax.set_xlim(0, 17)
ax.set_ylim(0, 7.6)
ax.axis("off")


def box(x, y, w, h, title, sub="", fc=FILL_GREY, ec=INK, ls="-", tc=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor=fc, edgecolor=ec, linewidth=1.4, linestyle=ls))
    ax.text(x + w / 2, y + h - 0.3, title, ha="center", va="top", fontsize=FS_S + 1,
            fontweight="bold", color=tc)
    if sub:
        ax.text(x + w / 2, y + h - 0.72, sub, ha="center", va="top", fontsize=FS_T, color=INK,
                linespacing=1.25)


def arrow(x0, y0, x1, y1, c=INK, ls="-"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=14,
                                 color=c, linewidth=1.4, linestyle=ls))


# inputs
box(0.1, 5.35, 2.7, 1.9, "netlist", "analog_top.spice\ncomparator_d:\n13 devices, L, W, nf")
box(0.1, 3.15, 2.7, 1.9, "PDK rules", "gf180mcu.drc numbers\nwritten as constants\n(SD 0.52, CO 0.22 ...)")
box(0.1, 0.95, 2.7, 1.9, "row description", "ROWS: fingers, nets,\nABBA order, dummies\n(written by a person)",
    fc=FILL_ORANGE, ec=ORANGE)

# generator
box(3.4, 3.15, 3.0, 4.1, "gdsfactory", "Python generator\ncomparator_opt12.py\n\nfingers from layers\nstraps / tracks by\ninterval colouring\nM3 verticals, pins",
    fc=FILL_BLUE, ec=BLUE, tc=BLUE)
for y in (6.3, 4.1, 1.9):
    arrow(2.8, y, 3.4, min(max(y, 3.5), 6.8))

# path A: one cell
box(7.0, 5.35, 2.6, 1.9, "path A", "one cell,\nevery wire by rule\n→ GDS")
arrow(6.4, 6.3, 7.0, 6.3)
# path B: row macros + LibreLane
box(3.4, 0.95, 3.0, 1.9, "row macros", "same ROWS, one\ngdsfactory macro per row\n+ LEF + black-box Verilog",
    fc=FILL_BLUE, ec=BLUE, tc=BLUE)
arrow(4.9, 3.15, 4.9, 2.85)
box(7.0, 0.95, 2.6, 1.9, "LibreLane", "OpenROAD places pins,\nroutes between rows\n→ routed GDS",
    fc=FILL_PURPLE, ec=PURPLE, tc=PURPLE)
arrow(6.4, 1.9, 7.0, 1.9)

# checks
box(10.2, 0.95, 3.2, 6.3, "machine checks", "finger check\n(drawing = netlist)\n\nKLayout DRC\ngf180mcu.drc\n\nKLayout LVS\nrun_lvs.py --combine\n\nnet-name check\n+ swapped-pin control",
    fc=FILL_GREEN, ec=GREEN, tc=GREEN)
arrow(9.6, 6.3, 10.2, 5.6)
arrow(9.6, 1.9, 10.2, 2.6)

box(14.0, 3.9, 2.9, 3.35, "performance", "kpex 2.5D extraction\nngspice benches\ndelay, noise, offset\nper-pair sensitivity")
arrow(13.4, 5.6, 14.0, 5.6)

# the person
box(14.0, 0.95, 2.9, 2.55, "a person", "reads render + metrics\nchooses the next rule\nkeeps or reverts\nrecords the reason",
    fc=FILL_ORANGE, ec=ORANGE, tc=ORANGE, ls="--")
arrow(15.45, 3.9, 15.45, 3.5, c=ORANGE)
# feedback to the row description / generator, below every box
ax.plot([15.45, 15.45, 1.45], [0.95, 0.45, 0.45], color=ORANGE, lw=1.6, ls="--")
arrow(1.45, 0.45, 1.45, 0.95, c=ORANGE)
ax.text(8.5, 0.12, "change a rule in the row description or the generator, re-run",
        ha="center", fontsize=FS_T, color=ORANGE, style="italic")
ax.text(11.8, 1.15, "any FAIL → the GDS is not used", ha="center", fontsize=FS_T, color=GREY)
save_fig(fig, "layout_flow_01_flow")
