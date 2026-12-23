# midref (midrail_ref) — slides

Block: `mixed_signal/midrail_ref` (cell `midref` = `midref_div` + one `midref_buf`; ADR 0016 sizing,
ADR 0021 one output). One V_DD/2 output **V_REF**: every cell's S0′ (netlist S2) level and every
comparator's reference input (inn of the 11-device `comparator`, ADR 0033; the plate is on inp).
Record for every [M] number below unless another run is named: `runs/midrail-ref/20261217T013936Z`
(verify + schematic, PDK `792ef670`, 44 / 44 PASS). `tb_cmp` uses the macro's 11-device comparator
(`../comparator/comparator.spice`, plate `top` on inp, the node on inn). The tap MIM `XCT` was enlarged to 5 × 5 µm
for the MIM area rule; the numbers below are with it.
Ideal bias I_B 12.36 µA [D, `data/sizing.json`].
LSB in this block's benches: 1.5 V / 256 = 5.86 mV [C, `bench.py`] (the macro's ADR 0025 grid is 6.70 mV).
Data: `extract.py` → `data/`; it asserts every re-derived figure against the record's `metrics.json`.

Rebuild: `python extract.py && cd .. && python make_all.py midrail_ref` (host venv). The waveforms need
`waves.py` once (container, see slide 2).

---

## 1. Circuit

![](fig/midref_01_circuit.png)

**Divider + one class-AB flipped-voltage follower**

- Divider: 2 × 204.1 kΩ ppolyf_u_3k, 54.5 fF MIM on the tap [M, opdev replicas]; output MIM 283.6 fF [M].
- Upper follower XM1 (input, 13.69 µA) / XM3 (shunt, 29.47 µA) / XM2 (diode, 15.79 µA); lower XM4 (14.99 µA) / XM6 (30.78 µA) / XM5 (15.79 µA) [M, typical / 27 °C / 3.3 V].
- Bias mirror from the ideal I_B 12.36 µA: XMBN → XMBN2 / XMBP (13.96 µA) → XMIB, XMIT [M]. In the macro `bias_gen_s` supplies it: 11.17 µA typical [M, `runs/bias-gen/20261222T015024Z`].
- L 0.34 µm (shunts 0.36 µm); XM1, XM2 20 fingers of 2 µm, XM4, XM5 26 of 0.5 µm [D, `midref.spice`]. Area 441 µm² [P, v2 README area rules].
- `XCT` is 5.00 × 5.00 µm (25 µm²), at the MIM minimum area (MIMTM.8a) [D, `midref.spice`].

## 2. Design recipe and Pareto frontier

![](fig/midref_01b_pareto.png)

**180 000 table samples → 17 ngspice front peels → log-normalised utopia knee `r0_161135`**

- Method [M, `midrail_ref_v2/size_v2.py`, ADR 0016 sizing kept device-for-device in `midref` (ADR 0021)]: Stage A samples 180 000 short-L designs (L ∈ [0.28, 0.36] µm [U]) via calibrated pygmid LUTs (27 592 table-feasible), then Stage B peels the Pareto front in ngspice over 45 PVT cells + 0.69×/1.77× bias, S0′ kick, noise and comparator decision (16 / 17 PASS; 7 sit on the final ngspice Pareto front).
- Objective [U]: minimise both per-buffer area and supply power, selecting the Pareto point closest to the utopia corner on log-normalised `(Area, Power)` axes (`knee()` in `size_v2.py`).
- Constraints [C/B/A]: follower headroom hr_f ≥ 0 over 45 PVT + bias span, |V_DD/2 error| ≤ 50 mV, S0′ kick settling ≤ 250 ns, noise ≤ 0.080 LSB, differential offset σ ≤ 2 LSB.
- (a) Optimal pick **`r0_161135`**: 340.4 µm² per buffer (441 µm² single-buffer total with full divider) and 260.3 µW single-buffer ngspice power (247.0 µW/buf with shared divider) [M]. The minimum-area endpoint (`r0_176603`, 221.7 µm²) costs +95 % power (507.0 µW); the minimum-power endpoint (`r0_168302`, 229.8 µW) costs +23 % area (419.2 µm²) and shrinks follower headroom to +17.3 mV.
- (b) Binding constraint: settling (≤ 16 ns vs 250 ns) and noise (0.0386 vs 0.080 LSB) have wide margin; follower headroom at ff/85 °C/3.6 V sets the ~230 µW power floor at L ≤ 0.36 µm (run-1 Stage B shows the infeasible headroom wall below the front). `r0_161135` keeps **+70.8 mV** of headroom margin at the knee [M].

## 3. S0′ kick and recovery

![](fig/midref_02_waveform.png)

**One cell's S0′ event is back within ½ LSB in 10 ns**

