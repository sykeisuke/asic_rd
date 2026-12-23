# Old PDK (open_pdks f6eeac7d) vs new PDK (792ef670): every block

**Study, not the chip's cell.** This compares two PDK versions on the designs of
2026-11-04; several of those blocks have changed since.

Slides for the PDK update of ADR 0028 (2026-11-05). Labels: [M] measured, with
the run it comes from; [P] PDK file; [D] derived here; [U] user decision.
"old" runs live in a local copy of the tree, not in this repository (code as of
2026-11-04, plain docker, so the container sees the image's own
`/foss/pdks` = f6eeac7d). "new" runs are the main
tree's on 792ef670 through `scripts/docker-pdk.sh`. Every run path below is
`runs/<target>/<stamp>` of that tree.

**Design version (historical comparison).** Every pair ran the code of
2026-11-04, the same in both trees. That is the current design for
`bias_gen` (its comparator benches have changed since, latest record
`bias-gen/20261222T015024Z`), `vrlo_ref`, `ramp_simple`, `ic_source` and `latch`
(compared with later records: `vrlo-ref/20261118T211050Z` and
`ramp-simple/20261118T211331Z`, every check line equal, compared 2026-11-20).
It is **not** the current design for `midref` (its tap MIM has since grown from
4.423 to 5 µm square, latest record `midrail-ref/20261217T013936Z`), `comparator`
(the 10-device cell, now `comparator_bkp/comparator_10dev`; current: the 11-device
`comparator` of ADR 0033), `sample_seq` (the ADR 0027 flop pipeline; current: ADR 0031),
`analog_top` (macro v7, codes 17 / 81 / 160 / 239; current v9,
16 / 79 / 158 / 237, `runs/analog-top/20261217T014027Z`) and
`cell_trannoise` (one v7 cell). Their numbers here show only that the PDK
change moved nothing; the current design's numbers are on those blocks'
own slides. Each figure states the design version in its top line.

Reproduce: `python extract.py` (WSL venv), then
`python ../../make_all.py pdk_compare`. Do not re-run `extract.py` now: it
reads the new tree's current data files, which for the comparator, the
sequencer and the macro belong to later designs; the figures rebuild from
`data/` as extracted on 2026-11-13. The old-PDK ic-source run:
`scripts/run_old_ic_source.sh`; the model test: `cox/run_cox.sh`.

## Slide 1 - what changed in the simulator models

![](fig/pdk_02_foxsub.png)

- The ngspice model files differ in exactly one card, repeated 9 times in
  `sm141064.ngspice` and in `sm141064.spice`: the poly-resistor substrate
  capacitor `fox_sub`, `.model fox_sub c` `+ cox=8.85e-05` (f6eeac7d) ->
  `.model fox_sub c cj=8.85e-05` (792ef670) [P] (`data/foxsub_models.csv`).
  It sits in `npolyf_u/s`, `ppolyf_u/s`, `ppolyf_u_1k/2k/3k`,
  `ppolyf_u_1k_6p0/2k_6p0`, as two halves `c1 1 3` / `c2 2 3`,
  `l = r_l/2`, `w = r_w` [P].
- `design.ngspice`, `sm141064_mim.ngspice`, `smbb000149.ngspice` (and their
  `.spice`) are byte-identical: MOS corner models, MIM, design parameters
  unchanged [P] (`data/model_files.csv`).
- Does ngspice honour `cox` on a C model? The earlier experiment
  left no output file; ADR 0028 records
  its conclusion (both 8.85 fF for 100 um^2). Re-run here, ngspice-46 in the
  pinned image: `cox=8.85e-5` 8.85 fF, `cj=8.85e-5` 8.85 fF, a C model with
  neither 0 fF [M] (`cox/run_cox.sh`, `data/coxtest.txt`). So `cox` is read
  as the area coefficient, not ignored.
- The real resistors under each commit, same deck: `ppolyf_u_3k` 1 x 20 um
  63.28 kohm, driven-half substrate C 0.853 fF; 1 x 64.98 um 204.1 kohm,
  2.753 fF; `ppolyf_u` 1 x 10.73 um 4.084 kohm, 0.451 fF; old = new in every
  digit printed [M] (`data/coxtest.txt`).
- Who instantiates them (`data/foxsub_use.csv`, netlists only):
  `bias_gen` 5 `ppolyf_u`, `midref` 2 `ppolyf_u_3k`, `vrlo_ref` 55,
  `ic_source` 49, `analog_top` 111 (bias_gen_s 5, midref_div 2, vrlo_ref 55,
  ic_source 49) [M]. None in `comparator`, `latch`, `sample_seq`,
  `ramp_simple`; `ramp_simple`'s benches load `vrlo_ref` and `ic_source`
  (`data/bench_dependencies.csv`).

