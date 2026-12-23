# Layout flow: how the comparator layout is drawn (gdsfactory + LibreLane), checked, and steered by a person

**Study, not the chip's cell.** The example cell is retired; the chip's comparator layout is
`comparator_sk` (`../../comparator/`), drawn by the same generator rules.

What this deck explains: how `mixed_signal/analog_layout/misc/` turns the
comparator netlist into GDS. It covers what gdsfactory and LibreLane are, what
each one decides, why a layout that leaves the flow is known to be DRC/LVS
correct, and where a person has to judge it.

The example is `comparator_opt12`, the layout of the previous 12-device
comparator (retired by ADR 0033). It predates the two-cut rule of 2026-12-17:
its vias are single cuts. The LibreLane path is shown on the 11-device cell,
which is the only cell it was run on.

Labels: [M] measured (run named), [P] PDK rule, [D] derived, [U] user.

Rebuild: `python extract.py` (it runs the generators on the host through
`genstub.py` and reads the run records below), then
`python ../../make_all.py layout_flow/` and `python make_pdf.py`.

Records used:

| Record | Run | Verdict |
| --- | --- | --- |
| `comparator_opt12` layout | `runs/comparator-layout/20261120T195710Z` | 7 / 7 PASS |
| `comparator_opt12` PEX | `runs/comparator-pex/20261120T195807Z` | 28 PASS / 1 FAIL (delay) |
| five 11-device layouts incl. three LibreLane routes | `runs/comparator-layout/20261113T094127Z` | 37 / 37 PASS |
| their PEX | `runs/comparator-pex/20261113T094422Z` | FAIL: delay on all four, `pnr1` single fall |
| `comparator_opt` layout / PEX | `runs/comparator-layout/20261115T010905Z`, `runs/comparator-pex/20261115T011534Z` | PASS (12.47 ns) |
| `comparator_opt` step 1, first try | `runs/comparator-layout/20261115T001702Z` | FAIL, 8 DRC violations |
| iteration steps | listed in `data/records.json` (from `REPORT_OPT.md`, `REPORT_OPT12.md`) | every step DRC 0, LVS match |

How the figures get their geometry: `genstub.py` replaces gdsfactory with a
recorder. The real generator `comparator_opt12.py` then runs on the host, and
every rectangle in figures 3-6 is one that the generator drew. `extract.py`
checks that the stub reproduces the record: 26.57 x 19.49 µm, 64 fingers, 15
dummies, via cuts 79 / 40 / 4, and the same strap/track levels per row. It also
checks the row-macro pins. The GDS of record is still the container build.

## 1. The tools and the flow

![](fig/layout_flow_01_flow.png)

**Four tools, each with one job; a person writes the rules and judges the result**

- **gdsfactory** is a Python library for drawing layout.
  - A cell is a Python function (`@gf.cell`) that returns a `Component`: polygons on named layers, written out as GDS.
  - The `gf180mcu` plugin 1.0.0 supplies the layer map.
  - Its ready-made transistors are not used here, for two reasons. A matched row needs fingers of two devices in one diffusion. The plugin FETs also carry gate pads that fail `gf180mcu.drc` M1.2a (ADR 0008).
- **LibreLane** is the open RTL-to-GDS flow around OpenROAD, Yosys and KLayout. Here it runs only 8 steps: it places three row macros at coordinates the script gives and routes the nets between them. There are no standard cells.
- **KLayout with the PDK's own decks** (`gf180mcu.drc`, `run_lvs.py`) gives every DRC and LVS verdict. Magic's DRC is never reported.
- **kpex 0.3.12 + ngspice** measure what the wires cost, in nanoseconds.
- One command runs everything: `STAGE=opt12 ./scripts/sim.sh comparator-layout` draws the cell and signs it off. `./scripts/sim.sh comparator-pex` then extracts and simulates it.

## 2. Step 1: a person writes the row description

![](fig/layout_flow_02_rows.png)

**The matching is decided in a data structure, before any shape exists**

- `ROWS` in `comparator_opt12.py` describes the whole layout:
  - a row is a list of segments, and a segment is one diffusion strip;
  - a segment is written `[net, (device, gate), net, (device, gate), net ...]`;
  - neighbouring fingers share the diffusion between them.
- Choices a person made ([D], `REPORT_OPT12.md`):
  - the input pair is two rows, ABBAAB over BAABBA (common centroid in x and y), with 2 dummies at each end;
  - each mirror load is a single finger, same orientation, between dummies;
  - the bias mirror is 11 : 5 : 1 by finger count, interleaved T B T T B T T;
  - the buffers sit in their own segments, under or over the column of the same net.
- [M] 64 fingers: 13 devices and 15 dummies (`runs/comparator-layout/20261120T195710Z`).
- Dummies are declared as devices in the generated LVS reference, because the PDK's LVS deck has no dummy waiver.

