# bias_gen_s layout

Layout of `bias_gen_s`, the bias generator of the analog macro
(`.subckt bias_gen_s` in `mixed_signal/Analog_top/analog_top.spice`, ports
`vdd vss icmp0 icmp1 icmp2 icmp3 iramp ivref ivrlo`). It is derived from the
`bias_gen` layout in `../bias_gen/`, which stays as the record of that cell.

## What differs from `bias_gen`

| | `bias_gen` | `bias_gen_s` |
| --- | --- | --- |
| `XOB` (44 fingers, `ivref2`) | drawn | removed |
| `XOL` (6 fingers of 4 um, `ivrlo`, bias of `vrlo_ref`) | none | drawn |
| PMOS array | 4 rows x 32 fingers (116 real + 12 dummy) | 4 rows x 22 fingers (78 real + 10 dummy) |
| PMOS diffusion row, x | 12.64 .. 58.44 um | 19.74 .. 51.34 um |
| Top-edge pins | `ivref`, `ivref2` | `ivref`, `ivrlo` (same x as `ivref2`) |
| `vdd` M3 shields beside the top-edge pins | not drawn | drawn, both sides of both pins, tied to the three `vdd` rails |
| Outline | 87.24 x 51.20 um | 87.24 x 51.20 um (unchanged) |

Everything else (NMOS array, resistors, start-up, the two MIMs, supply
straps, bottom-edge pins) is the `bias_gen` generator unchanged. The outline is
kept: the width is set by the NMOS array and the resistor column, the height by
the 22.36 um `XCP` MIM that sits over the PMOS array, so the area freed by
`XOB` is empty space left and right of the PMOS rows inside the same outline.

## PMOS array

One finger geometry (L 0.9 um, W 4 um), one continuous diffusion per row,
fingers of a device in source-sharing pairs. `P3` is `P0` mirrored in X and
`P2` is `P1` mirrored in X, so each device is point-symmetric about the array
centre. `D` is a dummy finger (gate on `vdd`).

```text
P3  D MP2 OV OV MP1 MP1 OV OV OV OV OL OL OV OV OV OV MP2 MP2 OV OV MP1 D
P2  D D OV OV MP2 MP2 OV OV MP1 MP1 OV OV MP2 MP2 OV OV MP1 MP1 OV OV OL D
P1  D OL OV OV MP1 MP1 OV OV MP2 MP2 OV OV MP1 MP1 OV OV MP2 MP2 OV OV D D
P0  D MP1 OV OV MP2 MP2 OV OV OV OV OL OL OV OV OV OV MP1 MP1 OV OV MP2 D
```

| Device | Fingers | Per row P0 / P1 / P2 / P3 | Centroid error x, y (um) |
| --- | --- | --- | --- |
| `XMP1` | 14 | 3 / 4 / 4 / 3 | 0.0000, 0.0000 |
| `XMP2` | 14 | 3 / 4 / 4 / 3 | 0.0000, 0.0000 |
| `XOV` | 44 | 12 / 10 / 10 / 12 | 0.0000, 0.0000 |
| `XOL` | 6 | 2 / 1 / 1 / 2 | 0.0000, 0.0000 |

The NMOS devices (`XMN1`, `XMN2`, `XOC0..3`, `XOR`) keep 0.0000 um in x and y.

## Pins

Cell coordinates in um, origin at the lower-left corner of the boundary
(layer 0/0), cell 87.24 x 51.20 um.

| Pin | Layer (label) | x | y | Edge | Shape |
| --- | --- | --- | --- | --- | --- |
| `icmp0` | Metal3 (42/10) | 26.40 | 0.30 | bottom | 0.38 wide, y 0 .. 0.60, `vss` M3 shields at x -/+ 1.40 |
| `icmp1` | Metal3 (42/10) | 29.20 | 0.30 | bottom | same |
| `icmp2` | Metal3 (42/10) | 32.00 | 0.30 | bottom | same |
| `icmp3` | Metal3 (42/10) | 34.80 | 0.30 | bottom | same |
| `iramp` | Metal3 (42/10) | 37.60 | 0.30 | bottom | same |
| `ivref` | Metal3 (42/10) | 14.20 | 50.90 | top | 0.38 wide, y 50.60 .. 51.20, `vdd` M3 shields at x 12.80 and 15.60 |
| `ivrlo` | Metal3 (42/10) | 56.20 | 50.90 | top | 0.38 wide, y 50.60 .. 51.20, `vdd` M3 shields at x 54.80 and 57.60 |
| `vss` | Metal4 (46/10) | 1.20 | 12.30 | west strap | x 0.60 .. 1.80, y 0.40 .. 50.80; M1 rails at y 1.00, 12.30, 23.60 |
| `vdd` | Metal4 (46/10) | 3.00 | 38.50 | west strap | x 2.40 .. 3.60, y 0.40 .. 50.80; M1 rails at y 27.20, 38.50, 49.80 |

The shields stop inside the cell (the `vss` ones at y 0.81, the `vdd` ones at
y 49.99); only the pin wires reach the edge. Metal4 and Metal5 are used by the
two MIMs and their plate connections (x 17.6 .. 70.2; 68.2 before the cut-redundancy change) and by the supply straps
(x 0.60 .. 3.60); do not route over the block on those layers.

## Cut redundancy (2026-12-17)

No connection of this block depends on one cut. The generator before this
change is kept in `data/prev_single_cut/bias_gen_s_layout.py`; `build.py`
builds both and prints the census (a connection = the cuts inside one
connected overlap region of the lower and the upper conductor).

