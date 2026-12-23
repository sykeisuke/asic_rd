# Ramp (`ramp_simple`) — slides

Record: `runs/ramp-simple/20261118T211331Z` (`./scripts/sim.sh ramp-simple`, phases `size schematic ramp
pvt adc4 plot check` re-run 2026-11-18 after the comparator merge, 44 / 44 check lines PASS, PDK
`792ef670`). Every check line, every report finding and all 522 metrics equal the earlier
`runs/ramp-simple/20261113T173433Z` (compared line by line). Its `src` lines (the real `ic_source`) are
re-used ("phase src not run this time") from the 2026-11-13 re-simulation on 792ef670 (container run
`runs/ramp-simple/20261113T163227Z`, 23 macro runs, judged in `20261113T173433Z`); the per-level
`data/src_levels.csv` was extracted from that container run's case files, which the 2026-11-18 `adc4`
phase has since overwritten. Typical waveform: the `nom` case of the latest record.

Macro bench: `adc4` and `src` substitute this ramp into the frozen v5 macro `ramp_simple/ref/analog_top_prev`
(its own comparator, not the current 11-device `comparator`, ADR 0033), so the conversion numbers on slides 3, 5 and 6
(crosstalk, INL in the conversion, codes) are of that bench. The v9 macro's ramp is on the analog_top slides. Rebuild: `python extract.py` here, then
`python make_all.py ramp_simple` in `block_report/`.

Labels: [M] measured (run named), [U] user decision, [P] PDK / drawn sizes, [D] derived, [A] assumed,
[C] contract. Grid of ADR 0025: LSB = (78.2 mV + 1.5 V + 99.9 mV) / (255 × 0.982) = 6.702 mV [U/D].

## 1. Circuit

![](fig/ramp_simple_01_circuit.png)

**Ramp: 73 unit MIMs and one reset switch; the slope is a unit ratio**

- C_R = 73 × 54.52 fF = 3.98 pF of the cells' 5 × 5 µm MIM; 4.056 pF with the four cells' average
  19 fF each [P; M `adc4`]. X_RST NMOS 0.5 / 0.28 µm to V_RLO = 0.420 V (vrlo_ref, 7/55 AV_DD) [P; U].
- Current from `ic_source`: I = C_U V_REF f_CLK = 0.5452 µA [D]; slope = V_REF f_CLK / 73 = 134.03 mV/µs
  = 1 LSB per 50 ns count [D]; N rounded down so the design slope is +0.28 % fast (R3 forbids slow) [D].
- No transistor or resistor current in the slope, no trim word [U, 2026-10-28].
- Area 1825 µm² of MIM, the switch 0.14 µm² of gate [P, sizing record].

## 2. Design recipe and Pareto frontier

![](fig/ramp_simple_01b_pareto.png)

**Two constrained frontiers from `size_simple.py`: N = 73 MIMs sits inside the narrow R9 / R3 window; W_RST = 0.5 µm is the first feasible step**

- Objective [D, `size_simple.py` / `DESIGN_RECIPE.md`]: minimise MIM array area, end-of-ramp dump charge into `vrlo_ref`, and reset-switch drain junction C_j / charge injection / C(V) INL while locking the slope to the I/C unit ratio (`ramp_simple/data/sizing.json`).
- (a) Ramp capacitor `N_RAMP` (unit MIMs of 54.52 fF): capacitive kick, crosstalk and near-trip cell-load excursion fall as 1/C while MIM area and dump charge grow linearly with C (`c2pf..c5pf` sweep [D]). Measured 3-aggressor crosstalk is 0.283 LSB at 4.056 pF (gate ≤ 0.30 LSB, R9 [M]), ruling out smaller arrays (N ≤ 68); I/C tracking with R3's slowest-slope gate ≥ 0.982 × grid (with 2 % slow source) forbids N ≥ 74 (0.970 < 0.982) [D]. **N = 73 units** (3.98 pF, 1825 µm², 6.91 pC dump, slowest 0.983) sits at the exact feasible knee.
- (b) Reset switch `W_RST` (0.1 µm grid, L = 0.28 µm, probed at ss/85 °C/3.0 V with 1.1× current [M/D]): smaller W cuts junction C_j (1.02 fF/µm), charge injection and C(V) INL, but raises static drop (gate ≤ 0.50 LSB, R8a) and reset τ = R_on C_tot (gate ≤ 30 ns, R8b). W = 0.4 µm fails R8a (~0.55 LSB [D]); **W_RST = 0.5 µm** (drop 0.442 LSB, τ 20.0 ns, C_j 0.51 fF, injection 0.184 mV [M]) is the minimum-C_j feasible point.

## 3. Typical waveform

![](fig/ramp_simple_02_waveform.png)

**Reset → S1 charge → release at TR → 259 counts → reset into V_RLO**

- (a) Count 0 at TR; V_RAMP at count 255 = 2.136 V (gate ≥ 2.100 V at the design current, R4), end of
  the ramp at count 259 = 2.163 V [M]; the window 0.5–2.0 V spans 224 codes [D].
- (b) Drop at TR (I × R_on of X_RST + what S1 left) 0.276 LSB, gate 0.5 LSB (R8a) [M; A].
- (c) Residual from the best-fit line over the window ≤ 0.0004 LSB; INL end-point 0.0005 LSB, gate
  0.2 LSB (R6) [M; A]; count 0 reads +35 mLSB, the start transient inside the pre-roll [M].
- Bench: ideal 0.5452 µA in ic_source's place, real vrlo_ref, four full-scale cells' S1 charge [bench].

## 4. Results against the gates

