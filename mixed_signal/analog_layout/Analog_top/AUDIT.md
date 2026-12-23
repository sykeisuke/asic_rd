# Physical-robustness audit of `wsa_analog_top`

Date 2026-12-16, re-run 2026-12-17 on the rebuilt macro. What DRC, antenna
and LVS do not judge: cut redundancy, device contacts, wells and taps,
matching geometry, name-only connections. The audit itself changes nothing.
The first audit (2026-12-16, on the first wired macro) failed on cut
redundancy; since then the seven block generators draw two or more cuts per
via and per gate head, the island has a via-doubling step, the top wiring has
a second `dvdd` / `dvss` rail, and the macro was rebuilt with them. The
verdict, the gate table and section 1 and 2 give the new result; the ranked
findings keep the first audit's text with a status column.

```sh
./scripts/sim.sh analog-top-audit                      # ~1 min, read-only on the layout; gated
mixed_signal/analog_layout/Analog_top/run_audit.sh     # the tables only (or one section: cuts devices wells matching misc)
```

Input: `build/gds/wsa_analog_top_labelled.gds` and the LVS database of the
same build (`work/analog_top/lvs-macro/wsa_analog_top.lvsdb`, device names and
reference net names). Output: `build/audit.txt` (scalar lines) and
`data/audit_*.csv`. Every number below is from those files.

## The gated check

Record on the rebuilt macro (`runs/analog-top-layout/20261217T175304Z`, GDS
written 2026-12-17 17:53 UTC): `runs/analog-top-audit/20261217T175422Z/metrics.json`,
**PASS**, 22 PASS / 0 FAIL. The first wired macro (GDS of 02:41 UTC, single
cuts in the blocks): `runs/analog-top-audit/20261217T034116Z/metrics.json`,
FAIL, 18 PASS / 4 FAIL.

The target does not build anything. Run `./scripts/sim.sh analog-top-layout`
first: the checker fails when the LVS database (or the labelled GDS) is
older than `build/gds/wsa_analog_top.gds`, and it prints which database it
read. `atop_dig` is flat in the macro; its vias are split into library /
router / wrapper with `../atop_dig/build/gds/atop_dig_grp.gds`, which must be
the group the island was built from (gate: four groups recognised).

| Gate (`check-analog-top-audit.awk`) | Want | First macro (`20261217T034116Z`) | Rebuilt macro (`20261217T175422Z`) |
| --- | --- | --- | --- |
| LVS database and labelled GDS not older than the GDS | 0, 0 | PASS | PASS |
| Every gate finger named by LVS; no metal net with two reference nets; four routed groups found in `atop_dig`; no cut outside an overlap | 2088 of 2088, 0, 4, 0 | PASS | PASS |
| Top wiring: connections with one cut; single Via1..Via4 that isolate a real device | 0, 0 | PASS | PASS |
| Block generators: single Via1..Via4 that isolate a real device | 0 | **FAIL 1188** | PASS 0 |
| `atop_dig` wrapper (`wrap.py`): the same | 0 | **FAIL 4** | PASS 0 |
| Router: single vias on the critical nets (`audit_critical_nets.csv`: `cnt_clk`, `acq`, `s0..2_k`, `dout_k`, `q_k`, the taps `t`, the delay chains `xg*`) | 0 | **FAIL 390** | PASS 0 |
| Gate heads of our own devices with one contact | 0 | **FAIL 1028** | PASS 0 |
| Single contact as the only link of a source / drain of 0.83 um or wider | 0 | PASS | PASS |
| Reference nets joined by something else than metal; top labels on two metal nets | 0, 0 | PASS | PASS |
| Floating gates; n-wells without a tap; devices with no tap in their well; unlabelled floating metal | 0 each | PASS | PASS |
| Closed guard rings: at least 7, Metal1 closed on each | 7, 0 open | PASS | PASS (7) |
| Every counted exception has a row in `audit_exceptions.csv` | yes | PASS | PASS |

Exceptions, counted and printed as `REPORT:` lines, each with its reason in
`audit_exceptions.csv` (first macro -> rebuilt macro): source / drain
narrower than 0.83 um with one contact (181 -> 154), library-cell internals
(753 -> 721), cuts that isolate only dummies or a tap (355 -> 14), router
vias on nets outside the critical table (0 -> 0: every routed net of the
island is in the table). A new kind of exception without a row fails. The
number of closed rings (7) is a constant of the checker: change it there
when a ring is added. Neither the checker, nor its constants, nor
`audit_exceptions.csv`, nor `audit_critical_nets.csv` was changed for the
rebuilt macro; the re-placed island is still recognised as four groups of
`../atop_dig/build/gds/atop_dig_grp.gds` (vias classed: library 32, router
1060, wrapper 42).

The 168 single contacts left in the block generators (154 on a real device,
14 on dummies only), all on a source / drain too narrow for two contacts
(`data/audit_bridges_summary.csv`):