| Connections | Before: 1 cut / 2 / more | Now: 1 cut / 2 / more |
| --- | --- | --- |
| Gate poly heads (contacts) | 258 / 0 / 0 | 0 / 258 / 0 |
| Resistor heads (contacts) | 0 / 14 / 0 | 0 / 14 / 0 |
| MOS S/D columns (contacts) | 0 / 0 / 276, 8 each | 0 / 0 / 276, 8 each (all that fit in 4 um) |
| Taps and guard ring (contacts) | 0 / 0 / 7 | 0 / 0 / 7 |
| Via1 | 209 / 14 / 10 | 0 / 210 / 23 |
| Via2 | 96 / 2 / 6 | 0 / 131 / 6 |
| Via3 | 0 / 0 / 10 | 0 / 0 / 10 |
| Via4 | 0 / 0 / 8 | 0 / 0 / 8 |
| Single-cut connections | 563 | 0 |

What was drawn:

- `via()` draws two cuts 0.52 um apart on a 0.90 x 0.38 um landing in both
  metals. Every S/D tap, gate-strap tap, track-to-vertical via and shield
  tie uses it, the same way on every finger of a matched array.
- Two contacts on every gate head (0.47 um pitch, Metal1 0.81 um long).
  They are centred on the gate except on 5 dummy gates (one each in `N1`,
  `N2`, `P0`, `P3` and the start-up PMOS row) and the start-up
  gates `XSB2..4`, where a neighbouring S/D column of another net runs on
  Metal1 to its own gate strap: there the pair sits 0.12 um off centre and
  the poly head is 0.085 um longer. No matched finger is in that case (the
  generator asserts it).
- Second, independent Metal3 verticals for the mirror lines, each tied with
  a via pair to every row: `nb` at x 18.20 and 22.00 (four NMOS gate bars and
  four PMOS drain tracks each); `pb` of the PMOS gate bars at x 50.40 and
  48.00; `ns` / `pb` of the left `XMN2` segment at 6.60 / 8.20 and
  20.80 / 19.60, of the right segment at 66.00 / 64.80 and 68.40 / 67.20
  (generator coordinates; cell x is the same). All join on the Metal2
  bridges at y 24.10 (`ns`) and 25.30 (`pb`).
- `ns` to `XR1`: 2 x 2 Via1 on the resistor head (was one cut).
- Each output `icmp0..3`, `iramp` keeps its four rows (2 fingers each), now
  with a Via1 pair per drain column and a Via2 pair per row.

Moved to make room, nothing else: the `vss` landing of the `XCN` bottom plate
from x 67.60 to 69.60; the dummy-gate tie drops from 0.60 to 0.70 um off the
diffusion ends, the supply rails 0.10 um longer at their east ends; the
dummy-drain bridge of rows `N1` / `N2` from track slot 0 to slot 2. Outline,
pins (position, layer, shape), devices, finger plan, dummies, MIMs and
resistors are unchanged (`bias_gen_s_pin_changes = 0`, pin-shape XOR 0).
The shield wires keep their x and length; at the supply rails each now has a
0.90 um wide landing (0.76 um from the pin wire next to it).

Limits, not single cuts:

- The `XR1` head, like every resistor head, is 1 um wide and carries two
  contacts; the 2 x 2 Via1 sits on that one head.
- A MIM plate reaches the circuit through one 2 x 2 Via3 / Via4 stack per
  plate (4 cuts, one place).
- The S/D via landing lies 0.19 um over the edge of the two neighbouring
  gates on Metal1. It is the same for every finger of one device and for
  `XOC0..3` / `XOR` among themselves; `XMN1` (drain straight to the gate
  strap on Metal1) has none, `XMN2` has it on both sides.

## Results

`build/layout-signoff.txt`, `./scripts/sim.sh bias-gen-s-layout`,
`runs/bias-gen-s-layout/20261217T040536Z` (9/9):

| Check | Result |
| --- | --- |
| Single-cut connections (contacts, Via1..Via4) | 0 (563 before) |
| Outline and pins against the single-cut layout | 0 changes |
| Centroid error, every matched device | 0.0000 um in x and y |
| Drawn fingers against the subcircuit (terminals, W, finger count) | 0 mismatches; 214 real + 44 dummy fingers |
| KLayout `gf180mcu.drc`, `all,-density` | 0 violations |
| Density rules (reported, not judged) | `DCF.1a`, `M1.4`, `M2.4`, `M3.4`, `M4.4`, `M5.4`, `MT.3` (`DCF.1a` is new against `bias_gen`: less diffusion in the same outline) |
| KLayout LVS (`run_lvs.py --combine`) against `build/bias_gen_s_lvs.spice` | match; reference 17 MOS + 44 dummy fingers, 5 + 2 resistors, 2 MIMs |
| Device-by-device pin names | 31 combined devices (27 MOS, 2 resistor, 2 MIM), 0 unmatched, 0 short |
| Negative control (`icmp0` and `ivref` labels swapped) | LVS mismatch; name check 2 unmatched, 2 short |

Not done here: parasitic extraction and post-layout simulation of this block
alone (`extract.py`, `run_extract.sh`, `run_pex.sh`, `sim_pex.py` of
`../bias_gen/` are not copied); the macro is extracted as a whole.

## Reproduce

```sh
./scripts/sim.sh bias-gen-s-layout
```

It runs `run_layout.sh` in the pinned container and writes
`build/gds/bias_gen_s.gds`, `build/bias_gen_s_lvs.spice`,
`build/layout-signoff.txt` and the renders `assets/bias_gen_s.png`,
`assets/bias_gen_s_nomim.png` (MIM and Metal4/5 hidden); the gates are in
`../check-leaf-layout.awk`. After a DRC failure, `python3 drc_markers.py`
prints each rule with its count and first marker coordinates.
