# Comparator: block report slides

Cell `comparator` (`mixed_signal/comparator`, ADR 0033, 2026-11-29; designed
2026-11-21 as `comp_swap`): the PMOS 5T OTA of the previous 12-device
comparator, kept device for device, followed by three plain skewed inverters
INV1 (strong N), INV2 (strong P), INV3 (strong N). 11 devices. The floating
plate is on **inp**, V_REF on **inn**, and dout falls once at the decision.
Its macro form `comparator_d` (used by `Analog_top` v9) adds the bias diode
XREFP. Layout `comparator_sk`. Labels: [M] measured (run named), [U] user,
[P] PDK, [D] derived, [A] assumed, [C] contract.

In the metric lines `sw` is this cell and `base` the previous 12-device
comparator (frozen in `comparator/ref/comparator_12dev.spice`), run through
the same benches for comparison.

Rebuild: `python extract.py` (reads the run records below), then
`python ../make_all.py comparator/`, then `python make_pdf.py` for
`comparator_slides.pdf`. Figures read only `data/`.

Records used (schematic runs of 2026-11-30 UTC; layout of 2026-12-17, two cuts per connection):

| Record | Run | Verdict |
| --- | --- | --- |
| typical gates, offset_lin (3 cells), bias table | `runs/comparator/20261130T034438Z` | 16 / 16 PASS |
| drawing, design currents, gain / power at 3.25 µA | `runs/comparator-schematic/20261130T083601Z` | 50 / 50 PASS |
| 45-cell PVT, ngspice MC and offset_lin at 7 cells | `runs/comparator-pvt/20261130T191715Z` | 5 PASS / 2 FAIL (offset_lin and its summary line) |
| layout `comparator_sk` | `runs/comparator-layout/20261217T050124Z` | 8 / 8 PASS |
| post-layout, pre vs `comparator_sk` | `runs/comparator-pex/20261217T050211Z` | 29 / 29 PASS |
| layout steps (slide 9) | 7 `comparator-layout` and 5 `comparator-pex` runs of 2026-11-30, then the two of 2026-12-17 above, named in `data/layout_steps.json` | 2 layout steps FAIL by design (`REPORT_SK.md`) |
| in the macro (slide 11) | `runs/analog-top/20261217T014027Z`, `runs/analog-top-pvt/20261130T083549Z` | 90 / 90; 7 PASS / 2 FAIL (over-voltage, waived by ADR 0034) |
| cell noise, extracted `comparator_sk` in the cell (slide 11) | `runs/cell-trannoise-pex-mars/20261222T063422Z` | 37 / 37 PASS |
| cell noise, schematic (slide 11) | `runs/cell-trannoise/20261130T083549Z` | FAIL (lost runs, c240 reltol) |
| inverter sizing (slide 2) | `comparator/size.py`: `data/stage_a.csv`, `stage_b.csv`, `sizing.json` | a search, not a gate (VERIFICATION.md row 1) |

Two biases appear in this deck. Keep them apart:
- the gate bias is the ideal **1.931 µA** into one tail finger [D]. The block's delay gate is judged there.
- the macro bias is **3.25 µA**, bias_gen's design output, 1.683x [D] (ADR 0017). The PEX gate is judged there.

Whether the 12.5 ns budget applies at the ideal bias or at the macro's bias is
ADR 0032 (proposed, user decision). This cell meets it at both, before and
after layout, at every condition simulated.

## 1. Circuit

![](fig/comparator_01_circuit.png)

**11 devices: PMOS 5T OTA and three skewed inverters; plate on inp**

- Devices [D] (`comparator.spice`, written by `size.py PHASE=SELECT`). Every L is at most 0.36 µm:
  - OTA, from the 12-device comparator's record f003 [M]: pair 12 x 1 µm at L 0.32, tail 11 fingers at L 0.28 (11 : 1 to the 1-finger diode XREFP), mirror loads 0.5 µm at L 0.36;
  - INV1 and INV3: strong NMOS 3 x 0.5 µm, weak PMOS 0.22 µm; INV2: strong PMOS 2 x 1 µm, weak NMOS 0.22 µm; all L 0.36.
