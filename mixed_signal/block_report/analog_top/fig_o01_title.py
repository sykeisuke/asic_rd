"""fig_o01_title -- slide 1: the macro from its top schematic to its layout, and what the report covers.
Pictures: fig/sch_analog_top.png (the rendered top sheet), fig/lay_analog_top.png with the blocks of
data/floorplan.json marked. Numbers: claims.py, slides 1 and 17."""
import ok

K = ok.K
fig = K.slide("The analog macro: from its top schematic to the wired layout")
p1 = K.panel(fig, 0.025, 0.545, 1, "Top schematic: the blocks and how they connect")
p2 = K.panel(fig, 0.560, 0.975, 2, "Layout: the same blocks, placed and wired")
K.arrow(fig, 0.5525)
ax, bx = ok.img(fig, "sch_analog_top", p1.xl, 0.44, p1.xr, p1.yc - 0.005, frame=ok.SCH, valign="t")
ok.steps(fig, p1, [
    ("1", "The chip takes four samples of a fast voltage, 50 ns apart,\nand turns each into an 8-bit number"),
    ("2", "The analog macro is the part that touches the signal: four sampling\ncells, the ramp that measures them, the references they need"),
    ("3", "Schematic: simulated block by block and as a whole over process,\ntemperature and supply; mismatch on the analog blocks only"),
    ("4", "Layout: placed and wired (test access not designed), passes the\nfoundry's checks, simulated with the parasitics of the wires"),
    ("5", "Some checks fail and some work is not done: listed at the end", K.RED),
], y=bx[1] - 0.012, dy=0.062, size=11.5, num_w=0.045)
ok.plot(fig, ok.plots.fig_macro_layout, p2.xl, p2.y0 + 0.11, p2.xr, p2.yc + 0.03)
K.bottom_takeaway(fig, p2, "Top down: the macro, then each block with its\nschematic, layout, waveforms and corners, then the\nmacro after layout, the chip, and what is open.", h=0.115, size=12.5)
K.footnote(fig, "Blue frame: schematic. Orange frames: the 14 block layouts placed in the macro. Purple areas are capacitors. "
           "The digital part and the chip have their own report, in digital_top/.")
ok.save(fig, 1, "title")
