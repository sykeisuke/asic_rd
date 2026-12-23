# Three ways to lay out the comparator: cicpy, gdsfactory, gdsfactory + LibreLane

**Study, not the chip's cell.** This compares layout flows. Only one of the layouts,
`comparator_sk`, is in the chip; its own slides are in `../../comparator/`.

Eight slides. The comparator netlist has to become a GF180 layout that passes
the PDK's KLayout DRC and LVS, keeps the input pair and the mirror matched,
and still meets the 12.5 ns delay after parasitic extraction. Claude wrote all
the layout code, in three different ways:

- **A. cicpy.** Claude picked this first, before anyone asked for gdsfactory. It
  is a schematic-driven placer and router.
- **B. gdsfactory alone.** Python draws every shape and every wire.
- **C. gdsfactory + LibreLane.** gdsfactory draws the transistor rows, and
  OpenROAD routes the wires between them.

The slides compare how each flow drew the cell, what came out, and what went
wrong along the way.

**Read this first: the three flows did not all draw the same circuit.** A ran
only on the retired 6-bit comparator (9 transistors). B1 ran on the 13-device
`CMP_LP`. B2 and C ran on the same 11-device `comparator_d`, from the same row
description, so that pair (slide 6) is the only like-for-like comparison. B2
then went on to the comparator the macro uses today (`comparator_sk`). C was
never run on that cell, and A was never run on any 8-bit cell.

<!--
Sources (not shown on the slides). Every number on the figures comes from
layout_compare/data/records.json, which extract.py writes from these runs:
  runs/drc/20261106T133158Z                 A: CMP KLayout DRC 0 (pass true, 4/4)
  runs/lvs/20261106T133311Z                 A: CMP LVS mismatch (pass false, 3/4)
  runs/comparator-layout/20261113T094127Z   B2 comparator_d + C pnr/pnrc/pnr2/pnr1 (pass true, 37/37)
  runs/comparator-pex/20261113T094422Z      their PEX (pass false: delay on all, pnr1 single fall)
  runs/comparator-layout/20261115T010905Z   comparator_opt layout (pass true, 44/44)
  runs/comparator-pex/20261115T011534Z      comparator_opt PEX 12.47 ns (its own gates PASS; run FAIL from the older layouts)
  runs/comparator-layout/20261120T195710Z   comparator_opt12 layout (pass true, 7/7)
  runs/comparator-pex/20261120T195807Z      comparator_opt12 PEX 13.75 ns (pass false, delay)
  runs/comparator-layout/20261217T050124Z   comparator_sk layout, two cuts per connection (pass true, 8/8)
  runs/comparator-pex/20261217T050211Z      comparator_sk PEX 8.09 ns (pass true, 29/29)
No surviving metrics.json holds these, so they come from documents (the run
history before 2026-11-05 03:49 UTC was deleted):
  CMP size 97.2 x 6.1 um               analog_layout/README.md, ADR 0006
  CMP_LP 60.51 x 20.91 um = 1265 um^2  ADR 0010 (run runs/gf-comparator/20260925T041246Z, deleted)
  54 plugin-pad DRC errors             ADR 0008 (first INV_GF)
Renders: analog_layout/physical/final_views/render/CMP.png, misc/build/render/CMP_LP.png,
misc/assets/comparator_*.png, all copied by extract.py into data/.
Rebuild: python3 extract.py ; then from mixed_signal/block_report:
  source /root/github/asic_rd/asic/bin/activate && python make_all.py layout_compare/
-->

## 1. The task

![](fig/layout_compare_s1_task.png)

**Turn the comparator netlist into a layout that passes every gate**

- Gates, in the order the flow runs them:
  1. KLayout DRC with the PDK deck `gf180mcu.drc`: 0 errors;
  2. LVS with `run_lvs.py --combine`: match;
  3. every device on its own nets, checked by name;
  4. input pair and mirror matched;
  5. delay after extraction at typical ≤ 12.5 ns, a quarter of one 50 ns count.
- DRC and LVS only prove the shapes and the connections. Only the extracted
  delay shows what the wires cost.
- Why this is hard here: GDS is a binary file, and Claude cannot drive a
  layout GUI. So every layout has to be a script in git that redraws the
  cell. A change is a re-run, never a GDS edit.
- The three flows differ in one thing: which tool decides where the devices
  and the wires go.

## 2. How each flow draws: who decides what

![](fig/layout_compare_s2_who.png)

**A lets a tool place and route from the schematic. B writes every decision into code. C keeps B's devices but hands the wires between rows to a digital router.**

- **A (cicpy):**
  - Magic's PDK generator draws the transistors.
  - cicpy places one guard-ringed device per instance, all in one row, and
    connects the nets with straight routes.
  - It cannot share a diffusion between devices, so it cannot match them.
