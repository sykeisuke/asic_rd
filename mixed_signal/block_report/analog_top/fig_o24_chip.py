"""fig_o24_chip -- the macro on the chip and the state of the chip build. Picture:
chip_integration/renders/06a_chip_final.png; every number of the build: data/chip.json (extract.py, CHIP)."""
import json
import os

from matplotlib.patches import Rectangle

import ok
import repo

K = ok.K
h = json.load(open(os.path.join(ok.DATA, "chip.json")))
fig = K.slide("On the chip the macro sits beside the digital part; the build passes")
p1 = K.panel(fig, 0.025, 0.60, 1, "The whole chip, 3.93 × 2.53 mm")
p2 = K.panel(fig, 0.615, 0.975, 2, "Chip build with the wired macro" if not h["pending"] else "Chip build, earlier digital part")
K.arrow(fig, 0.6075)
ax, bx = ok.img(fig, repo.find("chip_integration/renders/06a_chip_final.png" if not h["pending"] else
                                "chip_integration/merged_analog/renders/06a_chip_final.png"),
                p1.xl, 0.20, p1.xr, p1.yc + 0.012, frame=ok.LAY, valign="t", maxpx=1300)
# the two blocks in the picture (positions read off the render, fractions of its width / height)
for (x0, y0, x1, y1), name, ty in (((0.125, 0.400, 0.195, 0.482), "analog macro", 0.66),
                                   ((0.122, 0.500, 0.192, 0.617), "digital part", 0.36)):
    ax.add_patch(Rectangle((x0, 1 - y1), x1 - x0, y1 - y0, transform=ax.transAxes, fill=False, ec=K.RED, lw=1.8))
    ax.annotate(name, xy=(x1, 1 - (y0 + y1) / 2), xytext=(0.30, ty), xycoords="axes fraction", fontsize=12,
                weight="bold", va="center", color=K.INK, bbox=dict(fc="white", ec=K.RED, lw=1.0),
                arrowprops=dict(arrowstyle="-", color=K.RED, lw=1.3))
ok.lines(fig, p1.xl, bx[1] - 0.02, [
    "A ring of 72 pads around the core. The two blocks sit at the left edge, next to the four\nanalog pads; the rest of the core is filled with the metal pattern the foundry requires."],
    size=11.5)


def num(n, f="%d"):
    return (f % n, ok.OKC if n == 0 else ok.BAD)


K.table(fig, p2.xl, p2.xr, p2.yc + 0.02, [
    ["Checks of the chip build", ("%d of %d pass" % (h["n_pass"], h["n_pass"] + h["n_fail"]), ok.OKC if not h["n_fail"] else ok.BAD)],
    ["Design rules, whole chip", num(h["drc"], "%d errors")],
    ["Antenna", num(h["antenna"])],
    ["Metal density after fill", num(h["density"])],
    ["Unconnected pins", num(h["disconnected"])],
    ["Macro pins found and connected", ("%d of %d" % (h["pins_found"], h["pins_contract"]), ok.OKC if h["pins_found"] == h["pins_contract"] else ok.BAD)],
    ["Layout versus schematic,\nblocks as closed boxes", "%s,\nreported" % ("no error" if not h["lvs"] else "%d errors" % h["lvs"])],
    ["Digital setup / hold timing\n(macro pins not timed)", "%d / %d violations,\nreported" % (h["setup"], h["hold"])],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.054, size=11.5)
K.bottom_takeaway(fig, p2, "The chip-level check does not look\ninside the macro: its contents are\nproved by its own check.", h=0.125, size=13)
K.footnote(fig, "Reported, not judged: %d slew, %d load and %d fan-out limits exceeded, all at the pads. Not run: simulation of the chip-level wires "
           "(input pad wire, analog supply\nstrap); the foundry's submission pre-check; a check of the whole chip down to the transistors is not built."
           % (h["slew"], h["cap"], h["fanout"]))
ok.save(fig, 24, "chip")
