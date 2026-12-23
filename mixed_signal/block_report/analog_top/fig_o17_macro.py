"""fig_o17_macro -- slide 17: the macro, schematic and layout side by side. Pictures: fig/sch_analog_top.png,
fig/lay_analog_top.png with the blocks of data/floorplan.json marked. Numbers: claims.py, slide 17."""
import ok

K = ok.K
fig = K.slide("The macro: 14 block layouts placed and wired in 260 × 198 µm")
p1 = K.panel(fig, 0.025, 0.47, 1, "Schematic")
p2 = K.panel(fig, 0.485, 0.975, 2, "Layout, blocks marked")
K.arrow(fig, 0.4775)
ax, bx = ok.img(fig, "sch_analog_top", p1.xl, 0.44, p1.xr, p1.yc + 0.012, frame=ok.SCH, valign="t")
ok.lines(fig, p1.xl, bx[1] - 0.02, [
    "The sheet holds the blocks of the diagram: bias, reference,\nramp with its current source and start level, four cells,\nsequencer.",
    "In the layout the four cells sit in a row above the standard-\ncell block that drives them. Each cell is a switch block\n(small box) and a comparator (larger box).",
], size=12)
K.bottom_takeaway(fig, p1, "19 pins: 12 connected, 7 reserved for\ntest access that is not designed yet.", h=0.1, size=13)
ok.plot(fig, ok.plots.fig_macro_layout, p2.xl, p2.y0 + 0.02, p2.xr, p2.yc + 0.03)
K.footnote(fig, "The large purple areas are capacitors: the 73 units of the ramp and the capacitors of the current "
           "source, the V$_{DD}$/2 reference, the bias generator and the start level.")
ok.save(fig, 17, "macro")
