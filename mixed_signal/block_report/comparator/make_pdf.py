"""Comparator block report -> comparator_slides.pdf (16:9), page helpers in ../pdf_kit.py.

Every number is copied from SLIDES.md, which names the run records and labels each number;
nothing is computed here. Figures come from fig/*.png (python ../make_all.py comparator/).

Run (host venv): source /root/github/asic_rd/asic/bin/activate && python make_pdf.py
"""
import os
import sys

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import pdf_kit as S  # noqa: E402

OUT = os.path.join(HERE, "comparator_slides.pdf")
F, P = S.F, S.P
R_TYP = "runs/comparator/20261130T034438Z (16/16)"
R_SCH = "runs/comparator-schematic/20261130T083601Z (50/50)"
R_PVT = "runs/comparator-pvt/20261130T191715Z (5 PASS / 2 FAIL)"
R_LAY = "runs/comparator-layout/20261217T050124Z (8/8)"
R_PEX = "runs/comparator-pex/20261217T050211Z (29/29)"

SLIDES = [
    ("1  Design", "Circuit: PMOS 5T OTA + three skewed inverters",
     "11 devices (ADR 0033); plate on inp, V_REF on inn; dout falls once at the decision",
     "fig/comparator_01_circuit.png",
     ["OTA kept device for device from the 12-device comparator (f003): pair 12 × 1 µm L 0.32, tail 11 fingers L 0.28 (11 : 1 to XREFP), loads 0.5 µm L 0.36.",
      "INV1 / INV3: strong NMOS 3 × 0.5 µm, weak PMOS 0.22 µm. INV2: strong PMOS 2 × 1 µm, weak NMOS 0.22 µm. All L 0.36 µm.",
      "Rule [U]: the device that makes the decision edge is strong, the other minimum width; the weak one only restores the idle level after the ramp reset.",
      "At 3.25 µA, inp = inn: tail 29.69 µA (design 33), INV1 23.17 µA (23*), INV2 / INV3 0. Drawing netlists back 11/11."],
     R_SCH),

    ("1  Design", "Sizing the inverters (size.py)",
     "INV1 / INV3 trip at V_GS of the OTA load (0.943 V), so they flip as the OTA crosses balance",
     "fig/comparator_02_sizing.png",
     ["Stage A: DC trip of 48 n-type and 36 p-type candidates at five PVT cells. Chosen n-type n3_p0.22: trip 0.955 V, worst error 105 mV.",
      "The p-type target (V_DD − V_SG of the tail, 2.455 V) is out of reach: 24 PMOS fingers still miss by 166 mV. The whole ladder goes to stage B.",
      "Stage B: all 128 combinations on the charge-path bench (4.5 / 40.5 LSB, tt and ss/85/3.0, 1.931 µA): all keep one dout fall, 127 meet 12.5 ns.",
      "Pick n3_p0.22 / p2_n0.22 / n3_p0.22: worst 8.33 ns, 2.04 µm²; the fastest and the smallest. More INV2 PMOS only loads outb."],
     "comparator/data/stage_a.csv, stage_b.csv, sizing.json (size.py)"),

    ("1  Design", "One decision",
     "dout falls 4.89 ns after the plate crosses the static trip at 3.25 µA, 6.42 ns at 1.931 µA",
     "fig/comparator_03_waveform.png",
     ["Pre-layout comparator_d on the PEX bench: 54.52 fF MIM, ADR 0025 ramp, 40.5 LSB, typical, dout 10 fF.",
      "Static trip inp − V_REF = −2.60 mV at 3.25 µA, +0.10 mV at 1.931 µA: a systematic offset, signal-independent (a pedestal).",
      "outa is still near 1 V when dout falls: INV1 flips while the OTA is near balance.",
      "This netlist has the drawn S/D geometry; the block bench (slide 5) is 0.37-0.50 ns faster."],
     "runs/comparator-pex/20261217T050211Z (pre-layout)"),

    ("2  Results", "Typical results against the gates",
     "Every gate passes: 5.92 ns at the ideal 1.931 µA against 12.5 ns, 2.3× faster than the 12-device cell",
     "fig/comparator_04_results.png",
     ["Delay from the static trip 5.92 ns at 4.5 / 40.5 / 128.5 / 250.5 LSB (12-device 13.44); at 3.25 µA 4.52 ns (9.39).",
      "Noise at the pins 0.163 mV (< 1.2 mV); offset level dependence ≤ 0.0028 LSB at 3 cells (≤ 0.1); MC 200/200 crossed.",
      "σ(V_OS) 9.47 mV = 1.69 LSB (12-device 1.62); dout fall 0.54 ns; conversion power 63.7 µW (63.6).",
      "At 3.25 µA: tracking 185 µW (12-device 283), converting 109 µW; gain 116.3 dB."],
     R_TYP + ", " + R_SCH),

    ("2  Results", "PVT, 45 cells",
     "45/45 cells meet 12.5 ns at both biases: worst 8.33 ns at 1.931 µA, 6.53 ns at 3.25 µA",
     "fig/comparator_05_pvt.png",
     ["1.931 µA: 4.18-8.33 ns, worst ss/85/3.0 (12-device: 12.01-15.03 ns, 5/45). 3.25 µA: 3.23-6.53 ns.",
      "45/45: noise ≤ 0.192 mV, armed, one dout fall over the whole conversion, level spread ≤ 0.010 ns.",
      "dout fall ≤ 1.83 ns (6 ns waived); power ≤ 79.8 µW.",
      "Systematic trip offset −2.41..+2.08 mV (12-device +0.24..+0.51): it moves with temperature, a pedestal calibrated at the operating temperature."],
     R_PVT),

    ("2  Results", "Mismatch",
     "σ(V_OS) 1.5-2.0 LSB and a pure pedestal; offset_lin still FAILs on one sample undecided at 4.5 LSB",
     "fig/comparator_06_mc.png",
     ["ngspice MC, 100 samples at 7 corner cells: 8.02-10.03 mV = 1.53-1.96 LSB (12-device 1.38-1.84 LSB, same OTA).",
      "offset_lin (ADR 0015): 30 samples × 4 levels × 7 cells; level dependence ≤ 0.0058 LSB (gate 0.1).",
      "offset_lin " + F + " on its 'every sample decided' clause: one −4.8 LSB sample at ss/85/3.0 and ss/0/3.0 is low at the ramp start at 4.5 LSB.",
      "4.5 LSB lies in the pre-roll below the 0.5 V window; stimulus or clause: a user decision. The 12-device cell failed the same way."],
     R_PVT),

    ("3  Layout", "comparator_sk: layout and post-layout delay",
     "DRC/LVS clean at 521.7 µm²; extracted 8.09 ns at tt / 3.25 µA, 4.41 ns inside the 12.5 ns budget",
     "fig/comparator_07_pex.png",
     ["26.77 × 19.49 µm, 62 fingers incl. 13 dummies; KLayout gf180mcu.drc 0 (8 density rules reported only); KLayout LVS match; 18/18 on their nets; swapped-pin control rejected; two cuts on every via and gate connection.",
      "Pre → extracted: tt 3.25 µA 4.89 → <b>8.09 ns</b> " + P + "; ss/85/3.0 6.83 → 10.89; ff/0/3.6 3.45 → 5.95; tt 1.931 µA 6.42 → 10.75 ns (all < 12.5).",
      "Still pass at all four: one dout fall 16/16, noise 134-154 µV, code-offset spread ≤ 0.0005 LSB.",
      "Plate kick 0.28 → 1.29 mV, α 0.833 → 0.854; DC trip unchanged (−2.60 mV)."],
     R_LAY + ", " + R_PEX),

    ("3  Layout", "Where the layout delay comes from",
     "outa's wiring capacitance to quiet nets costs half of the 3.20 ns; 0.5 ns is the drawn junctions",
     "fig/comparator_08_pex_sens.png",
     ["From 8.09 ns, one part removed at a time (not additive): all wiring C −2.59; pre-layout junctions −0.49; no dummies −0.11 ns.",
      "Per net: outa −1.71, outb −0.88, tail −0.56, left −0.24, outc −0.19 ns.",
      "Pairs: outa–vss −0.84, outa–tail −0.52, outb–vss −0.35, outa–outb −0.27 ns; inp–outa and outa–outc help (+0.09, +0.08).",
      "Extracted C: outa 7.16 fF (3.70 to vss, 2.41 to tail), outb 4.11, outc 3.40, dout 2.23; plate 5.19 fF (1.37 to inn)."],
     R_PEX),

    ("3  Layout", "How the layout got there",
     "562 → 522 µm² and 8.12 → 7.74 ns with single cuts; two cuts per connection then cost 0.35 ns: 8.09 ns",
     "fig/comparator_09_layout_steps.png",
     ["1: opt12 ported, columns aligned: 562.3 µm², 8.12 ns. 2a: rows packed, layout " + F + " (M2.2a); 2b: left column one pitch from inn: 533.4 µm², 7.90 ns, kick 2.20 mV.",
      "3: shield between outb and outc: outb–outc 0.656 → 0.196 fF, 7.78 ns.",
      "4: PB straps, plate next to the diffusion: inp–outa 0.355 → 0.250 fF, kick 2.20 → 1.21 mV, 7.73 ns.",
      "5a: gaps 0.5 / 0.5 µm, layout " + F + " (no room for the shield); 5b: 0.7 / 0.5 µm: 521.7 µm², 7.74 ns.",
      "Final: two cuts on every via and gate connection: 521.7 µm², 8.09 ns, kick 1.29 mV."],
     "data/layout_steps.json (12 runs of 2026-11-30, two of 2026-12-17); analog_layout/misc/REPORT_SK.md"),

    ("4  Context", "Bias requirement",
     "0.8× the ideal bias (the smallest scale tested) is enough at every PVT cell",
     "fig/comparator_10_bias.png",
     ["Smallest tested multiple of 1.931 µA giving ≤ 12.5 ns at 4.5 and 40.5 LSB: 0.8× at 45/45 cells, deck and drawn S/D geometry alike.",
      "The 12-device cell needed 1.2-1.6× (worst ss/85/3.6, drawn geometry).",
      "The earlier bias_gen conflict (delivered ÷ required 0.896 for the 12-device cell) is gone: re-run 2026-12-22, ≥ 1.50 at all 135 cells, delay on the generator ≤ 8.03 ns.",
      "Pre-layout only; extracted, typical at 1.931 µA is 10.75 ns."],
     R_TYP + ", bias phase; runs/bias-gen/20261222T015024Z (45/45)"),

    ("4  Context", "In the four-cell macro (Analog_top v9)",
     "Codes 16 / 79 / 158 / 237; the trip offset is a pedestal that moves about one code from 0 to 85 °C",
     "fig/comparator_11_macro.png",
     ["Typical (90/90): codes 16 / 79 / 158 / 237 (v8 17 / 80 / 159 / 238). dout falls ~17.9 ns before the plate crosses V_REF: ≈ 2 mV below V_REF, −0.57 count, calibrated out.",
      "45 PVT cells: every functional gate " + P + "; codes −1..+1 of typical (+1 at 0 °C, −1 at 85 °C). Over-voltage " + F + " 3.335 V at a 3.6 V supply, waived (ADR 0034): the ramp end, not the comparator.",
      "Tracking AVDD 1069 µW (v8 1466); over the ramp 777 µW.",
      "One-cell noise with the extracted comparator 0.0547 / 0.0574 LSB at codes 16 / 240 (share 0.25), 37/37 " + P + "; comparator alone 0.0288 LSB at code 16. Schematic 0.0552 / 0.0495 LSB (that run " + F + ": lost runs, c240 reltol).",
      "Extracted macro: " + P + " at tt and ff/0/3.6 (tt codes 18 / 81 / 160 / 239); " + F + " at ss/85/3.0, plate-error spread 0.451 > 0.25 LSB."],
     "runs/: analog-top/20261217T014027Z, analog-top-pvt/20261130T083549Z, cell-trannoise-pex-mars/20261222T063422Z, cell-trannoise/20261130T083549Z, analog-top-pex/20261217T181502Z, T181508Z"),
]