- Sizing rule [U] (2026-11-21): the device that makes the decision edge is strong, the other one minimum width. outa rises, INV1's NMOS pulls outb down, INV2's PMOS pulls outc up, INV3's NMOS makes dout fall. The weak devices only restore the idle level after the ramp reset.
- Hookup: inp = V_BOT, the floating plate that S0' (netlist S2) freezes first. It drives XINP, whose drain is the mirror's diode node `left`. inn = V_REF (V_DD/2 from midref).
- Design currents at the macro's 3.25 µA [D] (`comparator/intent.py`): tail 33 µA, pair and loads 16.5 µA, INV1 23 µA* (* while tracking only). INV2 and INV3 carry no current at 3.25 µA, so they have no marker.
- ngspice at 3.25 µA with inp = inn [M] `runs/comparator-schematic/20261130T083601Z`:
  - tail 29.69 µA (-10.0 %), pair 14.84 µA, INV1 23.17 µA (+0.8 %), INV2 0.000, INV3 0.000 µA;
  - at 1.931 µA INV2 conducts as well (30.50 µA): at exact balance the chain parks near INV1's trip, and which later stage also conducts depends on the bias;
  - all within the 20 % sanity bound; the drawing netlists back to `comparator.spice`, 11 / 11 devices.

## 2. Sizing the inverters

![](fig/comparator_02_sizing.png)

**INV1 / INV3 trip at V_GS of the OTA load, so they switch as the OTA crosses balance; the transient picked the smallest combination**

Method [M] `comparator/size.py` (README "How it was sized"), every L 0.36 µm [U]:

- OP: the OTA alone at balance at five PVT cells. outa = left = V_GS(load) = **0.943 V** at typical [M] (`sizing.json`; V_TH 0.657, V_DSAT 0.277 V). An inverter whose strong NMOS switches at that level flips as the OTA crosses balance: outa does not have to swing first.
- Stage A (left): DC trip of 48 n-type and 36 p-type candidates [M] (`stage_a.csv`). Score: the worst |trip − target| over the five cells.
  - n-type shortlist: the four closest to V_GS(load). Chosen **n3_p0.22**: trip 0.955 V typical, worst error 105 mV, 0.62 µm² gate area [M]. No candidate is inside the 60 mV tolerance at all five cells.
  - p-type: its target, V_DD − V_SG of the tail (2.455 V), is out of reach. 24 PMOS fingers against a minimum NMOS still miss by 166 mV [M]. The whole skew ladder goes to stage B.
- Stage B (right): all 128 INV1 x INV2 x INV3 shortlist combinations on bench.py's charge-path bench at 4.5 / 40.5 LSB, typical and ss/85/3.0, ideal 1.931 µA [M] (`stage_b.csv`). All 128 keep the single dout fall; 127 meet 12.5 ns (one is at 12.51 ns).
  - Objective: the worst delay; ties within 0.1 ns go to the smaller gate area.
  - Pick: **n3_p0.22 / p2_n0.22 / n3_p0.22**, worst 8.33 ns at ss/85/3.0, 2.04 µm² for the three inverters [M]. It is the fastest and the smallest. More PMOS in INV2 only loads outb and slows INV1's edge.
- The OTA is not re-sized here: its fingers are the 12-device comparator's f003 (power x footprint search, archived in `comparator_bkp/comparator_12dev`).

## 3. One decision

![](fig/comparator_03_waveform.png)

**The plate crosses the static trip; dout falls 4.89 ns later at 3.25 µA, 6.42 ns at 1.931 µA**

- Bench: the pre-layout `comparator_d` on the comparator-pex bench. It has the 54.52 fF MIM, the ADR 0025 ramp, 40.5 LSB, typical 27 °C 3.3 V, and 10 fF on dout. The waveform files are `pex/work/pre_{tt,tti}/tran_40.5/tran.csv`. Re-read by `extract.py`, they reproduce the record's 4.89 / 6.42 ns within 0.05 ns [M] `runs/comparator-pex/20261217T050211Z`.
- Static trip: inp − V_REF = **−2.60 mV** at 3.25 µA and +0.10 mV at 1.931 µA [M]. The systematic offset comes from INV1's trip against the OTA's balance level, and it depends on the bias. Its level dependence is gated and passes: it is a pedestal (slides 4, 6).
- outa moves slowly and is still near 1 V when dout falls: INV1 flips while the OTA is still near balance, by design.
- This bench gives 4.89 ns. The block bench gives 4.52 ns at 3.25 µA and 5.92 ns at 1.931 µA (slide 4). The difference is the drawn S/D junction geometry on this netlist: the schematic run with that geometry gives 6.37 ns at 1.931 µA [M] `runs/comparator-schematic/20261130T083601Z` (xtb, S/D geometry).

