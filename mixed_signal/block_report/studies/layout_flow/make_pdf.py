"""Layout-flow slide show -> layout_flow_slides.pdf (16:9), page helpers in ../../pdf_kit.py.

Every number is copied from SLIDES.md, which names the run records; nothing is computed
here. Figures come from fig/*.png (python ../../make_all.py layout_flow/).

Run (host venv): source /root/github/asic_rd/asic/bin/activate && python make_pdf.py
"""
import os
import sys

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import pdf_kit as S  # noqa: E402

OUT = os.path.join(HERE, "layout_flow_slides.pdf")
F, P = S.F, S.P
LABEL = "  ·  <b>Study, not the chip's cell</b>"
L12 = "runs/comparator-layout/20261120T195710Z (7/7), runs/comparator-pex/20261120T195807Z"

SLIDES = [
    ("1  Tools", "Four tools, each with one job",
     "A person writes the rules and judges the result; tools draw, route and check",
     "fig/layout_flow_01_flow.png",
     ["<b>gdsfactory</b>: a Python library. A cell is a function (@gf.cell) that returns polygons on named layers, written as GDS. "
      "The gf180mcu plugin gives the layer map. Its transistors are not used: a matched row needs fingers of two devices in one diffusion, "
      "and the plugin FETs fail M1.2a (ADR 0008).",
      "<b>LibreLane</b>: the open RTL-to-GDS flow around OpenROAD. Here it runs 8 steps: places three row macros where the script says and routes between them.",
      "<b>KLayout + PDK decks</b> (gf180mcu.drc, run_lvs.py): every DRC/LVS verdict. Magic is never the verdict.",
      "<b>kpex + ngspice</b>: what the wires cost in ns.",
      "<tt>STAGE=opt12 ./scripts/sim.sh comparator-layout</tt>, then <tt>./scripts/sim.sh comparator-pex</tt>."],
     "ADR 0030; scripts/run-comparator-layout.sh"),

    ("2  Drawing", "Step 1: a person writes the row description",
     "The matching is decided in a data structure before any shape exists",
     "fig/layout_flow_02_rows.png",
     ["ROWS: a row is a list of segments; a segment is one diffusion, [net, (device, gate), net, …], neighbouring fingers sharing the diffusion between them.",
      "Pair in two rows ABBAAB / BAABBA, common centroid in x and y, 2 dummies per end.",
      "Mirror loads: single fingers, same orientation, between dummies. Bias mirror 11 : 5 : 1 by finger count, interleaved.",
      "64 fingers = 13 devices + 15 dummies; the dummies are devices in the LVS reference (no dummy waiver in the deck)."],
     L12),

    ("2  Drawing", "Step 2: each finger becomes shapes, from DRC numbers",
     "Every coordinate is computed from gf180mcu.drc values; nothing is placed with a mouse",
     "fig/layout_flow_03_finger.png",
     ["Gate i at x0 + SD_END + i·(L + SD); S/D contact columns between the gates.",
      "SD 0.52 = CO.7 0.15 + CO 0.22 + 0.15; SD_END 0.44; contact 0.22 at pitch 0.47; M1 column 0.34; strap pitch 0.70 = 0.38 + M2.2a 0.28.",
      "S/D column → M1 → via1 → its net's M2 track (or into the rail). Gate poly → its net's M1 strap, contacted there.",
      "Change L, W or a finger and every shape follows: a new layout is a re-run, never a GDS edit.",
      "Drawn from the generator's own rectangles; the host run reproduces the record (26.57 × 19.49 µm, cuts 79/40/4)."],
     "mixed_signal/analog_layout/misc/gfp_misc/cells/comparator_d.py constants; " + L12),

    ("2  Drawing", "Step 3: wires placed by a rule (interval colouring)",
     "Straps share a level only if they cannot touch; a person may pin a level",
     "fig/layout_flow_04_levels.png",
     ["Each strap spans its first to last contact (and its M3 vertical); sorted by left end, it takes the lowest level ≥ 0.45 µm clear of the others, else a new level.",
      "N row: vss 0, left 1 (overlaps vss), outa 2, outb back on 0.",
      "Dashed = fixed by a person: outb 0 / outc 2 kept the buffer straps apart (outb–outc 0.545 → 0.363 fF); plate inp outermost, quiet inn next to the diffusion.",
      "Two wires overlapping on one level stop the generator: no GDS is written."],
     "data/opt12_geometry.json level_calls (the generator's own _levels); REPORT_OPT12.md step 2"),

    ("2  Drawing", "The whole cell, layer by layer",
     "comparator_opt12: 26.57 × 19.49 µm = 517.8 µm², drawn entirely by the generator",
     "fig/layout_flow_05_buildup.png",
     ["Rows N, PB, PA, P2 from the bottom; M1 rails over the taps; Metal4 straps at both edges for the chip power grid.",
      "One M3 vertical per net that spans rows; grounded M3 shields between outa/left, outa/bst, outb/outc, outc/dout.",
      "Pins: inp, dout on M3 at the bottom; inn, ibias at the top.",
      "via1/2/3 79/40/4, 62 side-tap contacts."],
     L12),

    ("3  LibreLane", "Path B: gdsfactory rows, LibreLane routing",
     "Only GDS and LEF cross the boundary: OpenROAD sees boxes with pins and cannot touch a device",
     "fig/layout_flow_06_librelane.png",
     ["Same ROWS; each row a complete macro with one Metal3 pin per net on the 0.56 µm grid.",
      "build_pnr.py: LEF (SIZE, pins, OBS on M1/M2 everywhere and M3 except at pins), black-box Verilog, top netlist, config.yaml with the macro positions.",
      "Steps: Yosys elaborate → Floorplan → ManualMacroPlacement → IOPlacement → GlobalRouting → DetailedRouting → TrDRC → StreamOut. Verdict: the PDK deck via signoff.py.",
      "Scripted: devices, in-row wires, pins, floorplan. OpenROAD: die pin positions and every wire between rows.",
      "comparator_pnr: die 2028.4 µm², 194 µm routed, route DRC 0, KLayout DRC 0, LVS match."],
     "runs/comparator-layout/20261113T094127Z (37/37); ADR 0030 (after K. Guan, ICCAD 2026)"),

    ("4  Checks", "Why a layout that leaves the flow is DRC/LVS correct",
     "It is not trusted because a generator drew it; every run is checked, and a FAIL stops it",
     "fig/layout_flow_07_checks.png",
     ["Finger check (build.py): gate, S/D nets, L, ΣW and nf per device against analog_top.spice, before any tool.",
      "DRC: gf180mcu.drc; the 8 die-density rules are reported, not judged at cell level.",
      "LVS pairs nets by topology, so swapped inp/inn still matched (CMP_LP, ADR 0010): pin_names.py reads every device by net name, and a label-swapped copy must fail it.",
      "A real catch: comparator_opt step 1, first try, 8 DRC violations (M2.2a 6, M3.2a 2): " + F + ", not used.",
      "PEX: 13.75 ns > 12.5 ns at typical / 3.25 µA → " + F + "."],
     "runs/comparator-layout/20261120T195710Z, 20261115T001702Z; runs/comparator-pex/20261120T195807Z"),

    ("4  Checks", "Clean is not the same as good",
     "Seven layouts, all DRC/LVS clean with every device on its nets: one met the delay, one does not work",
     "fig/layout_flow_08_layouts.png",
     ["Extracted typical delay 12.47 ns (comparator_opt) to 16.46 ns (comparator_pnr2).",
      "comparator_pnr1 is clean but dout falls more than once at tt and ff: functionally broken.",
      "comparator_pnr is faster (13.15 vs 15.74 ns) only because the router put outb next to the plate: positive feedback, a 1.42 mV kick, not asked for, moves on a re-route.",
      "DRC and LVS cannot see any of this. PEX finds it; a person judges it."],
     "runs/comparator-pex/20261113T094422Z, 20261115T011534Z, 20261120T195807Z"),

    ("5  Human in the loop", "The person in the loop, measured",
     "One rule change, one layout run and one PEX run per point; the person reads the sensitivity and keeps or reverts",
     "fig/layout_flow_09_iterations.png",
     ["Every step DRC 0, LVS match; only the delay moves.",
      "comparator_opt: step 6 took 1.2 fF off outa for 0.09 ns; the sensitivity pointed at outa–outb; one grounded M3 wire (step 7) gave 12.47 ns.",
      "comparator_opt12: per-pair sensitivity showed 0.055 fF plate–bst cost 0.95 ns; moving the inp pin to the bottom edge took 14.63 → 13.84 ns. Steps 4 and 6 tried and reverted.",
      "Final 13.75 ns > 12.5 ns. Superseded: the chip's comparator_sk (ADR 0033) takes 8.09 ns."],
     "REPORT_OPT.md, REPORT_OPT12.md step tables (runs in data/records.json)"),
]

