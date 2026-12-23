"""fig_o16_bias -- slide 16: the bias generator. Pictures: fig/sch_bias_gen.png, fig/lay_bias_gen_mim.png.
Numbers: claims.py, slide 16."""
import ok

ok.block(16, "bias", "Bias generator: the operating currents, without trimming", [
    "Makes one steady current and copies it:\n3.25 µA to each comparator and the current source,\n11.2 µA to the reference buffer, 1.53 µA to the\nstart-level regulator.",
    "A start-up circuit keeps it from resting at zero current.",
], "sch_bias_gen", "lay_bias_gen_mim", "87.2 × 51.2 µm", [
    ["Process, temperature and\nsupply cases solved, no trim", ("135 of 135", ok.OKC), "all"],
    ["Start-up runs that reach\nthe operating point", ("180 of 180", ok.OKC), "all"],
    ["Comparator current, typical", "3.25 µA", "–"],
    ["Design rules / same circuit", ("0 / match", ok.OKC), "0 / match"],
    ["Comparator current against\nits need, 135 cases", ("≥ 1.50 ×", ok.OKC), "1.14 ×"],
    ["The block's own check", ("45 of 45", ok.OKC), "all"],
], "Its check was re-run for the\npresent comparator on 22 Dec:\nall lines pass.",
    "More: block_report/bias_gen/SLIDES.md and SLIDES_PEX.md",
    lay_note=("This macro variant is not extracted\nalone; the stand-alone block is\n(next two slides).",), dy=0.064)
