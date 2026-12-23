# vrlo_ref — verification record

Detailed record of every verification of this block. The one-line status
is in [`VERIFICATION_MATRIX.md`](../../docs/VERIFICATION_MATRIX.md); update both when a result changes.

## Current status

Cell `vrlo_ref`: shunt regulator on a 7/55 AVDD tap = 0.420 V, the ramp's
pre-roll reset level (ADR 0018, re-tapped by ADR 0025).

- **PASS (pre-layout, ideal bias).** 49 cells (45 PVT + bias / ramp-current
  extremes): level error <= 7.08 mV, S1 kick <= 0.021 LSB, MC sigma 0.78 LSB
  (`runs/vrlo-ref/20261106T045742Z`, 72/72).
- Open: on the real bias output, layout, PEX.

## Records

Rows are in the order they were recorded (oldest first) and keep the
folder, cell and target names they were recorded under; the name map is in
`docs/VERIFICATION_HISTORY.md`. Run history before 2026-11-05 03:49 UTC was
lost (`runs/` deletion), so stamps older than that no longer exist on disk.

| Domain | Verification | Status | Reproducible target |
| --- | --- | --- | --- |
| 8-bit unit cell | VR_LO supplier `vrlo_ref` replacing the ideal 0.5 V `VVRLO`: shunt regulator (PMOS-input OTA with a g-node diode, NMOS shunt, keep-alive source, 3.44 pF decap) on a 5/33 AVDD tap (28 : 5 ppolyf_u_3k units, ratiometric, user decision); 38.8 uW typical, 2942 um2; IDEAL bias 1.37 uA. Search with mismatch in stage B (the first pick, L 0.5 um loads, read sigma 1.52 LSB). Over 45 PVT cells + bias 0.69/1.77x + ramp current 0.74/1.62x, on the real ramp_simple with a 40 fF-per-cell S1 model: start-up 0.036, S1 kick at TR 0.022, recovery 1 us after the 6.6 pC dump 0.021, record-to-record 0.008 LSB (each <= 0.05), level error <= 6.9 mV (<= 2 LSB, assumed), PM >= 87 deg reset / >= 60 deg ramping; real 13.8 us ramp at 3 cells agrees; noise <= 0.024 LSB (<= 0.04); MC sigma 0.78 LSB (200 draws, <= 1). In analog_top (typical): codes unchanged 17/79/157/235, pedestal -0.144 LSB, kick and two-record repeat <= 0.002 LSB; the block S1 model is 1.5x conservative against the real cells. REQUIRES the ramp released >= 300 ns after the last S1 (user decision; Analog_top's timeline has 100 ns: there ramp_simple's own XRST leaves 0.048 LSB at ss/85/3.0 with an ideal source); xschem `vrlo_ref.sch` netlists back. Not done: bias generator output, divider local mismatch (no model), layout/PEX, macro at corners (ADR 0018) | PASS (pre-layout, ideal bias, 300 ns timeline) | `make vrlo-ref` (`runs/vrlo-ref/20261010T111343Z`) |
| 8-bit unit cell | `vrlo_ref` re-tapped for the ramp's pre-roll (ADR 0025, user 2026-10-29): 7/55 AVDD = 0.420 V on 55 identical ppolyf_u_3k strips (tap after unit 48), every MOS and capacitor unchanged (the search, re-run at a start-up wait of T0 = 10 us instead of 3 us, selects p195 again: 36.8 uW, 3382 um2; at 3 us the ss cells had not settled and nothing passed). 49 cells (45 PVT + bias 0.69/1.77x + ramp current 0.74/1.62x): level error <= 7.08 mV (1.21 LSB, ss/85/3.0), start-up 0.000 mV, S1 kick at TR <= 0.021 LSB, recovery 1 us after the dump <= 0.024 LSB, record to record <= 0.011 LSB, PM >= 87.1 deg reset / >= 60.6 deg ramping, noise <= 0.024 LSB, MC sigma 0.784 LSB (200 draws); schematic netlists back (68 instances; the checker's node set is now derived from `vr.py`, it was a hard-coded 33-unit list). Macro check on the frozen `macro/ref_analog_top` (old PMOS-mirror ramp) with VR_LO = 7/55 AVDD and VR_HI = VR_LO + 1.5 V: codes 17/79/157/235 equal ideal vs real, common pedestal -0.152 LSB with spread 0.001, S1 residual -0.0003 LSB, two records 0.006 LSB. Reported: the block benches' S1 model 1.00x conservative against the macro (was 1.5x). The first run of the macro phase failed on a missing newline in `macro.py`'s tb_params rewrite (`runs/vrlo-ref/20261030T173133Z`, 0 of 8 measures); fixed and re-run. Allocations in the 5.86 mV unit; ideal bias, no layout / PEX, not yet with the 73-unit ramp in the macro | PASS (pre-layout, ideal bias) | `./scripts/sim.sh vrlo-ref` (`runs/vrlo-ref/20261030T182135Z`, 41/41; size `20261030T173133Z`) |
| 8-bit unit cell | Re-run after the comparator merge (2026-11-18: `../comparator` now holds the macro's 12-device `comparator`; the 10-device cell is in `comparator_bkp`). No vrlo_ref bench instantiates the comparator (`macro/ref_analog_top` is a frozen, self-contained macro netlist and is unchanged), so nothing in this folder changed; the run confirms nothing here read the moved files. Every PASS line equal to the previous record | PASS (pre-layout, ideal bias) | `./scripts/sim.sh vrlo-ref` (`runs/vrlo-ref/20261118T211050Z`, 72/72; previous `runs/vrlo-ref/20261106T045742Z`, 72/72) |
