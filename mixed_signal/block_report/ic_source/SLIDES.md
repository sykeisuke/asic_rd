# I/C current source (`ic_source`) — slides

Record: `runs/ic-source/20261106T052524Z` (`./scripts/sim.sh ic-source`, every phase, 29 / 29 check
lines PASS, PDK `792ef670`). Typical waveform: `work/cases/nom/wave.csv` of the same run.
Rebuild: `python extract.py` here, then `python make_all.py ic_source` in `block_report/`.

Labels: [M] measured (run named), [U] user decision, [P] PDK / drawn sizes, [D] derived, [A] assumed,
[C] contract (the Ramp's hand-over, ADR 0025). LSB = 6.70 mV (ADR 0025 grid).

## 1. Circuit

![](fig/ic_source_01_circuit.png)

**The Ramp's current from a capacitor: I = C_U · V_REF · f_CLK**

- One unit MIM C_U = 54.52 fF [P] (the cells' 5 × 5 µm square) is charged to node a = V_REF = 5/33 AV_DD
  = 0.500 V and emptied every 50 ns: I = 54.52 fF × 0.5 V × 20 MHz = 0.5452 µA [D]; the Ramp slope
  V_REF f_CLK / 73 then holds without a trim word [U].
- A folded-cascode OTA (pair 28 × 2 / 1 µm, tail 0.325 µA) holds node a at V_REF through the pass device
  XM1; XMO, identical with its own 8-strip degeneration and cascode, copies the current to vramp [P/D].
- C_g = 79 C_U = 4.31 pF compensates the loop, C_F = 4 C_U sets the duty sensitivity; two minimum
  PMOS diodes pre-charge vg [P].
- Non-overlapping φ1 / φ2 from the frozen library (inv_2 + 2 × nor2_2) on DV_DD; bias I_BIAS 3.25 µA
  from bias_gen's ramp sink, V_CASP 1.54 V / V_CASN 1.47 V from V_GS stacks [M].

## 2. Design recipe and Pareto frontier

![](fig/ic_source_01b_pareto.png)

**Three constructive Pareto frontiers from `size_ic.py`: every pick is the minimum-area feasible point on its bound**

- Objective [D, `size_ic.py` / `DESIGN_RECIPE.md`]: minimise active + passive area (MOS, degeneration strips R_s, MIM units) and start-up time at the fixed 3.25 µA bias ladder; every free size is solved from the PDK gm/Id tables and Pelgrom rules (`ic_source/work/lut/*.npz`, `data/sizing.json`).
- (a) Pass mirror (`nf_pass`, `R_s` strips): degenerating with R_s = 8 strips (V_deg = 0.276 V, the headroom limit under the cascode at ss/85 °C/3.0 V; R_s = 9 gives 0.31 V and −3 mV triode [M]) shifts the area–mismatch frontier down 6.8×. Under R13's mirror share σ(ΔI/I) ≤ 0.40 %, **nf = 16, R_s = 8** (σ = 0.385 %, 704 µm²) is the smallest feasible design [D].
- (b) Folded-cascode OTA (`nf_pair = nf_sink`, multiples of 4 for exact 2 : 3 sink : diode ratio): input-referred offset σ(V_os) falls monotonically with matched gate area against R13's loop gate σ(V_os) ≤ 2.0 mV (0.40 % of V_REF). **nf = 28** (nb = 42, σ = 1.93 mV = 0.385 %, 364 µm²) is the first feasible step (nf = 24 misses at 2.06 mV) [D].
- (c) Compensation (`C_F`, `C_g` at ω_u = p_A / 4.4 for PM ≥ 60 °, R6): larger C_F lowers duty sensitivity C_U / (C_F + C_U) (gate ≤ 0.20 %/%, R9) at linear cost in C_g MIM area and start-up slew time (gate ≤ 60 µs, R7; worst MC draw 49.4 µs at C_g = 79). **C_F = 4, C_g = 79** (92 MIM units = 2300 µm², 0.20 %/% recipe / 0.155 %/% measured) sits at the exact feasible corner [D; M].

## 3. Typical waveform

![](fig/ic_source_02_waveform.png)

**Settles in 24 µs from a cold supply; node a saws 74.7 mV p-p around V_REF at 20 MHz**

- Start-up: one-period-average current peaks at 1.55 µA (0.64 µs) while vg slews, within 1 % of its
  final value at 24.3 µs (gate 60 µs, R7) [M; U].
- Settled: I_OUT = 550.3 nA, +0.93 % vs C_U V_REF f_CLK (gate 1.5 %, R1) [M; A]; node a mean +0.72 mV
  from V_REF (gate 2 mV), 74.7 mV p-p [M].
- Current ripple 23.9 nA p-p at the raw time points [M, `nom_i_out_pp_na`]; integrated on the Ramp
  0.0063 LSB (gate 0.05, R4) [M; C]. The plotted trace is the 2 ns linearised grid.
- Bench: ramp node held at 1.2 V, clock from 150 ns, 50 % duty [bench `tb_ic.py`].

## 4. Results against the gates

![](fig/ic_source_03_results.png)

**29 / 29 PASS; the slow-current sum is the thin one: 1.956 % of a 2.0 % allocation**

- Tracking at the MIM ss / ff corners 0.167 % (gate 1 %, R2); output resistance 124 GΩ over the
  0.420–2.156 V span (≥ 2 GΩ, R3) [M].
- Current noise through the 13.8 µs kernel 0.0218 LSB at code 255 (gate 0.11, R5) [M; C].
- Loop PM 67.0° typical, 71.2° ss, 62.3° ff (gate 60°, R6); unity 170 / 129 / 224 kHz [M; A].
- Duty sensitivity 0.155 %/% (gate 0.2, R9); AV_DD 3.0 / 3.6 V 0.0148 % (gate 0.5, R10) [M; A].
- Power 50.2 µW = AV_DD 24.2 + DV_DD 26.0 (phase generator) (gate 80, R12); headroom ≥ 311 mV typical,
  113 mV worst with the ramp at its top (XPLC2, ff/85 °C/3.0 V) [M].

## 5. PVT

![](fig/ic_source_04_pvt.png)

**45 cells: the current error stays within +0.71..+1.13 %, ±0.21 % about its mean**

- Current vs C_U V_REF f_CLK +0.71..+1.13 % (mean +0.92 %), largest at ff/85 °C/3.3 V [M].
- Spread about the PVT mean ≤ 0.21 % (ss/0 °C/3.0 V), gate 1.0 % (R2) [M; A].
- Worst headroom 113 mV at ff/85 °C/3.0 V, device XPLC2 (OTA load cascode) (≥ 0, R8) [M].
- Start-up ≤ 28.1 µs (fs/85 °C/3.0 V), gate 60 µs (R7) [M; U].

## 6. Mismatch

![](fig/ic_source_05_mc.png)

**100 draws: 3σ = 1.43 % (gate 2.0 %); start-up tail to 49.4 µs**

- Current error mean +0.96 %, σ 0.48 %, range −0.30..+2.15 % [M]; by part: loop (OTA offset) 0.34 %,
  pass mirror 0.29 %, switched capacitor 0.01 % [M].
- Slowest current = mismatch 3σ + PVT below the mean + 2 % duty × R9 = 1.956 % ≤ the Ramp's 2.0 % slow
  allocation (ADR 0025) [M; C] — 0.044 % of margin.
- Start-up median 24.3 µs, worst 49.4 µs (draw mc_2), 15 of 100 draws over 30 µs; gate 60 µs [M; U].

## Gaps (not run)

- Ideal bias sink in the block benches; layout and post-layout results are in `SLIDES_PEX.md` (3 FAIL); no VACASK transient noise of the source.
- In the Ramp's four-cell bench (frozen v5 macro) and in Analog_top v6+ it runs on the real circuit
  (ramp_simple slide 6); in the v9 macro its output XMO carries 0.550 µA over the ramp on
  `bias_gen_s`'s 3.25 µA [M, `runs/analog-top/20261217T014027Z`, 90 / 90 PASS].
- `runs/ic-source/20261106T052524Z` is still the latest record (checked 2026-11-20); data and figures
  rebuilt from it unchanged.