OWNS = [
    "<b>Owns:</b> the row description (matching, order, dummies), the floorplan rules, every pinned level, shield and pin edge, keep or revert, the budget decision.",
    "<b>Reads after every run:</b> the KLayout render; the REPORT lines (levels, via counts, vertical lengths, inp/inn distance from the pair centre); the PEX per-net and per-pair sensitivity.",
    "<b>Writes down:</b> each rule's reason as a comment in the generator; the 'what changed and why' and step tables with run records (REPORT_OPT12.md); the decision (ADR 0030).",
    "<b>Never:</b> edits a GDS by hand, or uses a GDS whose run has a FAIL in DRC, LVS or the name check.",
    "<b>Not run yet:</b> PEX at the worst PVT cells; mismatch on the extracted netlist; wiring R (kpex 0.3.12 writes 0 Ω, bound 6.60 ps). The chip's comparator_sk is checked inside the wired macro (DRC 0, antenna 0, LVS match).",
]


def title_page(doc):
    page = doc.new_page(width=S.W, height=S.H)
    page.draw_rect(pymupdf.Rect(0, 0, S.W, S.H), color=None, fill=S.ACCENT)
    S.html(page, pymupdf.Rect(70, 120, S.W - 70, 340), """
<div style='color:white'>
<div style='font-size:14pt;font-weight:bold'>Study, not the chip's cell</div>
<div style='font-size:28pt;font-weight:bold'>How the comparator layout is drawn</div>
<div style='font-size:17pt;margin-top:8pt'>gdsfactory + LibreLane, checked by the PDK's KLayout decks, steered by a person</div>
<div style='font-size:12pt;margin-top:22pt;color:#dfe7f3'>
GF180MCU (gf180mcuD, Ciel 792ef670) · comparator_opt12 (previous 12-device comparator, retired by ADR 0033) ·
mixed_signal/analog_layout/misc</div>
</div>""")
    S.html(page, pymupdf.Rect(70, 410, S.W - 70, 500), """
<div style='color:#c9d6ea;font-size:9.5pt'>
Runs of 2026-11-13 to 2026-11-20, text of 2026-12-22. From mixed_signal/block_report/studies/layout_flow/SLIDES.md; every number comes from the
run record in the page footer. The layout drawings are the generator's own rectangles, reproduced on
the host (same size, via counts and levels as the recorded build).</div>""")


def text_page(doc, n, total):
    page = doc.new_page(width=S.W, height=S.H)
    S.header(page, "5  Human in the loop" + LABEL, "What the person owns, and how the layout stays understood",
             "The machine guarantees DRC/LVS; the person owns intent, judgment and the record")
    S.html(page, pymupdf.Rect(S.M, 100, S.W - S.M, S.H - 32),
           f"<div style='font-size:11.5pt'>{S.bullets(OWNS)}</div>")
    S.footer(page, "REPORT_OPT12.md (Known limits), ADR 0030, ADR 0032", n, total)


def main():
    S.HERE = HERE          # figures are relative to this folder
    doc = pymupdf.open()
    total = len(SLIDES) + 2
    title_page(doc)
    for i, s in enumerate(SLIDES):
        S.slide(doc, (s[0] + LABEL,) + s[1:], i + 2, total)
    text_page(doc, total, total)
    doc.set_metadata({"title": "Comparator layout flow: gdsfactory + LibreLane",
                      "subject": "GF180MCU waveform-sampler comparator layout"})
    doc.save(OUT, garbage=4, deflate=True)
    print(f"wrote {OUT}: {doc.page_count} pages, {os.path.getsize(OUT) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