- **B (gdsfactory):** a script makes every decision.
  - B1 uses the plugin's transistors with their gate pads cut off.
  - B2 computes every finger from the DRC rule values.
  - Matching is written as data: ABBA common centroid, dummies, mirror ratio
    by finger count.
  - Wires are placed by a rule (interval colouring), and a person can pin
    the level of a sensitive wire.
- **C (gdsfactory + LibreLane):**
  - The rows are B2's, each turned into a macro.
  - OpenROAD routes every net between the rows, the supplies included.
  - There are no spacing or shield rules for sensitive nets.
- All three are judged by the same PDK decks. B and C also check every
  device's nets by name, and must reject a copy of the layout with inp and
  inn swapped. KLayout's LVS alone accepts that copy (ADR 0010).

## 3. A. cicpy: placed and DRC clean, but never wired

![](fig/layout_compare_s3_cicpy.png)

**Nine transistors in one row, each in its own guard ring. DRC passes, LVS fails, and the signal nets are not connected.**

- Circuit: the retired 6-bit comparator, 9 transistors (`spice/CMP.spice`).
  Size 97.2 × 6.1 µm (README; no metric holds it).
- [M] KLayout DRC 0 (`runs/drc/20261106T133158Z`).
- [M] KLayout LVS **FAIL** (`runs/lvs/20261106T133311Z`).
- There is no matching, and an unconnected cell cannot be extracted.
- Problems found on the way (ADR 0006):
  - Magic's gf180 device generator connects nothing. `nf = 4` comes out as
    four separate transistors. Claude wrote a ~400-line provider that adds
    the straps.
  - cicpy assumes sky130 units, which are wrong by 5× here. A 0.26 µm via
    came out 0.25 µm and failed V1.1, so the output scale had to be patched.
  - Magic's DRC passed a cell that KLayout failed on `NW.2b_LV`. Magic
    checks only the 0.6 µm well spacing; KLayout requires 1.4 µm. The devices
    were moved 1.5 µm apart.
  - With everything in one row, straight M3 routes shorted outa–vss,
    left–outa and tail–vss. Spreading the nets over M3–M5 still left two
    shorts.
- What was missing is a floorplan: rows and channels. The flow was not taken
  further, and the 8-bit comparator was never drawn with it.

## 4. B. gdsfactory alone: Python draws every shape and wire

![](fig/layout_compare_s4_gdsfactory.png)

**Matched and DRC/LVS clean, but the first version was too slow after extraction**

- **B1, `CMP_LP`** (13 devices, 8-bit minimum-power comparator):
  - 60.5 × 20.9 µm = 1265 µm².
  - DRC 0, LVS match, pin names checked (ADR 0010; its run record was deleted
    on 2026-11-05).
  - The input pair is side by side, not common centroid.
  - The extracted netlist was written but **never simulated**.
  - The plugin's transistors fail M1.2a as drawn: 54 errors on the first
    inverter (ADR 0008). Their gate pads are cut off.
- **B2, `comparator_d`** (11 devices + 9 dummies):
  - [M] 35.48 × 15.50 µm = 549.9 µm²; DRC 0, LVS match, 19 / 19 devices on
    their nets (`runs/comparator-layout/20261113T094127Z`).
  - Input pair ABBA ×3, common centroid.
  - [M] Extracted delay 15.74 ns, more than 12.5 ns
    (`runs/comparator-pex/20261113T094422Z`).
  - The drain tracks of the 24-finger pair put ~10 fF on outa.
- How the B2 generator works:
  1. a person writes the rows as data;
  2. each finger is computed from the DRC rule values;
  3. wires are placed by interval colouring;
  4. every run checks fingers against the netlist, then DRC, LVS, names,
     extraction and the delay.

## 5. C. gdsfactory + LibreLane: the router wires the rows

![](fig/layout_compare_s5_librelane.png)

**Four floorplans of the same three row macros. All clean, all slower than 12.5 ns, one broken.**

- [M] From `runs/comparator-layout/20261113T094127Z` and
  `runs/comparator-pex/20261113T094422Z`:

  | Layout | Floorplan | Die | Extracted delay, tt |
  | --- | --- | --- | --- |
  | `comparator_pnr` | wide channels | 2028 µm² | 13.15 ns |
  | `comparator_pnrc` | compact | 733 µm² | 14.68 ns |
  | `comparator_pnr2` | two bands | 612 µm² | 16.46 ns |
  | `comparator_pnr1` | one N row + one P row | 1044 µm² | 14.01 ns, broken (see below) |

- All four pass KLayout DRC and LVS, and route DRC is 0.
- **`pnr1` is functionally broken.** At tt and ff, dout falls more than once
  in all four transients, although DRC and LVS are clean.
- What crosses the boundary into LibreLane: per row, a GDS plus a LEF (size,
  Metal3 pins on the 0.56 µm grid, metal blocked except at the pins);
  black-box Verilog; the top netlist; the macro positions.
- LibreLane runs 8 steps. Its own `KLayout.DRC` step stopped without an
  error line (3.1.0.dev2), so it was removed from the list. The verdict comes
  from the same PDK deck instead.