| Block | Single S/D contacts | Devices |
| --- | --- | --- |
| `atop_sw` (each of 4) | 5 | the 0.22 to 0.5 um NMOS: the three inverter NMOS, S0 and S2 |
| `comparator_sk` (each of 4) | 20 (18 real, 2 dummy only) | XINV1N / P, XINV2N, XINV3N / P, XLOADD, XLOADM and the dummies beside them |
| `midref` | 58 (54 real, 4 dummy only) | XM4, XM5: 26 fingers of 0.5 um each, and their end dummies |
| `ramp_simple` | 4 (2 real, 2 dummy only) | XRST (0.5 um) and its dummies |
| `ic_source` | 6 | the narrow switches XSA, XSG, XSU1, XSU2. One of the six (43.25, 184.40, net `ic.ct`) is the contact on the diffusion shared by XSA and XSG: the unit capacitor XCU reaches both switches through it |

The router: 24 single Via1 remain in the island (of 327 router Via1
connections); none is a bridge, the net has another path at each.

## Verdict

**The audit passes on the rebuilt macro (22 / 22 gates,
`runs/analog-top-audit/20261217T175422Z`). The cut-redundancy objection of
the first audit is closed; what is left are the recorded exceptions and the
remarks below (findings 11 to 20), none of them gated.**

- The **top-level wiring** (`analog_top_layout.py`): 260 via arrays, none
  with one cut, the smallest has two; no single cut whose loss disconnects
  anything. New since the first audit: a second Metal5 rail for `dvdd` and for
  `dvss` over the island, so each trunk reaches the rails by two Via4 arrays
  of 8 cuts (was one of 10) and each of the eight island straps by two;
  `ic_source.dvss` by 6-cut Via3 arrays at both ends (was 2).
- The **block generators**: no single Via1..Via4 that isolates a real device
  (was 1188), no gate head of our own devices with one contact (was 1028),
  the island wrapper 0 (was 4), router vias on the critical nets 0 (was 390).
  Single-cut bridges in the blocks went from 2571 to 168, all of them the one
  contact of a source / drain of 0.22 to 0.5 um (table above): 154 on real
  devices, 14 on dummies. They are accepted as exceptions with their reason,
  not fixed: a second contact needs 0.83 um of COMP, and the finger width is
  a sizing decision (finding 11). In the single-finger devices among them
  (the comparator's loads and inverters, the switches' inverter NMOS, S0, S2,
  XRST, the `ic_source` switches) one open contact is still an open device,
  and the one on `ic.ct` carries the ramp current source's unit capacitor
  (I = C V f for the whole chip). That contact is the remaining single point
  worth a second look in `ic_source` (a wider shared diffusion would take
  two); it is a block change and was not made here.
- **Library cells**: 721 single cuts inside the standard cells (691 in
  `atop_dig`, 30 in the `ic_source` clock cells), frozen library layout.
- **No connection exists by name only**: every reference net sits on one
  metal net, no top label sits on two.
- **Wells and taps**: every well tied, 16 contacts at least; no floating gate,
  no floating well, no floating metal other than the seven planned pin stubs.
- **Matching**: centroids coincide for every matched pair and mirror, dummies
  at both ends of every matched row, resistors as unit strips with end
  dummies. Remarks: two pairs are cross-coupled halves, not interdigitated;
  MIMs cover part of bias_gen's mirror arrays unevenly; the MIM units have no
  dummy units around them.

Status of the findings after the rebuild: 1 to 9 closed (gates above; 8 by
the gate-head gate, 9 by the router gate). 10 closed at top level (`dvdd`,
`dvss`, `ic_source.dvss`) and, by the block records, in `comparator_sk`
(supply entries 2 x 4 per layer); `ic_source`'s own DVDD / DVSS entry is not
measured separately by this audit. 11 is the exception class above, still a
decision (XM4 / XM5 as 13 x 1.0 um would remove 58 of them). 12 to 20 are
unchanged remarks: none was addressed and none is gated. Not done on the
rebuilt macro: the functional post-layout simulation.

## Ranked findings (first audit, 2026-12-16)

The text, coordinates and counts of this table are those of the first wired
macro; the status is in the paragraph above.

Class: **top** = `analog_top_layout.py`; **block** = a block generator;
**lib** = inside a library standard cell (not ours); **router** = LibreLane
output; **decision** = a design choice for the owner, not a layout bug.
"Cut off" = device terminals that lose their net if that one cut is open.