## 3. Step 2: each finger becomes shapes, from DRC numbers

![](fig/layout_flow_03_finger.png)

**Every coordinate is computed; nothing is placed with a mouse**

- Gate i sits at x0 + SD_END + i·(L + SD). The S/D contact columns lie halfway between gates.
- The constants are `gf180mcu.drc` values [P] written into `comparator_d.py`:
  - SD 0.52 = CO.7 0.15 + CO 0.22 + 0.15;
  - SD_END 0.44 = 0.15 + 0.22 + CO.4 0.07;
  - contact 0.22 (CO.1) at pitch 0.47 (CO.2a);
  - M1 column 0.34 (CO.6a);
  - strap pitch 0.70 = 0.38 landing + M2.2a 0.28.
- Every S/D column runs on Metal1 to its net's Metal2 track (via1), or straight into the rail if its net is the row's rail.
- Every gate's poly runs to its net's Metal1 strap and is contacted there. The figure shows the vss, left and outa straps of this row.
- Change L, W or a finger and every shape moves with it. A new layout is a re-run, never an edit of the GDS.

## 4. Step 3: wires are placed by a rule (interval colouring)

![](fig/layout_flow_04_levels.png)

**Straps share a level only if they cannot touch; a person may pin a level**

- Each net's strap runs from its first to its last contact, plus its M3 vertical. Straps are placed in order of their left ends. Each takes the lowest level where it clears every other strap by ≥ 0.45 µm (GAP); if none is free, it opens a new level.
- N row ([M], the generator's own call):
  - vss, the dummy gates, takes level 0;
  - left overlaps vss, so it goes to level 1;
  - outa goes to level 2;
  - outb reuses level 0.
- Dashed levels were fixed by a person:
  - outb 0 / outc 2 (`BUF_STRAPS`): on adjacent levels the two buffer straps ran 0.32 µm apart, a Miller capacitance across XBUF3 / XBUF4. Moving them cut outb-outc from 0.545 to 0.363 fF (step 2, [M] `REPORT_OPT12.md`).
  - the plate inp on the outer level 2, with level 1 empty, and the quiet inn next to the diffusion.
- The generator checks its own output: two wires overlapping on one level stop it with an error, and no GDS is written.

## 5. The whole cell, layer by layer

![](fig/layout_flow_05_buildup.png)

**comparator_opt12: 26.57 × 19.49 µm = 517.8 µm², drawn entirely by the generator**

- Rows from the bottom: N, PB, PA, P2. The vss and vdd Metal1 rails sit over the substrate tap and the n-well tap.
- One M3 vertical per net that spans rows. Grounded M3 shields sit between outa/left, outa/bst, outb/outc and outc/dout.
- Pins: inp and dout on M3 at the bottom edge; inn and ibias at the top; vdd and vss as rails plus Metal4 straps for a chip power grid.
- [M] via1 / via2 / via3 79 / 40 / 4; 62 side-tap contacts; strap/track levels N (3, 1), PB (3, 0), PA (3, 0), P2 (2, 2) (`runs/comparator-layout/20261120T195710Z` REPORT lines).

## 6. Path B: gdsfactory rows, LibreLane routing

![](fig/layout_flow_06_librelane.png)

**Only GDS and LEF cross the boundary: OpenROAD sees boxes with pins and cannot touch a device**

- Path B uses the same `ROWS`. Each row becomes a complete macro (own rail, tap, well) with one Metal3 pin per net on the 0.56 µm routing grid (`comparator_pnr.py`).
- `build_pnr.py` writes the router's inputs:
  - a LEF per macro: SIZE, the pins, and OBS over Metal1/2 everywhere and over Metal3 except 0.3 µm around each pin;
  - black-box Verilog per macro;
  - the top netlist;
  - `config.yaml` with the macro positions.
- LibreLane steps: Yosys elaborate → Floorplan → ManualMacroPlacement → IOPlacement → GlobalRouting → DetailedRouting → TrDRC → StreamOut.
  - LibreLane's own KLayout.DRC step is left out: in 3.1.0.dev2 it stopped without an error line.
  - The verdict comes from the same PDK deck, through `signoff.py`, on the flattened routed GDS.
- What is scripted: devices, in-row wiring, pins, floorplan and netlist. What OpenROAD decides: the die-edge pin positions and every wire between rows, supplies included.
- [M] `comparator_pnr`: die 2028.4 µm², 194 µm routed, route DRC 0, KLayout DRC 0, LVS match (`runs/comparator-layout/20261113T094127Z`).
- The approach follows K. Guan, ICCAD 2026, hybrid GDSFactory + OpenROAD with LEF abstraction (ADR 0030). The paper's fine-grained per-finger LEF pins are not done here.

## 7. Why a layout that leaves the flow is DRC/LVS correct

![](fig/layout_flow_07_checks.png)

**It is not trusted because a generator drew it; every run is checked, and a FAIL stops it**

- **Finger check** (`build.py`): before any tool runs, every real finger's gate and S/D nets, its L, and the summed W and nf per device are compared with `analog_top.spice`.
- **DRC**: the PDK deck `gf180mcu.drc`. The 8 density rules apply to the whole die, so at cell level they are reported, not judged.
- **LVS**: `run_lvs.py --combine` against a reference generated from `analog_top.spice` plus the declared dummies.
- **Names**: LVS pairs nets by topology. A GDS with inp and inn swapped still "matched" ([M] CMP_LP, ADR 0010). `pin_names.py` therefore reads each extracted device back by net name, and a copy of the GDS with the pin labels swapped must fail that check: [M] 2 devices off, rejected.
- **A real catch**: the first try at `comparator_opt` step 1 had 8 DRC violations (M2.2a: 6, M3.2a: 2). The run FAILed and that layout was not used ([M] `runs/comparator-layout/20261115T001702Z`).
- **PEX** is the only gate that sees performance: [M] 13.75 ns > 12.5 ns at typical, 3.25 µA → **FAIL** (`runs/comparator-pex/20261120T195807Z`).

## 8. Clean is not the same as good

![](fig/layout_flow_08_layouts.png)

**Seven layouts, all DRC/LVS clean with every device on its nets; only one met the delay, and one did not work**

The chip's cell `comparator_sk` is not in this comparison: 8.09 ns extracted (`runs/comparator-pex/20261217T050211Z`).

- [M] Extracted typical delay ranges from 12.47 ns (`comparator_opt`) to 16.46 ns (`comparator_pnr2`).
- `comparator_pnr1` is DRC/LVS clean, but dout does not fall exactly once at tt and ff ([M] `runs/comparator-pex/20261113T094422Z`). It is functionally broken.
- `comparator_pnr` was faster than the generator's cell (13.15 vs 15.74 ns) only because the router put outb next to the plate. That is positive feedback with a 1.42 mV kick. Nothing asked for it, and a re-route can move it (`REPORT.md`).
- The `comparator_opt12` point is the 12-device cell, whose pre-layout delay is already 9.99 ns (11-device cell: 8.34 ns).
- None of this is visible to DRC or LVS. It is found by PEX and judged by a person.

## 9. The person in the loop, measured

![](fig/layout_flow_09_iterations.png)

**Each point is one rule change, one layout run and one PEX run; the person reads the sensitivity and keeps or reverts the change**

- Every step is DRC 0 and LVS match. What changes is the delay.
- `comparator_opt`:
  - step 6 removed 1.2 fF from outa but saved only 0.09 ns;
  - the sensitivity run then pointed at outa-outb coupling;
  - one grounded M3 wire between the two verticals (step 7) gave 12.47 ns ([M] `runs/comparator-pex/20261115T010446Z`).
- `comparator_opt12`:
  - per-pair sensitivity showed that 0.055 fF from the plate to `bst` cost 0.95 ns;
  - moving the inp pin to the bottom edge (step 3) took the delay from 14.63 to 13.84 ns;
  - steps 4 and 6 were tried and reverted (13.98, 13.76 ns).
- Final: 13.75 ns, still over 12.5 ns. Superseded: the chip's `comparator_sk` (ADR 0033) takes 8.09 ns, inside the budget (`runs/comparator-pex/20261217T050211Z`).

## 10. What the person owns, and how the layout stays understood

**The machine guarantees DRC/LVS; the person owns intent, judgment and the record**

- **Owns**:
  - the row description (matching, order, dummies);
  - the floorplan rules;
  - every pinned level, shield and pin edge;
  - keep or revert;
  - the budget decision.
- **Reads after every run**:
  - the KLayout render;
  - the REPORT lines: levels, via counts, vertical lengths, inp/inn distance from the pair centre;
  - the PEX per-net and per-pair sensitivity.
- **Writes down**:
  - each rule's reason, as a comment in the generator;
  - the "what changed and why" table and the step table with run records (`REPORT_OPT12.md`);
  - the design decision (ADR 0030).
- **Never** edits a GDS by hand, and never uses a GDS whose run has a FAIL in DRC, LVS or the name check.
- **Not run yet**: PEX at the worst PVT cells; mismatch on the extracted netlist; wiring R (kpex 0.3.12 writes 0 Ω, geometric bound 6.60 ps). For the chip's `comparator_sk`, DRC, antenna (0) and LVS inside the wired macro are done (`runs/analog-top-layout/20261217T175304Z`).
