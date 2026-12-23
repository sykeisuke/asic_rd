"""fig_o15_startlevel -- slide 15: the ramp start level. Pictures: fig/sch_vrlo_ref.png, fig/lay_vrlo_ref.png.
Numbers: claims.py, slide 15."""
import ok

ok.block(15, "startlevel", "Ramp start level: a regulator holds 0.42 V where the ramp waits", [
    "The ramp starts below the lowest input (0.5 V):\n7/55 of the supply = 0.420 V, from 55 equal resistors.",
    "A small regulator holds the level when the ramp\ncapacitor and the four cells connect to it.",
    "An error here shifts all four codes together:\npart of the pedestal.",
], "sch_vrlo_ref", "lay_vrlo_ref", "79.0 × 48.8 µm", [
    ["Level error, 49 cases,\nschematic and layout", ("≤ 7.1 mV", ok.OKC), "11.7 mV"],
    ["Spread from mismatch\n(1 sigma)", ("0.78 step", ok.OKC), "1.0 step"],
    ["Noise", ("0.024 step", ok.OKC), "0.04 step"],
    ["After layout,\nwith parasitics", ("39 of 39 checks", ok.OKC), "all"],
    ["Design rules / same circuit", ("0 / match", ok.OKC), "0 / match"],
], "Passes before and after layout.", "Steps here are the block bench's 5.86 mV (1.5 V / 256); the chip's code step is 6.70 mV.  More: block_report/vrlo_ref/SLIDES.md, SLIDES_PEX.md",
    sch_crop=(0.0, 0.1, 1.0, 1.0), dy=0.07, th=0.08)