| ID | Class, block | What | Measured | Why it matters in silicon | Fix | Effort | Severity |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | block, `atop_sw` x4 | Signal path of every cell through single cuts | Hold MIM driven plate (`top`) to the three switches: 1 Via1 + 1 Via2 in series (cell 0: 22.02, 54.90). `vref` to S2: 1 contact + 1 Via1 + 1 Via2 (23.88, 51.75). `s0`, `s1`, `s2` pins: 1 Via2 each, 3 gates behind. `vin`, `vramp`: 1 Via1 + 1 Via2 each. 17 contact, 13 Via1, 7 Via2 such cuts per cell | An open is a dead cell; a resistive cut on `top` or `vref` adds an RC in the sampling path of that cell only (a per-cell error that looks like a design problem) | `atop_sw/atop_sw_layout.py`: `via()` and `stack()` default to 2 cuts (the pads are on wires 0.44 um or wider; a 1 x 2 bar along the wire fits) | small | MUST |
| 2 | block, `comparator_sk` x4 | Input gates, bias entry and tail through single cuts | `bot` to XINP: 2 stacks of 1 Via1 + 1 Via2, each feeding 6 of the 12 fingers (37.98, 53.53 / 60.53). `vref` to XINN: the same. `pbias`: 1 Via1 + 1 Via2 (33.96, 61.69) between the pin and XREFP + tail gates (11 terminals behind). `tail`: 3 single Via2, 13 to 24 terminals behind each. AVDD of the three inverters: 1 Via1 + 1 Via2. 67 contact, 60 Via1, 29 Via2 per comparator | Half an input device floating = an offset of the full pair imbalance, not an open: the cell still converts, wrongly. `pbias` open = no bias in that cell | `misc/gfp_misc/cells/comparator_sk.py`: `via()` (line 210) draws one cut on a 0.38 um pad; make it a 1 x 2 bar (pad 0.38 x 0.90) along the wire, and use two stacks on the gate straps | small to medium (the cell is dense: re-check spacing, re-run PEX, the delay moved before with small changes) | MUST |
| 3 | block, `ic_source` | Unit capacitor and clock through single cuts | XCU top plate (`ct`) from Metal5 down: 1 Via4 + 1 Via3, overlap 0.38 x 0.38 (43.25, 184.40), the only Via3 / Via4 of that net. `cnt_clk` into the clock generator: 1 Via3 (24.94, 179.50), 8 gates behind. `nb` gate line: 2 stacks of 1 Via1 + 1 Via2, 56 gates behind each. `vg`: Via2 with 35 to 40 terminals. Pair tail `ts`: 2 single Via2, 32 S/D each. 264 contact, 265 Via1, 92 Via2, 2 Via3, 1 Via4 | I = C V f: an open on XCU or on the clock = no ramp on the whole chip; a resistive cut on XCU = incomplete charge transfer at 20 MHz = slope error | `ic_source/ic_source_layout.py`: `via()` (line 449) to 2 cuts; the XCU exit and the clock entry as 2 x 2 (`via_stack_grid` exists, default 2 x 2, not used there) | small | MUST |
| 4 | block, `bias_gen_s` | Mirror lines through single cuts | `pb`: one Via2 (182.2, 163.2) with 83 S/D behind, two more with 40. `ns`: two Via2 with 56 each. `nb`: Via2 with 34 to 38 terminals. Each output `pbias0..3`, `pbias_r`: 4 single Via1 + 4 single Via2, 2 of the 8 fingers behind each. 214 contact, 148 Via1, 66 Via2 | One open on an output = that comparator runs on 6/8 of its current, silently. One open on `pb` / `ns` = the reference current of the whole macro changes | `bias_gen_s/bias_gen_s_layout.py`: `via()` (line 374) to 2 cuts; `via_pair_h` and `via_stack_2x2` already exist, use them for every device tap | small | MUST |
| 5 | block, `midref` | Buffer through single cuts | Tails `n`, `p`: 2 single Via2 each, 24 to 26 S/D behind. `vin` gates: single Via1 / Via2 with 13 gates. `ivref` entry: 1 Via1 + 1 Via2 (6 terminals). 160 contact, 93 Via1, 22 Via2 | `vref` feeds four S2 and four comparators: a fault here is a fault in every cell | `midrail_ref/midref_layout.py`: `via()` (line 321) to 2 cuts | small | MUST |
| 6 | block, `vrlo_ref` | Loop nodes through single cuts | `g`: 1 Via1 + 1 Via2 (206.15, 73.42), 17 terminals behind. `d1`: 2 single Via2, 9 each. Gate of XM1 (output `vrlo`): 1 Via1, 7 gates. `ivrlo` entry 1 Via1 + 1 Via2. 52 contact, 43 Via1, 16 Via2 | Ramp start level of all four cells | `vrlo_ref/vrlo_ref_layout.py`: `via()` (line 324) to 2 cuts | small | MUST |
| 7 | block, `atop_dig` wrapper | The island's pin vias are single | `cnt_clk`: 4 single Via2 drawn by `wrap.py` (`via2()`, one 0.26 cut), 4 to 12 clock gates behind each (51.48, 14.30: 12 of 24). | The sequencer and the latches lose their clock | `atop_dig/wrap.py`: `via2()` to 2 cuts | trivial | MUST |
| 8 | block, all | One contact per gate finger | 1257 poly shapes carry gates, every one has exactly 1 contact (0 with two). In the analog blocks 1033 gate fingers. A second contact fits in the existing poly-Metal1 overlap on 420 heads (bias 188, ic 204, vrlo 28); the others need a longer head | One finger of N stops being driven: a floating gate inside a matched device (1/12 of the comparator pair, 1/8 of a bias output). Not an open, so nothing flags it | Per generator: second contact where it fits; elsewhere a poly strap across the fingers of one device with 2 or more contacts | medium | SHOULD |
| 9 | router, `atop_dig` | Router vias are single | 390 single router vias (Via1 and Via2) that are the only link of a pin, all on nets of the critical table; 32 more are inside the library flop cells. `gen_pnr.py` sets no via option; the flow has no redundant-via step | Standard for a routed digital block, but it carries the twelve switch controls and four `dout` | Post-route via doubling (a KLayout script on the island where the overlap allows) or accept | medium | decision |
| 10 | block / top | Supply entries that are one small array | `comparator_sk`: all of AVDD enters by one stack of 2 Via1 / 2 Via2 / 2 Via3 (30.88, 65.16), AVSS by one (55.45, 46.90). `ic_source` DVDD and DVSS: 2 cuts per layer. Top: `dvdd` and `dvss` trunk to the island rail by one Via4 array of 10 each (12, 28 / 9, 24); `ic_source.dvss` by 2-cut Via3 | No redundancy if the array is bad; current is not the issue (see IR / EM) | `comparator_sk.py`: 2 x 4 stack on each rail; `ic_source_layout.py` likewise; `analog_top_layout.py`: second array or second branch for `dvdd` / `dvss` | small | SHOULD |
| 11 | decision | S/D with one contact because the finger is narrow | Fingers of 0.22 to 0.5 um take one contact (two need 0.83 um of COMP): comparator loads XLOADD / XLOADM and the inverters (14 fingers per comparator), `midref` XM4 / XM5 (52 fingers of 0.5 um), `atop_sw` NMOS (6 per cell), XRST, `ic_source` XSA / XSG. Fingers of 1 um and wider: 2 contacts per um everywhere (edge cover 0.44) | In a multi-finger device a lost contact removes one finger (1/26 of XM4); in the single-finger devices (loads, switches, XRST) it is an open | Finger width of 0.84 um or more where the device allows (XM4 / XM5 as 13 x 1.0 um) is a sizing change, hence a decision. The 0.22 um devices cannot | medium | SHOULD (pair), acceptable (minimum devices) |
| 12 | decision | MIM units have no dummy units | 73 ramp units: 37 with four neighbours, 28 with three, 8 with two. XCU (`ic_source`) has two. Plate (5 x 5 um) and Via4 pattern (36, same pattern id) identical on all 165 unit MIMs; the surroundings are not: against an inner ramp unit XCU differs by 11.0 um2 of FuseTop, 24.5 um2 of Metal4, 5.1 um2 of Metal5 within 1.5 um | The slope argument is "same unit in both places". Edge units see a different etch environment; the size of the effect is not quantified here | A ring of dummy units around the ramp array and around XCU, or accept as a gain error removed by the transfer measurement | medium | SHOULD |
| 13 | block, `bias_gen_s` | MIMs over part of the mirror arrays | Share of gate area under Metal4 / Metal5 / FuseTop: XMN1 0.10, XMN2 0.50, XOC0..3 0.30 / 0.24 / 0.25 (equal among the four), XOR 0.00; XMP1 = XMP2 0.86, XOV 0.90 / 0.80 / 0.82, XOL 0.67 | Metal over one half of a mirror shifts it systematically (stress, anneal). The four comparator outputs are covered alike, so cell-to-cell matching holds; the absolute current (XMN1 against XMN2, the K = 8 core) and XOR / XOL do not | Move the two MIMs off the arrays or cover the arrays completely | medium | SHOULD |
| 14 | block, `midref`, `ic_source` | Pairs as cross-coupled halves | `midref` XM1 / XM2: rows `m1*10 m2*10` and `m2*10 m1*10`; XM4 / XM5 `m4*13 m5*13` / `m5*13 m4*13`. `ic_source` XIA / XIR `ir*14 ia*14` / `ia*14 ir*14`, XN1 / XN2 the same. Centroid error 0, drain sides balanced | The baseline says interdigitated. A linear gradient cancels; a second-order one over the 10 to 30 um row does not | Interdigitate in the generator's finger table, or record the exception | medium | acceptable, record it |
| 15 | block, `comparator_sk` | Load mirror: unequal metal over the two devices | XLOADD 0.00, XLOADM 0.25 of the gate under Metal3; single 0.5 um fingers with dummies between and at both ends, same orientation | Systematic part of the comparator offset; it is a pedestal (signal independent) | Mirror the Metal3 track or add a dummy track | small | acceptable |
| 16 | block, `vrlo_ref` | Input pair centroid | XM1 / XM2 (7 fingers each, `m1 m2*2 m1*2 ...`): centroids 0.146 um apart along the row, drains 4/3 against 3/4 | Odd finger count; negligible | none | - | acceptable |
| 17 | decision, macro | XREFP inside each comparator, not one row of four | XREFP (1 x 1.0 / 0.28) is the first finger of the tail row, `(dum11) refp tail*11 (dum12)`; ratio 11 : 1 by finger count | It is matched to its own tail, which is the mirror that matters; cell-to-cell current matching is set by XOC0..3 (common centroid, same cover). The random mismatch of a one-finger diode is the comparator's Monte Carlo, not quantified here | Update the rule text | - | acceptable |
| 18 | lib | Library cells: single contacts | 692 single + 792 two-cut contact connections in `atop_dig`, 30 + 35 in the `ic_source` clock cells | Library standard | none | - | acceptable |
| 19 | top | End cells have no neighbour | Cells identical: XOR of cell k against cell 0 is 0.000 um2 on every layer, in the cell outline and in the cell + wiring window. Cell 0 has no comparator to its west, cell 3 no switch block to its east | Edge environment of the end cells (well proximity, etch) | Dummy cell at each end, or accept as part of the per-cell pedestal | medium | acceptable |
| 20 | block | Gates contacted at one end, W 4 um | 258 fingers in `bias_gen_s` (L 0.9 um), DC bias lines | none at DC | none | - | acceptable |

