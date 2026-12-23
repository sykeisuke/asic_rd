"""fig_o08_cell_layout -- slide 8: the sampling switches and capacitor. Pictures: fig/sch_cell.png,
fig/lay_cell_sw.png. Numbers: claims.py, slide 8."""
import ok

ok.block(8, "cell_layout", "Sampling cell: three switches and a 54.5 fF capacitor", [
    "Stores one sample on a metal-insulator-metal\ncapacitor, the smallest the process allows.",
    "Top to bottom in the schematic: input switch,\nramp switch, capacitor, reference switch.",
], "sch_cell", "lay_cell_sw", "11.3 × 16.8 µm", [
    ["Design-rule check", ("0 errors", ok.OKC), "0"],
    ["Same circuit as schematic", ("match", ok.OKC), "match"],
    ["Wrong layouts caught", ("2 of 2", ok.OKC), "all"],
    ["In the macro, after layout:\ninput plate − input", "0.016 mV", "0.67 mV"],
    ["Floating plate − reference", "0.050 mV", "0.67 mV"],
], "Not simulated alone after\nlayout: covered by the\nsimulation of the macro.",
    "The two voltage rows are taken at the sampling moment. More: mixed_signal/analog_layout/atop_sw/README.md",
    sch_crop=(0.31, 0.07, 0.597, 1.0), sch_note="part of the cell sheet",
    lay_note=("The capacitor is the square\nat the bottom.",), split=(0.36, 0.60), dy=0.07)
