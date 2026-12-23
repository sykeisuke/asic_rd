# Final results

Status on 2026-12-22. Every number is from a run record or, for the five
block layouts without a run target, from the block's
`mixed_signal/analog_layout/<block>/data/`. "Typical" is tt, 27 °C, 3.3 V.
"PVT" is 5 corners × 0 / 27 / 85 °C × 3.0 / 3.3 / 3.6 V = 45 cells.
1 LSB = 6.70 mV. **PASS** means every check of the named run passes; a run
with one failing check is **FAIL**.

## 1. Analog blocks

### Schematic

| Block | Result | Limit | Verdict | Run |
| --- | --- | --- | --- | --- |
| Comparator, typical | delay 5.92 ns; noise 0.163 mV | 12.5 ns; 1.2 mV | PASS 16 / 16 | `runs/comparator/20261130T034438Z` |
| Comparator, PVT | delay 4.18 – 8.33 ns; one mismatch sample undecided at the 4.5 LSB test point (ss, 3.0 V; below the 0.5 V input range) | 12.5 ns; every sample decides | **FAIL** 5 PASS / 2 FAIL (offset linearity) | `runs/comparator-pvt/20261130T191715Z` |
| Latch | clock-to-output ≤ 1.49 ns | 20 ns | PASS 56 / 56 | `runs/latch/20261119T003808Z` |
| Sampling sequencer | smallest switch gap 1.53 × the inverter-chain delay | ≥ 1 × | PASS 39 / 39 | `runs/sample-seq/20261115T105738Z` |
| V_DD/2 reference | kick settles in 15.1 ns; noise 0.037 LSB | 250 ns; 0.080 LSB | PASS 44 / 44 | `runs/midrail-ref/20261217T013936Z` |
| Bias generator | 1.50 × the comparator's need at the worst of 135 cells; comparator delay on it 8.03 ns | ≥ 1.14 ×; 12.5 ns | PASS 45 / 45 | `runs/bias-gen/20261222T015024Z` |
| Ramp start level | error ≤ 7.1 mV | 11.7 mV | PASS 72 / 72 | `runs/vrlo-ref/20261118T211050Z` |
| Ramp | INL in the conversion 0.12 LSB; cell-to-cell disturbance 0.28 LSB | 0.30 LSB; 0.30 LSB | PASS 44 / 44 | `runs/ramp-simple/20261118T211331Z` |
| Ramp current source | slowest-current sum 1.956 % | 2.0 % | PASS 29 / 29 | `runs/ic-source/20261106T052524Z` |

### Layout and extracted simulation

| Block | Result | Limit | Verdict | Record |
| --- | --- | --- | --- | --- |
| Comparator layout | 521.7 µm², DRC 0, LVS match | 0; match | PASS 8 / 8 | `runs/comparator-layout/20261217T050124Z` |
| Comparator, extracted | delay 8.09 ns (schematic 4.89 at the same 3.25 µA) | 12.5 ns | PASS 29 / 29 | `runs/comparator-pex/20261217T050211Z` |
| V_DD/2 reference | kick settles in 16.8 ns; noise 0.034 LSB | 250 ns; 0.080 LSB | PASS 21 / 21 | `analog_layout/midrail_ref/data` |
| Bias generator (single-cut layout) | every check within 0.03 % of the schematic | as the schematic | PASS 22 / 22; the macro uses the two-cut `bias_gen_s`, not simulated alone | `analog_layout/bias_gen/data` |
| Bias generator `bias_gen_s`, layout only | DRC 0, LVS match | 0; match | PASS | `runs/bias-gen-s-layout/20261217T040536Z` |
| Ramp start level | dump recovery 0.275 mV; phase margin 52.3° | 0.293 mV; 45° | PASS 39 / 39 | `analog_layout/vrlo_ref/data` |
| Ramp, ideal fixed current | slope −1.56 % (two cases); top of the ramp 2.075 V with a 2 % slow current | ± 0.5 %; ≥ 2.100 V | **FAIL** 12 PASS / 3 FAIL | `analog_layout/ramp_simple/data` |
| Ramp in the four-cell bench, ideal current | gain +1.50 %; INL 0.123 LSB | 1.8 %; 0.30 LSB | PASS 16 / 16 | `analog_layout/ramp_simple/data` |
| Ramp with extracted current source | slope +4.4 % (fast); INL 0.118 LSB; disturbance 0.269 LSB | – ; 0.30 LSB; 0.30 LSB | PASS 9 / 9, provisional: run with an intermediate `ic_source` extraction | `analog_layout/ramp_simple/data` |
| Ramp current source | current +4.83 %; phase margin at ff 57.5°; slowest-current sum 2.33 % | ± 1.5 %; ≥ 60°; ≤ 2.0 % | **FAIL** 18 PASS / 3 FAIL | `analog_layout/ic_source/data` |
| Sampling switches | DRC 0, LVS match | 0; match | PASS | `runs/atop-sw-layout/20261217T040407Z` |
| Latches and sequencer | DRC 0, LVS match | 0; match | PASS | `runs/atop-dig-layout/20261217T063931Z` |