## 1. Cut redundancy

A connection is the set of cuts inside one overlap of the lower and the upper
conductor. Counts of connections with one cut / with two cuts / all, on the
rebuilt macro (the first macro in the table after it):

| Layer | top wiring | block generators | library cells | router + island wrapper |
| --- | --- | --- | --- | --- |
| Contact | - | 168 / 1341 / 2279 | 722 / 827 / 1687 | 0 / 0 / 1 |
| Via1 | 0 / 4 / 4 | 0 / 865 / 993 | 0 / 21 / 21 | 24 / 283 / 327 |
| Via2 | 0 / 86 / 118 | 0 / 430 / 490 | - | 0 / 161 / 181 |
| Via3 | 0 / 31 / 60 | 0 / 14 / 71 | - | 0 / 0 / 20 |
| Via4 (Metal4-Metal5) | 0 / 2 / 78 | 0 / 13 / 54 | - | - |
| Via4 on MIM top plates | - | 0 / 0 / 175 (36 or more each) | - | - |

Single-cut bridges on the rebuilt macro: top wiring 0, block generators 168
(154 isolate a real device; all contacts on narrow S/D), library cells 721,
router 0, island wrapper 0 (`data/audit_bridges.csv`, 889 rows).

The first macro, for the record (everything from here to the end of this
section describes it):