## 4. Typical results against the gates

![](fig/comparator_04_results.png)

**Every gate passes at typical: delay 5.92 ns at the ideal 1.931 µA against 12.5 ns, 2.3x faster than the 12-device cell**

Block bench, typical, ideal 1.931 µA, dout 10 fF, ADR 0025 grid. Values from [M] `runs/comparator/20261130T034438Z` (16 / 16 PASS) unless noted:

- Delay from the static trip: 5.92 ns at 4.5 / 40.5 / 128.5 / 250.5 LSB, against ≤ 12.5 ns [U] (1/4 count). Spread 0.000 ns (≤ 5 ns).
- Noise at the pins 0.163 mV, gate < 1.2 mV [U].
- Offset signal-independence (ADR 0015): the code offset moves at most 0.0006 / 0.0028 / 0.0003 LSB at tt, ss/85/3.0 and ff/85/3.6 (30 samples each, none undecided); gate 0.1 LSB.
- Other gates: size (netlists equal the sizing record), dout armed at the ramp start, one falling crossing per level (plate +1.48..+1.54 V), MC 200 / 200 crossed, harness (the 12-device cell reproduces its 13.4439 ns record), faster (5.92 < 13.44 ns), bias table complete.
- Reported, this cell / the 12-device cell:
  - delay at 3.25 µA: 4.52 / 9.39 ns;
  - latency from the ideal ramp crossing: 7.14 / 15.24 ns, a level-independent pedestal of 0.14 count;
  - dout fall 10-90 %: 0.54 / 0.39 ns (6 ns waived, ADR 0015);
  - α at the trip: 0.837 / 0.845;
  - σ(V_OS) (200 MC samples): 9.47 mV = 1.69 LSB / 9.20 mV = 1.62 LSB;
  - mean power over the conversion: 63.7 / 63.6 µW.
- At 3.25 µA [M] schematic run: static power 109 µW converting (±50 mV), 185 µW while tracking (inp = inn; the 12-device cell 283 µW); gain 44.9 · 36.5 · 31.7 · 32.9 V/V = 116.3 dB.

## 5. PVT, 45 cells

![](fig/comparator_05_pvt.png)

**All 45 cells meet 12.5 ns at both biases: worst 8.33 ns at 1.931 µA, 6.53 ns at 3.25 µA**

All values are from [M] `runs/comparator-pvt/20261130T191715Z`. The 45 cells are 5 corners x 0/27/85 °C x 3.0/3.3/3.6 V. The bias is constant over PVT.

- Delay from the static trip at 1.931 µA: 4.18-8.33 ns, 45/45 within 12.5 ns, worst ss/85 °C/3.0 V. Reported, not gated (ADR 0015). The 12-device cell on the same bench: 12.01-15.03 ns, 5/45.
- At 3.25 µA: 3.23-6.53 ns, worst ss/27/3.0 (12-device: up to 10.73 ns).
- Gates passed at every cell (45/45): noise at the pins at most 0.192 mV (ff/85/3.6), gate < 1.2 mV; armed; one falling dout crossing over the whole conversion; level spread at most 0.010 ns.
- dout fall at most 1.83 ns (ff/85/3.6; 6 ns waived, ADR 0015). The 12-device cell's worst was 0.50 ns.
- Reported:
  - systematic trip offset −2.41..+2.08 mV (12-device +0.24..+0.51 mV). INV1's trip tracks V_GS(load) to about 100 mV over PVT, divided by the OTA gain. It is a pedestal, but one that moves with temperature: about 1 LSB from 0 to 85 °C (slide 11);
  - α 0.825-0.847; mean power at most 79.8 µW;
  - latency from the ideal ramp crossing −14.48..21.15 ns.
- The plate reaches at most 3.405 V by count 260 on this bench, with no device limit gated here. The macro's over-voltage verdict is Analog_top's (slide 11).

## 6. Mismatch

