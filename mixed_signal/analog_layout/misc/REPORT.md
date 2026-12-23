# comparator_d — one row description, two layouts

This report covers `comparator_d`, the comparator as `Analog_top/analog_top.spice`
instantiates it: 11 transistors, ports `inp inn ibias dout vdd vss`. The
layout is drawn twice from **one row description**, and the two layouts
differ only in who routes between the rows:

- **generator-routed** `comparator_d`: one gdsfactory cell. The Python
  generator places every wire by rule.
- **auto-routed** `comparator_pnr`: each row is its own gdsfactory macro.
  LibreLane (OpenROAD) routes every net between the rows.

A sixth layout, `comparator_opt` (generator-routed, the pair in two rows,
12.47 ns after extraction), has its own report:
[`REPORT_OPT.md`](REPORT_OPT.md).

The decision and its reasons are in
[ADR 0030](../../../docs/decisions/0030-comparator-layout-gdsfactory-librelane.md).
The post-layout simulation is in
[`comparator/pex/README.md`](../../comparator/pex/README.md).

| | generator-routed `comparator_d` | auto-routed `comparator_pnr` | auto-routed, compact `comparator_pnrc` | auto-routed, two bands `comparator_pnr2` | one N + one P row `comparator_pnr1` |
| --- | --- | --- | --- | --- | --- |
| size | 35.48 x 15.50 um = **549.9 um²** | die 43.12 x 47.04 um = **2028.4 um²** (x3.69) | die 31.92 x 22.96 um = **732.9 um²** (x1.33) | die 34.16 x 17.92 um = **612.1 um²** (x1.11) | die 58.24 x 17.92 um = **1043.7 um²** (x1.90) |
| KLayout `gf180mcu.drc` (density apart) | 0 | 0, and 0 on each of the three row macros | 0 (same row macros) | 0 (same row macros) | 0 (its own two row macros, 0 each) |
| KLayout LVS vs `analog_top.spice` + 9 dummies | match | match | match | match | match (`analog_top.spice` + its 64 dummies) |
| devices on their reference nets by name | 19 / 19 | 19 / 19 | 19 / 19 | 19 / 19 | 19 / 19 |
| routed wire between rows, route DRC | (part of the cell) | 194 um, 0 | 120 um, 0, Metal1-4 only | 166 um, 0, Metal1-4 only | 158 um, 0, Metal1-4 only |
| delay from the static trip, PEX, typical (budget 12.5 ns, pre-layout 8.34) | **15.74 ns** | **13.15 ns** | **14.68 ns** | **16.46 ns** | **14.01 ns, but dout falls more than once** (see below) |
| plate kick after the decision (pre-layout 0.20 mV) | 0.48 mV | 1.42 mV | 0.80 mV | 0.46 mV | 2.09 mV |
| code offset (pre-layout 0.095 LSB), spread over 4 levels | 0.195 LSB, 0.0002 | 0.560 LSB, 0.0002 | 0.314 LSB, 0.0002 | 0.190 LSB, 0.0002 | -0.341 LSB, 0.0002 |

Run records: `runs/comparator-layout/20261113T094127Z` (37/37 PASS, all
five layouts; the first four equal to their earlier records) and
`runs/comparator-pex/20261113T094422Z` (FAIL: the delay row above, and
`comparator_pnr1`'s transient at tt and ff, where dout does not fall
exactly once; the other numbers equal to the earlier records).

## Quick start

From the repository root. Every tool runs in the pinned IIC-OSIC-TOOLS
container; `make tools` installs the gdsfactory `gf180mcu` plugin once.

