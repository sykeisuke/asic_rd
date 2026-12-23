# V_RLO regulator (`vrlo_ref`) — slides

Record: `runs/vrlo-ref/20261118T211050Z` (`./scripts/sim.sh vrlo-ref`, phases `verify schematic macro`,
72 / 72 check lines PASS, PDK `792ef670`; re-run 2026-11-18 after the comparator merge: every check line and
all 106 metrics equal to the earlier `runs/vrlo-ref/20261106T045742Z`, compared line by line). Typical
waveform: the `nom` case of `runs/ramp-simple/20261118T211331Z` (the real `vrlo_ref` under the 73-unit Ramp
on an ideal 0.5452 µA).
Rebuild: `python extract.py` here, then `python make_all.py vrlo_ref` in `block_report/`.

Labels: [M] measured (run named), [U] user decision, [P] PDK / drawn sizes, [D] derived, [A] assumed.
Allocation unit of this block: 1.5 V / 256 = 5.86 mV ("LSB" below); the Ramp's grid LSB is 6.70 mV
(ADR 0025 folds this block's error and σ into it).

## 1. Circuit

![](fig/vrlo_ref_01_circuit.png)

**V_RLO regulator: a shunt regulator holds the Ramp's reset level at 7/55 AV_DD**

- Divider of 55 identical `ppolyf_u_3k` strips, tap after 48: V_RLO = 7/55 AV_DD = 0.420 V [U, ADR 0025],
  ratiometric to AV_DD like V_REF; R_u = 63.3 kΩ [P]; tap filter 1.0 pF, V_RLO decap 3.44 pF [P].
- PMOS-input OTA (pair 7 × 2 / 0.5 µm) with a g-node diode, NMOS shunt XMS (18 × 1 / 1 µm) sinks the
  Ramp's reset current and the end-of-ramp dump; keep-alive XMK sources 3 I_B into V_RLO [P].
- Design currents from the finger ratios: I_B 1.37 µA (ideal in the block benches) [U/A],
  tail 2.74 µA, keep-alive 4.11 µA, 1.37 µA per pair device [D]. In the macro (v9) I_B comes from
  `bias_gen_s` (XOL): 1.528 µA, `vrlo_ref` 35.5 µW over the ramp [M, `runs/analog-top/20261217T014027Z`].
- 36.8 µW incl. I_B (typical, reset state), 3382 µm² of devices: MOS 58, poly 1100, MIM 2224 [M/P,
  `vrlo_ref/data/sizing.json`].

## 2. Design recipe and Pareto frontier

![](fig/vrlo_ref_01b_pareto.png)

**800 ngspice samples in P × A order: Stage B's mismatch filter removes L_L = 0.5 µm and picks the L_L = 1.0 µm knee `p195`**

- Method [M, `vrlo_ref/size_vrlo.py`]: Stage A draws 800 random points over 9 free sizes (IB, NT, NI, LI, N3, N5, LL, NS, CDW; keep-alive NK derived to balance the shunt) and runs ngspice (`tb_tran` + `tb_loop`) at typical (0.7× tightened gates) and binding ss/85 °C/3.0 V (0.85× gates): 86 / 800 pass (`vrlo_ref/data/stage_a.csv`).
- Objective [D]: minimise Power × Area (`P × A` iso-cost hyperbolas on panel a); Stage B checks Stage-A passers in ascending `P × A` order across 10 PVT/bias/ramp-current span cells, 60-draw MC mismatch (≤ 0.85 LSB, spec R10 ≤ 1.0 LSB), and noise (≤ 0.034 LSB, spec R11 ≤ 0.04 LSB) (`vrlo_ref/data/stage_b.json`).
- (a) Optimal pick **`p195`**: lowest-`P × A` Stage-A passer `p98` (L_L = 0.5 µm, 44.0 µW, 2240 µm², P × A = 98.4k) passes 10 / 10 PVT cells but is rejected by Stage B MC mismatch (**1.020 > 0.85 LSB**). The very next point in `P × A` order — and the sharp knee of the L_L = 1.0 µm Pareto frontier — is **`p195`** (**36.8 µW, 3382 µm²**, P × A = 124.3k, 10 / 10 cells PASS, MC σ 0.752 LSB, noise 0.0236 LSB) [M].
- (b) Binding constraints: ss/85 °C/3.0 V S1 kick residual (≤ 0.293 mV, Stage A 0.249 mV) and systematic level error (≤ 11.72 mV, Stage A 9.96 mV) screen out 89 % of random draws, while Stage B's MC gate enforces L_L = 1.0 µm on the load/shunt mirror (inset) [M].

## 3. Typical waveform

![](fig/vrlo_ref_02_waveform.png)

**From a cold supply to a settled reset level, through the S1 charge and the end-of-ramp dump**

- (a) AV_DD 0 → 3.3 V in 100 ns: V_RLO within 0.05 LSB of its settled 0.4208 V at 2.88 µs [M, this
  waveform]; the macro waits 60 µs (ic_source), R8 gates at T0 = 10 µs: 0.000 mV at 49 / 49 cells [M].
- (b) Four full-scale cells' S1 charge at TCONN: V_RAMP +30.0 mV, V_RLO +11.4 mV peak [M]; both back to
  0.0875 mV above the pre-charge level at TR, 300 ns later (gate 0.335 mV = 0.05 LSB of 6.70 mV) [M,
  `nom_kick_res_tr_mv`, ramp-simple record].
- (c) Reset 50 ns after count 259: 4.06 pF from 2.17 V dump into V_RLO, peak 1.158 V [M]; V_RAMP back within
  0.05 LSB in 426 ns (gate 1 µs) [M, `nom_rec_ns`].
- The 300 ns TS3 → TR gap is this block's timeline requirement [U, ADR 0018 R6].

## 4. Results against the gates

![](fig/vrlo_ref_03_results.png)

**Every gate passes at its worst cell; the level error uses 60 % of its allocation**

- Level |V_RLO − 7/55 AV_DD| worst 7.08 mV (ss/85 °C/3.0 V), gate 11.72 mV = 2 LSB (R9) [M; gate A].
- S1 charge left at TR 0.124 mV, recovery 1 µs after the dump 0.141 mV, record-to-record 0.064 mV,
  start-up 0.000 mV; gate 0.293 mV = 0.05 LSB each (R5 / R4 / R7 / R8) [M; gates D].
- Phase margin ≥ 87.05° reset state, ≥ 60.59° ramp state, both at ff/0 °C/3.6 V (gate 45°, R12) [M; A].
- Noise 1 Hz–1 GHz 0.0236 / 0.0239 / 0.0240 LSB at tt / ss85 3.0 / ff0 3.6 (gate 0.04, R11) [M; A];
  AV_DD → V_RLO 0.127 at 10 Hz (= 7/55, ratiometric) [M].
- In the macro: the `macro` phase uses the frozen v5 copy `vrlo_ref/macro/ref_analog_top` (its old
  comparator), not the current v9 macro; typical: codes 17 / 79 / 157 / 235 ideal = real, common pedestal
  −0.152 LSB with spread 0.0011 LSB, S1 residual 0.0003 LSB, two records 0.006 LSB (gates 0.05) [M].
  The v9 macro (11-device comparator, ADR 0033, real `vrlo_ref`) reads 16 / 79 / 158 / 237, 90 / 90 PASS [M,
  `runs/analog-top/20261217T014027Z`].

## 5. PVT

![](fig/vrlo_ref_04_pvt.png)

**49 cells: 45 PVT + ideal bias 0.69 / 1.77× + Ramp current 0.74 / 1.62×**

- Level error rises at 85 °C (6.3–7.1 mV, keep-alive PMOS vs shunt NMOS mirror), worst 7.08 mV at
  ss/85 °C/3.0 V; ≤ 1.50 mV at 0 / 27 °C [M].
- S1 charge at TR worst 0.124 mV at ss/85 °C/3.0 V (42 % of 0.293 mV) [M].
- PM worst at ff/0 °C/3.6 V: 87.05° reset, 60.59° ramp state [M].
- Span cells: worst level error 2.19 mV (Ramp current 1.62×), worst kick 0.021 mV (bias 0.69×) [M].

## 6. Mismatch

![](fig/vrlo_ref_05_mc.png)

**σ(V_RLO) = 4.59 mV = 0.784 LSB in 200 draws, gate 1 LSB**

- 200 local-mismatch draws at typical, one ngspice process per draw, draws 0–10 reproduced with the
  same seeds; mean +0.33 mV, mismatch-free +0.974 mV [M].
- Worst systematic + 3σ = 7.08 + 3 × 4.59 = 20.9 mV = 3.6 LSB [D], inside the ~4 spare overrun counts
  (README s.5) but without margin; the Monte Carlo ran at typical only.
- Not in the draw: the divider strips' local mismatch (`ppolyf_u_3k` carries global variation only).

## Gaps (not run)

- The 49-cell block benches load the OLD PMOS-mirror ramp (`../ramp_gen/ramp_simple`, 4 pF), not the
  73-unit Ramp on `ic_source`; only the waveform above (ramp-simple bench) and Analog_top v6+ see the
  current arrangement.
- Ideal bias (I_B 1.37 µA); layout and post-layout results are in `SLIDES_PEX.md`; no VACASK transient noise; macro check at typical only and
  on the frozen v5 macro (the real-vs-ideal V_RLO comparison is not repeated on the v9 macro).
