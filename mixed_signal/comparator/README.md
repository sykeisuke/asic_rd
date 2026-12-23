# comparator: PMOS 5T OTA + three skewed inverters

The cell comparator of every `Analog_top` cell since 2026-11-29 (ADR 0033).
It was designed on 2026-11-21 as `comp_swap`, a redesign of the 12-device
comparator (now [`../comparator_bkp/comparator_12dev`](../comparator_bkp/comparator_12dev/README.md))
for the swapped hookup: floating plate on **inp**, VREF = VDD/2 on **inn**;
dout **falls once** at the decision, the latch / Gray convention of spec
s.5.3. It aims at less delay. The cell is `comparator`, its macro form
`comparator_d` (+ bias diode XREFP), read by `../Analog_top` through its
generators. Layout: `comparator_sk` in `../analog_layout/misc/`
(`STAGE=sk ./scripts/sim.sh comparator-layout`); post-layout: `pex/`
(`./scripts/sim.sh comparator-pex`).

## What changed against the 12-device comparator

The PMOS 5T OTA is kept device for device (pair 12 x 1 um L 0.32, loads
1 x 0.5 um L 0.36, tail 11 x 1 um L 0.28; sizing record f003 of
`../comparator_bkp/comparator_12dev`). The current-starved inverter and its starve source XBST
are gone; three **plain, skewed inverters** follow the OTA (11 devices):

| stage | in -> out | edge at the decision | strong device | weak device | DC trip (typ) | trip target |
| --- | --- | --- | --- | --- | --- | --- |
| INV1 | outa -> outb | outa rises, outb falls | NMOS 3 x 0.5 um | PMOS 0.22 um | 0.955 V | V_GS of the OTA load NMOS at balance, 0.943 V |
| INV2 | outb -> outc | outc rises | PMOS 2 x 1 um | NMOS 0.22 um | 1.865 V | (VDD - V_SG of the tail PMOS = 2.455 V: out of reach, see below) |
| INV3 | outc -> dout | dout falls into 10 fF | NMOS 3 x 0.5 um | PMOS 0.22 um | 0.955 V | as INV1 |

All inverter L = 0.36 um. Why the trips:

- With the plate on inp, outa sits at the OTA's balance level while the plate
  is near VREF, and that level is the V_GS of the mirror load (outa = left
  = V_GS(XLOADD) = 0.943 V typical; V_DSAT of the load is 0.277 V, V_TH
  0.657 V). An inverter whose strong NMOS (same L as the load) switches at
  that V_GS flips as the OTA crosses balance: outa does not have to swing
  first, and the strong NMOS makes the falling outb edge.
- The edge that carries the decision is made by the strong device of each
  stage; the weak device only restores the idle level after the conversion
  (ramp reset, microseconds), so it is minimum width.
- INV2's PMOS counterpart of that rule (trip at VDD - V_SG of the tail, a PMOS
  at the tail's low current density) needs > 24 PMOS fingers against a
  minimum NMOS (24 fingers still trip 117 mV short). The sizer kept the whole
  skew ladder (2..24 fingers) and the transient picked 2 fingers: more PMOS
  only loads outb and slows INV1's edge (`data/stage_b.csv`).

## How it was sized (`size.py`, recorded)

1. `OP`: the OTA alone at balance at five PVT cells -> the trip targets.
2. Stage A: DC trip of every candidate (n-type: NMOS 1..8 x 0.5 um vs PMOS
   0.22..1 um; p-type: PMOS 1..24 x 1 um vs NMOS 0.22..0.5 um) at the same
   five cells; n-type shortlist = the four closest to V_GS(load) over all five
   cells (`data/stage_a.csv`).
3. Stage B: every INV1 x INV2 x INV3 shortlist combination (128) through
   bench.py's charge-path bench at 4.5 / 40.5 LSB, typical and ss/85/3.0;
   objective the worst delay from the static trip, ties (0.1 ns) to the
   smaller gate area; all 128 keep the single fall (`data/stage_b.csv`).
4. `SELECT`: the netlists and `data/sizing.json` from the record.

## Run it