## 2. Analog macro (four cells, ramp, references, bias)

Inputs at 16.5 / 80.5 / 160.5 / 240.5 LSB.

| Check | Result | Limit | Verdict | Run |
| --- | --- | --- | --- | --- |
| Schematic, typical | codes 16 / 79 / 158 / 237; error after a straight-line fit 0.058 LSB; 1069 µW tracking, 717 + 60 µW during the ramp | 0.5 LSB after the fit | PASS 90 / 90 | `runs/analog-top/20261217T014027Z` |
| Schematic, PVT, conversion | 45 / 45 cells; codes within ± 1 of typical; error after the fit ≤ 0.064 LSB | 0.5 LSB | PASS (all functional checks) | `runs/analog-top-pvt/20261130T083549Z` |
| Schematic, PVT, highest voltage | 3.335 V on the floating plate; above the limit at all 15 cells at 3.6 V | 3.3 V | **FAIL** (run 7 PASS / 2 FAIL); waived by the user, ADR 0034 | same run |
| Layout | 260 × 198 µm; DRC 0, antenna 0, LVS match (744 devices) | 0; 0; match | PASS 24 / 24 | `runs/analog-top-layout/20261217T175304Z` |
| Robustness audit | no single-cut connection | 0 | PASS 22 / 22 | `runs/analog-top-audit/20261217T175422Z` |
| Extraction | – | – | PASS 24 / 24 | `runs/analog-top-extract/20261217T180613Z` |
| Extracted, tt | codes 18 / 81 / 160 / 239; plate error spread 0.157 LSB | 0.25 LSB | PASS 13 / 13 (C), 13 / 13 (RC estimate) | `runs/analog-top-pex/20261217T181502Z`, `…/20261217T181513Z` |
| Extracted, ff / 0 °C / 3.6 V | – | 0.25 LSB | PASS 13 / 13 | `runs/analog-top-pex/20261217T181508Z` |
| Extracted, ss / 85 °C / 3.0 V | plate error spread 0.451 LSB (schematic 0.139) | 0.25 LSB | **FAIL** 12 / 13 | `runs/analog-top-pex/20261217T181508Z` |
| Extracted, the eight other ss cells | plate error spread 0.27 – 0.43 LSB | 0.25 LSB | **FAIL** (run 109 PASS / 20 FAIL) | `runs/analog-top-pex-stim/20261221T070058Z` |
| 10 MHz full-range sine, ss / 85 °C / 3.0 V | 5.9 LSB peak to peak off a pure sine extracted; 4.9 LSB schematic | 0.25 LSB | **FAIL** | `runs/analog-top-pex-stim/20261221T070058Z` |

The ss and sine failures have the same cause: the input moves while other
cells still track, and that reaches the shared reference. With four equal,
steady inputs the extracted cells agree to 0.008 LSB.

## 3. Noise of one cell

| Case | Result | Limit | Verdict | Run |
| --- | --- | --- | --- | --- |
| Extracted comparator, code 16 | 0.0547 LSB | 0.25 LSB | PASS | `runs/cell-trannoise-pex-mars/20261222T063422Z` (37 / 37) |
| Extracted comparator, code 240 | 0.0574 LSB | 0.25 LSB | PASS | same run |
| Schematic | 0.0552 LSB (code 16), 0.0495 LSB (code 240) | 0.25 LSB | **FAIL** as a run, 34 PASS / 9 FAIL: the noise is inside the limit, but five code-240 simulations stopped early and the accuracy cross-check gave 1.41 × (0.070 LSB) | `runs/cell-trannoise/20261130T083549Z` |