## Slide 2 - every paired target

![](fig/pdk_01_overview.png)

- 20 targets paired on 2026-11-05, same code, same phases (`data/pairs.csv`).
  They differ on two, `drc` (density reports) and `top-placement` (P&R noise);
  every result metric both records carry is identical on the other 18, four of
  which (`nmos-dc`, `nmos-width`, `sample-seq`, `layout`) record none; run times (`*_s`, `*_sec`,
  `*_seconds`, `tn_wall_s`) excluded and listed in `pairs.csv` [M].
- Result metrics compared and identical: bias-gen 105, midrail-ref 85,
  vrlo-ref 106, ic-source 610, ramp-simple 484, ramp-gen 1103, analog-top
  func 468, comparator 76, comparator-schematic 37, latch 84,
  cell-trannoise 96, chip-floorplan 75, lvs 4, gf-inverter 12 [M].
  sample-seq records no metrics: its 39 check lines are equal [M].
- Not the simulator: `drc` MOMU / MOMU2 density violations 0 -> 4 (new rule
  DCF.1a in `density.rb`; density is reported, not judged) and
  `top-placement` vias +1 / +2, wirelength -5 of 114699, hold WS
  0.5485 -> 0.5471 ns, analog-macro density report 7 -> 8 [M]
  (`drc/20261105T104802Z` vs `20261105T164256Z`,
  `top-placement/20261105T105237Z` vs `20261105T114107Z`).
- Verdicts that flip are not numbers: `cell-trannoise` new FAIL = the
  drawings netlist `comparator_d` with ` m=1 par=1` (new xschem symbols,
  regenerated 2026-11-06, ADR 0028); `layout` new FAIL = `CMP.gds` not
  writable in the main tree. `chip-floorplan`, `lvs`, `top-placement` FAIL
  under both [M].
- Pairing corrections made here: bias-gen uses the second pair of the day
  (`20261105T164455Z` vs `20261105T164635Z`): the first pair's only
  difference, noise estimate 0.0953 -> 0.0956 LSB, comes from
  `verify_bg.py` reading `ramp_gen/data/noise_breakdown.csv` while the
  concurrent ramp-gen run rewrote it [M][D]. analog-top: compare.json paired
  old `func` with new `schematic op`; the like pair is `20261105T132449Z` vs
  `20261105T142409Z` (PHASES=func, 468 identical) [M].

## Slide 3 - blocks with poly resistors, per PVT cell

![](fig/bias_gen_pdk.png)

![](fig/midrail_ref_pdk.png)

![](fig/vrlo_ref_pdk.png)

![](fig/ramp_simple_pdk.png)

- The paired runs already ran these blocks' default phases, which include
  their PVT and MC benches; the per-cell data files of both trees are
  byte-identical (`data/percell_compare.csv`) [M]:
  - `bias_gen` (`fig/bias_gen_pdk.png`): 135-cell op (2160 values),
    135-cell comparator delay (810), startup 183 rows, MC 201 draws,
    noise spectrum 161 points: max |new - old| = 0. Old `bias-gen/20261105T164455Z`,
    new `bias-gen/20261106T045549Z`.
  - `midrail_ref` (`fig/midrail_ref_pdk.png`): kick at 47 cells x 2 cases
    (752 values), MC 201 draws: 0. Old `midrail-ref/20261105T040116Z`, new
    `midrail-ref/20261106T045524Z`.
  - `vrlo_ref` (`fig/vrlo_ref_pdk.png`): 49-cell transient (490 values),
    98 loop points, MC 201, macro check: 0. Old `vrlo-ref/20261105T040447Z`,
    new `vrlo-ref/20261106T045742Z` (latest record
    `vrlo-ref/20261118T211050Z`: all 72 check lines and 106 metrics equal
    to it).
  - `ramp_simple` (`fig/ramp_simple_pdk.png`): PVT 135 rows (45 cells x
    3 MIM corners, on the real `vrlo_ref`), 32-level adc4: 0. Old
    `ramp-simple/20261105T040841Z`, new `ramp-simple/20261106T051310Z`
    (latest record `ramp-simple/20261118T211331Z`: all 44 check lines and
    522 metrics equal to it). The `vrlo_ref` macro check and `ramp_simple`'s
    adc4 run on frozen v5 macro copies in those blocks' folders, not on v7
    or v8.
- The data file's run is matched by its modification time against the run
  windows of the same tree (`extract.py`, `producer()`).
- Code of these five block folders is identical between the trees
  (`data/code_identity.csv`; `data/`, `work/`, `assets/`, `lut/` excluded)
  [M].

## Slide 4 - ic_source PVT and MC under the old PDK

