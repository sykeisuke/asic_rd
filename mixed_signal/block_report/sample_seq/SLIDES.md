# sample_seq: the on-chip sampling sequencer (slides)

Block `mixed_signal/sample_seq`: ADR 0029 structure (shift register + one EE628 clock generator per
cell), ADR 0031 delay stages (gaps of a four-inverter delay, 4 × `inv_2`; supersedes ADR 0027's
≥ 5 ns), `SPEC.md` Q1-Q8 + Q2b.
Record: `runs/sample-seq/20261115T105738Z` (39 PASS / 0 FAIL, phases size schematic typ pvt duty
wave check). Macro: `runs/analog-top/20261217T014027Z` (v9, 90/90, typical). Figures rebuild from
`data/` (`python extract.py`, then `python ../make_all.py sample_seq`).
Slide naming: the bottom-plate switch S2 of the netlist is **S0'**; S0 = input gate, S1 = ramp
connect; HIGH = switch closed. t4 = the run's own four-inverter delay (`n1` → `a1`, four `inv_4`).

Labels: [M] measured (run named), [U] user, [C] contract, [P] PDK / library, [D] derived, [A] assumed.

## 1. One clock, four sampling instants: shift register + one clock generator per cell

![](fig/sample_seq_01_circuit.png)

- Four `dfxtp_2` on the 20 MHz clock turn `acq` into one track level per cell, t0..t3, one period
  (50 ns) apart [C] ADR 0024.
- Each t_k drives one `seq_clkgen`; its three outputs are cell k's S0', S0, S1 [D] (`sample_seq.spice`).
- 128 frozen standard cells on DVDD: 56 `inv_2` (48 in the delay stages), 52 `inv_4`, 12 `nand2_2`,
  4 `inv_8`, 4 `dfxtp_2` [D] (`sample_seq.spice`; ADR 0029 version: 344). Area not recomputed.
- Why a per-cell level, not the free-running clock: the template re-arms every half period, so both
  delays would have to fit in 25 ns and every cell would sample every cycle [D] (ADR 0029).

## 2. Inside one generator: the EE628 non-overlapping clock generator + three short delay stages

![](fig/sample_seq_05_clkgen.png)

- B. Murmann's EE628 `template_clkgen` gate for gate: input inverters, cross-coupled NAND pair,
  four-inverter chains, early phases [U] (ADR 0029; structure kept by ADR 0031 [U]).