At code 16 with the extracted comparator the switches give 0.049 LSB, the
comparator 0.029 LSB, the ramp 0.005 LSB and the latch 0.001 LSB. Only the
comparator is extracted; the rest of the cell is the schematic.

## 4. Digital

| Check | Result | Limit | Verdict | Run |
| --- | --- | --- | --- | --- |
| Controller, capture, serial readout (main's synchronous capture) | codes 16, 20, 27, 200 read back | same codes | PASS | `runs/digital-top/20261223T024217Z` |
| Place and route, rebuilt from the RTL | DRC, LVS, setup and hold violations 0 at 20 MHz; all 314 metrics equal to the committed layout | 0 | PASS | `runs/digital-physical/20261223T042608Z` |
| Configuration register (proposal, not in the chip) | RTL simulation only | – | PASS 20 / 20 | `runs/config-register/20261222T010749Z` |

The first two rows are main's digital block, the one in the chip.

## 5. Chip

| Check | Result | Limit | Verdict | Run |
| --- | --- | --- | --- | --- |
| Chip with main's digital block and the wired analog macro | DRC, XOR, antenna, density and routing violations 0; all 19 macro pins found | 0 | PASS 18 / 18 | `runs/chip-integration/20261223T024239Z` |
| Same run, reported only | LVS errors 0 (macros as black boxes); setup / hold violations 0, worst slack 6.20 / 0.57 ns | – | reported | same run |
| Same run, limit reports, all at the pads | 100 capacitance (0.2 pF limit of the inner wires applied to pads), 14 slew (1.18 ns against 1.0 ns, ss corner), 3 fan-out | – | reported | same run |
| Previous chip (digital block before the merge) | DRC, XOR, antenna, density and routing violations 0; all 19 macro pins connected | 0 | PASS 18 / 18 | `runs/chip-merged/20261222T012917Z` |

The chip LVS sees both macros as black boxes and is reported, not judged.

## 6. Failed

1. **Extracted macro at every ss cell**: plate error spread 0.27 – 0.451 LSB against 0.25. No fix designed.
2. **10 MHz sine** (ss, 85 °C, 3.0 V): 5.9 LSB off a pure sine extracted, 4.9 LSB on the schematic (limit 0.25 LSB). A property of the design; no fix designed.
3. **Ramp current source, extracted**: current +4.83 % (limit 1.5 %), phase margin 57.5° at ff (limit 60°), slowest-current sum 2.33 % (limit 2.0 %). A fix is proposed, not applied.
4. **Ramp, extracted, at a fixed current**: slope −1.56 % in two cases (limit 0.5 %), top of the ramp 2.075 V with a 2 % slow current (limit 2.100 V).
5. **Voltage on the floating plate**: 3.335 V at a 3.6 V supply (limit 3.3 V). Waived, ADR 0034.
6. **Comparator offset linearity**: one mismatch sample at ss / 3.0 V undecided below the input range.
7. **Schematic noise run**: incomplete (section 3); the run with the extracted comparator passes.

## 7. Not run

- Extracted macro: the 34 PVT cells that are neither ss nor the tt and ff cells above; mismatch; noise.
- Schematic macro with mismatch.
- Ramp together with the final `ic_source` extraction.
- `bias_gen_s` (the bias generator in the macro) extracted on its own.
- `ic_source` failure analysis on the two-cut layout (slides show the single-cut one).
- Controller driven by the comparator crossing times of the bottom-plate cell.
- Timing of the analog macro's pins in the chip; chip LVS with the transistors inside both macros.
- Provider precheck of the chip with the wired macro.
- Test access (external ramp, analog monitor, stand-alone comparator, replica) is not designed; seven macro pins end on stubs.

The published dates for the shuttle run, slot purchase 2026-12-09 and clean
GDS 2026-12-16, have passed.