| Layer | top wiring | block generators | library cells | router + island wrapper |
| --- | --- | --- | --- | --- |
| Contact | - | 1229 / 562 / 2515 | 722 / 827 / 1689 | - |
| Via1 | 0 / 4 / 4 | 1032 / 29 / 1101 | - | 316 / 0 / 336 |
| Via2 | 0 / 86 / 118 | 396 / 22 / 452 | - | 117 / 16 / 153 |
| Via3 | 0 / 45 / 60 | 2 / 23 / 71 | - | 0 / 0 / 20 |
| Via4 (Metal4-Metal5) | 0 / 2 / 68 | 1 / 12 / 54 | - | - |
| Via4 on MIM top plates | - | 0 / 0 / 175 (36 or more each) | - | - |

No cut connects nothing (0 cuts outside an overlap).

A count of one is not always a risk (a net may have other connections), so
the tool also builds the graph of conductor shapes and cuts and lists the
**bridges**: one cut between two shapes, device terminals on both sides
(`data/audit_bridges.csv`, 3718 rows).

| Class | Bridges | of which isolate a real device |
| --- | --- | --- |
| top wiring | 0 | 0 |
| block generators | 2571 | 2216 |
| library cells (721 contacts, 32 vias inside flop cells) | 753 | 753 |
| router, `atop_dig` | 390 | 390 |
| island wrapper `wrap.py` (Via2 on `cnt_clk`) | 4 | 4 |

Block generators, bridges that isolate a real device:

