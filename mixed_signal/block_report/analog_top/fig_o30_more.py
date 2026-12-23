"""fig_o30_more -- slide 30: where to find more (links are added to the PDF page by make_pdf.py)."""
import glob
import os

import ok
import pages

K = ok.K
fig = K.slide("Where to find more")
p = K.panel(fig, 0.025, 0.975, "", "Detailed slides and records")
F = pages.failures()
dig = sorted(glob.glob(os.path.join(ok.BR, "digital_top", "*.pdf")))       # that folder's one deck
dig = "digital_top/" + (os.path.basename(dig[0]) if dig else "digital_top_slides.pdf")
L = [
    ("What failed, in detail", "this file, from page %d" % pages.page(F[0] if F else "o28"), "page:" + (F[0] if F else "o28")),
    ("Comparator", "comparator/comparator_slides.pdf", "../comparator/comparator_slides.pdf"),
    ("How block layouts are made", "studies/layout_flow/layout_flow_slides.pdf", "../studies/layout_flow/layout_flow_slides.pdf"),
    ("Latch", "latch/SLIDES.md", "../latch/SLIDES.md"),
    ("Sampling sequencer", "sample_seq/SLIDES.md", "../sample_seq/SLIDES.md"),
    ("Ramp", "ramp_simple/SLIDES.md, SLIDES_PEX.md", "../ramp_simple/SLIDES.md"),
    ("Ramp current source", "ic_source/SLIDES.md, SLIDES_PEX.md", "../ic_source/SLIDES.md"),
    ("V$_{DD}$/2 reference", "midrail_ref/SLIDES.md, SLIDES_PEX.md", "../midrail_ref/SLIDES.md"),
    ("Ramp start level", "vrlo_ref/SLIDES.md, SLIDES_PEX.md", "../vrlo_ref/SLIDES.md"),
    ("Bias generator", "bias_gen/SLIDES.md, SLIDES_PEX.md", "../bias_gen/SLIDES.md"),
    ("Digital part and chip", dig, "../" + dig),
    ("Noise of one cell", "mixed_signal/cell_trannoise/README.md", "../../cell_trannoise/README.md"),
    ("Macro schematic and simulation", "mixed_signal/Analog_top/README.md", "../../Analog_top/README.md"),
    ("Macro layout, wiring, extraction", "mixed_signal/analog_layout/Analog_top/README.md", "../../analog_layout/Analog_top/README.md"),
    ("Robustness audit", "mixed_signal/analog_layout/Analog_top/AUDIT.md", "../../analog_layout/Analog_top/AUDIT.md"),
    ("Post-layout simulation of the macro", "mixed_signal/Analog_top/pex/README.md", "../../Analog_top/pex/README.md"),
    ("Chip", "chip_integration/README_merged.md", "../../../chip_integration/README_merged.md"),
    ("Source of every number here", "analog_top/SOURCES.md", "SOURCES.md"),
]
links = []
dy = 0.058
mid = (p.xl + p.xr) / 2
for half, x0, x1 in ((L[:9], p.xl, mid - 0.012), (L[9:], mid + 0.012, p.xr)):
    y = p.yc + 0.012
    K.table(fig, x0, x1, y, [[(a, ok.B), (b, {"color": ok.SCH, "size": 10.5})] for a, b, c in half],
            cols=[(0.0, "left"), (1.0, "right")], dy=dy, size=11.5)
    for i, (a, b, c) in enumerate(half):
        links.append((x0, y - (i + 1) * dy, x1, y - i * dy, c))
ok.strip(fig, p, "This report explains itself; these give the detail behind each slide.", h=0.055, size=13)
K.footnote(fig, "Paths that do not start with mixed_signal/ or chip_integration/ are under mixed_signal/block_report/. "
           "The specification of the chip is docs/PROTOTYPE_SPECIFICATION.md.")
ok.save(fig, 30, "more", links=links)