```sh
./scripts/sim.sh comparator-layout                # all three layouts: draw, LibreLane, DRC, LVS, names
STAGE=cell    ./scripts/sim.sh comparator-layout  # generator-routed only
STAGE=macro   ./scripts/sim.sh comparator-layout  # row macros + LibreLane, wide floorplan (needs the cell stage's LVS reference)
STAGE=compact ./scripts/sim.sh comparator-layout  # the same macros, generator's floorplan (PNRC_CH / PNRC_EDGE in tracks)
STAGE=two     ./scripts/sim.sh comparator-layout  # the same macros in two bands, [P2 | N] under P1 (PNR2_CH / _EDGE / _HGAP)
STAGE=one     ./scripts/sim.sh comparator-layout  # one NMOS row under one PMOS row, N padded with dummies (PNR1_CH / _EDGE)
./scripts/sim.sh comparator-pex                   # extract all five, simulate against pre-layout (~4 min)
```

Each run writes `runs/<target>/<stamp>/metrics.json`. The PASS/FAIL lines
come from `check-comparator-layout.awk` and `comparator/pex/check-pex.awk`.

## Names: "generator-routed" and "auto-routed"

Until this report, the two layouts were called **hand-routed** and
**LibreLane-routed** (ADR 0030, `comparator/pex`, the cell noise figures).
"Hand-routed" is wrong: nobody drew a wire of `comparator_d` by hand.
`comparator_d.py` computes every strap, track and vertical from the row
description by fixed rules (interval colouring, a spreader for the M3
verticals). Both layouts are scripted. What differs is who routes between
the rows:

| Name from now on | Was | Cell | Who routes between the rows |
| --- | --- | --- | --- |
| **generator-routed** | hand-routed, "hand" | `comparator_d` | the gdsfactory generator, deterministic rules in `comparator_d.py` |
| **auto-routed** | LibreLane-routed, "pnr" | `comparator_pnr` | OpenROAD's global and detailed router, inside LibreLane |

The short keys `hand` and `pnr` stay as they are: in metric names
(`pex_hand_*`), folders (`comparator/pex/build/hand`,
`cell_trannoise/pex/hand`, `cell_trannoise_swap/pex/hand`) and cache keys.
Renaming them would orphan the run records and force the VACASK cell noise
runs (hours) to re-run. Read `hand` as generator-routed and `pnr` as
auto-routed. These still carry the old words until they are next
regenerated or edited:

- ADR 0030;
- the `VERIFICATION_MATRIX.md` rows;
- `comparator/pex/README.md`;
- the figure legends.

## One row description feeding both flows

```text
gfp_misc/cells/comparator_d.py: ROWS
 │   three finger rows: devices, gate nets, diffusion nets, L, W, dummies
 │
 ├─► comparator_d()                     generator-routed
 │     the three rows in one cell; gate straps (M1) and S/D tracks (M2) per
 │     row; one M3 vertical per net that spans rows; vdd / vss M1 rails,
 │     Metal4 power straps; signal pins on M3 at the top edge
 │     └─► build/gds/comparator_d.gds
 │
 └─► comparator_pnr.py: cmp_row_n, cmp_row_p1, cmp_row_p2      auto-routed
       the same rows, each a complete block (own rail, tap, well) with one
       Metal3 pin per net on the 0.56 um track grid
       └─► librelane/build_pnr.py: LEF (OBS), black-box Verilog, top netlist,
           config.yaml with the row locations
           └─► LibreLane / OpenROAD: I/O pins, global + detailed routing
               └─► librelane/collect.py: flattened build/gds/comparator_pnr.gds

both GDS ─► signoff.py drc / lvs   (the PDK's KLayout decks)
         ─► pin_names.py           (every device on its reference nets by name)
         ─► comparator/pex         (kpex 2.5D extraction, ngspice benches)

LVS reference, generated by build.py: analog_top.spice's comparator_d
(L, W, nf) + the 9 dummy fingers the generator declares (dummies())
```

Both layouts share `ROWS`, so they share the devices, the dummies and the
LVS reference. A change to a row changes both layouts at once.
`build.py` checks the drawing against the netlist finger by finger before
LVS: gate and S/D nets, L, and the summed W and finger count per device
(`comparator_d_finger_mismatches = 0`).

## The layouts

### Generator-routed `comparator_d` (35.48 x 15.50 um)

![comparator_d, generator-routed](assets/comparator_d.png)