| Block | Contact | Via1 | Via2 | Via3 | Via4 |
| --- | --- | --- | --- | --- | --- |
| `bias_gen_s` | 214 | 148 | 66 | | |
| `comparator_sk` (each) | 67 | 60 | 29 | | |
| `ic_source` | 264 | 265 | 92 | 2 | 1 |
| `midref` | 160 | 93 | 22 | | |
| `ramp_simple` | 2 | 2 | 2 | | |
| `atop_sw` (each) | 17 | 13 | 7 | | |
| `vrlo_ref` | 52 | 43 | 16 | | |

Does a second cut fit? In the existing overlap (two cuts + spacing +
enclosure, by the bounding box): on 420 of the 1033 analog gate heads, on 11 of
the 1428 single Via1 / Via2 pads of the blocks (the generators draw a 0.38 um
pad per cut). The pads
sit on wires that can take a 0.38 x 0.90 pad, so the fix is in the helper,
not in the floorplan. Blocked by a rule: contacts on S/D of fingers narrower
than 0.83 um, and everything inside the library cells.

Where the cause is: every block generator has a helper `via(level, x, y)`
that draws one cut (`comparator_sk.py` 210, `atop_sw_layout.py` 123,
`bias_gen_s_layout.py` 374, `midref_layout.py` 321, `vrlo_ref_layout.py` 324,
`ic_source_layout.py` 449, `ramp_simple_layout.py` 171, `wrap.py` 101). The
top generator's helper refuses fewer than two; the block helpers have no
such check.

## 2. Device contacts

Rebuilt macro (`data/audit_fingers_by_block.csv`); in brackets the first
macro where it differs:

| Block | Fingers | One contact on an S/D side | Gate poly with one contact | W 4 um or more, gate contacted at one end | Smallest edge cover |
| --- | --- | --- | --- | --- | --- |
| `bias_gen_s` | 258 | 0 | 0 (258) | 258 | 0.44 |
| `comparator_sk` (each) | 62 | 14 | 0 (62) | 0 | 0.44 |
| `ic_source` | 346 | 30 | 20, the library clock cells (330) | 3 | 0.16 (library cells) |
| `midref` | 117 | 56 (66) | 0 (117) | 0 | 0.44 |
| `ramp_simple` | 3 | 3 | 0 (3) | 0 | 0.44 |
| `atop_sw` (each) | 11 | 6 | 0 (11) | 0 | 0.44 |
| `vrlo_ref` | 64 | 0 | 0 (64) | 0 | 0.44 |
| `atop_dig` | 1008 | 656 (96 with none: series stacks) | 904 (library) | 0 | 0.16 |

Edge cover = contacts x 0.22 um / finger width. Fingers of 1 um and more
carry 2 contacts per um on both sides in every analog block. No gate without
a contact, no S/D of an analog device without one.

Resistors: 133 strips, every head has 2 contacts (the minimum found is 2).
MIM top plates: 36 Via4 on each 5 x 5 um unit (1.44 per um2), 210 on the
11.7 um plate, 841 on the 22.4 um plates, 2916 on the 41.5 um plate. The
hold capacitor: FuseTop is `bot` (the floating plate), Metal4 is `top`; the
Metal4 plate leaves through the single stack of finding 1.

## 3. Current density and IR

The pinned PDK tree has no electromigration or current-per-cut figure in
`libs.tech` (searched for "electromigration" and "mA/um": nothing). Assumed
[A], conservative for an aluminium 0.18 um process: 1 mA per um of metal
width, 0.2 mA per cut.

| Path | Narrowest top metal (um) | Smallest top array | Current | Against [A] |
| --- | --- | --- | --- | --- |
| avdd, ring to blocks | 1.2 (Metal4), rails 2.8 (Metal5) | 8 cuts; every block strap crosses both rails: 2 arrays | 0.32 mA total | 1.2 mA, 1.6 mA per array |
| avss | 0.4 (shield and tie lines), rails 2.8 | 2 cuts on shield ties, 8 on straps | 0.32 mA total | 0.4 mA on the narrowest (guard-ring and shield ties) |
| dvdd / dvss | 0.8 (Metal4 trunk), rails 3.0 and 2.4 | 8 cuts; two arrays on each trunk and on each island strap | not given per domain | 0.8 mA, 1.6 mA per array |
| vref | 1.0 (Metal2), 0.44 at the pin landings, tracks 3.0 | 2 cuts at each S2 and `inn` landing, 5 on the arms, 25 at the stem | 0.2 mA peak (S2 kick), ns | 0.4 mA per landing |
| vramp | 0.44 | 2 cuts | 0.55 uA | far below |
| vin | 0.44 (drops), 0.6 | 2 cuts | charging 54.5 fF | far below |
| vrlo | 0.44 | 2 cuts | reset pulse | far below |
| pbias0..3, pbias_r, ivref, ivrlo | 0.38 | 2 cuts | 3.25 uA class | far below |

No path is near a current limit. Inside the blocks the same nets pass the
single cuts of findings 1 to 6: 0.2 mA peak on `vref` goes through one
contact, one Via1 and one Via2 into S2 of each cell, at the assumed limit of
one cut and with no spare.