![](fig/comparator_06_mc.png)

**σ(V_OS) is 8-10 mV at the pins (1.5-2.0 LSB), like the 12-device cell; the offset is a pure pedestal, but one sample never decides at 4.5 LSB**

- σ(V_OS) at the pins over 7 corner cells, ngspice, 100 samples each [M] `runs/comparator-pvt/20261130T191715Z`:
  - this cell 8.02-10.03 mV = 1.53-1.96 LSB with each cell's α and LSB (worst ss/0/3.0);
  - the 12-device cell 8.44-10.16 mV = 1.38-1.84 LSB. The OTA is the same, so the difference is mostly run-to-run MC scatter.
  - Not gated (ADR 0015). VACASK MC of this cell alone was not run.
- offset_lin, the ADR 0015 gate, covers 30 samples x 4 levels at 7 cells. Each sample's code offset moves at most 0.0058 LSB (fs/27/3.3); gate 0.1 LSB. The in-cell code-offset σ is 1.49-1.69 LSB.
- The gate still **FAILs** on its "every sample decided" clause (✕ in the figure): one sample with a code offset of about −4.8 LSB at ss/85/3.0 and at ss/0/3.0 is already low at the ramp start at 4.5 LSB. The 12-device cell failed the same clause the same way; the first record of this cell (`runs/comp-swap-pvt/20261121T185828Z`) did too.
- The 4.5 LSB level lies in the pre-roll below the 0.5 V window (the window starts at about code 11.6). Whether to change that stimulus or the clause is open, a user decision.

## 7. After layout

![](fig/comparator_07_pex.png)

**The layout comparator_sk is DRC/LVS clean at 521.7 µm²; extracted, it takes 8.09 ns at 3.25 µA, 4.41 ns inside the 12.5 ns budget**

- Layout [M] `runs/comparator-layout/20261217T050124Z` (8 / 8), generator `analog_layout/misc/gfp_misc/cells/comparator_sk.py` in the floorplan of the 12-device `comparator_opt12`:
  - 26.77 x 19.49 µm = 521.7 µm² (`comparator_opt12`: 517.8 µm² for 12 devices), 62 fingers including 13 dummies;
  - KLayout `gf180mcu.drc` 0, with the 8 die-density rules reported, not judged;
  - KLayout LVS matches `analog_top.spice`'s `comparator_d` plus the dummies;
  - 18 / 18 devices are on their nets by name, and a control with inp / inn swapped is rejected;
  - every via and gate connection has at least two cuts; 20 source / drain contacts, on 0.5 and 0.22 µm fingers too narrow for two, stay single.
- PEX [M] `runs/comparator-pex/20261217T050211Z` (29 / 29), kpex 2.5D CC onto 12 devices + 6 dummy groups, RC bound 6.36 ps. Delay from the static trip, pre-layout → extracted:
  - tt 3.25 µA: 4.89 → **8.09 ns, PASS** (the gate);
  - ss 85 °C 3.0 V: 6.83 → 10.89 ns; ff 0 °C 3.6 V: 3.45 → 5.95 ns; tt 1.931 µA: 6.42 → 10.75 ns (reported, all under 12.5 ns).
- Still passing after layout at all four conditions: one dout fall in 16 / 16 transients; noise 134-154 µV (< 1.2 mV); code-offset spread ≤ 0.0005 LSB (≤ 0.1).
- Reported, pre → extracted at tt: α 0.833 → 0.854, plate kick 0.28 → 1.29 mV, code offset −0.354 → −0.229 LSB, DC trip −2.60 mV both, OTA −3 dB 39.8 → 35.5 MHz, dout fall 0.56 → 0.64 ns.
- Supply wiring R (vdd 1.84 kΩ, vss 15.0 kΩ, sum of segments) is not simulated.

## 8. Where the layout delay comes from

![](fig/comparator_08_pex_sens.png)

**The OTA output outa's wiring capacitance to quiet nets costs half of the 3.20 ns; 0.5 ns is the drawn junctions**

From the REPORT lines of [M] `runs/comparator-pex/20261217T050211Z` (sk, tt, 3.25 µA, 128.5 LSB, from 8.09 ns). The removals are not additive.