- Bench `tb_kick.spice`: S0′ and S0 close together on one cell's 54.52 fF MIM + 17.12 fF plate parasitic [D, bench]; case 1 V_REF sinks −89.8 fC, case 2 sources +80.7 fC [M].
- Peak 194.4 / 173.2 mV from the settled level; back within ½ LSB (2.93 mV) after 10.0 / 10.0 ns; residual at 250 / 300 ns ≤ 0.0004 mV [M]; gate ≤ 250 ns [C].
- Settled level −3.98 mV from V_DD/2 = the typical V_DD/2 error (op record) [M].
- Waveforms: `waves.py` re-simulates the block's own `tb_kick.spice` (filled by `bench.fill` / `verify.kick_subs`) with `wrdata`, through `mixed_signal/midrail_ref/container.sh` (not a `sim.sh` target). The kick bench has no comparator; its measures equal the latest record's typical row (194.415 mV, 9.954 ns, −89.81 fC; asserted in `extract.py`).

## 4. Typical results vs gates

![](fig/midref_03_results.png)

**All gates pass; one timeline constraint reported**

- V_REF − V_DD/2: −3.98 mV typical, worst −8.58 mV (fs/85 °C/3.6 V) ≤ 50 mV [A bound] [M]. Supply 78.86 µA = 260.3 µW incl. I_B (max 87.2 µA) [M].
- Follower headroom ≥ 0: worst +71 mV (ff/85 °C/3.6 V); bias sources +1033 mV, output diodes +591 mV [M].
- Noise V_REF(decision) − V_REF(sample): 0.0365 / 0.0367 / 0.0370 LSB at tt27/3.3, ss85/3.0, ff0/3.6 ≤ 0.080 LSB allocation [B]; two buffers on one tap, same spectra, 0.0383–0.0386 LSB [M].
- 11-device comparator on the node (V_REF on inn): trip shift +0.0029 LSB ≤ 0.05 [C]; node within 15.5 µV in the 200 ns before the trip ≤ ¼ LSB = 1465 µV [C] (3941.2 µV over the conversion: the node drives the input pair whose drain is the high-impedance output); a neighbour's S0′ closing during a hold moves a trip ≤ 2.2e-5 LSB ≤ 0.25 [C] [M]. Drawing check: `tb_cmp.sch` as drawn falls +0.472 ns after the bench (gate 1 ns) [M].
- Reported, not gated: at a 2 LSB code the sourcing case makes the held cell's dout fall falsely during the hold (lowest dout −0.016 V) [M]. The frozen timeline never closes an S0′ while another cell holds (macro rule) [D, README §3].

## 5. PVT

![](fig/midref_04_pvt.png)

**45 PVT cells + 0.69× / 1.77× bias**

- Rows: 5 corners, plus typical / 27 °C at 0.69× and 1.77× I_B (bench.py span [M, old bias_gen]); columns 0/27/85 °C × 3.0/3.3/3.6 V [C]. Bias-span kick runs at 3.3 V only.
- (a) Follower headroom ≥ 0: worst +71 mV at ff/85 °C/3.6 V; +209 mV at 0.69× / 3.6 V [M].
- (b) V_DD/2 error: −0.6 … −8.6 mV; worst −8.58 mV at fs/85 °C/3.6 V; bound 50 mV [A] [M].
- (c) S0′ kick, slower charge direction: 7.4 … 15.1 ns; worst 15.1 ns at ss/85 °C/3.0 V ≤ 250 ns [M].
- In the macro, `bias_gen_s` delivers 0.66–1.38× of 12.36 µA over its 135 cells, inside the span checked here except its low end (0.664 < 0.69) [D]. The bias-gen record covers that end: the same buffer devices (frozen previous copy) on the real generator at its 135 cells keep follower headroom ≥ +41 mV and V_DD/2 error ≤ 9.45 mV [M, `runs/bias-gen/20261222T015024Z`].

## 6. Monte Carlo

![](fig/midref_05_mc.png)

**V_DD/2 offset σ 4.25 mV: a pedestal common to all cells**

- Typical, 200 draws, reproducible: σ 4.25 mV, μ −4.31 mV, |μ| + 3σ 17.1 mV ≤ 50 mV [A bound] [M].
- ff/85 °C/3.6 V: σ 4.21 mV, μ −7.71 mV, |μ| + 3σ 20.3 mV; ss/0 °C/3.0 V: σ 4.17 mV, |μ| + 3σ 14.7 mV [M].
- Follower headroom under mismatch (reported): ff/85/3.6 3 of 200 draws below 0 (worst −12 mV, nominal +71 mV); ss/0/3.0 worst +689 mV [M].
- One node: V_REF is both the plate level and the comparator reference, so the offset moves their common level only (no reference pedestal between them) [D, ADR 0021]. Divider ratio mismatch not modelled by the PDK [P].

## Not covered / open

- Bias from `bias_gen_s` (ideal I_B here); its low end 0.664× is just below the 0.69× checked.
- Layout and post-layout results are in `SLIDES_PEX.md`. Not modelled or not run: divider local mismatch [A]; VACASK transient noise.
- The settling after all four cells' S0′ close at once (start of tracking).
