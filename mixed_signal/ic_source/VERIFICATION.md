# ic_source — verification record

Detailed record of every verification of this block. The one-line status
is in [`VERIFICATION_MATRIX.md`](../../docs/VERIFICATION_MATRIX.md); update both when a result changes.

## Current status

Cell `ic_source`: I = C_UNIT x V_REF x F_CLK = 0.545 uA from one unit MIM
switched at 20 MHz, folded-cascode loop, cascoded pass mirror.

- **PASS (pre-layout).** `ic-source` 29/29 (`runs/ic-source/20261106T052524Z`):
  current +0.93 % vs C V f, PVT 45/45, MC 3 sigma 1.43 %, slowest current
  1.956 % inside the 2.0 % allocation, headroom at the ramp top >= 113 mV.
- Start-up up to ~49 us (MC): the macro waits T0 = 60 us after power-up.
- Open: ideal bias sink in the block benches, layout, PEX.

## Records

Rows are in the order they were recorded (oldest first) and keep the
folder, cell and target names they were recorded under; the name map is in
`docs/VERIFICATION_HISTORY.md`. Run history before 2026-11-05 03:49 UTC was
lost (`runs/` deletion), so stamps older than that no longer exist on disk.

| Domain | Verification | Status | Reproducible target |
| --- | --- | --- | --- |
| Ramp | I/C current source `mixed_signal/ic_source` (cell `ic_source`, ports iout ibias clk avdd avss dvdd dvss) for `ramp_simple`: I = C_UNIT x V_REF x F_CLK = 54.52 fF x 5/33 AVDD x 20 MHz = 0.5452 uA, one unit MIM switched at the count clock (standard-cell non-overlap phases on DVDD), node a held at V_REF by a folded-cascode OTA (no chopper, offset by area: pair and fold sinks 28 x 2 um at L 1 um) through a degenerated (8 strips), cascoded PMOS pass mirror (16 fingers); C_g 79 units, C_F 4; no resistor or transistor current in the slope, no trim. Sizer reproduces, schematic netlists back (88 devices). Typical: I +0.93 % vs C V f, node a 0.72 mV, MIM-corner tracking 0.17 %, r_out 124 Gohm, ramp ripple 0.006 LSB, duty 0.155 %/%, AVDD 0.015 %, 50.2 uW (26 of it the phase generator on DVDD); PM 67.0 / ff 62.3 / ss 71.2 deg; noise 0.019 LSB at code 255; PVT 45/45 (current +0.71..+1.13 %, headroom >= 113 mV); MC 100 draws 3 sigma 1.43 %; slowest current 1.96 % inside the ramp's 2.9 % margin. Start-up 24.3 us typical, 28.1 us worst PVT, MC median 24.3 / max 49.4 us (15 of 100 over 30 us): R7 set to 60 us by the user (2026-10-29, power-up only), benches 70 us with the 5 us window after it. Ideal bias sink, no layout / PEX / VACASK noise, not yet in `ramp_simple` adc4 or the macro (T0 must rise to ~60 us) | SUPERSEDED 2026-10-30 by the ADR 0025 `ic_source` row below (was PASS (pre-layout)) | `JOBS=6 ./scripts/sim.sh ic-source` (`runs/ic-source/20261029T052948Z`, 28/28) |
| Ramp | `ic_source` against the ADR 0025 ramp (span 0.420-2.156 V from `ramp_simple`'s sizing record, slow allocation 2.0 %): devices unchanged, sizer reproduces, schematic netlists back (88 devices); output resistance over the new span 124 Gohm (>= 2); new gate: headroom of every loop and pass device with the ramp at its top (2.156 V x AVDD / 3.3) >= 0 at typical and ss/85/3.0, ff/85/3.0, ff/0/3.6: 311 / 190 / 113 / 217 mV; loop PM 67.0 deg; noise at code 255 with the load at the top 0.022 LSB; slowest current (mismatch 3 sigma + PVT + 2 % duty) 1.956 % <= 2.0 %; PVT 45/45 and MC re-used from `20261029T052948Z` (span-independent benches). Ideal bias sink, no layout / PEX | PASS (pre-layout; slow allocation 2 % margin) | `JOBS=3 PHASES="size schematic op loop noise plot check" ./scripts/sim.sh ic-source` (`runs/ic-source/20261030T173136Z`, 29/29) |
