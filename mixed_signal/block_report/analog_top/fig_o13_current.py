"""fig_o13_current -- slide 13: the ramp current source and its three failing post-layout checks, with the
cause in short. Pictures: fig/sch_ic_source.png, fig/lay_ic_source.png. Numbers and causes:
mixed_signal/analog_layout/ic_source/REPORT.md (claims.py, slide 13)."""
import ok

ok.block(13, "current", "Ramp current source: three checks fail after layout", [
    "Charges one unit capacitor to a reference voltage\nat every clock period:",
], "sch_ic_source", "lay_ic_source", "109.1 × 69.5 µm", [
    ["Current error, schematic", ("+0.93 %", ok.OKC), "1.5 %"],
    ["Current error, layout", ("+4.83 %", ok.BAD), "1.5 %"],
    ["Slowest case, schematic", ("1.96 %", ok.OKC), "2.0 %"],
    ["Slowest case, layout", ("2.33 %", ok.BAD), "2.0 %"],
    ["Phase margin, fast corner,\nschematic / layout", ("62.3° / 57.5°", ok.BAD), "60°"],
    ["Start-up, mismatch,\nschematic / layout", ("≤ 49.4 / 50.9 µs", ok.OKC), "60 µs"],
    ["Design rules / same circuit", ("0 / match", ok.OKC), "0 / match"],
], "In the macro the ramp is 1.41 %\nsteep (schematic 1.56 %) and the\nconversion passes. Fixes not done.",
    "Phase margin: how far a control loop is from oscillating. The three failures are explained later in "
    "this report.  More: block_report/ic_source/SLIDES_PEX.md",
    sch_crop=(0.0, 0.03, 1.0, 0.6), sch_note="main part of the sheet", formula="current = C × V × f = 0.545 µA",
    lay_note=(("One cause for all three:", {"weight": "bold", "color": ok.K.RED}),
              "stray capacitance that the sizing left out.\nAbout 2 fF on the switched node, nearly\n4 % of the unit; about 35 fF instead of\n5 fF in the control loop."),
    dy=0.058, th=0.125)
