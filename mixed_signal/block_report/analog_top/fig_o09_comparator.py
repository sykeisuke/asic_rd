"""fig_o09_comparator -- slide 9: the comparator. Pictures: fig/sch_comparator.png, fig/lay_comparator.png
(prep_images.py). Numbers: claims.py, slide 9."""
import ok

ok.block(9, "comparator", "Comparator: decides in 8.1 ns after layout, limit 12.5 ns", [
    "Compares the floating plate with the 1.65 V\nreference.",
    "A 5-transistor amplifier and three inverters:\n11 transistors, 3.25 µA bias current.",
    "Its random offset, about 2 steps, does not depend\non the input: part of the pedestal.",
], "sch_comparator", "lay_comparator", "26.8 × 19.5 µm", [
    ["Delay, schematic, typical", "4.89 ns", "12.5 ns"],
    ["Delay, layout, typical", ("8.09 ns", ok.OKC), "12.5 ns"],
    ["Delay, layout,\nslow / 85 °C / 3.0 V", ("10.89 ns", ok.OKC), "12.5 ns"],
    ["Delay, schematic,\n45 cases", "3.23 – 6.53 ns", "12.5 ns"],
    ["Noise, schematic", "0.163 mV", "1.2 mV"],
    ["Design rules / same circuit", ("0 / match", ok.OKC), "0 / match"],
    ["Offset check with mismatch", ("1 fails", ok.BAD), "all"],
], "The delay stays under a quarter\nclock period, also in the four\npost-layout conditions run.",
    "The failing check: with mismatch, one sample at each of two slow, 3.0 V conditions stays undecided 4.5 steps above the "
    "ramp start, below the input range.  Delays at 3.25 µA.", sch_crop=(0.0, 0.1, 1.0, 1.0), dy=0.058, th=0.125)
