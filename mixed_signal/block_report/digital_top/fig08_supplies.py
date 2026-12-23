"""fig08 -- supply domains: which pads feed which rail and macro, and the AVDD rail break.

From chip_integration/src/chip_top.sv, chip_core.sv, librelane/pad_cfg.tcl (two brk5 around
avdd_pad) : every ocd_io cell carries
DVDD, DVSS, VDD and VSS rails edge to edge; brk5 has only VSS, so it cuts DVDD, DVSS and VDD.
Pad counts from data/padring.json.
"""
import style

style.set_block(__file__)
import dg  # noqa: E402
from dg import box, dot, text, wire  # noqa: E402
from style import (BLUE, FILL_GREEN, FILL_ORANGE, FS, FS_S, FS_T, GREEN, GREY, INK, ORANGE,  # noqa: E402
                   PURPLE, RED)

P = dg.load("padring.json")
n = {}
for p in P["pads"]:
    c = p["cell"].replace("gf180mcu_ocd_io__", "")
    n[c] = n.get(c, 0) + 1

# ====================================================================== (a) ring rails at the AVDD pad
fig, ax = dg.canvas(14, 3.4, (-3.4, 27.0), (-0.9, 6.6))
cells = [("fill", None), ("fill", None), ("brk5", "brk"), ("avdd_pad\n(vdd cell)", "avdd"), ("brk5", "brk"),
         ("fill", None), ("avss_pad\n(vss cell)", "avss"), ("fill", None), ("IO43\n(bi_24t)", "io")]
widths = {"brk": 0.6}
rails = [("DVDD", 4.6, GREY), ("DVSS", 3.9, GREY), ("VDD", 3.2, PURPLE), ("VSS", 2.5, INK)]
x = 0.0
xs = []
for name, kind in cells:
    w = widths.get(kind, 2.6)
    col = RED if kind in ("brk", "avdd") else GREY
    box(ax, x, 0.6, x + w, 5.4, None, color=col, fill="#FBE5E5" if kind == "brk" else "white", lw=1.0)
    if kind != "brk":
        text(ax, x + w / 2, 1.3, name, size=FS_T, color=RED if kind == "avdd" else INK)
    else:
        text(ax, x + w / 2, 0.35, "brk5", size=FS_T, color=RED, va="top")
    xs.append((x, w, kind))
    x += w
for rn, y, col in rails:
    text(ax, -0.25, y, rn, size=FS_T, color=col, ha="right")
    for (x0, w, kind) in xs:
        if kind == "brk" and rn != "VSS":
            continue
        c = col
        if kind == "avdd" and rn == "VDD":
            c = RED
        elif kind == "avdd" and rn in ("DVDD", "DVSS"):
            c = "#C8C8C8"
        ax.plot([x0, x0 + w], [y, y], color=c, lw=3.0 if rn in ("VDD", "VSS") else 2.2, solid_capstyle="butt",
                zorder=3)
ax0 = xs[3][0] + xs[3][1] / 2
text(ax, ax0, 3.45, "AVDD", size=FS_T, color=RED, va="bottom")
text(ax, ax0, 5.0, "isolated stubs", size=FS_T, color=GREY)
# bond pads
for (x0, w, kind) in xs:
    if kind in ("avdd", "avss", "io"):
        box(ax, x0 + 0.4, 5.6, x0 + w - 0.4, 6.4, None, color=INK, fill="#FFF4CC", lw=1.0)
text(ax, x + 0.4, 6.0, "bond pads (die edge)", size=FS_T, color=GREY, ha="left")
text(ax, x + 0.4, 1.2, "core side", size=FS_T, color=GREY, ha="left")
wire(ax, (ax0, 0.6), (ax0, -0.6), color=RED, lw=2.4, arrow=True)
text(ax, ax0 + 0.2, -0.45, "own 10 µm strap → analog macro avdd", size=FS_T, color=RED, ha="left")
dg.save(fig, "digital_08a_avdd_break")

