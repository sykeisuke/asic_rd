# latch: the clocked latch after the comparator (slides)

Block `mixed_signal/latch` (ADR 0019, `SPEC.md` S1-S12): one `gf180mcu_as_sc_mcu7t3v3__dfxtn_2`.
Default-phase record (slides 1-3): `runs/latch/20261119T003808Z` (56 PASS / 0 FAIL, every default phase).
Since 2026-11-18 its kick bench `tb_kick` uses the previous 12-device comparator (plate `top` on inp, V_REF on inn,
dout falls at the decision; now `comparator_bkp/comparator_12dev`). It was not re-run with the 11-device
cell of ADR 0033 that the macro uses; only the kick / comparator numbers changed against
`runs/latch/20261106T033242Z` (10-device comparator). 45-cell PVT (slides 4-5): opt-in phase `pvt`, simulated
in `runs/latch/20261113T163447Z` (wrapper stopped for low memory, the container finished) and judged by
`PHASES=pvtcheck ./scripts/sim.sh latch`, record `runs/latch/20261113T181831Z` (10 PASS / 0 FAIL); still the
newest record with that phase, and the drive / aperture benches it uses did not change on 2026-11-18.
Figures rebuild from `data/` (`python extract.py`, then `python ../make_all.py latch`).

Labels: [M] measured (run named), [U] user, [C] contract, [P] PDK / library, [D] derived, [A] assumed.

## 1. One library flop between the comparator and the Gray capture

![](fig/latch_01_circuit.png)

- `dfxtn_2`, the frozen 3.3 V library's only negative-edge D flip-flop: static master-slave,
  26 devices, 59.27 µm² [P] (SPEC.md s.1); replaces the hand-made TSPC [U] (ADR 0019).
- d = the comparator's dout (11-device `comparator`, ADR 0033, sensed plate on inp, V_REF on inn; dout
  falls once at the decision) [D, `Analog_top/analog_top.spice` XCMP]; sampled on the falling edge of the 20 MHz
  count clock, half a count from the counter's rising edge [C]; q is the Gray capture clock,
  `wilkinson_gray_counter.v` unchanged.
- q drives 50 fF directly [U]: no buffer (buff_2 / buff_4 only add 0.07-0.14 ns of clock-to-q) [M]
  (explore phase).
- On DVDD, one per cell inside `atop_cell` next to its comparator [U].

## 2. Typical waveforms: one q edge per sampling edge, 0.49 ns clock-to-q

![](fig/latch_02_waveform.png)

- Drive bench, typical 27 °C / 3.3 V, clock edge 0.5 ns [A], d edge 10.4 ns 10-90 % (`bench.py`
  TDF_SLOW: the old 10-device comparator's slowest dout fall over PVT [M]
  `runs/comparator-updt-v3-pvt/20261007T024232Z`). Kept as a slow-edge case: the previous 12-device comparator's
  dout falls in 0.38 ns in `tb_kick` [M] and ≤ 0.69 ns over 135 cells on bias_gen [M, `runs/bias-gen/20261119T004707Z`].
- d moves once in each clock phase in each direction; q follows at the next falling clock edge only
  (S2) [M].
- Clock-to-q 0.49 ns (fall), 0.55 ns (rise); q 90-10 % fall 0.20 ns into 50 fF [M]
  (`data/drive.csv`, gates ≤ 20 ns / ≤ 2.15 ns).

## 3. Typical against the gates

![](fig/latch_03_results.png)

- S3 load on dout 3.57 fF (≤ 10 fF); S4 0.49 ns (≤ 20 ns), 0.20 ns (≤ 2.15 ns); S5 q within
  0.24 mV of its rail (≤ 1.0 V [U]) [M].
- S6 every clock edge up to 8 ns 10-90 % passes (largest tested; requirement 1 ns [A]) [M].
- S7 aperture: 90 typical runs, q falls exactly once and never rises; slowest clock-to-q 1.04 ns at
  1 fs from the boundary (< 75 ns) [M].
- S10 kick with the previous 12-device comparator in the cell: code-dependent part 2.8e-4 LSB (≤ 0.01 LSB), common
  part +7.1e-4 LSB (a pedestal term); S12 q at the first edge after dout in 32 / 32 code × phase runs [M].
  Comparator delay in this bench 0.78 ns from the plate's crossing of V_REF (carries the comparator's
  systematic offset; was 21.87 ns with the 10-device cell), dout fall 0.38 ns [M].
- Reported: DVDD 6.20 / 6.23 µW clocked (d high / low), leakage 1.58 nA [M].

## 4. 45 PVT cells

![](fig/latch_04_pvt.png)

- 5 corners × 0 / 27 / 85 °C × 3.0 / 3.3 / 3.6 V, same drive bench as slide 2 (d edge 10.4 ns, clock
  edge 0.5 ns [A], q into 50 fF [U]) [M] (`runs/latch/20261113T181831Z`, 10 / 10 PASS).
- Clock-to-q (fall) 0.392 ns (ff/0/3.6) .. 0.672 ns (ss/85/3.0), gate ≤ 20 ns; q fall into 50 fF
  ≤ 0.273 ns (ss/85/3.0), gate ≤ 2.15 ns, still no buffer [M].
- q moves once at each of the 4 sampling edges at every cell; load on dout ≤ 3.70 fF (ss/85/3.6),
  gate ≤ 10 fF [M].
- Reported: clocked DVDD power 4.26 .. 9.49 µW (highest ff/0/3.6), leakage ≤ 8.69 nA [M].

## 5. Aperture: bisected to 1 fs, q still falls once

![](fig/latch_05_aperture.png)

- At every one of the 45 cells the dout edge is bisected to 1 fs from the boundary between two
  sampling edges: 2025 runs, q falls exactly once, never rises, no runt towards V_DD/2 + 0.3 V,
  stays low (S7) [M] (`runs/latch/20261113T181831Z`).
- Slowest clock-to-q at 1 fs: 1.492 ns (ss/85/3.0), gate < 75 ns; slowest q fall in the aperture
  runs 0.326 ns [M].
- Regeneration time constant τ 17.8 .. 34.3 ps over the 45 cells; panel (b) names three:
  tt/27/3.3 23.3, ss/0/3.0 28.1, ff/85/3.6 21.6 ps [M] / [D] (fit of clock-to-q vs ln of the distance).
- Panel (a): typical q waveforms at −10 ps, −0.1 ps, −1 fs (q falls at this edge) and +1 fs (q falls
  at the next edge, 50 ns later) [M].

## Not covered (gaps)

- No mismatch, no PEX, no VACASK aperture-jitter bench for this cell (SPEC.md S9 not re-measured;
  the TSPC's 1.7 ps is not this latch's).
- The kick (S10 / S12) is typical only and the clock-edge sweep (S6) at four corner cells; neither is in
  the 45-cell PVT. The PVT phase was not re-run after the 2026-11-18 comparator switch (it has no
  comparator in it).
- S10 / S12 with the 11-device comparator of ADR 0033 not run.
- The drive bench's d edge (10.4 ns) still derives from the 10-device comparator; not re-derived for the
  11-device one (dout fall ≤ 1.83 ns over 45 cells, `runs/comparator-pvt/20261130T191715Z`, so the bench is
  conservative for S2 / S4).