Bottom to top:
- the vss rail over a substrate tap;
- the N row (loads, XBUF1 / XBUF3);
- the P1 row (input pair, XBUF2 / XBUF4);
- the P2 row (XTAIL / XBST / XREFP);
- the vdd rail over the n-well tap.

The two P rows share one n-well. The M4 straps at the left (vdd) and
right (vss) edges let a chip-level PDN land Metal5 on the cell.

### Auto-routed `comparator_pnr` (die 43.12 x 47.04 um)

![comparator_pnr, auto-routed](assets/comparator_pnr.png)

The three row macros are placed by script. Every wire between them, the
supplies included, is OpenROAD's. The I/O pins are on the die edge.

The row macros, each KLayout DRC 0 on its own:

| Macro | Size | Pins | |
| --- | --- | --- | --- |
| `cmp_row_n` | 10.43 x 4.55 um | 5 | ![cmp_row_n](assets/cmp_row_n.png) |
| `cmp_row_p1` | 29.18 x 8.08 um | 9 | ![cmp_row_p1](assets/cmp_row_p1.png) |
| `cmp_row_p2` | 21.02 x 6.68 um | 4 | ![cmp_row_p2](assets/cmp_row_p2.png) |

The row macros add up to 423.7 um². The rest of the die is the 6.72 um
routing channels between the rows and the 6.72 um margin around them.

### Auto-routed, compact `comparator_pnrc` (die 31.92 x 22.96 um)

