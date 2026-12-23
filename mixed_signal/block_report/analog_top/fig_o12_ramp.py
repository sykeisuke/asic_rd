"""fig_o12_ramp -- slide 12: the ramp. Pictures: fig/sch_ramp_simple.png, fig/lay_ramp_simple.png.
Numbers: claims.py, slide 12."""
import ok

ok.block(12, "ramp", "Ramp: constant current into 73 capacitors gives a straight ramp", [
    "A constant current charging a capacitor gives\na voltage that rises at a constant rate.",
    "73 units of the same kind as the sampling capacitor,\n3.98 pF. A switch holds the start level.",
    "A cell that has decided disturbs the ramp slightly\nfor the cells still waiting (crosstalk).",
], "sch_ramp_simple", "lay_ramp_simple", "99.8 × 38.4 µm", [
    ["Deviation from a straight\nline, schematic", ("0.12 step", ok.OKC), "0.3 step"],
    ["Crosstalk between cells,\nschematic", ("0.28 step", ok.OKC), "0.30 step"],
    ["After layout, alone,\nideal current", ("12 pass, 3 fail", ok.BAD), "all"],
    ["After layout,\nfour-cell bench", ("16 of 16", ok.OKC), "all"],
    ["Design rules / same circuit", ("0 / match", ok.OKC), "0 / match"],
], "Alone after layout the slope is\n1.56 % low; in the four-cell\nbench every check passes.",
    "Crosstalk is close to its limit.  More: block_report/ramp_simple/SLIDES.md and SLIDES_PEX.md",
    sch_crop=(0.1, 0.22, 1.0, 1.0), dy=0.072)
