# comparator_sk — the layout of the skewed-inverter comparator

`comparator_sk` is the layout of `comparator_d` as
`Analog_top/analog_top.spice` instantiates it since 2026-11-29 (ADR 0033):
`mixed_signal/comparator`'s cell (designed as `comp_swap`: the PMOS 5T OTA
plus three plain skewed inverters INV1..INV3, 11 devices) and the bias diode
XREFP, 12 transistors, ports `inp inn ibias dout vdd vss`. The floating
plate is on **inp**, VREF on inn. outa rises at the decision. INV1's strong
NMOS pulls outb down, INV2's strong PMOS pulls outc up, and INV3's strong
NMOS makes dout fall once.

It is drawn in the floorplan of [`comparator_opt12`](REPORT_OPT12.md), the
layout of the 12-device cell (starved stage XBST / XBUF*), by the same
generator rules. That layout and its PEX record do not apply to the macro
any more.

| | pre-layout | **`comparator_sk`** |
| --- | --- | --- |
| size | — | 26.77 x 19.49 um = **521.7 um²** (`comparator_opt12`, 12 devices: 517.8) |
| fingers (dummies) | — | 62 (13) |
| KLayout `gf180mcu.drc`, density apart | — | 0 |
| KLayout LVS vs `analog_top.spice` + dummies | — | match |
| devices on their reference nets by name | — | 18 / 18; inp / inn-swapped control rejected |
| cuts per connection (Via1..Via3, gate contacts) | — | 2 or more on every one; 20 S/D contacts of 0.5 / 0.22 um fingers single ([Cut redundancy](#cut-redundancy-2026-12-17)) |
| delay from the static trip, typical, 3.25 uA (budget 12.5 ns) | 4.89 ns | **8.09 ns** (PASS; 7.74 with single cuts) |
| the same at ss 85 C 3.0 V / ff 0 C 3.6 V (reported) | 6.83 / 3.45 ns | 10.89 / 5.95 ns |
| the same at typical, 1.931 uA (the block's gate bias, reported) | 6.42 ns | 10.75 ns |
| dout falls exactly once, 4 levels x 4 corners | 16 / 16 | 16 / 16 |
| code offset, spread over 4 levels (gate 0.1 LSB), tt | -0.354 LSB, 0.0002 | -0.229 LSB, 0.0003 |
| plate kick after the decision, tt | 0.28 mV | 1.29 mV |
| plate alpha, tt | 0.833 | 0.854 |
| noise at the pins, tt (gate 1.2 mV) | 153 uV | 142 uV |
| OTA -3 dB, tt | 39.8 MHz | 35.5 MHz |
| dout fall, 90-10 %, tt | 0.56 ns | 0.64 ns |
| DC trip / gain / power at the trip +-50 mV, tt | -2.60 mV / 117.0 dB / 109 uW | -2.60 mV / 116.9 dB / 109 uW |

Delay at all four levels (4.5 / 40.5 / 128.5 / 250.5 LSB) agrees to 2 ps;
the worst level is reported. Every gate of `comparator-pex` passes at all
four corners, pre-layout and extracted alike.

Run records (2026-12-17 UTC, the layout with two cuts per connection):

- `runs/comparator-layout/20261217T050124Z`: PASS, 8 / 8 (`STAGE=sk`).
- `runs/comparator-pex/20261217T050211Z`: PASS, 29 / 29.

The single-cut layout of 2026-11-30 (`runs/comparator-layout/20261130T090226Z`
7 / 7, `runs/comparator-pex/20261130T090339Z` 29 / 29) is what the sections
"What changed against comparator_opt12", "What the delay is made of", "The
plate" and "How it got here" below describe; their numbers are that
layout's. Its generator is kept in `data/prev_single_cut/comparator_sk.py`.
What two cuts changed is in [Cut redundancy](#cut-redundancy-2026-12-17).

## Quick start

```sh
STAGE=sk ./scripts/sim.sh comparator-layout   # draw, KLayout DRC / LVS, names, swapped-pin control (~1 min)
./scripts/sim.sh comparator-pex               # extract, simulate against pre-layout (~2 min, JOBS=6)
```

The generator is `gfp_misc/cells/comparator_sk.py`. It imports the row
format, the design-rule numbers and the load row from `comparator_d.py`, and
the pair rows and the level assigner from `comparator_opt12.py`. It writes
`build/gds/comparator_sk.gds`. The PEX flow is `mixed_signal/comparator/pex/`,
adapted from the 12-device record's flow.

## The layout

![comparator_sk](assets/comparator_sk.png)

The n-well (21/0) is left out of this picture only (`RENDER_HIDE` in
`build.py`). It covers the PMOS rows, the upper 14 um of the cell, and is in
the GDS.

Bottom to top:

```text
    vss rail (M1) over the substrate tap                                     inp, dout pins (M3)
N   [vss D vss XLOADD left D vss XLOADM outa D vss]  [vss INV1N outb INV1N vss INV1N outb] [vss INV2N outc] [vss INV3N dout INV3N vss INV3N dout]
PB  [tail D tail D tail  B A A B B A  D tail D tail] [vdd INV1P outb] [vdd INV2P outc INV2P vdd] [vdd INV3P dout]
        one M2 track: outa (+ the PB inverters' outb / outc / dout / vdd, right of the pair)
PA  [tail D tail D tail  A B B A A B  D tail D tail]
P2  [ibias D ibias XREFP vdd  XTAIL x 11  tail D tail]
    vdd rail (M1) over the n-well tap                                        inn, ibias pins (M3)
    (A = two fingers of XINP, B = two fingers of XINN, D = dummy finger)
```

M3 verticals, left to right: `ibias`, `inp`, `tail`, `left`, `inn`, `vss`,
`outa`, shield, `vdd`, `outb`, shield, `outc`, `dout`.

## What changed against comparator_opt12, and why

| Rule in `comparator_sk` | Why | Evidence (final record) |
| --- | --- | --- |
| No XBST. The bias row is one diffusion, `ibias D ibias XREFP vdd` + 11 XTAIL fingers + `tail D tail` (1 : 11 by finger count) | The cell has no starved stage, so there is no `bst` net | finger check 0 mismatches; 13 dummies |
| The weak devices INV1P / INV2N / INV3P are **0.22 um channel strips with 0.36 um contact pads** at each S/D, each pad 0.12 um clear of the gate and grown toward the tracks | A contact needs 0.36 um of COMP (CO.4 0.07). Field poly to related COMP must be 0.10 um (PL.5b). Growing the pad away from the gate straps keeps the S/D M1 0.27 um from the first strap (M1.2a 0.23) | DRC 0, LVS W = 0.22 um |
| The three inverters are runs of diffusions. **P** runs from the pair (0.6 um), **N** is right-aligned to it, gaps 0.7 / 0.5 um. Every group boundary has a supply column | Aligning each group's N and P drain columns on one x (step 1) left the 3-finger NMOS dictating the width: 562 um². Packing both rows takes 41 um² off. The verticals stand on the N drain column nearest the P one; the tracks jog the rest (<= 0.9 um) | 562.3 -> 533.4 -> 521.7 um² (steps 2, 5) |
| The loads' `left` column one vertical pitch left of `inn` | Packed, the loads moved left and the `left` vertical pushed `inn` to +2.32 um, where its via landing on the PA strap sat 0.25 um from a `left` landing (M2.2a) | inp / inn at -1.90 / +1.90 um; DRC 0 |
| Grounded M3 from the vss rail **between the outa and outb verticals** (across INV1) | 4.7 um apart with nothing between, the two verticals still coupled 0.12 fF of Metal3 sidewall in kpex's 2.5D model; the Miller factor across INV1 makes that 0.56 ns | outa-outb 0.172 -> 0.066 fF (step 2) |
| Inverter gate straps pinned: **outb next to the diffusion, outc two levels out** (N and PB) | As in opt12, the outc strap starts where the outb strap ends | outb-outc M1 0.186 -> 0.131 fF |
| Grounded M3 **between the outb and outc verticals** (across INV2), in a 0.7 um diffusion gap | Packed, the two verticals are 1.3 um apart: 0.45 fF of Metal3 sidewall. At 0.5 um there is no room for the shield (the generator stops) | outb-outc 0.656 -> 0.196 fF, delay 7.90 -> 7.78 ns (step 3) |
| **PB's gate straps: inp (the plate) next to the diffusion, inn on level 1**; PA keeps inn 0 / inp 2 | INV1P's outa strap runs over the pair from the outa vertical and takes the lowest free level; with inp on level 2 it sat on level 1, beside the plate. Swapping inp and inn in PB puts outa on level 2, two levels from the plate | inp-outa 0.355 -> 0.250 fF, plate kick 2.20 -> 1.20 mV, delay 7.78 -> 7.73 ns (step 4) |
| Unchanged from `comparator_opt12`: pair in two rows ABBAAB / BAABBA, two dummies per end tied to tail, outa the only band track over the pair, tail / left over the diffusion, the vss shield beside outa, the inp and dout pins on the bottom edge, minimum-width tracks, two via stacks per rail, tap columns under both Metal4 straps | Same reasons as in [`REPORT_OPT12.md`](REPORT_OPT12.md) | outa-left 0.294 fF |

### What the delay is made of

The layout adds 2.85 ns to the pre-layout 4.89 ns at typical, 3.25 uA. The
change of the typical delay (128.5 LSB, 7.74 ns) when one thing is removed
from the extracted netlist (`sim.py sensitivity()`):

| Removed | delta |
| --- | --- |
| all wiring capacitance | -2.24 ns |
| wiring C of outa / outb / tail / left / outc | -1.46 / -0.74 / -0.47 / -0.19 / -0.17 |
| wiring C of inn / dout / inp / ibias | -0.08 / -0.06 / -0.01 / -0.01 |
| drawn junction areas -> pre-layout's | -0.50 |
| the dummy fingers | -0.12 |
| one pair: outa-vss / outa-tail / outb-vss / outa-outb | -0.77 / -0.43 / -0.32 / -0.21 |
| one pair: outa-left / outb-outc / outc-vss / outb-vdd / outa-inn | -0.14 / -0.11 / -0.08 / -0.07 / -0.05 |
| one pair: inp-outa / outa-outc (they help) | +0.07 / +0.07 |

As in opt12, what remains is mostly plain capacitance to quiet nets on the
OTA output `outa` (6.28 fF in total), which a 3.25 uA tail charges slowly:

- outa-vss 3.0 fF: Metal3 sidewall to the vss shield beside it, and Metal1
  fringe to the substrate in the N row.
- outa-tail 2.2 fF: Metal1 between the interleaved drain and tail columns of
  the pair (intrinsic to the finger pattern), and Metal2 between the outa
  band track and the tail tracks.

The inverters' own nets cost less: outb 3.56 fF (0.74 ns), outc 3.05 fF
(0.17 ns), dout 2.06 fF (0.06 ns, beside the bench's 10 fF load).

### The plate

The plate's wiring C is 4.72 fF: 1.34 fF to inn (VREF, mostly the PB inn
strap beside the plate strap), 0.66 fF to left, only 0.25 fF to outa (the PB
pair's outa drain columns end 0.36 um from the plate strap), 0.000-0.02 fF
to outb / outc / dout. Coupling to outa is positive feedback: it pushes the
plate up as outa rises, so it shortens the delay (+0.07 ns when removed) but
kicks the plate after the decision (1.20 mV, pre-layout 0.28 mV) and raises
the local alpha near the trip (0.857 vs 0.833). The offset stays
signal-independent: spread 0.0004 LSB at tt, <= 0.0006 LSB at every corner.

### How it got here

Each row is one `STAGE=sk` layout run and one `comparator-pex` run, all on
2026-11-30 UTC. Every layout record that passed is KLayout DRC 0 and LVS
match.

| Step | Layout record | PEX record | Area um² | outa-outb fF | outb-outc fF | inp-outa fF | kick mV | Typical delay |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1. opt12 ported: XBST gone, the inverter groups' N and P drain columns on one x, gaps 1.0 um, vss shield beside outa only | `20261130T055741Z` | `20261130T083548Z` | 562.3 | 0.172 | 0.497 | 0.222 | 1.15 | 8.12 ns |
| 2a. rows packed (N right-aligned to P), gaps 0.7, outb / outc straps 0 / 2, outa / outb shield | `20261130T084014Z` (FAIL: M2.2a 1, inn pushed to +2.32 um) | — | 533.4 | | | | | |
| 2b. the loads' left column held one pitch left of inn | `20261130T084344Z` | `20261130T084509Z` | 533.4 | 0.066 | 0.656 | 0.355 | 2.20 | 7.90 |
| 3. outb / outc shield | `20261130T084856Z` | `20261130T085014Z` | 533.4 | 0.066 | 0.196 | 0.355 | 2.20 | 7.78 |
| 4. PB straps inp 0 / inn 1 (outa strap to level 2) | `20261130T085244Z` | `20261130T085407Z` | 533.4 | 0.061 | 0.196 | 0.250 | 1.21 | 7.73 |
| 5a. pair to INV1P 0.6 um, inverter gaps 0.5 / 0.5 | `20261130T085653Z` (FAIL: no room for the outb / outc shield) | — | | | | | | |
| 5b. inverter gaps 0.7 / 0.5 | `20261130T085758Z` | `20261130T085919Z` | 521.7 | 0.062 | 0.196 | 0.250 | 1.20 | 7.74 |
| final (= 5b, re-run from the final generator) | `20261130T090226Z` | `20261130T090339Z` | 521.7 | 0.062 | 0.196 | 0.250 | 1.20 | **7.74** |

The kick in step 1 is pre-layout's 0.28 mV plus the reported difference
(+0.86 mV); the other steps are read directly. Step 1's column-aligned
placement is not kept in the generator; it is recorded by its runs.

Two steps taught something:

- Step 2: kpex's sidewall model couples two parallel Metal3 verticals
  4.7 um apart (0.12 fF over 8-9 um). Across a gain stage that is worth a
  shield even at that distance.
- Step 4: the plate kick and the alpha change came from one strap (INV1P's
  outa strap) running over the pair beside the plate strap. Moving the plate
  to the strap level next to the diffusion halved the kick at no cost in
  area; the price is plate C to the quiet VREF (inp-inn 0.60 -> 1.34 fF).

## Cut redundancy (2026-12-17)

The audit of the macro (`../Analog_top/AUDIT.md`) found one cut per via and
one contact per gate head in this cell: one bad cut in silicon would open a
net that neither LVS nor simulation sees. The generator now draws at least
two cuts on every Via1 / Via2 / Via3 connection and every gate connection.
Outline (26.77 x 19.49 um), every pin's layer and rectangle, device sizes,
finger order, dummies and the grounded M3 shields are unchanged (the pin
rectangles are printed by every layout run and equal the single-cut
layout's).

Cut census, read from the GDS by `build.py` (a connection = the cuts inside
one connected overlap region of the lower and the upper conductor):

| Connections with 1 / 2 / more cuts (cuts) | single-cut layout | now |
| --- | --- | --- |
| gate contacts (poly - Metal1) | 62 / 0 / 0 (62) | 0 / 19 / 7 (72) |
| Via1 | 75 / 2 / 0 (79) | 0 / 62 / 7 (156) |
| Via2 | 34 / 2 / 0 (38) | 0 / 33 / 3 (86) |
| Via3 | 0 / 2 / 0 (4) | 0 / 0 / 2 (16) |
| S/D and tap contacts (COMP - Metal1) | 20 / 52 / 2 (290) | 20 / 40 / 6 (290) |
| `comparator_sk_single_cut_connections` (vias + gate contacts) | 171 | **0** (a gate of the layout run) |

How each kind of connection got its second cut:

| Connection | Now | Metal it costs |
| --- | --- | --- |
| Gate contacts | Adjacent fingers on one strap share one poly bar under the strap, so their contacts (one per finger, as before) are one connection of 2, 3, 4 or 12. A single finger gets a 0.83 um head with two contacts: centred for the dummies, grown along the strap for XLOADD / XLOADM (mirrored) and the weak inverter devices, so no strap grows there | poly only; the vss / vdd dummy straps +0.2 um at their ends |
| inp, inn onto their straps (one stack per pair row) | 2 Via1 along the strap, 2 Via2 along the vertical. inp and inn mirror each other about the pair centre: Via1 pair outward, Via2 pair away from the diffusion on strap level 0 and toward it on the outer level | Metal2 +0.79 um2 on each, Metal1 and Metal3 0 |
| tail, left columns of the pair (tracks over the diffusion) | 2 Via1 side by side on a 0.78 x 0.38 um Metal1 landing (0.28 um to the next column) under the 0.28 um track, which lost its 0.38 um landings; the end dummies' three tail columns are one landing with one cut each | Metal1 |
| tail, left Via2 (3 and 4 connections) | second cut along the vertical: tail toward the band, left toward the gate straps (the only free sides) | Metal2 0.38 x 0.52 each; left's vertical +0.52 um at its top |
| outa columns and vertical on the band track | 2 Via1 side by side on a 0.78 um Metal1 landing under the track, 2 Via2 along the track | Metal1, Metal3 landing 0.9 um wide; no Metal2 over the pair |
| outa onto INV1N's / INV1P's straps | 2 Via1 and 2 Via2 along the strap | Metal3 landing 0.9 um wide |
| N / P2 track columns (left, outa, outb, outc, dout; ibias, tail) | second Via1 along the column, toward the diffusion | Metal2 0.38 x 0.52 |
| ibias: pin to track and to the 12-finger gate strap | 2 + 2 on each | Metal2 +0.79 um2 |
| vdd of the inverters (vdd vertical) | 2 x 2 Via1 and Via2 on the rail, 2 on the band track, 2 per column | — |
| vdd, vss entry (Metal4 strap to the rail) | 2 x 4 cuts on Via1, Via2 and Via3 (was 2); the landings run 0.74 um past the strap, inward | Metal1..Metal4 landing 1.94 x 0.9 um |
| vss vertical, the two shields at the rail | 2 side by side | — |

Left single, all listed by the layout run as `REPORT: ... single cut`
lines (layer, x, y, net, reason): the S/D contact of the 0.5 um NMOS
fingers (the loads and their dummies 6, XINV1N 4, XINV3N 4) and of the
0.22 um devices on their 0.36 um contact pads (XINV2N 2, XINV1P 2, XINV3P
2), 20 columns. A second contact needs 0.83 um of COMP: a wider finger, or
more junction on left / outa / outb / outc / dout. Also not changed: each
pair row's strap still hangs on its own stack (now 2 + 2 cuts) for its six
fingers per input; the two rows are not cross-connected a second way.

The loads: Metal3 (the vss vertical) lay over a 0.09 um strip of XLOADM's
gate and nothing over XLOADD's. A 0.16 um tab on the left vertical
(XLOADD's own gate and drain net) now covers the same strip of XLOADD's
gate (0.09 / 0.09 um, printed by the layout run).

Drawn metal per net (um2, merged, single-cut generator -> now; `build.py`
draws the kept generator in a second process and reports both):

| Net | Metal1 | Metal2 | Metal3 |
| --- | --- | --- | --- |
| inp | 6.034 -> 6.034 | 0.289 -> 1.079 (+0.790) | 5.480 -> 5.480 |
| inn | 6.034 -> 6.034 | 0.289 -> 1.079 (+0.790) | 4.997 -> 4.997 |
| outa | 8.983 -> 9.916 (+0.933) | 3.401 -> 4.296 (+0.895) | 3.283 -> 3.876 (+0.593) |
| outb | 3.345 -> 3.584 (+0.239) | 1.581 -> 3.047 (+1.466) | 3.549 -> 3.944 (+0.395) |
| outc | 3.981 -> 4.154 (+0.173) | 0.840 -> 1.987 (+1.147) | 3.549 -> 3.747 (+0.198) |
| tail | 14.206 -> 17.270 (+3.064) | 12.064 -> 13.623 (+1.559) | 3.762 -> 3.762 |
| left | 3.164 -> 4.096 (+0.932) | 4.557 -> 5.620 (+1.063) | 4.241 -> 4.518 (+0.277) |

Post-layout (`comparator-pex`, kpex 2.5D CC, all gates pass in both):

| | single cuts (`20261130T090339Z`) | two cuts (`20261217T050211Z`) | change |
| --- | --- | --- | --- |
| delay from the static trip, tt / 3.25 uA (gate 12.5 ns) | 7.74 ns | 8.09 ns | +0.36 |
| ss 85 C 3.0 V / 3.25 uA | 10.44 ns | 10.89 ns | +0.46 |
| ff 0 C 3.6 V / 3.25 uA | 5.68 ns | 5.95 ns | +0.27 |
| tt / 1.931 uA | 10.27 ns | 10.75 ns | +0.48 |
| dout falls once, 4 levels x 4 corners | 16 / 16 | 16 / 16 | |
| noise at the pins, tt / ss / ff / tti (gate 1.2 mV) | 141 / 152 / 135 / 149 uV | 142 / 154 / 134 / 150 uV | |
| code offset spread, worst corner (gate 0.1 LSB) | 0.0006 LSB | 0.0005 LSB | |
| code offset, tt | -0.241 LSB | -0.229 LSB | |
| plate kick, tt | 1.20 mV | 1.29 mV | |
| plate alpha, tt | 0.857 | 0.854 | |
| C of inp (plate) / inn | 4.72 / 4.89 fF | 5.19 / 5.37 fF | +0.47 / +0.48 |
| inp to inn / left / outa / tail | 1.338 / 0.659 / 0.250 / 0.617 fF | 1.372 / 0.995 / 0.266 / 0.710 fF | |
| C of outa | 6.28 fF | 7.16 fF | +0.88 |
| C of outb / outc / dout | 3.56 / 3.05 / 2.06 fF | 4.11 / 3.41 / 2.23 fF | +0.56 / +0.36 / +0.16 |
| C of tail / left | 12.90 / 6.35 fF | 14.65 / 7.94 fF | +1.75 / +1.59 |
| outa-outb / outa-left / outb-outc / outc-dout | 0.062 / 0.294 / 0.196 / 0.221 fF | 0.082 / 0.381 / 0.239 / 0.240 fF | |

The margin to the 12.5 ns budget at ss 85 C 3.0 V goes from 2.06 to
1.61 ns. Where the 0.36 ns at typical comes from (added C x the pair's
sensitivity): outa-tail +0.42 fF, 0.09 ns (Metal1 sidewall between the
0.78 um tail landings and the outa columns beside them, 0.28 um instead of
0.50); outa-vss +0.31 fF, 0.07 ns; outa-outb +0.020 fF, 0.07 ns; outa-left
+0.09 fF, 0.04 ns; outb's capacitance to vss and outc, 0.06 ns. The plate
gains 0.34 fF to left (the left landings of PB lie 0.25 um from the plate
strap); inn's total grows by the same amount (PA's left landings lie
0.25 um from its strap).

How it got here (each row one layout run and one PEX run, 2026-12-17 UTC;
every layout row is DRC 0, LVS match, 0 single-cut connections):

| Step | Layout record | PEX record | tt | ss | tt 1.931 uA |
| --- | --- | --- | --- | --- | --- |
| single-cut generator with the census (the "before") | `20261217T040123Z` | (`20261130T090339Z`) | 7.74 | 10.44 | 10.27 |
| a. two cuts everywhere, second cut along the column / vertical, single-finger gate heads centred | `20261217T041051Z` | `20261217T041158Z` | 8.21 | 11.05 | 10.91 |
| b. single-finger heads of the weak inverter devices and the loads grown along the strap. Centred, INV1P's outa strap ran on under the outb vertical: outa-outb 0.113 -> 0.091 fF | `20261217T044302Z` | `20261217T044353Z` | 8.13 | 10.95 | 10.80 |
| c. tried: N-track vias of left / outa / outb side by side on Metal1 landings. outa-outb Metal2 sidewall fell (0.025 -> 0.010 fF) but the landings 0.32 um from the vss columns cost more (outa-vss +0.21, outb-vss +0.30 fF). Not kept | `20261217T044749Z` | `20261217T044833Z` | 8.17 | 11.01 | 10.87 |
| d. outb's Via2 on the N track, outa's on its straps, outa's and outc's band vias laid along the track / strap; left's and outb's N-strap Via2 pairs turned away from outa's strap | `20261217T045228Z` | `20261217T045316Z` | 8.09 | 10.89 | 10.75 |
| e. tried: outa's band vias back along the column (Metal2 +2.31 instead of +0.90 um2): 8.10 ns, no gain. Not kept | `20261217T045532Z` | `20261217T045622Z` | 8.10 | 10.90 | 10.75 |
| final (= d + the Metal3 tab over XLOADD) | `20261217T050124Z` | `20261217T050211Z` | **8.09** | **10.89** | **10.75** |

What the steps taught:

- A second cut along a vertical needs a 0.9 um tall landing. Two such
  landings of neighbouring nets face each other, and kpex's sidewall model
  couples them 1-2 um apart. Across INV1 that is worth 3 ns/fF, so the
  direction of each pair was chosen net by net (`STRAP_VIA`, `TRACK_V2X`,
  `BAND_X` in the generator).
- A 0.83 um gate head centred on a single finger lengthens its strap by
  0.2 um. At INV1P that put outa's strap under the outb vertical.
- The cost that remains is mostly the tail landings beside the outa columns
  of the pair. Two cuts side by side do not fit a narrower landing, and the
  second cut along the column was estimated worse (0.55 um more column in
  the band, 0.48 um from the outa columns, plus Metal2 beside the outa
  track); not drawn.

## Against the checklist

| Criterion | `comparator_sk` |
| --- | --- |
| Area | 521.7 um², 0.8 % over `comparator_opt12` (12 devices, 517.8): no XBST row, but the two 3-finger NMOS inverters set the width |
| Matching | Pair: 2-D common centroid, two end dummies per row. Loads: single fingers, same orientation, between dummies. Bias mirror: XREFP : XTAIL = 1 : 11 by finger count in one diffusion, dummies at both ends. The inverters are not matched devices |
| Contacts | P devices: 2 per S/D column (W = 1 um). N devices: 1 (W = 0.5 um). The 0.22 um devices: 1, on a 0.36 um pad. Gates: 2 or more contacts on every poly bar / head (26 connections, 72 contacts) |
| Vias | 156 via1, 86 via2, 16 via3; no connection on one cut. Supply stacks to Metal4 2 x 4 per layer |
| Pins | `inp`, `dout` on M3 at the bottom edge; `inn`, `ibias` on M3 at the top edge; `vdd`, `vss` as M1 rails over the full width and Metal4 straps over the full height |
| Dummies | 13, all in the LVS reference: 8 on the pair (off, on tail), 3 on the N load row, 2 on the bias row |
| Critical nets | outa 7.16 fF, outb 4.11, outc 3.41, dout 2.23, plate 5.19 fF. Across a gain stage: outa-outb 0.082, outa-left 0.381, outb-outc 0.239, outc-dout 0.240 fF |
| Performance | Typical delay at 3.25 uA 8.09 ns, **4.41 ns inside the 12.5 ns budget**. Noise, offset spread and single fall pass at every corner and both biases |

## Known limits

- **The budget is gated at the macro's 3.25 uA at typical (8.09 ns).** At
  ss 85 C 3.0 V it is 10.89 ns, at ff 0 C 3.6 V 5.95 ns, at the block's own
  gate bias (1.931 uA, typical) 10.75 ns: all under 12.5 ns, reported.
- The layout adds 3.20 ns (65 %) to the pre-layout delay, 0.36 ns of it the
  second cuts. 0.50 ns of that
  cannot be drawn away: the drawn S/D junctions (0.52 um between gates,
  0.44 / 0.48 um at the ends) against the pre-layout netlist's 0.18 um. That
  belongs in the sizer's junction expressions.
- The plate kick after the decision is 1.29 mV, 4.6 times pre-layout's
  0.28 mV. Reported, not gated, signal-independent. It adds to the plate's
  end-of-ramp voltage, the macro's open over-voltage item
  (`analog-top-pvt`). Plate C to VREF is 1.37 fF, the plate's wiring C
  5.19 fF.
- The inp and inn wires are not equal in length (verticals 14.04 and
  12.77 um, pins on opposite edges), and the two pair rows' strap orders
  differ (PB: inp 0 / inn 1, PA: inn 0 / inp 2). They are symmetric about
  the pair centre in x (1.90 um each side). The DC trip equals pre-layout's
  to 0.01 mV and the code offset spread is <= 0.0006 LSB. Mismatch on the
  extracted netlist was not run.
- The shields are worth what kpex 2.5D's sidewall model says; no second
  extractor was run. Supply IR drop is not simulated; kpex 2.5D RC writes
  0 ohm wiring resistance, the geometric bound is 5.6 ps.
- Not run on this layout: PEX at the worst PVT cells, mismatch on the
  extracted netlist, antenna checks.
- The macro (`../Analog_top/`) instances this cell four times. It was not
  re-run here with the two-cut cell; outline and pin rectangles are
  identical, the Metal4 landings at the two rail crossings are 0.74 um
  longer (inward), and the cell's extracted netlist changed.
- The other stages of `comparator-layout` (`cell`, `macro`, `compact`,
  `two`, `one`, `opt`, `opt12`) draw earlier cells and their finger checks
  read `analog_top.spice`, so they are expected to fail; not run.

## What is where

```text
mixed_signal/analog_layout/misc/
├── gfp_misc/cells/comparator_sk.py      the generator (comparator_d.py's rules, comparator_opt12.py's pair rows)
├── data/prev_single_cut/comparator_sk.py   the single-cut generator of 2026-11-30, kept for the comparison
├── build.py                             knows the cell (CMPD_ROWS); cut census, metal area per net, DRC marker positions
├── check-comparator-layout.awk          stage `sk`
├── assets/comparator_sk.png             the render shown here
└── REPORT_SK.md                         this file
scripts/run-comparator-layout.sh         STAGE=sk
mixed_signal/comparator/pex/             make comparator-pex
├── extract.py                           kpex 2.5D CC of comparator_sk; C by partner, by kind, by layer
├── sim.py                               pre vs sk, tt / ss / ff at 3.25 uA, tt at 1.931 uA; sensitivity() incl. SENS_PAIRS
├── tb_tran.spice, tb_dc.spice, tb_ac.spice   plate (bot) on inp, VREF on inn
├── plots.py                             assets/*.png
└── check-pex.awk                        gates and REPORT lines
```

## Verified baseline

| Item | Version |
| --- | --- |
| PDK | `gf180mcuD` at Ciel `792ef670` (ADR 0028) |
| Container | IIC-OSIC-TOOLS `2026.07` |
| gdsfactory PDK plugin | `gf180mcu` 1.0.0 |
| Extraction | kpex 0.3.12, 2.5D CC |
| Netlist | `comparator_d` of `Analog_top/analog_top.spice` (skewed-inverter comparator + XREFP, 2026-11-29) |