Single arrays (no second path), first macro: `dvdd` and `dvss` trunk to
island rail (10 cuts each), each comparator's AVDD and AVSS entry (2 cuts per
layer), `bias_gen_s.avss` (one jumper, 10 and 15 cuts), `ic_source` DVDD /
DVSS (2 cuts). Rebuilt macro: `dvdd` and `dvss` have two rails (two arrays of
8 on each trunk, 16 arrays of 8 on the island straps), `ic_source.dvss` 6-cut
arrays; `bias_gen_s.avss` unchanged (one Metal5 jumper, plus the Metal4
bridge onto `ramp_simple`'s strap). The analog rails themselves reach the rings twice (west ring, and
the riser to the north ring).

## 4. Wells, taps, guard rings

| | |
| --- | --- |
| N-wells | 14; none without a tap; fewest contacts 16 (`atop_sw`), comparator 100, `bias_gen_s` 270, `ic_source` 392; each tied by one metal net (AVDD, or DVDD for the two DNWELL islands: 156 and 18 contacts) |
| P taps | every block; fewest 21 contacts (`atop_sw`); all on `avss`, the isolated p-wells on `dvss` (32 to 40 contacts per LVPWELL in `atop_dig`; 4 and 8 in the `ic_source` clock cells) |
| Farthest device from its tap | PMOS 9.98 um (comparator), NMOS 9.34 um (`atop_dig`); analog blocks otherwise below 4 um. The deck files searched contain no rule named DF.13, so no margin is quoted |
| Closed rings (COMP + contacts + Metal1 all closed) | 7, all p-type on `avss`: `atop_dig` (858 contacts), `vrlo_ref` MIM area (400), `midref` divider (164), `bias_gen_s` resistor (126), `ic_source` resistors (394), `ic_source` clock island (184), XRST (42). One contact per 0.47 to 0.50 um of ring |
| Not rings | the n-well taps are bars above and below the rows, the p taps of the MOS rows are bars: no PMOS or NMOS array has a closed ring of its own |
| DNWELL islands | `atop_dig`: nearest other n-well 17.3 um, nearest outside gate 13.7 um. `ic_source` clock: nearest other n-well (AVDD) 3.65 um, nearest outside gate 4.68 um, with the closed `avss` ring between |

## 5. Matching, from the geometry

Finger positions from the GDS, device names from the LVS database
(`data/audit_devices.csv`, `data/audit_rows.csv`). "Row" = one diffusion
island; dummies in brackets.