![](fig/ramp_simple_03_results.png)

**All gates pass; the trip-kick crosstalk and the count-255 reach are the thin ones**

- Slope vs design +0.019 % (gate 0.5 %, R1); ramp INL alone 0.0005 LSB (gate 0.2, R6) [M].
- INL in the conversion, four cells, real − ideal ramp after a line: 0.125 LSB ideal current
  (gate 0.30 [U], R6) [M]; trip-kick crosstalk, three aggressors 24 LSB early: 0.283 LSB (gate 0.30 [U],
  6 % margin, R9) [M].
- Crosstalk vs distance 0.006 / 0.027 / 0.107 / 0.278 / 0.283 / 0.272 / 0.187 LSB at 0.25 / 1 / 4 / 16 /
  24 / 32 / 64 LSB; |·| ≤ 0.0010 LSB without the ramp (ideal ramp) [M]: the comparator's post-decision pull
  through C_GD, stored on the capacitor (accepted, ADR 0025). Measured with the frozen v5 macro's comparator;
  not re-measured with the 11-device `comparator` of the v9 macro.
- Reset: drop 0.442 LSB sized worst (ss/85/3.0, 1.1×, gate 0.5), τ 20.0 ns (gate 30 ns), S1 charge left
  0.0875 mV (gate 0.335 mV), recovery 426 ns (gate 1 µs) [D/M].
- V_RAMP at count 255 with the source 2 % slow: 2.101 V against 2.100 V [M] (1 mV of margin); slow
  margin left to the cell +0.07 % [D].

## 5. PVT

![](fig/ramp_simple_04_pvt.png)

**45 cells, typical MIM, design current: everything passes, temperature moves it most**

- |slope − design| ≤ 0.083 % (85 °C) [M]; drop at TR worst 0.401 LSB at ss/85 °C/3.0 V (gate 0.5) [M].
- V_RAMP at count 255 ≥ 2.1338 V (ff/85 °C/3.6 V), 33.8 mV above the 2.100 V gate [M].
- INL end-point ≤ 0.00056 LSB; start settled at count 0 in every cell [M].
- MIM corners with a FIXED current: slope vs design −9.03..−8.94 % (ss), +10.81..+10.93 % (ff) — what
  ic_source's current tracks (its MIM-corner tracking 0.167 %) [M].

## 6. In the conversion

![](fig/ramp_simple_05_conversion.png)

**Four cells at 32 levels: the ramp's own share is a gain, an offset and ≤ 0.125 LSB**

- Input-referred error on the ideal ramp 1.03–1.07 LSB (the cells' own pedestal), on ramp_simple
  0.50–0.78 LSB [M, `data/adc4_levels.csv`].
- Ramp share = real − ideal: gain −0.058 %, offset −0.286 LSB, residual ≤ 0.125 LSB (gate 0.30) [M].
- The steps at 132 / 196 LSB are the crosstalk of the cells that decided earlier in the same run [M].
- No Monte Carlo of the cell is on record (73 MIMs + one switch); the ramp-current mismatch is
  ic_source's: 3σ 1.43 % (its slide 6) [M].

## 7. The chain

![](fig/ramp_simple_06_chain.png)

**ic_source's current sets the slope, the slope sets the codes on the ADR 0025 grid**

- ic_source: 0.5503 µA, +0.93 % vs C_U V_REF f_CLK = 0.5452 µA; PVT +0.71..+1.13 %, mismatch 3σ 1.43 %
  [M, `runs/ic-source/20261106T052524Z`].
- Ramp: 4.056 pF with the cells, design slope 134.03 mV/µs (+0.28 % vs grid) [D]; in the frozen v5 macro on
  the real source +0.96 % vs the grid, 0.88 % fast against the ideal ramp (gate: not slower than 1.8 %, R3)
  [M, `runs/ramp-simple/20261118T211331Z`, src lines of the 2026-11-13 re-simulation].
- Codes: V_IN 0.503 / 1.0 / 1.5 / 1.995 V read 13 / 87 / 161 / 234 (<= 254); levels 0.5 / 1.5 / 2.5 / 4.5 LSB
  above the reset read 1 / 2 / 3 / 5 (no dead zone); INL in the conversion 0.121 LSB (gate 0.30), offset
  -0.17 LSB; crosstalk at 24 LSB 0.280 LSB (gate 0.30) [M, same lines].
- The plotted levels (panels b, c) are the 23 cases re-simulated on 792ef670 (container run
  `runs/ramp-simple/20261113T163227Z`, re-used by `20261118T211331Z`) [M].
- For reference, the v9 macro (11-device comparator, ADR 0033, plate on inp): slope 136.13 mV/µs = +1.56 % vs the
  design slope; codes 16 / 79 / 158 / 237 at 16.5 / 80.5 / 160.5 / 240.5 LSB, 90 / 90 PASS [M,
  `runs/analog-top/20261217T014027Z`].

## Gaps (not run)

- Typical only in the conversion benches, and on the frozen v5 macro (crosstalk not re-measured with the
  11-device comparator); layout and post-layout results are in `SLIDES_PEX.md`; no VACASK noise of the cell with the real source (`cell-trannoise` uses an
  ideal 0.545 µA).
- Sensed-node maximum at the end of the ramp: 3.09 V typical (over R4's 3.0 V allocation, under the 3.3 V
  rating, spec s.5.3); in the v9 macro over PVT 3.335 V at sf/85 °C/3.6 V, over 3.3 V at all 15 cells at 3.6 V (FAIL, waived, ADR 0034) [M,
  `runs/analog-top-pvt/20261130T083549Z`].