![](fig/ic_source_pdk.png)

- The paired run of 2026-11-05 used `PHASES=size schematic op loop noise
  plot check`: 610 result metrics identical (`ic-source/20261105T042246Z` vs
  `20261105T161507Z`) [M]. Its new side shows 29 checks against 25 because
  `phases.sh` re-uses the last PVT / MC lines of a phase that is not
  selected; those 4 lines are not a 792ef670 result.
- Run this session under f6eeac7d in the old tree, as paired.sh ran its old
  side, with the new tree's default phases (adds `pvt mc`), JOBS=4:
  `scripts/run_old_ic_source.sh`, run directory
  `/root/asic_rd_pdk792/runs/ic-source/20261113T163345Z` [M].
- PVT, 45 cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V), 33 quantities per
  cell (1485 values: current error, every headroom, start-up, power,
  ripple): `data/pvt.csv` of the old run equals the new tree's
  (`ic-source/20261106T052524Z`) byte for byte, max |new - old| = 0 [M].
  The typical / corner operating points (`op.csv`, 14 cases, 462 values)
  also equal [M]. New record for reference: current error +0.71..+1.13 %,
  headroom >= 112.6 mV, 45 / 45 pass [M] (`ic-source/20261106T052524Z`).
- MC (100 draws): the host wrapper of the old run was stopped by Claude
  Code's memory-pressure reaper; its container finished (19:44Z) and
  `scripts/finish_old_ic_source.sh` wrote the record the wrapper would
  have: 29 / 29 PASS, the same as the new record. `mc.csv` (100 draws)
  equals the new tree's byte for byte, and all 631 result metrics the two
  records share are equal (run times excluded) [M]
  (`/root/asic_rd_pdk792/runs/ic-source/20261113T163345Z` vs
  `ic-source/20261106T052524Z`). The f6eeac7d-era record of 2026-10-29
  (`data/old_tree_ic_source_data_before/`) equals it too (older code,
  supporting evidence only).

## Slide 5 - MOS / MIM-only blocks and the macro

![](fig/comparator_pdk.png)

![](fig/latch_pdk.png)

![](fig/sample_seq_pdk.png)

![](fig/analog_top_pdk.png)

![](fig/cell_trannoise_pdk.png)

- `comparator` (`fig/comparator_pdk.png`; the 10-device cell of that date,
  now `comparator_bkp/comparator_10dev`), `latch`, `sample_seq` (the ADR
  0027 design of that date): no poly resistor in the netlist, MOS and MIM
  models byte-identical, typical pairs identical (76 + 37, 84 metrics; 39
  check lines) [M][P]. The current 11-device `comparator` and the ADR 0031
  sequencer have no poly resistor either; they were not paired. Their PVT / MC
  (`comparator-pvt`, the latch's PVT) were not re-run under the old PDK: the
  models they read are the same bytes.
- `analog_top` (`fig/analog_top_pdk.png`): macro v7 of that date (ADR 0027
  sequencer, 10-device comparator, codes 17 / 81 / 160 / 239 under both
  commits): typical function (468 metrics, codes, trips, power) identical on
  2026-11-05 [M]. No PVT phase existed for analog-top under either commit
  at that date, so none is compared. The current v9 macro ran only on
  792ef670 (`runs/analog-top/20261217T014027Z`).
- `cell_trannoise` (`fig/cell_trannoise_pdk.png`, one v7 cell with the
  10-device comparator): 96 metrics identical
  (`cell-trannoise/20261105T104005Z` vs `20261105T164051Z`) [M]; the
  one-cell netlist (switches, MIM, comparator, latch, ramp_simple's MIMs)
  holds no poly resistor.

## Gaps

- `ramp-simple`'s `src` phase (the ramp on the real `ic_source`, 23 macro
  runs) is not in `make ramp-simple`'s default phases. It was not paired
  under f6eeac7d; it was re-simulated on 792ef670 on 2026-11-13 (container
  run `runs/ramp-simple/20261113T163227Z`, judged in `20261113T173433Z`):
  every `adc4_src_*` metric equals the f6eeac7d-era lines of 2026-10-30.
  The latest record `20261118T211331Z` re-uses those lines.
- Not compared old vs new: `comparator-pvt`, the latch PVT, `analog-top`
  PVT (new since 2026-11-13), the bias_gen / vrlo_ref `size` searches, PEX,
  layout DRC of new cells. Only the ngspice-visible change is covered;
  KLayout DRC / LVS deck changes (ADR 0028) show up only through `drc`,
  `lvs`, `top-placement` above.
- VACASK: `cell-trannoise` translates the PDK models with its own converter;
  the one-cell bench has no poly resistor, so `fox_sub` does not reach it.
