# ramp_gen — verification record

Detailed record of every verification of this block. The one-line status
is in [`VERIFICATION_MATRIX.md`](../../docs/VERIFICATION_MATRIX.md); update both when a result changes.

## Current status

Cells `ramp_gen` (Miller integrator) and the old PMOS-mirror `ramp_simple`.
**Comparison record only**: not in the macro since `Analog_top` v6 (ADR 0026).

- `ramp-gen` 100/100 (`runs/ramp-gen/20261106T050023Z`). Kept because
  `vrlo_ref`'s benches and the comparison report `COMPARISON.md` use it.

## Records

Rows are in the order they were recorded (oldest first) and keep the
folder, cell and target names they were recorded under; the name map is in
`docs/VERIFICATION_HISTORY.md`. Run history before 2026-11-05 03:49 UTC was
lost (`runs/` deletion), so stamps older than that no longer exist on disk.

| Domain | Verification | Status | Reproducible target |
| --- | --- | --- | --- |
| 8-bit unit cell | Shared ramp generator `ramp_gen`: Miller integrator (4 pF MIM, 0.469 uA slope current on a 0.5 V virtual ground), two-stage OTA, 2 pF MIM output, on its OWN bias_gen; xschem `ramp_gen.sch` netlists back (15 devices). Ramp: slope +0.008 %, INL 0.002 LSB, unchanged for 4 / 16 / 64 cells of load, PM 59-61 deg, recovery 578 ns, 82 uW. Four cells on the real ramp through the xschem testbench `tb_ramp_adc4.sch` (48 runs, real vs ideal ramp): codes 18/82/162/242 for mid-codes 16/80/160/240, error spread 0.064 LSB over 32 levels, the ramp's own INL 0.006 LSB and offset +0.53 LSB, its crosstalk share <= 0.004 LSB. Noise from 1 Hz by exact integration kernel (ngspice): 0.072 LSB at code 4, 0.113 at code 255 (OTA 1/f low, bias_gen 1/f high); VACASK transient noise per group (2 kHz-20 MHz) matches the kernel within error bars | PASS (typical) | `make ramp-gen` (`runs/ramp-gen/20261002T232629Z`) |
| 8-bit unit cell | Ramp comparison baseline `ramp_simple` (PMOS current source L = 8 um + the same 4 pF MIM + reset switch, same bias, same trim) through the same benches as `ramp_gen`, incl. the xschem four-cell testbench: meets 12 of the 20 shared requirements against 20 for `ramp_gen`. INL 0.096 LSB (bow), slope -2.9 / -12.9 % with 16 / 64 cells, error spread 1.02 LSB on real cells, integrated trip-kick crosstalk +0.11 LSB; better in noise (0.008 / 0.088 LSB at codes 4 / 255 vs 0.072 / 0.113), power (23 vs 82 uW), area and recovery. Report: `mixed_signal/ramp_gen/COMPARISON.md` | MEASURED (baseline, not a candidate) | `make ramp-gen` (`runs/ramp-gen/20261003T001715Z`) |
| 8-bit unit cell | Versionless name of the frozen comparator copy (2026-11-18, user: no v1-2-3 names): `ref/comparator_updt` -> `ref/comparator_prev` (`cmp_updt.spice` unchanged; `tb_ramp_adc4_sch.py`, `tb_ramp_adc4.sch`, `tb_ramp_simple_adc4.sch`, `ref/unit_cell_bps/cmp_blk.sym`, `trannoise/tn_netlist.py` follow). A first run (`runs/ramp-gen/20261118T211336Z`, 74 PASS / 1 FAIL) missed one `os.path.join` form of the path in `tn_netlist.py` (FAIL: tn_netlist.py for case all); fixed and re-run: every PASS line equal to the previous record | PASS (comparison only) | `./scripts/sim.sh ramp-gen` (`runs/ramp-gen/20261118T212323Z`, 100/100; previous `runs/ramp-gen/20261106T050023Z`, 100/100) |