```sh
./scripts/sim.sh comparator                         # size check, typical gates, offset_lin, bias table (~10 min here)
./scripts/sim.sh comparator PHASES='size verify'    # netlist check + typical gates only
./scripts/sim.sh comparator PHASES='search size verify'   # re-run the sizing search first
./scripts/sim.sh comparator-pvt                     # 45 PVT cells, MC + offset_lin at 7 cells
./scripts/sim.sh comparator-schematic               # xschem views, netlist back, testbenches, renders
```

## Results (2026-11-21; full record in [`VERIFICATION.md`](VERIFICATION.md))

| ideal 1.931 uA bias unless noted | comparator | previous comparator (12 dev) |
| --- | --- | --- |
| delay from the static trip, typical | **5.92 ns** | 13.44 ns |
| delay over 45 PVT cells | **4.18..8.33 ns**, 45/45 <= 12.5 ns | 12.01..15.03 ns, 5/45 |
| at the macro's 3.25 uA, 45 PVT cells | <= 6.53 ns | <= 10.73 ns |
| bias needed for 12.5 ns, worst of 45 cells | 0.8 x | 1.4..1.6 x |
| noise at the pins, worst PVT | 0.192 mV | 0.190 mV |
| sigma(Vos) at the ADC input, 7 cells | 1.35..1.94 LSB | 1.38..1.84 LSB |
| systematic trip offset over PVT | -2.4..+2.1 mV | +0.2..+0.5 mV |
| power at the decision point (tracking, macro bias, typ) | 185 uW | 283 uW |

What to know before adopting it:

- The systematic offset over PVT is larger (INV1's trip tracks V_GS(load)
  only to ~100 mV over PVT; divided by the OTA gain ~45). It is
  input-independent (offset_lin <= 0.006 LSB), so it is a pedestal, but it
  moves by ~0.8 LSB across temperature / supply.
- While tracking (inp = inn exactly), INV1 sits at its trip and draws its
  crowbar (23 uA, set by the "weak" 0.22 um PMOS at V_SG 2.36 V). Lower than
  the old cell's tracking power, but not zero.
- The `pvt_offset_lin` gate fails exactly as `../comparator_bkp/comparator_12dev`'s does: one MC
  sample at ss/85/3.0 and one at ss/0/3.0 has a -4.8 LSB offset, so at the
  4.5 LSB level (0.45 V, inside the pre-roll below the 0.5 V window) it has
  decided before the ramp starts.
- In the macro (`../Analog_top`, 2026-11-29) the systematic offset shows as
  a decision ~17.9 ns before the plate crosses VREF (about -2 mV), the same
  for all four cells within 0.09 ns: the codes move by -0.54 LSB against v8
  (16 / 79 / 158 / 237), a pedestal, residual 0.058 LSB.
- Not done for the cell alone: VACASK MC / transient noise (the 12-device
  cell's `vacask.sh` phases were not carried over); the cell's noise in its
  surroundings is `../cell_trannoise`.

## Files

| File | What it is |
| --- | --- |
| `comparator.spice`, `comparator_d.spice` | the cell and its macro form (+ bias diode XREFP); GENERATED by `size.py` |
| `size.py` | the sizer (phases OP, A, B, SELECT); `data/stage_a.csv`, `data/stage_b.csv`, `data/sizing.json` |
| `bench.py`, `tb_{tran,dc,nz,mc}.spice`, `check-comparator.awk` | benches and gates (copied from `../comparator_bkp/comparator_12dev`; variants `sw` = comparator, `base` = `ref/comparator_12dev.spice`) |
| `pvt.py`, `run-pvt.sh` | PVT, MC, offset_lin over corners |
| `comparator_sch.py`, `tb_sch.py`, `intent.py`, `intent_op.py`, `xtb.py`, `check-schematic.awk`, `schematic.sh` | the xschem views and their checks |
| `ref/comparator_12dev.spice`, `ref/comparator_12dev_d.spice` | frozen copy of `../comparator_bkp/comparator_12dev`'s cell (2026-11-18), the side-by-side reference |
| `run.sh`, `container.sh` | entry points (`make comparator`, `comparator-pvt`, `comparator-schematic`) |
