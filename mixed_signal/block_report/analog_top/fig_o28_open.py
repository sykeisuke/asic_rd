"""fig_o28_open -- slide 28: what is not finished, in order of importance, and the accepted waiver.
Every row: claims.py. Details: the slides after it (fig_f*.py)."""
import json
import os

import ok
import pages

K = ok.K
h = json.load(open(os.path.join(ok.DATA, "chip.json")))
n = json.load(open(os.path.join(ok.DATA, "noise.json")))["pex"]
fig = K.slide("What is not finished, in order of importance")
p = K.panel(fig, 0.025, 0.975, "", "Open items, and one accepted exception")
N = {"weight": "bold", "color": K.GD}
K.table(fig, p.xl, p.xr, p.yc + 0.008, [
    [("1", N), ("A moving input disturbs the shared reference: slow-corner\nspread 0.45 step (limit 0.25); 10 MHz sine 5.9 steps p-p off", ok.BAD),
     "Confirmed by runs (page %d); on the schematic too (4.9 steps p-p).\nSteady inputs agree within 0.008 step. No fix designed" % pages.page("o29")],
    [("2", N), ("Ramp current source after layout: 3 checks fail\n(current +4.8 %, slowest case, phase margin 57.5°)", ok.BAD),
     "Stray capacitance left out of the sizing. In the macro the\nconversion passes; fixes documented, not done"],
    [("3", N), ("Test access and supply decoupling are not\nin the macro", ok.OPEN),
     "A fault inside the macro cannot be located from outside: no\nexternal ramp, monitor or stand-alone comparator; 7 pins reserved"],
    [("4", N), ("Layout simulated at 11 of 45 cases; no mismatch;\nwire resistance not extracted", ok.OPEN),
     "With 26 estimated wire resistances the typical result is the\nsame: identical codes, plate errors within 0.0001 step"],
    [("5", N), ("Chip: no transistor-level check or simulation\nacross the macro boundary", ok.OPEN),
     "The build passes its %d checks with the macro as a closed box. Not\nrun: pad wires, controller with real decisions, foundry pre-check" % h["n_pass"]],
    [("6", N), ("Smaller: comparator mismatch check at a level below the\ninput range; 154 single contacts on narrow fingers", ok.OPEN),
     "None blocks the function shown in this report; each is\nrecorded with its reason"],
    [("✓", N), ("Closed: cell noise with the extracted comparator;\nbias generator checked with the present comparator", ok.OKC),
     "%.3f / %.3f step against 0.25, all %d checks pass (page %d).\nBias generator: 45 of 45 checks pass" % (n["c16"]["sigma"], n["c240"]["sigma"], n["n_pass"], pages.page("o34"))],
    [("A", N), ("Accepted by the owner: floating plate up to 3.335 V\nat a 3.6 V supply (limit 3.3 V)", ok.OKC),
     "Only at a supply 9 % above nominal, by 6 to 35 mV; the node\nstays at least 0.23 V below the supply in all 45 cases"],
], cols=[(0.0, "left"), (0.03, "left"), (0.50, "left")], dy=0.0635, size=11.5, header=["", "Item", "What it means"])
F = pages.failures()
y1 = ok.strip(fig, p, "What fails, where, why and how to fix it, with waveforms: from page %d on." % pages.page(F[0] if F else "o29"),
              h=0.055, size=13)
K.footnote(fig, "Red: a result outside its limit. Amber: work not done. "
           "Green: closed, or outside its limit and accepted with the reason.")
ok.save(fig, 28, "open", links=[(p.xl, p.y0 + 0.022, p.xr, y1, "page:" + (F[0] if F else "o29"))])
