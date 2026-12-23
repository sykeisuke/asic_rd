# atop_sw - sampling switches, control inverters and hold MIM of one cell

Layout of the part of `atop_cell` (`mixed_signal/Analog_top/analog_top.spice`) that is
neither the comparator nor the latch: inverters `XI0..2` (s0b, s1b, s2b), transmission
gates `XS0` (vfe-top) and `XS1` (vramp-top), the NMOS switch `XS2` (vref-bot) and the
5 x 5 um hold MIM `XCS`. 11 MOS + 1 MIM, no dummy devices. gf180mcuD, 5LM, MIM option B.

Ports: `vfe vramp s0 s1 s2 vref bot vdd vss`. Internal, labelled: `top s0b s1b s2b`.

## Floorplan (11.30 x 16.80 um, origin at the south-west corner)

```
 y 16.8 +--- vfe  vramp vref (M3) ------ vdd M4 - vss M4 -+
        |  vdd n-tap rail (M1), n-well y 12.35..16.60     |
        |  s0b / s1b M2 tracks, TG PMOS gate contacts     |
        |  PMOS row:  I0P I1P | S0P S1P | I2P             |
        |  NMOS row:  I0N I1N | S0N S1N | I2N             |
        |  s0 / s1 / s2 M2 tracks, gate contacts          |
        |  top stack        S2 + bot stack     vss stack  |
        |  vss p-tap rail (M1), y 6.90..7.50              |
        | M3  +---------------------------+               |
        | s0  |  MIM: M4 plate = top      |== bot M5 ==> bot (M3, east edge)
        | s1  |  FuseTop / M5 = bot       |               |
        | s2  +---------------------------+               |
 y 0    +--- s0 s1 s2 (M3) -------------------------------+
```

- `bot` is the MIM top plate (FuseTop / M5, terminal 1 of `XCS`); the M4 plate (`top`)
  lies under all of it. `bot` leaves the plate on two short M5 bridges: north to the S2
  drain (one 1x2 stack M5..M1) and east to the pin stack (M5..M3).
- S2 shares its gate poly with I2 above it; the `s2` M2 track ends on that gate. The S2
  drain has a vss M1 column on its east side and `vref` on its west side.
- `s0`, `s1`, `s0b` stay west of x = 5.9 um, 1.5 um or more from any `bot` metal; the
  `s1b` track ends at x = 6.09 um on the S1P gate head (y 14.35, 5 um north of the `bot`
  stack). The `s2` track ends at x = 7.74 um, 0.02 um short of the `bot` stack's west
  edge as before. The south M3 channel (x 0.5..2.6) is under / beside the `top` plate edge, not under
  FuseTop.
- No device, no Via1..Via3 and no M1..M3 wire under FuseTop. The bottom plate is reached
  through a west Via4 arm only (MIMTM.10b).

## Pins (cell coordinates, um)

| Pin | Layer | x | y | Edge | Shape |
| --- | --- | --- | --- | --- | --- |
| `s0` | Metal3 (label 42/10) | 0.75 | 0..0.60 | south | 0.44 wide |
| `s1` | Metal3 | 1.55 | 0..0.60 | south | 0.44 wide |
| `s2` | Metal3 | 2.35 | 0..0.60 | south | 0.44 wide |
| `vfe` | Metal3 | 4.44 | 16.20..16.80 | north | 0.44 wide |
| `vramp` | Metal3 | 6.04 | 16.20..16.80 | north | 0.44 wide |
| `vref` | Metal3 | 7.10 | 16.20..16.80 | north | 0.44 wide |
| `bot` | Metal3 | 10.70..11.30 | 1.85 | east | 1.00 high (y 1.35..2.35) |
| `vdd` | Metal4 (label 46/10) | 8.20..9.40 | 15.00..16.80 | north | strap, on the M1 rail y 15.60..16.20 |
| `vss` | Metal4 | 9.80..11.00 | 7.90..16.80 | north | strap, on the M1 rail y 6.90..7.50 |

The M1 rails stop inside the cell (vss x 0.60..11.00, vdd x 0.60..9.30); they do not
reach the west edge.

## Cut redundancy

Since 2026-12-16 (`Analog_top/AUDIT.md`, finding 1) the generator draws no single-cut
via and no single-contact gate head. The single-cut generator and its signoff are kept
in `data/prev_single_cut/`. `build.py` counts the cuts on the drawn shapes of both (a
connection = the cuts inside one connected overlap region of the lower and the upper
conductor) and writes the census into `build/layout-signoff.txt`.

| Connections with 1 / 2 / more cuts | Before | After |
| --- | --- | --- |
| Gate poly head contacts | 7 / 0 / 0 | 0 / 7 / 0 |
| Source / drain contacts | 10 / 8 / 0 | 5 / 12 / 1 |
| Tap contacts | 0 / 0 / 2 | 0 / 0 / 2 |
| Via1 | 13 / 1 / 2 | 0 / 14 / 2 |
| Via2 | 7 / 1 / 2 | 0 / 8 / 2 |
| Via3 | 0 / 3 / 2 | 0 / 3 / 2 |
| Via4 (outside the MIM) | 0 / 3 / 1 | 0 / 3 / 1 |
| Single-cut connections | 37 | 5 |

