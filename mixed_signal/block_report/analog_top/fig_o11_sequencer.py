"""fig_o11_sequencer -- slide 11: the sampling sequencer. Pictures: fig/sch_sample_seq.png, fig/lay_dig.png.
Gaps in the macro: data/cases.json; block numbers: claims.py, slide 11."""
import ok

s, l = ok.C["sch"], ok.C["lay_tt"]
ok.block(11, "sequencer", "Sequencer: all switch signals of the four cells from one clock", [
    "Four flip-flops pass the start signal on,\none clock period per cell.",
    "Behind each, a small circuit makes that cell's three\nedges in fixed order: reference, input, ramp.",
    "The input and ramp switches of a cell must never\nbe closed together: the gaps between edges matter.",
], "sch_sample_seq", "lay_dig", "Left 30 % of 175.9 × 28.3 µm", [
    ["Gap between edges,\n45 cases", ("≥ 1.53 × delay\nof 4 inverters", ok.OKC), "1.0 ×"],
    ["Cells 50 ns apart,\n45 cases", ("within 0.012 ns", ok.OKC), "0.05 ns"],
    ["Gaps in the macro,\nschematic", "%.3f / %.3f ns" % (s["seq_g20"][0] * 1e9, min(s["seq_g01"]) * 1e9), "–"],
    ["Gaps in the macro,\nlayout", "%.3f / %.3f ns" % (l["seq_g20"][0] * 1e9, min(l["seq_g01"]) * 1e9), "–"],
    ["Rules / antenna /\nsame circuit", ("0 / 0 / match", ok.OKC), "0 / 0 / match"],
], "The order holds after layout;\nthe gaps get a little longer.",
    "Gaps: reference switch to input switch / input switch to ramp switch.  More: block_report/sample_seq/SLIDES.md",
    sch_crop=(0.06, 0.2, 1.0, 1.0), lay_crop=(0.0, 0.41, 0.3, 0.59),
    lay_note=("132 library cells. One cell's logic was placed\nand routed automatically, then copied\nfour times: identical wiring.",),
    split=(0.345, 0.64), dy=0.072, th=0.105)