# ====================================================================== (b) domains
fig, ax = dg.canvas(14, 5.6, (-0.4, 27.6), (-0.4, 10.6))
# pads
box(ax, 0.0, 8.0, 5.4, 9.8, None, color=GREY, fill="#EDEDED")
text(ax, 2.7, 9.25, "DVDD × %d,  DVSS × %d" % (n.get("dvdd", 0), n.get("dvss", 0)), size=FS_T)
text(ax, 2.7, 8.55, "dvdd / dvss pads, 3.3 V", size=FS_T, color=GREY)
box(ax, 0.0, 4.4, 5.4, 6.2, None, color=PURPLE, fill="#F1EAF7")
text(ax, 2.7, 5.65, "VDD × 1,  VSS × 1", size=FS_T)
text(ax, 2.7, 4.95, "vdd / vss pads (west), 3.3 V", size=FS_T, color=GREY)
box(ax, 0.0, 0.8, 5.4, 2.6, None, color=RED, fill="#FBE5E5")
text(ax, 2.7, 2.05, "AVDD × 1,  AVSS × 1", size=FS_T)
text(ax, 2.7, 1.35, "vdd / vss cells at bidir[45:44]", size=FS_T, color=GREY)
# rails
box(ax, 7.4, 8.0, 12.6, 9.8, "I/O ring DVDD / DVSS", color=GREY, size=FS_T)
box(ax, 7.4, 4.4, 12.6, 6.2, "core ring + grid VDD / VSS", color=PURPLE, size=FS_T)
box(ax, 7.4, 0.8, 12.6, 2.6, "AVDD strap (drawn)", color=RED, size=FS_T)
wire(ax, (5.4, 8.9), (7.4, 8.9), color=GREY, lw=2.0, arrow=True)
wire(ax, (5.4, 5.3), (7.4, 5.3), color=PURPLE, lw=2.0, arrow=True)
wire(ax, (5.4, 1.7), (7.4, 1.7), color=RED, lw=2.0, arrow=True)
# loads
box(ax, 15.0, 8.0, 26.8, 9.8, None, color=GREY, fill="white")
text(ax, 20.9, 9.25, "pad drivers and receivers (all 72 cells)", size=FS_T)
text(ax, 20.9, 8.55, "I/O voltage seen by the board = 3.3 V", size=FS_T, color=GREY)
box(ax, 15.0, 5.6, 26.8, 7.0, None, color=GREEN, fill=FILL_GREEN)
text(ax, 20.9, 6.3, "digital block  ·  glue cells", size=FS_T, color=GREEN)
box(ax, 15.0, 3.4, 26.8, 4.8, None, color=ORANGE, fill=FILL_ORANGE)
text(ax, 20.9, 4.1, "analog macro dvdd / dvss: sequencer, latches", size=FS_T, color=ORANGE)
box(ax, 15.0, 0.8, 26.8, 2.6, None, color=ORANGE, fill=FILL_ORANGE)
text(ax, 20.9, 2.05, "analog macro avdd / avss: cells, comparators,", size=FS_T, color=ORANGE)
text(ax, 20.9, 1.35, "ramp, references, bias", size=FS_T, color=ORANGE)
wire(ax, (12.6, 8.9), (15.0, 8.9), color=GREY, lw=2.0, arrow=True)
wire(ax, (12.6, 5.3), (13.8, 5.3), (13.8, 6.3), (15.0, 6.3), color=PURPLE, lw=2.0, arrow=True)
dot(ax, 13.8, 5.3, PURPLE)
wire(ax, (13.8, 5.3), (13.8, 4.1), (15.0, 4.1), color=PURPLE, lw=2.0, arrow=True)
wire(ax, (12.6, 1.7), (15.0, 1.7), color=RED, lw=2.0, arrow=True)
text(ax, 13.6, -0.1, "all grounds (DVSS, VSS, AVSS) are one net on the COB board", size=FS_T, color=INK)
dg.save(fig, "digital_08b_domains")
