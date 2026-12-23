"""fig_o19_checks -- slide 19: the layout checks of the macro and their results. Numbers: claims.py, slide 19."""
import ok

K = ok.K
fig = K.slide("The layout passes rule, antenna and connectivity checks")
p = K.panel(fig, 0.025, 0.975, "", "What each check asks, and its result for the macro")
K.table(fig, p.xl, p.xr, p.yc + 0.005, [
    [("Design-rule check (DRC)", ok.B), "Can the factory make every shape?\nWidths, spacings, overlaps of the foundry's rules", ("0 errors", ok.OKC)],
    [("Antenna check", ok.B), "A long wire collects charge during manufacturing and can\ndamage the gate it is tied to. Is any wire too long?", ("0 errors", ok.OKC)],
    [("Layout versus schematic (LVS)", ok.B), "Transistors and connections are read back from the layout.\nAre they the same circuit as the schematic?", ("match: 744 devices,\nno shorts, no opens", ok.OKC)],
    [("Control: wrong layouts", ok.B), "Would the check notice a mistake? Four layouts with one\ndeliberate error each were run through it", ("4 of 4 rejected", ok.OKC)],
    [("Equal wiring of the four cells", ok.B), "Are the wires of plate, comparator output and switch\nsignals the same length in every cell?", ("difference 0.000 µm", ok.OKC)],
    [("Metal density", ok.B), "Minimum metal coverage over the whole chip;\na small block cannot meet it alone", "17 markers,\njudged on the chip"],
], cols=[(0.0, "left"), (0.27, "left"), (0.77, "left")], dy=0.088, size=12, header=["Check", "What it asks", "Result"])
ok.strip(fig, p, "A match proves the connections, not the performance. Performance after layout comes from "
         "simulation with extracted parasitics.", size=13)
K.footnote(fig, "DRC, antenna and LVS use the foundry's rule files in KLayout. The deliberate errors: bias lines swapped (caught by our "
           "added net-name check),\nreference and ramp swapped, output names swapped, a supply strap cut.")
ok.save(fig, 19, "checks")