- Removing one part at a time: all wiring C −2.59 ns; pre-layout junction areas −0.49 ns; no dummies −0.11 ns.
- Wiring C of one net at a time: outa −1.71, outb −0.88, tail −0.56, left −0.24, outc −0.19 ns. The rest are within ±0.08 ns.
- Largest coupling pairs: outa-vss −0.84, outa-tail −0.52, outb-vss −0.35, outa-outb −0.27, outa-left −0.17 ns. inp-outa and outa-outc *help* by +0.09 and +0.08 ns (positive feedback onto the plate and across two stages).
- Extracted C [M]: outa 7.16 fF (3.70 to vss, 2.41 to tail), outb 4.11, outc 3.40, dout 2.23, tail 14.65 fF; plate (inp) 5.19 fF, of which 1.37 fF is to inn and 0.27 fF to outa.
- outa is charged by the 3.25 µA tail, so its capacitance to ground costs most. The junction part (0.49 ns) cannot be drawn away: drawn S/D 0.52 µm between gates against the pre-layout netlist's 0.18 µm (`REPORT_SK.md`).

## 9. How the layout got there

![](fig/comparator_09_layout_steps.png)

**From the ported 12-device floorplan: 562 → 522 µm² and 8.12 → 7.74 ns with single cuts; two cuts per connection then cost 0.35 ns: 8.09 ns, plate kick 1.29 mV**