- Mapping: p1e = S0' (opens first), p1 = S0, p2e = S1; the late phase p2 is not built [D].
- One delay stage D = `seq_dly` = 4 × `inv_2` (was 22 × `dlybuff_2`) in three paths (blue): before
  XI13 (S0' → S0), after XN2 (S0 → S1), before XI14 (re-entry S1 open → S0 closed) [D] (ADR 0031).
- The NAND pair lets one phase move only after the other phase's feedback (b1 / b2) has moved:
  order by construction, gaps by D.

## 3. One record at typical: S0' → S0 → S1 a few hundred ps apart, cells 50 ns apart

![](fig/sample_seq_02_waveform.png)

- Typical 27 °C, 3.3 V, 50 % duty; every control loaded with atop_cell's input stage + 20 fF route [A];
  bench max step 20 ps [M] `runs/sample-seq/20261115T105738Z` (`wave` phase, `work/wave_typ/out.csv`).
- Cell 0: S0' opens 0.76 ns after the clock edge, S0 0.41 ns later, S1 closes 0.27 ns after that;
  t4 = 0.170 ns [M] (gate every gap ≥ 1.0 × t4 [U]).
- Re-entry (acq high again): S1 opens 0.84 ns after the edge, S0 closes 0.65 ns later; S0' closes
  0.12 ns before S0 [M] (`edges_typ.json`).
- The four S0' openings 50 ns apart within 8.6 ps [M] (Q4 ≤ 50 ps [A]).

## 4. Typical against the requirements, and the same quantities inside the macro

![](fig/sample_seq_03_results.png)

- Q2 gaps 0.407 / 0.271 / 0.646 ns = 2.39 / 1.59 / 3.79 × t4 (≥ 1.0 [U]); Q2b 10 / 90 clearance
  0.339 / 0.179 / 0.562 ns (> 0 [D]) [M] `runs/sample-seq/20261115T105738Z`.
- Q3 S0 open 1.17 ns after the edge (≤ 15 ns [A]), S0' open → S1 closed 0.68 ns (≤ 25 ns [A]);
  Q4 0.0086 ns (≤ 0.05 [A]); Q5 0.756-0.765 ns (≤ 2 ns [A]); Q1, Q6, Q7 pass [M].
- Q8 reported: DVDD 27.5 µW tracking, 23.1 µW holding (the four flops' clock pins); 23.7 pJ per
  entry, 24.6 pJ per re-entry (ADR 0029 version 64.5 pJ) [M].
- In the macro (v9, typical): S0' 0.751-0.759 ns after its edge, gaps 0.386 / 0.258 ns over
  t4 = 0.171 ns (≥ 1.51 ×), clearance 0.300 / 0.200 ns, spacing within 0.0083 ns [M]
  `runs/analog-top/20261217T014027Z` (90/90).

## 5. 45 PVT cells and clock duty: every gap ≥ 1.53 × t4, no 10 / 90 overlap

![](fig/sample_seq_04_pvt.png)

- 5 corners × 0/27/85 °C × 3.0/3.3/3.6 V [M] (`data/pvt.csv`), duty 30 / 70 % at tt/27/3.3,
  ff/0/3.6, ss/85/3.0 [M] (`data/duty.csv`); all 39 checks PASS `runs/sample-seq/20261115T105738Z`.
- Gaps S0' → S0 0.305-0.604, S0 → S1 0.203-0.399, re-entry 0.485-0.958 ns (min ff/0/3.6, max
  ss/85/3.0); t4 0.127-0.255 ns; min gap / t4 **1.528** (S0 → S1, sf/85/3.0; ≥ 1.0 [U]), 1.565 with
  duty [M].
- Q2b clearance ≥ 0.250 / **0.133** / 0.420 ns, all at ff/0/3.6 (> 0 [D]); S0' opens 0.565-1.131 ns
  after the edge (ss/85/3.0, ≤ 2 ns [A]); spacing ≤ 12.4 ps (ss/85/3.0, ≤ 50 ps [A]) [M].
- DVDD ≤ 40.4 µW tracking, ≤ 34.1 µW holding, ≤ 31.4 pJ per entry, all at ff/85/3.6 [M] (reported).
- Macro over 45 PVT cells: sequencer gaps ≥ 1.47 × t4 (sf/85/3.0), smallest 0.193 ns (ff/0/3.6), PASS;
  the run FAILs only on bottom-plate over-voltage (waived, ADR 0034) [M] `runs/analog-top-pvt/20261130T083549Z`.

## 6. Sizing N: smallest even inv_2 count with every gap ≥ 1.15 × t4

![](fig/sample_seq_06_sizing.png)

- Each PVT cell run at N = 2 and 6 `inv_2` per stage; each gap fitted to a + b N and divided by that
  cell's t4 (135 lines) [M] (size phase, `data/size_fit.csv`).
- Aim 1.15 × t4 = 1.0 [U] + 15 % layout / route skew and mismatch [A]; smallest even N meeting it
  everywhere: **N = 4** [D] (`data/sizing.json`); N = 2 gives 1.14 × at the binding cell.
- Binding: S0 → S1 at ff/0/3.6, a 0.087 ns + 0.0290 ns per `inv_2` (0.029-0.058 ns over PVT) against
  t4 = 0.127 ns: 1.60 × at N = 4 [M].
- The fit at N = 4 matches the 45 PVT runs made at N = 4 within -0.001 .. +0.000 ns, all three gaps [D]
  (`data/size_fit.csv` vs `data/pvt.csv`).

## Not covered (gaps)

- No mismatch Monte Carlo of the standard cells (with gaps of a few hundred ps it matters more than
  at 5 ns; the 0.133 ns S0 → S1 clearance at ff/0/3.6 is the number to watch), no substrate coupling of the DVDD clock edges into
  the cells (README "Not done").
- Layout: inside `atop_dig` (`runs/atop-dig-layout/20261217T063931Z`). In the extracted macro the smallest gap is
  0.303 ns = 1.47 × t4 at tt (`runs/analog-top-pex/20261217T181502Z`), 0.448 ns = 1.45 × at ss/85/3.0 and
  0.228 ns = 1.47 × at ff/0/3.6 (`20261217T181508Z`), 10 / 90 clearance ≥ 0.100 ns [M]. Block-alone PEX not run.
- Spec §4 / §5.1 / §5.5 still say ≥ 5 ns between transitions; ADR 0031 records that changing it is a
  specification revision (0.9-draft), not done.
- Macro: typical and all 45 PVT cells pre-layout; extracted at tt, ff/0/3.6 and the ss cells; mismatch not run.