| Group | Unit finger | Pattern | Centroid error (um) | Dummies at both ends | Drain sides | Remarks |
| --- | --- | --- | --- | --- | --- | --- |
| `comparator_sk` XINP / XINN | 12 x 1.0 / 0.32 each | `(d)*2 inn*2 inp*4 inn*4 inp*2 (d)*2` over `(d)*2 inp*2 inn*4 inp*4 inn*2 (d)*2` | 0 | yes | 6 / 6 each | Metal2 cover 0.47 both, Metal3 0.143 / 0.146 |
| XLOADD / XLOADM | 1 x 0.5 / 0.36 | `(d) loadd (d) loadm (d)` | 1.76 apart (single fingers) | yes | same side | Metal3 cover 0.00 / 0.25 (finding 15) |
| XTAIL : XREFP | 11 : 1 fingers of 1.0 / 0.28 | `(d) refp tail*11 (d)` | - | yes | | ratio is a finger count |
| inverters | 0.22, 0.5, 1.0 um | separate islands | - | no (not matched) | | one contact per S/D on the 0.22 and 0.5 um fingers |
| `atop_sw` switches, inverters | single fingers | separate islands | - | none in the cell | | identical in the four cells (XOR 0); S2 alone on its island, `bot` on one side, no half-size dummy |
| `bias_gen_s` NMOS: XMN1, XMN2, XOC0..3, XOR | 4.0 / 0.9; 10, 80, 8 x 4, 8 fingers | 8 rows `(d) mn2*10 (d)`; 4 rows of 2-finger groups in mirrored order | 0 (all at 167.34, 149.60) | yes | balanced | MIM cover unequal (finding 13) |
| `bias_gen_s` PMOS: XMP1, XMP2, XOV, XOL | 4.0 / 0.9; 14, 14, 44, 6 | 4 mirrored rows | 0 (167.34, 175.80) | yes | balanced | |
| `bias_gen_s` resistor | 5 strips 1.0 x 10.73 | `(d) r*5 (d)`, pitch 2.06 | - | yes | | 2 contacts per head |
| `midref` XM1 / XM2 | 20 x 2.0 / 0.34 | `m1*10 m2*10` over `m2*10 m1*10` | 0 | yes | 10 / 10 | halves, not interdigitated (finding 14) |
| `midref` XM4 / XM5 | 26 x 0.5 / 0.34 | `m4*13 m5*13` over `m5*13 m4*13` | 0 | yes | 13 / 13 | one contact per S/D (finding 11) |
| `midref` bias mirrors | single fingers | `(d) mbn2 mbn (d)`, `(d) mib (d)` 5 um away, `(d) mbp mit (d)` | - | yes | | Metal3 cover XMIB 0.75, XMBN 0.09 |
| `midref` divider | 8 strips 1.0 x 16.245 | `(d) rt rb rb rt rb rt rt rb (d)` | 0 | yes | | Thue-Morse order confirmed |
| `vrlo_ref` divider | 55 strips 20 x 1.0, two columns | `(d) r*28 (d)` and `(d) r*20 r*7 (d)*2` | - | yes | | tap after strip 48 of 55 = 7 / 55 |
| `vrlo_ref` XM1 / XM2 | 7 x 2.0 / 0.5 | `m1 m2*2 m1*2 m2*2 m1*2 m2*2 m1*2 m2` | 0.146 | yes | 4/3, 3/4 | |
| `vrlo_ref` XM3 / XM4 / XM5 | 6 : 4 : 2 of 1.0 / 1.0 | `m3*3 m4*2 m5*2 m4*2 m3*3` | 0 | yes | balanced | |
| `ic_source` XIA / XIR | 28 x 2.0 / 1.0 | `ir*14 ia*14` over `ia*14 ir*14` | 0 | yes | 14 / 14 | halves (finding 14) |
| `ic_source` XN1 / XN2; XNB / XNCS | 28 each; 42 / 28 | halves in two rows; `ncs*6 nb*8 ncs*8 nb*6` mirrored + a row of `nb*14` | 0; XNB 3.5 x, 1.8 y from XNCS | yes | balanced | |
| `ic_source` XM1 / XMO | 16 x 2.0 / 1.0 | four rows of 8 | 0 | yes | 8 / 8 | Metal2 cover 0.546 both |
| `ic_source` XPL1 / XPL2 | 4 x 2.0 / 1.0 | `pl1*2 pl2*4 pl1*2` | 0 | yes | 2 / 2 | Metal2 cover 0.14 / 0.33 |
| `ic_source` XRS1 / XRS2 | 8 strips each | interleaved `1 2 2 1 2 1 1 2 2 1 1 2 1 2 2 1` | - | yes | | |
| `ic_source` XRU / XRL | 28 / 5 strips | `(d)*2 rl*5 ru*20 (d)`; 8 more RU strips in the other column, 24.7 um away | - | yes | | not interleaved |
| MIM units | 5 x 5 um, 36 Via4 | 73 in the ramp, 1 XCU | - | no dummy units | | finding 12 |
| `ramp_simple` XRST | 1 x 0.5 / 0.28 | `(d) rst (d)` | - | yes | | one contact per S/D |
| Four cells | | XOR against cell 0: 0.000 um2, cell outline and cell + wiring window | | no dummy cells | | bus channel above differs as intended (vref arms, drops) |

`vref` as built: one stem (10 cuts at the buffer, 25 onto each track), cells
1 and 2 on track A, cells 0 and 3 on track B, S2 and `inn` of one cell on
the same arm (5 cuts at each tap, 2 at each pin landing). No cell is fed
through another. `vramp`: trunk fed at x 84 (6 + 4 cuts), taps at x 23, 64,
105, 146 with 3 + 2 cuts each.

## 6. Other checks

| Check | Result |
| --- | --- |
| Reference net on more than one metal net (joined by well, substrate or label) | 0 |
| Top label on more than one metal net; metal net with two top labels | 0; 0 |
| LVS options | `implicit_connect` is off in the deck call (`lvs.py`) |
| Gate poly without a contact | 0 |
| N-well without a tap | 0 |
| Metal net on no device and no tap | 7: the planned pin stubs `ext_ramp`, `amon`, `cmp_out`, `ramp_sel`, `amon_sel0`, `amon_sel1`, `cmp_sa_en` |
| Poly used as wiring | no poly shape longer than 10 um |
| Dummy gates through one cut | 355 bridges isolate only dummies or taps; a floating dummy gate has S = D, so no current path |
| Non-Manhattan edges on COMP, Poly2, Metal1..5 | none |
| Wide-metal slotting, minimum-area islands | not measured here; the DRC deck covers them and passes |

## Limits of this audit

- Net names inside series-combined resistor strings are not resolved (LVS
  combines the strips); the name-only check covers MOS and MIM terminals and
  labels.
- "A second cut fits" is a bounding-box test of the existing overlap, not a
  DRC run.
- The MIM edge effect, the metal-cover effect and the XREFP mismatch are not
  quantified: no measurement or model in the repository gives the numbers.
- The current limits in section 3 are assumed, not from the PDK.