- OpenROAD sees boxes with pins. It cannot see a device, the plate, or which
  net is sensitive.

## 6. Same circuit, same rows: B against C

![](fig/layout_compare_s6_same_circuit.png)

**On the one like-for-like comparison, the generator's cell is smaller and the router's fastest result came from feedback nobody asked for**

- Area: the router's floorplans take 1.11–3.69× the area of the generator's
  549.9 µm² cell.
- Delay: none of the five meets 12.5 ns (pre-layout 8.34 ns). B is 15.74 ns;
  C ranges from 13.15 to 16.46 ns. The shared cause sits inside the pair row,
  which both flows use: about 10 fF on outa.
- C's fastest layout (`pnr`, 13.15 ns) was fast for the wrong reason:
  - the router placed outb next to the floating plate (inn in this cell);
  - plate–outa coupling rose from 0.10 to 0.65 fF;
  - the plate kick after the decision rose from 0.48 to 1.42 mV (2.9×).
  That is positive feedback. Nothing asked for it, and a re-route can move it.
- The offset still shifts by the same amount at every level (spread
  0.0002 LSB), so it stays a pedestal. It is not a controlled property of the
  layout.

## 7. Only the generator flow was steered to the budget

![](fig/layout_compare_s7_iterate.png)

**One rule change per step, one layout run and one PEX run each. The layout's own delay cost fell from +7.4 to +3.2 ns.**

- [M] Extracted delay at typical, 3.25 µA (schematic → layout):

  | Layout | Circuit | Schematic | Extracted | Area | Run |
  | --- | --- | --- | --- | --- | --- |
  | `comparator_d` | 11 devices | 8.34 ns | 15.74 ns | 549.9 µm² | `20261113T094422Z` |
  | `comparator_opt` | 11 devices | 8.34 ns | **12.47 ns** | 485.7 µm² | `20261115T011534Z` |
  | `comparator_opt12` | 12-device cell, ADR 0032 | 9.99 ns | 13.75 ns | 517.8 µm² | `20261120T195807Z` |
  | `comparator_sk` | today's macro cell, ADR 0033 | 4.89 ns | **8.09 ns** | 521.7 µm² | `20261217T050211Z` |

- What a person changed:
  - `opt`: the pair in two rows, outa the only track over the pair, and a
    grounded M3 wire between the outa and outb verticals;
  - `opt12`: a per-pair sensitivity run found 0.055 fF from the plate to bst
    costing 0.95 ns; moving the plate pin to the bottom edge took the delay
    from 14.63 to 13.84 ns;
  - `sk`: shields across INV1 and INV2, and the plate strap next to the
    diffusion, which took the kick from 2.20 to 1.21 mV. Two cuts on every via and gate
    connection (2026-12-17) then brought it to 1.29 mV and the delay from
    7.74 to 8.09 ns.
- In C the only knob was the floorplan (channel, edge, bands). There was no
  way to control one net's neighbours.
- The circuit changed between `opt12` and `sk`. Part of the gain comes
  from the faster ADR 0033 cell, not from the layout alone.

## 8. Scorecard

![](fig/layout_compare_s8_scorecard.png)

**B2 delivered. C proved the hand-off works but cannot yet be trusted with the plate. A never produced a working circuit.**

- **A, cicpy:** DRC 0, LVS FAIL (unrouted), no matching, no extraction.
  Dropped.
- **B1, gdsfactory with plugin transistors:** clean and LVS matched, but the
  pair is side by side and the extracted netlist was never simulated.
  Superseded by B2.
- **B2, gdsfactory with its own rows:** clean, 2-D common-centroid pair, and
  the only flow with layouts inside the 12.5 ns budget: `comparator_opt`
  12.47 ns (`runs/comparator-pex/20261115T011534Z`) and `comparator_sk` 8.09 ns
  (`runs/comparator-pex/20261217T050211Z`, 29/29). `comparator_sk` is placed and
  wired in the Analog_top macro (`runs/analog-top-layout/20261217T175304Z`).
- **C, gdsfactory + LibreLane:** the GDS → LEF → OpenROAD hand-off gives
  DRC/LVS-clean layouts. But it costs 1.1–3.7× the area, misses the budget
  in all four floorplans (13.15–16.46 ns), one floorplan is broken, and the
  router decides what sits next to the plate. It would need spacing or
  shield rules for the plate, outa and outb before it could be used for an
  analog cell. It could still be useful for wiring between blocks at macro
  level, where there are no matched devices.
- Not done for any flow:
  - extraction at the worst PVT corners;
  - mismatch on the extracted netlist;
  - antenna checks on the cell alone (the wired macro with `comparator_sk`: 0);
  - wire resistance (kpex 0.3.12 writes 0 Ω).
- Not done for a fair three-way comparison:
  - C on today's `comparator_sk` circuit;
  - A on any 8-bit circuit.