![comparator_pnrc, auto-routed in the generator's floorplan](assets/comparator_pnrc.png)

The same three row macros, placed the way the generator stacks its rows,
and routed by LibreLane (`build_pnr.py pnrc`, `STAGE=compact`):

- N at the bottom; P1 **one track** (0.56 um) above it, the N gate pins
  facing the P1 gate pins across that channel;
- P2 **mirrored (FS) and abutting P1**: the two vdd rails sit back to back
  and the two n-wells merge into one, as in `comparator_d`;
- a 1.12 um (two-track) edge for the I/O pins;
- routing limited to **Metal1-4** (`RT_MAX_LAYER: Metal4`): Metal5 stays
  free for a chip PDN, as on the generator-routed cell.

Channel and edge were stepped down until the route failed (all at
2026-11-13, `STAGE=compact`):

| channel / edge (tracks) | die (um²) | route DRC | KLayout DRC |
| --- | --- | --- | --- |
| 3 / 3 | 832.6 | 0 | 0 |
| 2 / 2 | 750.8 | 0 | 0 |
| **1 / 2** (default) | **732.9** | 0 | 0 |
| 2 / 1 | 689.9 | 6 | 5 x M2.2a |
| 1 / 1 | 672.7 | 6 | 1 x M2.2a |

The edge is what binds: one track leaves the I/O pins no room. Set them
with `PNRC_CH` / `PNRC_EDGE`. The first compact route had no layer limit,
and kpex 0.3.12 stopped on it (`KeyError: 'Metal1'`): its gf180 table has
no Metal1-MetalTop capacitance. Capping the route at Metal4 removed that.
The routed GDS's shapes per metal are in the record
(`pnrc_metal5_shapes = 0`).

### Auto-routed, two bands `comparator_pnr2` (die 34.16 x 17.92 um)

![comparator_pnr2, auto-routed in two bands](assets/comparator_pnr2.png)

Three rows are not needed electrically. Every PMOS finger is 1 um wide, so
P1 and P2 could share one row; the split is for width. P1 is 29.2 um wide
(the 24-finger pair and two buffers), P2 21.0 um, and N 10.4 um. One PMOS
row would be ~50 um long next to a 10 um N row, with most of the N side
empty. Putting **N and P2 side by side** under P1 matches the widths
(31.5 um against 29.2 um). The rows are not redrawn (`build_pnr.py pnr2`,
`STAGE=two`):

- bottom band: P2 mirrored (FS, pins up) on the left, abutting N on the
  right, tops aligned, so both pin edges sit on the channel;
- top band: P1, pins down, one track (0.56 um) above;
- every inter-row net crosses that one channel (N-P1: left, outa, outb,
  dout; P2-P1: tail, bst, vdd);
- two-track edge, Metal1-4.

Stepped down like `pnrc` (channel / edge / P2-N gap in tracks):

| channel / edge / gap | die (um²) | route DRC | KLayout DRC |
| --- | --- | --- | --- |
| 2 / 2 / 2 | 652.0 | 0 | 0 |
| 1 / 2 / 1 | 622.2 | 0 | 0 |
| **1 / 2 / 0** (default) | **612.1** | 0 | 0 |
| 1 / 1 / 0 | 555.1 | 3 | 0 |

It is the smallest auto-routed layout, 1.11x the generator-routed cell. It
is also the slowest after extraction: 16.46 ns at typical, with outa at
11.39 fF, the most of the four (OTA -3 dB 20.0 MHz). Which routed segment
adds the extra ~1.3 fF over `comparator_pnrc` has not been traced. Its kick (0.46 mV) and code offset (0.190 LSB) are
the generator-routed cell's. Magic's supply-segment sum reads 165 kohm on
vss (6.8 kohm vdd), against 17 ohm to 3 kohm on the other layouts. That
sum over-counts any path, and the benches use ideal supplies. It is not
explained and the vss route has not been looked at.

### Auto-routed, one NMOS row + one PMOS row `comparator_pnr1` (die 58.24 x 17.92 um)

![comparator_pnr1, one NMOS row and one PMOS row](assets/comparator_pnr1.png)

Every PMOS in one row and every NMOS in the other, drawn from a second row
set, `comparator_d.ROWS1` (macros `cmp_row1_p`, `cmp_row1_n`;
`build_pnr.py pnr1`, `STAGE=one`):

- P (55.66 x 9.48 um): bias diffusion | pair | XBUF2 | XBUF4 | XBST's
  fifth finger | 8 PMOS dummies, the dummies sized so the pair's two sides
  are equally wide and the pair sits in the middle;
- N (55.34 x 5.25 um): 24 NMOS dummies | loads | buffers | 24 NMOS
  dummies, the active devices in the middle, the dummies (the row's L and W)
  filling it to P's length;
- N below P, one track between them, two-track edge, Metal1-4.

Every segment keeps its matching; the dummy counts are computed from the
row widths (`_rows1()`), and the LVS reference carries all 64 dummies
(`build.py` writes it with the same finger-by-finger check).

It is DRC and LVS clean, but it is the largest compact layout, 1043.7 um²
(the rows are 55 um long). After extraction it is the only layout that
**fails functionally**: at typical and ff, dout does not fall exactly once
in any of the four transients (`single_fall` 0 of 4), with a 25.7 / 32.5 ns
fall (8.4 ns on `comparator_pnr2`); at ss it passes (5.5 ns fall). The
code offset is negative (-0.341 LSB, the decision early), the kick 2.09 mV,
and the noise at the pins 231 uV (all others 117-166 uV). The extracted
C has the most inn-outa coupling of the five layouts (0.949 fF), and the
most on outb (6.16 fF), dout (4.24 fF) and ibias (15.94 fF). Positive
feedback from the output stage into the plate is the likely cause; the
waveforms have not been inspected.

## Placement rules and why

### Inside the rows (both layouts)

The matching rules come from `comparator/CLAUDE.md` ("Layout intent") and
the matching baseline in `mixed_signal/CLAUDE.md`.

```text
    vdd rail (M1) over the n-well tap
P2  [ibias D ibias XREFP vdd  XTAIL/XBST  T B T T B T T  XTAIL tail D tail] [bst D bst XBST vdd D vdd]
P1  [tail D tail  XINP/XINN  ABBA ABBA ABBA  D tail]  [bst XBUF2 outb]  [dout XBUF4 vdd]
N   [vss D vss XLOADD left D vss XLOADM outa D vss]  [outb XBUF1 vss XBUF3 dout]
    vss rail (M1) over the substrate tap              (D = dummy finger)
```

| Rule | Why |
| --- | --- |
| Own finger rows drawn from the PDK layers, not the plugin's transistors | Matching needs fingers of two devices in one diffusion. A plugin cell draws one device. The rows use `gf180mcu.drc`'s 3.3 V (LV) values. |
| XINP / XINN: 24 fingers in units of two, **ABBA ABBA ABBA**, common centroid on one tail diffusion, a dummy at each end | Linear gradients across the row cancel. The end dummies give every active finger the same neighbours. The pair's offset goes straight into the per-cell pedestal (ADR 0015). |
| XLOADD / XLOADM: single fingers, **same orientation** (source left, drain right), each between two dummies | The mirror load is the largest offset source (~7.5 of 9.4 mV at the pins). The same orientation removes the source/drain asymmetry between the two devices. |
| XTAIL / XBST / XREFP: one L (0.28 um), 1 um fingers, **ratio by finger count 11 : 5 : 1**, interleaved T B T T B T T | A mirror ratio is a finger count, never a width ratio. Interleaving spreads both outputs over the diode's neighbourhood. |
| The bias row is **two diffusions** (XBST's fifth finger in the second) | Three devices with odd finger counts cannot all end on a shared drain. |
| Dummies are **devices in the LVS reference** (gate on the row's supply, S and D on one net or on the supply) | KLayout extracts a dummy as a transistor and the PDK deck has no dummy waiver. Three dummies sit on signal nets (`left`, `outa`, plus S = D on `tail`, `ibias`, `bst`). Their junctions load those nodes. |
| XBUF1..4 in their own segments next to the loads and the pair; XBUF1's drain directly under XBUF2's (`outb`) | The inverters need no matching. They sit where their nets already are, so `outb` is one short vertical. |

### Between the rows

| | generator-routed | auto-routed |
| --- | --- | --- |
| Row order | N, P1, P2 from the bottom | the same (manual placement), so the comparison isolates the routing |
| Row positions | N and P2 centred on the pair row's centre | centred on P1, every coordinate a multiple of 0.56 um so the macro pins land on Metal3 tracks |
| Gate / track sides | N gates up and P1 gates down, so both gate bands face the channel between them; tracks face the rails | the same inside each macro; each macro's pins are on its gate-side edge |
| Wire levels | interval colouring: two nets share a strap or track level only where their extents do not overlap, so each row is as short as its nets allow | inside the macro, the same; between macros, OpenROAD's choice |
| inp / inn | M3 verticals at the pair's centre +-5.5 um (equal length, `comparator/CLAUDE.md`) | wherever the router puts them |
| Channels | 1.2 um between N and P1, 0.45 um between P1 and P2 | 6.72 um (12 tracks) between the rows and to the die edge. Not minimised: the run does not search for the smallest channel. |
| Supplies | M1 rails, M4 straps, one via stack each | routed as signals by the detailed router. There are no standard cells and the comparator draws microamps, so no PDN is built. |

## What is scripted and what OpenROAD decides

| | Scripted (gdsfactory, `build_pnr.py`) | Decided by OpenROAD (LibreLane) |
| --- | --- | --- |
| Devices, fingers, dummies, diffusions | every one, both layouts | nothing |
| Wiring inside a row | every strap, track and stub, both layouts | nothing: the LEF blocks Metal1 / Metal2 over each macro, and Metal3 except around its pins |
| Row macro pins | net, layer (Metal3), position on the 0.56 um grid, one free track between pins | — |
| Floorplan | die 43.12 x 47.04 um, core area, row locations and orientation (`Odb.ManualMacroPlacement`) | — |
| Top netlist | three instances, nets by name (`comparator_pnr.v`) | — |
| Die I/O pins | — | their positions on the die edge (`OpenROAD.IOPlacement`) |
| Wiring between rows | — | **every inter-row net**: global routing (regions, layers), then detailed routing (tracks, vias, Metal1-5), supplies included |
| Spacing and shielding of sensitive nets | none given (no non-default rules) | the router places `outb` next to `inn` (see below) |

The LibreLane step list is fixed in `build_pnr.py`:
1. `Yosys.Synthesis` (elaborate only)
2. `OpenROAD.Floorplan`
3. `Odb.ManualMacroPlacement`
4. `OpenROAD.IOPlacement`
5. `OpenROAD.GlobalRouting`
6. `OpenROAD.DetailedRouting`
7. `Checker.TrDRC`
8. `KLayout.StreamOut`

LibreLane's own `KLayout.DRC` step is left out. In 3.1.0.dev2 it stopped
on this macro-only design without an error line
(`runs/comparator-layout/20261112T023147Z`). The verdict comes from the same
deck, `gf180mcu.drc`, run through `signoff.py` on the flattened GDS.

## Area and parasitics

| | generator-routed | auto-routed | auto-routed, compact | auto-routed, two bands |
| --- | --- | --- | --- | --- |
| area | 549.9 um² | 2028.4 um² die (x3.69); rows alone 423.7 um² | 732.9 um² die (x1.33) | 612.1 um² die (x1.11) |
| routed wire between rows | (part of the cell) | 194 um, route DRC 0 | 120 um, route DRC 0 | 166 um, route DRC 0 |
| extracted capacitors (kpex 2.5D) | 46 | 47 | 51 | 49 |

Extracted capacitance per net (fF, total), `runs/comparator-pex/20261113T092914Z`:

| net | generator-routed | auto-routed | compact | two bands | what it does |
| --- | --- | --- | --- | --- | --- |
| tail | 13.28 | 16.19 | 16.50 | 15.71 | pair tail |
| outa | 9.77 | 10.81 | 10.14 | 11.39 | OTA output: sets the delay |
| left | 8.13 | 9.36 | 9.11 | 9.77 | mirror diode node |
| inp | 7.30 | 8.64 | 7.82 | 8.22 | VREF side |
| bst | 5.81 | 9.65 | 8.14 | 9.28 | starved inverter source |
| ibias | 5.23 | 6.27 | 5.64 | 7.02 | bias diode |
| inn | 4.72 | 6.11 | 5.38 | 5.85 | **the floating plate** |
| outb | 2.31 | 4.47 | 3.90 | 2.89 | starved inverter output |
| dout | 2.18 | 3.69 | 3.33 | 2.53 | output |
| inn to inp | 2.52 | 2.71 | 2.57 | 2.50 | parallel gate straps along the pair row |
| inn to outa | 0.105 | 0.652 | 0.795 | 0.715 | Miller path into the plate |

The compact layout sits between the other two on every net except tail and
inn-outa. Its typical delay, 14.68 ns, is between them too (alpha 0.298,
the lowest of the three; kick 0.80 mV; code offset 0.314 LSB, spread over
the four levels 0.0002 LSB, so still a pedestal). Like the others it
misses 12.5 ns, for the reason below: the outa wiring is inside the pair
row, which all three share. The inn-outa coupling is again the router's,
not a rule.

![wiring capacitance per net](../../comparator/pex/assets/fig_caps.png)

What the numbers mean (details in `comparator/pex/README.md`):

- **outa ~10 fF in both layouts.** That wiring sits inside the pair row,
  which both layouts share: the M2 tracks that join the 24 interleaved drains
  run the whole 22 um row side by side. It halves the OTA bandwidth (-3 dB
  39.8 MHz -> 17.8 / 11.2 MHz). This is why both layouts miss the 12.5 ns
  delay budget at typical. It is a cost of the ABBA row as drawn, not of
  either router.
- **inn to inp 2.5-2.7 fF** from the two gate straps lowers the plate's
  alpha: 0.377 -> 0.350 (generator-routed) and 0.310 (auto-routed).
- **The router couples outb into inn.** It places `outb` next to `inn`:
  0.18 fF directly, and inn-outa goes from 0.105 to 0.652 fF. outb rises at
  the decision, so the plate is pushed through the trip. That positive
  feedback makes the auto-routed comparator *faster* than the
  generator-routed one (13.15 vs 15.74 ns) despite a lower OTA bandwidth.
  It also gives a 1.42 mV kick and a 0.47 LSB later code. The shift is the
  same at every level (spread 0.0002 LSB), so pedestal calibration removes
  it. But it is not a controlled property: nothing in the flow asked the
  router for it, and a re-route can move it.
- **DC is unchanged** (trip -0.080 mV, gain 95.7 dB, 109 uW): the
  extraction adds capacitance only. This also shows the merged netlist kept
  every device and connection.
- **Supply wiring.** Magic RC sums vdd / vss segments to 2.6 kohm / 17 ohm
  (generator-routed) and 6.6 kohm / 1.26 kohm (auto-routed, minimum-width
  signal wires); 2.6 kohm / 3.0 kohm for the compact one. These sums
  over-count any real path. The benches use ideal supplies, so this IR drop
  is not simulated.

![delay per DUT and corner](../../comparator/pex/assets/fig_delay.png)

### In the cell (VACASK transient noise, typical)

The extracted comparator in one `Analog_top` cell, total conversion noise
σ in LSB (12 seeds; schematic comparator for reference):

| cell | level | schematic | generator-routed | auto-routed |
| --- | --- | --- | --- | --- |
| base (plate on inn) | mid-code 16.5 | 0.0730 +- 0.0042 | 0.0668 +- 0.0039 | 0.0669 +- 0.0039 |
| base | mid-code 240.5 | 0.0707 +- 0.0071 | 0.0617 +- 0.0062 | 0.0740 +- 0.0074 |
| swap (plate on inp) | mid-code 16.5 | 0.0544 +- 0.0031 | 0.0548 +- 0.0032 | 0.0573 +- 0.0033 |
| swap | mid-code 240.5 | 0.0584 +- 0.0059 | 0.0579 +- 0.0058 | 0.0606 +- 0.0061 |

- Base cell: `runs/cell-trannoise-pex/20261112T091905Z`, 27/29. Both FAILs
  are the auto-routed layout's 6 GHz / 2 GHz band check (x1.246, x1.211,
  tolerance 0.177). That is open.
- Swap cell: `runs/cell-trannoise-swap-pex/20261112T175701Z`, 69/69. Both
  layouts are within error of the schematic swap cell and use 22-24 % of
  the 0.25 LSB share. The comparator alone gives 0.022-0.028 LSB, and the
  switches 0.044-0.055 LSB. The auto-routed layout passes the band check
  here (x1.037). In the swap cell, the extracted comparator takes 26.7 /
  30.1 ns from the plate crossing to the decision (generator / auto),
  noiseless. That is reported, not gated.

## Run records

| What | Command | Criterion | Record |
| --- | --- | --- | --- |
| Both layouts: draw, DRC, LVS, names, LibreLane | `./scripts/sim.sh comparator-layout` | `gf180mcu.drc` 0 (density reported), KLayout LVS match, 19 devices on their nets, swapped inp/inn control rejected, row macros DRC 0, LibreLane exit 0, route DRC 0 | `runs/comparator-layout/20261112T024018Z`, **16/16 PASS** (repeat of `20261112T023443Z`) |
| LibreLane with its own `KLayout.DRC` step | the same, earlier step list | — | `runs/comparator-layout/20261112T023147Z`: the step stopped without an error line, so it was removed from the list |
| PEX of both layouts vs pre-layout | `./scripts/sim.sh comparator-pex` | delay <= 12.5 ns (typical), noise at the pins < 1.2 mV, code offset spread <= 0.1 LSB, extraction LVS match | `runs/comparator-pex/20261112T031016Z`, **33/35**: FAIL delay at typical, generator-routed 15.74 ns and auto-routed 13.15 ns |
| All three layouts, incl. the compact auto-routed one | `./scripts/sim.sh comparator-layout` | the same gates for `comparator_pnrc` | `runs/comparator-layout/20261113T083512Z`, **22/22 PASS** |
| Two-band layout `comparator_pnr2` with the other three | `./scripts/sim.sh comparator-layout` | the same gates for `comparator_pnr2` | `runs/comparator-layout/20261113T092520Z`, **28/28 PASS** |
| PEX of all four vs pre-layout | `./scripts/sim.sh comparator-pex` | as above | `runs/comparator-pex/20261113T092914Z`: FAIL delay at typical, 15.74 / 13.15 / 14.68 / 16.46 ns (generator / auto / compact / two bands); every other gate PASS |
| PEX of all three vs pre-layout | `./scripts/sim.sh comparator-pex` | as above | `runs/comparator-pex/20261113T083821Z`: FAIL delay at typical, 15.74 / 13.15 / 14.68 ns (generator / auto / compact); every other gate PASS |
| Base cell noise with the extracted comparator | `./scripts/sim.sh cell-trannoise-pex` | `cell_trannoise`'s gates per layout | `runs/cell-trannoise-pex/20261112T091905Z`, 27/29 (auto-routed band check) |
| Swap cell noise with the extracted comparator | `./scripts/sim.sh cell-trannoise-swap-pex` | `cell_trannoise_swap`'s gates per layout | `runs/cell-trannoise-swap-pex/20261112T175701Z`, **69/69 PASS** |

Density rules (`DCF.1b`, `M1.4`..`M5.4`, `MT.3`, `PL.8`) are die-level and
are reported, never judged, for every cell and macro.

## What is where

```text
mixed_signal/analog_layout/
├── signoff.py                     KLayout DRC / LVS with the PDK decks (every verdict)
└── misc/
    ├── gfp_misc/cells/
    │   ├── comparator_d.py        ROWS + the generator-routed cell
    │   └── comparator_pnr.py      the three row macros for LibreLane
    ├── build.py                   draws a cell, renders it, writes the LVS reference,
    │                              finger-by-finger check, --control (inp/inn swapped)
    ├── pin_names.py               every extracted device on its reference nets by name
    ├── librelane/
    │   ├── build_pnr.py           row GDS + LEF + Verilog, top netlist, config.yaml
    │   ├── harden.sh              in-container: build_pnr, row DRC, LibreLane, collect, signoff
    │   └── collect.py             finds the streamed GDS, flattens it, LibreLane's figures
    ├── check-comparator-layout.awk   PASS / FAIL lines
    ├── assets/                    the renders shown here
    └── build/                     output, git-ignored: gds/, render/, pnr/ (LibreLane run), *.spice
scripts/run-comparator-layout.sh   entry point (STAGE=cell | macro | all)
mixed_signal/comparator/pex/       extraction and post-layout benches of both layouts
```

## Known limits

- **Both layouts miss the 12.5 ns delay budget at typical** after
  extraction. The next decision is a layout revision (shorter or
  wider-spaced pair drain tracks, inn / inp straps apart) or a re-size.
- The auto-routed coupling of outb into inn is the router's choice, not a
  rule. A flow that keeps it would need non-default spacing or shielding
  for `inn` and `outb`.
- Wiring resistance is not simulated: kpex 2.5D RC writes 0 ohm in 0.3.12.
  The geometric bound is 5.8 / 7.5 ps on the largest signal net.
- The supplies are ideal in the benches. In the auto-routed layout they
  are minimum-width signal wires.
- The dummy fingers' junctions are in the extraction, but not in
  `analog_top.spice`.
- Not run: antenna checks, mismatch on the extracted netlist, and the
  comparator inside an `Analog_top` layout (none exists yet).

## Verified baseline

| Item | Version |
| --- | --- |
| PDK | `gf180mcuD` at Ciel `792ef670` (ADR 0028) |
| Container | IIC-OSIC-TOOLS `2026.07` |
| gdsfactory PDK plugin | `gf180mcu` 1.0.0 (`make tools`) |
| LibreLane | 3.1.0.dev2 (in the container), library `gf180mcu_as_sc_mcu7t3v3` for the track grid |
| Extraction | kpex 0.3.12 |
| Netlist | `comparator_d` of `Analog_top/analog_top.spice` as regenerated 2026-11-08 |
