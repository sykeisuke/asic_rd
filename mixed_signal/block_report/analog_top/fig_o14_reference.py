"""fig_o14_reference -- slide 14: the V_DD/2 reference. Pictures: fig/sch_midref_buf.png, fig/lay_midref.png.
Numbers: claims.py, slide 14."""
import ok

ok.block(14, "reference", "V$_{DD}$/2 reference: one buffer holds 1.65 V for all four cells", [
    "Two equal resistors divide the supply by two.",
    "A buffer amplifier makes the level strong enough for\n4 reference switches and 4 comparators.",
    "A closing switch kicks the level briefly;\nthe buffer brings it back.",
], "sch_midref_buf", "lay_midref", "50.8 × 23.4 µm", [
    ["Level error, 45 cases,\nschematic", ("≤ 8.6 mV", ok.OKC), "50 mV"],
    ["Recovery after a kick,\nschematic / layout", ("≤ 15.1 / 16.8 ns", ok.OKC), "250 ns"],
    ["Noise", ("0.037 step", ok.OKC), "0.08 step"],
    ["After layout,\nwith parasitics", ("21 of 21 checks", ok.OKC), "all"],
    ["Design rules / same circuit", ("0 / match", ok.OKC), "0 / match"],
], "Alone it passes. In the macro at\nthe slow corner it is still\nrecovering when the next cell\nsamples (open item 1).",
    "Steps here are the block bench's 5.86 mV (1.5 V / 256); the chip's code step is 6.70 mV.  More: block_report/midrail_ref/SLIDES.md, SLIDES_PEX.md", sch_note="the buffer; the divider is a second sheet",
    dy=0.066, th=0.15)
