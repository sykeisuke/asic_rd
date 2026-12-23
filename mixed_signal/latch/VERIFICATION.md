# latch — verification record

Detailed record of every verification of this block. The one-line status
is in [`VERIFICATION_MATRIX.md`](../../docs/VERIFICATION_MATRIX.md); update both when a result changes.

## Current status

Cell `latch` = one `gf180mcu_as_sc_mcu7t3v3__dfxtn_2` (negative-edge), no
buffer.

- **PASS (pre-layout).** Typical record 56/56 (2026-11-06 rebuild); 45 PVT
  cells incl. aperture bisection to 1 fs: q falls exactly once, clock-to-q
  <= 1.49 ns worst, q fall <= 0.27 ns into 50 fF
  (`runs/latch/20261113T181831Z`, 10/10).
- Open: mismatch, PEX, kick and clock-edge sweep over PVT.

## Records

Rows are in the order they were recorded (oldest first) and keep the
folder, cell and target names they were recorded under; the name map is in
`docs/VERIFICATION_HISTORY.md`. Run history before 2026-11-05 03:49 UTC was
lost (`runs/` deletion), so stamps older than that no longer exist on disk.

| Domain | Verification | Status | Reproducible target |
| --- | --- | --- | --- |
| 8-bit unit cell | Clocked latch after `cmp_updt`: negative-edge TSPC flip-flop + weak keeper + 50 fF driver (13 devices, `mixed_signal/cmp_tspc`), count clock uninverted, Gray capture RTL unchanged (q is its capture clock). Load on dout 1.9 fF (was 43.5-50 fF; cmp_updt delay -1.4 ns, dout fall 3.2 ns); clock-to-q 0.77-1.25 ns, q fall 0.57-0.71 ns into 50 fF, static levels within 20 mV, at typical / ss 0 C 3.0 V / ff 85 C 3.6 V; clock edges pass up to 6 / 8 / 4 ns (requirement 1 ns); one monotonic q fall for every crossing time down to 1 fs from the sampling edge (without the keeper q fell twice: lost conversion); VACASK aperture jitter 1.7 ps = 3.4e-5 LSB against the 0.010 LSB allocation; in-cell clock kick code-dependent 3.8e-5 LSB (L6 0.01), common 4.9e-4 LSB. NOISE_BUDGET L3 (tau <= 1 ns) not met as written (1.2 ns; S7 single-edge gate instead, user's decision); L4 sticky output not implemented (RTL unchanged); aperture/kick/noise typical only, no mismatch, no PEX, not yet in `unit_cell_bps` (ADR 0014) | PASS (block; L3 open) | `make cmp-tspc` (`runs/cmp-tspc/20261006T053805Z`; xschem testbenches `tb_*.sch` reproduce the benches, gates hold with drawn S/D junction geometry) |
| 8-bit unit cell | Clocked latch after `cmp_updt_v3` from the frozen library: `cmp_scff` = one `gf180mcu_as_sc_mcu7t3v3__dfxtn_2` (the library's only negative-edge flop; no `dffnq` in it), ports of `tspc_dff`. No buffer: q 90-10 % fall into 50 fF 0.20 ns typ, 0.27 ns worst of 4 cells (<= 2.15 ns; `buff_2`/`buff_4` simulated, only add delay); clock-to-q 0.44-0.67 ns; dout load 3.6 fF; clock edges pass to 8 ns at 4 cells; aperture 180 runs bisected to 1 fs at typ / ss0 3.0 / ff85 3.6: q falls exactly once, never rises, stays low, worst clock-to-q 1.27 ns, tau 22-28 ps (no keeper needed); kick with `cmp_updt_v3` code-dependent 2.05e-5 LSB (<= 0.01), q at the right edge in 32/32; power 6.20 uW typ in both d states (9.44 uW ff85; `tspc_dff` on the same bench 2.50 uW d high / 0.01 uW d low); schematic netlists back. No VACASK jitter bench, no mismatch, no PEX | PASS (pre-layout) | `make cmp-scff` (`runs/cmp-scff/20261010T185415Z`, ADR 0019) |
| 8-bit blocks | Latch `dfxtn_2` over 45 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V; d edge 10.4 ns, clock edge 0.5 ns, q into 50 fF), new opt-in phases `pvt` (`bench_pvt.py`, imports `bench.py` unchanged) / `pvtcheck` (`check-pvt.awk`), default phases unchanged: q moves once at each of the 4 sampling edges, static levels; dout load <= 3.70 fF (ss/85/3.6); clock-to-q 0.392 (ff/0/3.6) .. 0.672 ns (ss/85/3.0) <= 20 ns; q fall into 50 fF <= 0.273 ns (ss/85/3.0) <= 2.15 ns, no buffer; aperture bisected to 1 fs at every cell, 2025 runs: q falls exactly once, never rises, no runt, stays low, slowest clock-to-q 1.492 ns (ss/85/3.0) < 75 ns; tau 17.8-34.3 ps; reported DVDD 4.26-9.49 uW, leakage <= 8.69 nA. Smoke at typical reproduced the 2026-11-06 record. The simulating wrapper was stopped by the host for low memory; the container finished and the table was judged by `pvtcheck`. Kick (S10/S12) and clock-edge sweep (S6) not in the PVT set; no mismatch / PEX | PASS (pre-layout) | `./scripts/sim.sh latch PHASES='pvt check'` (simulation `runs/latch/20261113T163447Z`) + `PHASES=pvtcheck` (`runs/latch/20261113T181831Z`, 10/10) |
| 8-bit blocks | `tb_kick` on the macro's comparator (2026-11-18, user: consumer benches switch to the new comparator and re-run): `../comparator/comparator.spice`'s `comparator` (12 devices: the 10-device core + one output inverter), plate `top` on inp, VBL on inn, dout still falls at the decision (was the 10-device `cmp` with the plate on inn); `tb_sch.py` and the `check-tb.awk` instance line follow, gates unchanged. Every gate passes as before; kick code-dependent part 2.86e-4 LSB (was 2.05e-5; gate 0.01), common part +7.19e-4 LSB (was -1.25e-3). Comparator delay in this bench, measured from the plate's crossing of VBL (not from the static trip, so it carries the comparator's systematic input offset): 0.78 ns (was 21.87 ns); dout fall 0.38 ns (was 5.68 ns) | PASS | `./scripts/sim.sh latch` (`runs/latch/20261118T210517Z`, 56/56; previous default-phase record `runs/latch/20261106T033242Z`, 56/56) |
| 8-bit blocks | `vbl` renamed `vref` (2026-11-18, user: "VBL should be replaced by VREF everywhere"): `tb_kick` drops its separate `VVBL vbl` source (same ideal VDD/2 as `VVREF`), the comparator's inn on `vref`; `check-tb.awk` expects 17 bench lines. Every gate equal; numeric changes at solver level only: kick code-dependent part 2.86e-4 -> 2.82e-4 LSB, code-250 count ripple 110 -> 60 ps peak-to-peak | PASS | `./scripts/sim.sh latch` (`runs/latch/20261119T003808Z`, 56/56) |