OPEN = [
    "<b>offset_lin clause.</b> One MC sample undecided at the 4.5 LSB stimulus, in the pre-roll below the 0.5 V window: change the stimulus or the clause (user decision).",
    "<b>Bottom-plate over-voltage</b> in the macro: 3.335 V > 3.3 V at the 3.6 V cells. Set by the ramp end; the layout's 1.29 mV plate kick adds to it. Waived (ADR 0034).",
    "<b>Not run on comparator_sk:</b> PEX at the worst PVT cells, mismatch on the extracted netlist, a second extractor; supply IR drop (vss wiring 15.0 kΩ summed).",
    "<b>Extracted macro at slow corners:</b> plate-error spread 0.451 LSB > 0.25 at ss/85/3.0. The 33 PVT cells outside tt, ff/0/3.6 and ss, mismatch and noise are not run on the extracted macro.",
    "<b>Budget (ADR 0032, proposed):</b> 12.5 ns met at both biases before and after layout, so the decision no longer blocks the comparator.",
    "<b>Trip offset drifts with temperature</b> (about 1 code from 0 to 85 °C): calibrate the pedestal at the operating temperature.",
]


def title_page(doc):
    page = doc.new_page(width=S.W, height=S.H)
    page.draw_rect(pymupdf.Rect(0, 0, S.W, S.H), color=None, fill=S.ACCENT)
    S.html(page, pymupdf.Rect(70, 120, S.W - 70, 340), """
<div style='color:white'>
<div style='font-size:28pt;font-weight:bold'>Comparator: block report</div>
<div style='font-size:17pt;margin-top:8pt'>PMOS 5T OTA + three skewed inverters (ADR 0033), its layout comparator_sk, and the macro around it</div>
<div style='font-size:12pt;margin-top:22pt;color:#dfe7f3'>
GF180MCU (gf180mcuD, Ciel 792ef670) · mixed_signal/comparator · analog_layout/misc (comparator_sk) · Analog_top v9</div>
</div>""")
    S.html(page, pymupdf.Rect(70, 410, S.W - 70, 500), """
<div style='color:#c9d6ea;font-size:9.5pt'>
Status of 2026-12-22, from run records of 2026-11-30 to 2026-12-22. Condensed from mixed_signal/block_report/comparator/SLIDES.md,
which labels every number and names its record; each page footer names the record of that page.</div>""")


def open_page(doc, n, total):
    page = doc.new_page(width=S.W, height=S.H)
    S.header(page, "5  Open", "What is still open for the comparator",
             "The cell passes every gate except one offset_lin clause; the extracted macro misses its plate-error gate at the slow corner")
    S.html(page, pymupdf.Rect(S.M, 100, S.W - S.M, S.H - 32),
           f"<div style='font-size:11.5pt'>{S.bullets(OPEN)}</div>")
    S.footer(page, "SLIDES.md (Not covered), ADR 0034, analog_layout/misc/REPORT_SK.md (Known limits), docs/VERIFICATION_MATRIX.md",
             n, total)


def main():
    S.HERE = HERE          # figures are relative to this folder
    doc = pymupdf.open()
    total = len(SLIDES) + 2
    title_page(doc)
    for i, s in enumerate(SLIDES):
        S.slide(doc, s, i + 2, total)
    open_page(doc, total, total)
    doc.set_metadata({"title": "Comparator block report",
                      "subject": "GF180MCU waveform-sampler comparator, ADR 0033, layout comparator_sk"})
    doc.save(OUT, garbage=4, deflate=True)
    print(f"wrote {OUT}: {doc.page_count} pages, {os.path.getsize(OUT) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