How: every Via1 / Via2 is a 1x2 bar (pitch 0.52 um) on one landing, along the wire it
sits on (`top`, `vfe`, `vramp`: on the M1 column; `vref`: beside the S2 source; `s0`,
`s1`, `s2`: along the M3 trunk; `s0b`, `s1b`: along the M1 column). Every gate head is a
0.83 um poly bar along its M2 track with two contacts and two Via1. Source / drain:
the shared inverter source has two contact columns (vss 2, vdd 4 contacts); the I2N vss
source and the NMOS `vfe`, `vramp` and `vref` diffusions are extended away from the gate
for a second contact. For that, I1 sits 0.33 um west and the I2 / S2 column 0.05 um east
of their former positions; no pin, no rail and no well edge moved.

Remaining single-cut connections (all source / drain contacts, each a `REPORT:` line):

| Net | Device terminal | x, y (um) | Why it stays single |
| --- | --- | --- | --- |
| `bot` | S2 drain, W 0.36 | 7.95, 8.45 | Kept minimum on purpose: junction area on the floating plate is Cp and leakage; the metal above it is a 1x2 stack |
| `top` | S0N / S1N shared, W 0.50 | 5.24, 11.60 | Between two gates 0.52 um apart, one column fits; the same M1 column lands on S0P / S1P with 2 contacts |
| `s0b` | I0N drain, W 0.44 | 1.08, 11.57 | A second column would leave the implant / well margin on the west edge |
| `s1b` | I1N drain, W 0.44 | 3.15, 11.57 | The room east of it is used by the second `vfe` contact of S0N (DF.3a) |
| `s2b` | I2N drain, W 0.44 | 7.15, 11.57 | 0.28 um (DF.3a) from the second `vramp` contact of S1N |

A contact pad wider than the channel (as the comparator's 0.22 um devices) needs 0.83 um
of free height beside each gate; the rows have 0.79 um between the gate heads and the
n-well, so it was not used. The device sizes are the schematic's.

`bot` metal area is unchanged: Metal1 0.38, Metal2 0.38, Metal3 1.12, Metal4 0.76,
Metal5 23.17 um2 before and after (the `bot` stacks were 1x2 already; nothing was added).

## Result

`build/layout-signoff.txt` (run of 2026-12-17, `runs/atop-sw-layout/20261217T040407Z`):

| Check | Result |
| --- | --- |
| Single-cut Via1..Via4 connections / gate heads / unlisted | 0 / 0 / 0 |
| Outline and the 9 pins against the single-cut layout | identical (11.30 x 16.80 um, 0 pins differ) |
| KLayout `gf180mcu.drc`, `all,-density` | 0 violations |
| Density rules (recorded, not judged) | 8 rule names flagged (cell-level, as every block) |
| KLayout LVS (5LM, MIM B, combine) vs `build/atop_sw_lvs.spice` | match, 11 MOS + 1 MIM |
| Device-by-device net names | 12 devices, 0 unmatched, 0 short |
| Control `vfe` <-> `vramp` labels swapped | LVS mismatch, 4 devices unmatched |
| Control `s0` <-> `s1` labels swapped | LVS mismatch, 6 devices unmatched |

Not run: antenna deck, parasitic extraction, post-layout simulation.

## For the integrator

- Keep other Metal4 1.2 um away from the MIM plate (cell x 2.44..9.30, y 0.40..6.60;
  MIMTM.1). The plate is 0.40 um from the south edge and 2.0 um from the east edge, so
  Metal4 in a neighbour needs 0.8 um to the south edge. Keep Metal5 off x 3.9..11.1,
  y 1.2..9.1 (`bot`).
- N-well: x 0.40..9.30, y 12.35..16.60 (vdd). 0.20 um from the north edge.
- Free for routing over the cell: Metal5 north of y 9.2; Metal4 west of x 8.1 for
  y 9.1..16.8 (nothing but the two straps there). Metal1, Metal2 and Metal3 are used
  throughout the device area.
- `vfe`, `vramp` and `vref` leave north; `s0`, `s1`, `s2` leave south; a route to `bot`
  should stay on Metal3 and away from the `s` wires.

## Reproduce

```sh
./mixed_signal/analog_layout/atop_sw/run_layout.sh
```

Outputs: `build/gds/atop_sw.gds` (top cell `atop_sw`, PR boundary on 0/0),
`build/atop_sw_lvs.spice`, `build/layout-signoff.txt`, `assets/atop_sw.png`,
`assets/atop_sw_nomim.png`. Generator: `atop_sw_layout.py`; reference and controls:
`build.py`; LVS and names: `pin_names.py`.