Each step is one `STAGE=sk comparator-layout` run and one `comparator-pex` run, steps 1-5b of 2026-11-30, the last of 2026-12-17 [M] (run stamps in `data/layout_steps.json`; the step descriptions are `REPORT_SK.md`'s):

- 1: `comparator_opt12` ported (XBST gone, inverter N/P drain columns aligned): 562.3 µm², 8.12 ns.
- 2a: rows packed. Layout **FAIL** (M2.2a: the `left` vertical pushed inn so that its via landed 0.25 µm from a `left` landing). 2b: `left` column held one pitch left of inn: 533.4 µm², 7.90 ns. Packing brought outb-outc to 0.656 fF and the plate-outa coupling up, which doubled the kick to 2.20 mV.
- 3: grounded M3 shield between the outb and outc verticals: outb-outc 0.656 → 0.196 fF, 7.78 ns.
- 4: in the PB pair row the plate strap moved next to the diffusion, inn to level 1. inp-outa 0.355 → 0.250 fF, kick 2.20 → 1.21 mV, 7.73 ns. The price is more plate C to the quiet V_REF.
- 5a: inverter gaps 0.5 / 0.5 µm: layout **FAIL** (no room for the outb / outc shield; the generator stops). 5b: gaps 0.7 / 0.5 µm: 521.7 µm², 7.74 ns.
- Final: 5b with two cuts on every via and gate connection (`20261217T050124Z` / `20261217T050211Z`): 521.7 µm², 8.09 ns, outa-outb 0.082, outb-outc 0.239, inp-outa 0.266 fF, kick 1.29 mV. A single cut passes DRC and LVS but is a risk in silicon.
- Every passing layout step is KLayout DRC 0 and LVS match.

## 10. Bias requirement

![](fig/comparator_10_bias.png)

**0.8x of the ideal bias (the smallest scale tested) is enough at every PVT cell: the cell no longer leans on bias_gen**

- The requirement is the smallest tested multiple of 1.931 µA from which the delay is ≤ 12.5 ns at 4.5 and 40.5 LSB. Tested: 0.8 1 1.2 1.4 1.6 1.683 1.8 2 2.5 3 4. Source: [M] `runs/comparator/20261130T034438Z`, bias phase, gate `bias_table`, 45 / 45 cells resolved in both geometries.
- This cell: 0.8x at all 45 cells, controlled deck and drawn S/D geometry alike. The real requirement is below the tested range.
- The 12-device cell (4 cells in this record): 1.2-1.6x, worst ss/85/3.6 with the drawn geometry.
- This removes the earlier conflict with bias_gen, which failed the 12-device requirement at the resistor-ss corner (delivered / required 0.896, `runs/bias-gen/20261119T004707Z`). Re-run against this cell on 2026-12-22: PASS 45 / 45, delivered / required at least 1.50 at all 135 cells, comparator delay on the generator at most 8.03 ns [M] `runs/bias-gen/20261222T015024Z`.
- Pre-layout only. After extraction the delay at typical 1.931 µA is 10.75 ns (slide 7); the bias sweep was not repeated on the extracted netlist.

## 11. In the macro

![](fig/comparator_11_macro.png)

**Analog_top v9 reads 16 / 79 / 158 / 237; the cell's trip offset makes dout fall 1.7-69 ns before the plate crossing, a pedestal that moves by about one code from 0 to 85 °C**

Analog_top v9 is the four-cell macro with this comparator, pre-layout, at 3.25 µA:

- Typical [M] `runs/analog-top/20261217T014027Z` (90 / 90 PASS): codes 16 / 79 / 158 / 237 for inputs at 16.5 / 80.5 / 160.5 / 240.5 LSB (v8 with the 12-device cell: 17 / 80 / 159 / 238). dout falls 17.85-17.90 ns *before* the plate crosses V_REF. With the ramp's 0.136 V/µs and α 0.81-0.87 that is about 2 mV below V_REF [D]: the cell's systematic trip offset. In counts it is −0.57 against v8: a per-cell pedestal, removed by calibration.
- Power over the ramp 777 µW (AVDD 717, four cells 389) [M]; tracking AVDD 1069 µW (v8 1466). The 397 µW less is four times the comparator's tracking power at 3.25 µA, 185 against 283 µW (slide 4) [D].
- 45 PVT cells [M] `runs/analog-top-pvt/20261130T083549Z` (left panel): every functional gate passes; codes −1..+1 of typical. dout leads the plate crossing by 1.7-23.5 ns at 0 °C, 8.3-35.4 ns at 27 °C, 25.1-69.0 ns at 85 °C: codes +1 at 0 °C, −1 at 85 °C. The pedestal must be calibrated at the operating temperature.
- Over-voltage **FAIL**, waived (ADR 0034: only at a 3.6 V supply, at most 35 mV over): the bottom plate reaches 3.335 V > 3.3 V (sf/85/3.6), > 3.3 V at all 15 cells at 3.6 V. It is the ramp end, not the comparator: 3.038 V at typical in v8 and v9 alike.
- One-cell transient noise, schematic (VACASK, right panel, light bars) [M] `runs/cell-trannoise/20261130T083549Z`: 0.0552 ± 0.0032 LSB at code 16, 0.0495 ± 0.0050 LSB at code 240, against a 0.25 LSB share. With one group noisy at code 16: switches 0.0485, comparator 0.0304, ramp 0.0049, latch 0.0018 LSB. The run is FAIL: five group-alone runs at code 240 were lost to "timestep too small", so there is no c240 breakdown, and the c240 reltol agreement is x1.41 (tol 0.31).
- With the extracted two-cut `comparator_sk` in the cell (right panel, solid bars): PASS 37 / 37 [M] `runs/cell-trannoise-pex-mars/20261222T063422Z`. 0.0547 ± 0.0032 LSB at code 16 and 0.0574 ± 0.0058 LSB at code 240, against the 0.25 LSB share. One group noisy, code 16 / 240: switches 0.0492 / 0.0493, comparator 0.0288 / 0.0219, ramp 0.0050 / 0.0049, latch 0.0014 / 0.0012 LSB. The c240 reltol agreement is x1.11 (tol 0.31).
- After layout the whole macro is placed and wired (`runs/analog-top-layout/20261217T175304Z`, 24 / 24: DRC 0, antenna 0, LVS match). Simulated extracted [M]: PASS at tt (`runs/analog-top-pex/20261217T181502Z`, C, and `20261217T181513Z`, RC; codes 18 / 81 / 160 / 239, plate-error spread 0.157 LSB) and at ff/0/3.6; **FAIL** at ss/85/3.0, spread 0.451 LSB against 0.25 (`20261217T181508Z`).

## Not covered

- PEX at the worst PVT cells and mismatch on the extracted netlist of `comparator_sk`. Antenna was checked in the macro (0 violations), not on the cell alone.
- The extracted macro at the 33 PVT cells other than tt, ff/0/3.6 and the ss cells, and with mismatch or noise.
- VACASK MC and transient noise of the cell alone (the cell's noise in its real surroundings is slide 11).
- Waveforms of the block bench itself: it deletes its wave files. Slides 3 and 7 use the PEX bench instead.
