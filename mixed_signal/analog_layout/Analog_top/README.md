# Analog macro `wsa_analog_top`: placed and wired

The analog hard macro of the chip: every block layout of `analog_top`
(`mixed_signal/Analog_top/analog_top.spice`, v9) instanced unchanged, all 42
nets between them wired, KLayout DRC and antenna clean, KLayout LVS match
against a reference built from the schematic. 260 x 198 um, 19 pins.

```sh
./scripts/sim.sh analog-top-layout     # build, renders, DRC, antenna, density, LVS, controls
```

Record: `runs/analog-top-layout/20261217T175304Z/metrics.json` (24 / 24 gates),
GDS sha256 `58e0f52fc0d430ca`. This is the rebuild of 2026-12-17 with the
seven cut-redundant block layouts (two or more cuts on every via and gate
head: `atop_sw`, `comparator_sk`, `bias_gen_s`, `midref`, `vrlo_ref`,
`ramp_simple`, `ic_source`, and the re-routed `atop_dig`); outline, pins and
placement are those of the first wired macro
(`runs/analog-top-layout/20261217T024153Z`, 24 / 24, GDS `ae3fb56e47f5d1e2`).
Top-level changes against it: a second Metal5 rail for `dvdd` and for `dvss`
over the island, 6-cut Via3 arrays on `ic_source.dvss`, and the `atop_sw.vref`
riser placed on the pin where it leaves the block. Physical-robustness audit:
[`AUDIT.md`](AUDIT.md), `runs/analog-top-audit/20261217T175422Z` (22 / 22).
The placement-only version of 2026-12-02 (place holders, loose MIMs, no
wiring) is kept in `../Analog_top_bkp/placed_20261202/`.

![macro](assets/wsa_analog_top.png)

Wiring only (Metal4, Metal5 and the MIM layers hidden):

![wiring](assets/wsa_analog_top_wiring.png)

## Tool decision

Top-level placement and routing are a deterministic generator in KLayout
Python (`klayout.db`), `analog_top_layout.py`. The macro has about 45 analog
nets with explicit matching rules (identical cells, a star-routed reference,
a centre-fed ramp trunk, shielded bias and reset lines, separate supply
domains). An auto-router does not honour these and does not reproduce a wire
from one run to the next; here every wire is a line of reviewed code and two
builds give the same GDS. LibreLane / OpenROAD is used where it fits, the
standard-cell island `atop_dig`; gdsfactory draws the device-level leaf cells.

## What is in it

| Instance | Cell | Source | x, y (um) | Size (um) | Orientation |
| --- | --- | --- | --- | --- | --- |
| `dig` | `atop_dig` (sample_seq + four latches, DNWELL island) | `../atop_dig` | 22.50, 9.50 | 175.92 x 28.28 | R0 |
| `sw0..3` | `atop_sw` (S0 / S1 / S2, inverters, hold MIM) | `../atop_sw` | 16.78 + 41.0 k, 43.30 | 11.30 x 16.80 | R0 |
| `cmp0..3` | `comparator_sk` | `../misc` | 29.78 + 41.0 k, 46.30 | 26.77 x 19.49 | R0 |
| `midref` | `midref` (divider + buffer) | `../midrail_ref` | 73.00, 92.40 | 50.80 x 23.40 | R0 |
| `ramp` | `ramp_simple` | `../ramp_simple` | 131.80, 92.40 | 99.80 x 38.40 | R0 |
| `ic` | `ic_source` | `../ic_source` | 14.70, 118.80 | 109.10 x 69.50 | mirrored in x (digital pins west) |
| `bias` | `bias_gen_s` | `../bias_gen_s` | 131.80, 137.30 | 87.24 x 51.20 | R0 |
| `vrlo` | `vrlo_ref` | `../vrlo_ref` | 202.70, 9.00 | 48.80 x 79.00 | transposed (x <-> y; pins west) |

14 instances, 55.8 % of the outline. No place holder and no device drawn by
this generator: every MIM is inside a block. The four cells are the same
two cells at exactly 41.0 um pitch, same orientation, aligned to the four
groups of the island.

```text
 north: dvss dvdd (x 8.5, 19.5)                     avss avdd (x 189, 203)
 +--------------------------------------------------------------------------+
 | D |  ic_source (mirrored)            |R|  bias_gen_s                      |
 | I |                                  |I|                                  |
 | G |                                  |S|----------------------------------|
 |   |----------------------------------|E|  ramp_simple                     |
 | T |            |  midref             |R|                                  |
 | R |            |                     |S|                        +--------+|
 | U |== pbias0..3, ivref, ramp_rst + shields =====================| vrlo_  ||
 | N |== vramp feed / trunk | vin | vref A, B (Metal3)  ===========| ref    ||
 | K |== avdd, avss rails x2 (Metal5) =============================| (trans-||
 |   | [sw0|cmp0]  [sw1|cmp1]  [sw2|cmp2]  [sw3|cmp3]              |  posed)||
 |   |  s2 s0 s1 tracks, avss shield, dout                      rst|        ||
 |   | [ atop_dig: group 0 | group 1 | group 2 | group 3 ]       | |        ||
 +--------------------------------------------------------------------------+
 west: vin (y 30.64), 3 planned     south: acq cnt_clk q0 q1 q2 q3 ramp_rst, 4 planned
```

## Pins

Outline 260 x 198 um, AVSS (outer) and AVDD (inner) rings, west pin heights
and north supply pin positions are those of the 2026-12-02 contract. The
south pins moved to stand under the island's pins.

| Pin | Side | Layer | Position (um) | Status | Was (2026-12-02) |
| --- | --- | --- | --- | --- | --- |
| `vin` | west | Metal3 | y 30.64 | core | same |
| `ext_ramp`, `amon`, `cmp_out` | west | Metal3 | y 50.16, 64.69, 79.22 | planned | same |
| `acq` | south | Metal2 | x 27.00 | core | 20.0 |
| `cnt_clk` | south | Metal2 | x 51.48 | core | 57.8 |
| `q0`, `q1`, `q2`, `q3` | south | Metal2 | x 62.68, 103.68, 144.68, 185.68 | core | 76.7, 95.6, 114.5, 133.4 |
| `ramp_rst` | south | Metal2 | x 200.56 | core | 38.9 |
| `ramp_sel`, `amon_sel0`, `amon_sel1`, `cmp_sa_en` | south | Metal2 | x 152.3, 171.2, 190.1, 209.0 | planned | same |
| `dvss`, `dvdd` | north | Metal4, 10 x 8 | x 8.5, 19.5 | core | same |
| `avss`, `avdd` | north | Metal4, 10 x 8 | x 189.0, 203.0 | core | same |

`build/wsa_analog_top.pins.csv` keeps its format and its 19 names in the old
row order (west, south, north); within the south side the physical order of
the pins is now `acq cnt_clk q0 q1 q2 ramp_sel amon_sel0 q3 amon_sel1
ramp_rst cmp_sa_en`.

**Planned pins.** Test access and decoupling are not designed, and nothing
is drawn for them. Their seven pins stay as labelled stubs (7.6 um of metal,
connected to nothing) with status `planned`, so the chip flow's contract (19
names, `chip_core.sv` instantiating all of them) is unchanged. In LVS each
is a port of the reference with no device on it; the check is that its label
names a net of its own (`lvs_pin_labels_without_net = 0`, `lvs_shorts = 0`).
Consequence for the chip: those seven chip nets end on a floating stub; they
must stay unconnected or tied off outside the macro until the circuits exist.

## Wiring scheme

| | |
| --- | --- |
| Signals | horizontal Metal3 on fixed tracks, vertical Metal2 |
| Supplies | vertical Metal4 (the blocks' own straps, extended), horizontal Metal5 |
| Vias | arrays of 0.26 um cuts, 0.36 um apart, 0.12 um enclosure; two or more cuts on every connection (the helper refuses fewer) |
| Widths | vref tracks and stem 3.0 um, vin and vramp trunk 2.0, vramp feed 1.0, `bot` 1.0, supply rails 2.8 to 3.0; the other signal wires 0.44 to 0.6 (minimum 0.28) |
| Cells | `wsa_analog_top` holds the outline, the block instances and the 19 pin shapes and labels; `wsa_analog_top_wires` holds every wire and the 31 labels of the internal nets |

The chip flow takes every Metal*/10 label of the top cell as a pin, which is
why the labels of the internal nets sit in the wiring cell. The PDK LVS deck
names a net by the labels of the top cell, so `lvs.py` runs on a copy with
those 31 texts repeated one level up, same place, no shape changed:
`build/gds/wsa_analog_top_labelled.gds`.

Net by net:

- **vref**: a star at the buffer output. One 3.0 um Metal2 stem under
  `midref.out`, two 3.0 um Metal3 tracks, four arms: cells 1 and 2 west and
  east on track A, cells 0 and 3 west and east on track B. S2 and `inn` of one
  cell share an arm; no cell is fed through another. The S2 riser stands on
  `atop_sw.vref` where the pin crosses the block's north edge (x 6.88 to 7.32
  in the block): the pin's Metal3 is now one piece with a wider landing lower
  down, and its bounding box would put the riser 0.095 um from the vramp stub.
- **vramp**: 2.0 um Metal3 trunk along the cell row, fed at its centre
  (x 84.32) from a separate feed track that collects `ramp_simple.vramp` and
  `ic_source.iout`; four identical Metal2 stubs. avss shield tracks below and
  above; `ramp_rst` and the digital trunk do not come near it.
- **vin**: west pin, Metal2 under the digital trunk (crossing at right
  angles), 2.0 um Metal2 riser, 2.0 um Metal3 track between two avss shield
  tracks, four Metal2 drops.
- **bot_k**: Metal3 only, 10.7 um, straight east from `atop_sw.bot` and up
  into `comparator_sk.inp`; an avss Metal3 shield between it and the
  switch-control tracks; the same in the four cells.
- **s2_k / s0_k / s1_k**: three Metal3 tracks in the gap between island and
  cells, Metal2 at both ends; **dout_k**: 9.1 um straight Metal3 from the
  comparator onto the island's landing. The same four times.
- **pbias0..3, pbias_r, ivref**: Metal3 from `bias_gen_s`, Metal2 down the
  column gap under the supply risers, Metal3 tracks at the top of the channel
  (above an avss shield track). **ivrlo** runs round the north and east of
  `ramp_simple`; **vrlo** goes from `vrlo_ref` west and up into `ramp_simple`.
- **ramp_rst**: south pin, then one layer per section (Metal2, Metal4,
  Metal5, Metal3) so that no layer of the gate's net is long (antenna);
  avss lines on both sides of the vertical part (Metal2 and Metal4), avss
  Metal3 below and above the horizontal part and beside the pin stub.
- **cnt_clk**: south pin straight into the island; Metal3 west, Metal4 up the
  west side between the dvss and dvdd trunks, into `ic_source.clk`.
- **avdd / avss**: two Metal5 rails each over the bus channel, fed from the
  west ring and, through two Metal4 risers in the column gap, from the north
  ring. Every strap of the cells, `midref`, `ic_source` (avdd), `vrlo_ref`
  (avdd) and `ramp_simple` (west) crosses both rails: two via arrays each.
  `bias_gen_s` by two Metal5 jumpers (avdd) and a jumper plus a Metal4 bridge
  (avss); `ic_source.avss` by three Metal4 bridges to the riser;
  `ramp_simple` east strap to the north ring; `vrlo_ref.avss` by two drops
  to the south ring; the island's guard ring by four ties to the south ring.
- **dvdd / dvss**: north pins, Metal4 trunks down the west side, two Metal5
  rails each over the island (y 22.0 to 25.0 and 15.8 to 18.2 for `dvss`,
  26.5 to 29.5 and 18.8 to 21.2 for `dvdd`): every one of the eight island
  straps and each trunk has two Via4 arrays of 8 cuts. Branches into
  `ic_source` (`dvdd` in Metal4, `dvss` through two 6-cut Via3 arrays).
  They cross `vin` once at right angles and run parallel to no analog net.

## Connectivity and matching

`data/connectivity.csv` has one row per net (what it connects, metal length
per layer, narrowest width, cuts per layer); `data/matching.csv` the paths
below. Resistance is wire only, from the PDK's sheet values (Metal1..4
90 mohm/sq, Metal5 40 mohm/sq); vias and the wire inside the blocks are not
in it. These are estimates for review, not extraction.

| Path | Cell 0 | Cell 1 | Cell 2 | Cell 3 | Spread |
| --- | --- | --- | --- | --- | --- |
| `bot` length (um) | 10.7 | 10.7 | 10.7 | 10.7 | 0 |
| `dout`, `s0`, `s1`, `s2` length | same | same | same | same | 0 |
| vref, buffer to S2: length um / R ohm | 102.4 / 3.73 | 61.4 / 2.28 | 44.0 / 1.76 | 85.0 / 3.20 | 1.97 ohm |
| vref, buffer to `inn` | 78.8 / 2.68 | 37.8 / 1.23 | 56.2 / 1.78 | 97.2 / 3.23 | 2.00 ohm |
| vramp, trunk centre to the cell | 82.6 / 6.88 | 41.6 / 5.03 | 41.6 / 5.03 | 82.6 / 6.88 | 1.85 ohm (symmetric) |
| vin, track start to the cell | 21.4 / 2.61 | 62.4 / 4.46 | 103.4 / 6.30 | 144.4 / 8.15 | plus 2.73 ohm pin to track |

- The S2 kick of 0.2 mA on the longest vref arm: 0.2 mA x 3.73 ohm = 0.75 mV
  (< 1 mV asked). The arms are not of one length: the buffer stands above
  cells 1 / 2.
- vramp: `ramp_simple` to the trunk centre 9.1 ohm, `ic_source.iout` to the
  centre 12.4 ohm (0.55 uA).
- Supplies, ring to block, one rail counted (two are there): avdd to cell 0
  0.9 ohm, cell 3 2.6, `midref` 3.4, `ic_source` 4.2, `vrlo_ref` 4.6,
  `bias_gen_s` 1.1; avss to cell 3 2.9 ohm. With at most ~0.1 mA per block
  (macro total 0.32 mA while tracking) the drop stays below 0.5 mV.
- `ramp_rst` 110.9 um, 18 ohm; `vrlo` 47 um, 4.2 ohm.

## Signoff

KLayout with the PDK decks only.

| Check | Result |
| --- | --- |
| `gf180mcu.drc` `all,-density` | 0 |
| `gf180mcu.drc` `antenna` alone | 0 |
| Density rules (die-level, reported) | 17 markers, 9 rule names (DCF.1a, DCF.1b, M1.4..M5.4, MT.3, PL.8) not met by the macro alone |
| LVS reference (`make_lvs_ref.py`) | 14 block instances, each = schematic devices + dummies; 1490 schematic devices, none unplaced; 1690 reference devices of which 196 dummies; 35 nets of `analog_top`, none missing; 0 overrides |
| LVS (`gf180mcu.lvs`, deep, 5LM, MIM B, 3k, combined) | match; 744 devices each side after combining (352 nfet, 366 pfet, 15 MIM, 11 resistors); 0 shorts, 0 opens; 42 labelled nets all on the reference net of their name |
| Control `pbias_swap` | rejected by the label gate (see below) |
| Control `vref_vramp_swap` (cell 2) | rejected: LVS mismatch |
| Control `q_label_swap` | rejected: LVS mismatch and labels |
| Control `avdd_open` (comparator 2 strap) | rejected: LVS mismatch |

**The LVS reference** is written at run time from
`mixed_signal/Analog_top/analog_top.spice` (top-level nets; the 0 V ammeters
`VM*` shorted; the latch moved from `atop_cell` to the island) and from each
block's own `build/<cell>_lvs.spice` (devices and dummies verbatim, internal
nets prefixed with the instance). Before writing it the script proves, with
KLayout's netlist comparer, that each block reference less its dummies (MOS
with drain = source or gate = bulk, resistor with both ends on one net) is
the schematic's circuit of that block. Two sizes differ inside the layout
grid and are listed in the run: `bias_gen_s` draws its two MIMs 22.36 um
(schematic 22.3607) and its five resistor strips 10.73 um (10.7324). No
device, net or size is overridden.

**`pbias_swap`** exchanges `pbias0` and `pbias1` at the comparators. The four
bias outputs and the four cells are identical, so this is the same circuit
to a topological comparison and the deck says "match". It is caught by the
second gate of `lvs.py`: every label of the macro must sit on the reference
net of that name (`lvs_names_mismatched`), which reports `pbias0` on
`PBIAS1`. The same gate is what makes cell k's nets cell k's.

## Extraction

```sh
./scripts/sim.sh analog-top-extract                            # ~5 min
mixed_signal/analog_layout/Analog_top/run_extract.sh kpex      # cross-check, ~5 min, on its own
mixed_signal/analog_layout/Analog_top/run_extract.sh rc        # Magic extresist report, on its own
```

Record: `runs/analog-top-extract/20261217T180613Z/metrics.json` (24 / 24
gates), layout GDS sha256 `58e0f52fc0d430ca`, netlist
`build/analog_top_pex.spice` sha256 `cbf9ec32d1865049`. The extraction of the
first wired macro (single cuts in the blocks) is
`runs/analog-top-extract/20261217T031959Z` (GDS `ae3fb56e47f5d1e2`); the
"was" figures below are from it. Magic 8.3.678, KLayout + kpex
of the pinned container, ngspice 46. The target runs the first four steps;
it takes the results of `kpex` and `rc` from their files when they belong to
the same GDS.

**Method** (`extract.py`; the blocks' method on the whole macro).

1. *Flat view.* The labelled macro flattened with KLayout; only the 50
   labels of the top cell are kept (19 pins, 31 internal nets). The 156
   labels inside the blocks are dropped: the four comparators carry the same
   names and a flat extractor would join them by name.
2. *Magic*, the PDK's extraction of that one cell (node C to substrate and
   coupling C), parsed from the raw `.ext`. Flat, so no hierarchical
   capacitance bookkeeping; 1 s.
3. *Pairing.* Magic's devices (parallel fingers merged) are compared with
   the LVS reference `build/wsa_analog_top_lvs.spice` by KLayout's netlist
   comparer, the 42 labelled nets tied by name: 847 = 847 device groups,
   451 = 451 nets, 0 unpaired, 0 ambiguous. Every block-internal net gets
   the reference's name from that pairing, every device the reference
   device's name. midref's divider is two resistors in the reference and
   2 x 4 strips in series in the layout: the six inner nets are named
   `midref_rt_s1..3`, `midref_rb_s1..3`.
4. *Netlist*, tables, probe maps, checks.
5. *Smoke test*: the macro bench (`tb_analog_top.spice`) for 1 us from the
   cold supply, on the schematic, the extracted netlist and the RC variant.
6. *Cross-check* (`kpex` step): kpex's KLayout LVS on the flat view against
   the unit list of step 3 (uncombined: 2396 = 2396, match), kpex 2.5D,
   the Metal4 / Metal5 plate overlap inside the MIMs taken out (266 fF).

**`build/analog_top_pex.spice`**, `.subckt analog_top vin ramp_rst cnt_clk
acq q0 q1 q2 q3 avdd avss dvdd dvss`, 219 kB, drops into the bench in place
of `analog_top.spice`.

| | In the netlist |
| --- | --- |
| Devices | all 2396 drawn units, dummies included, in 1028 lines: 720 MOS lines (2088 fingers; one line = the reference device's own W, nf and m, as the schematic bins it; drawn AD / AS / PD / PS), 133 resistor strips (7 `ppolyf_u`, 126 `ppolyf_u_3k`), 175 MIM units (`cap_mim_2f0_m4m5_noshield`). Census = LVS reference: nfet 1579.70 um, pfet 1775.12 um of W, 175 MIMs 7610.84 um2, resistor length 75.11 + 2482.45 um |
| Standard cells | flat, as their 1044 transistors with their internal nets and parasitics (`dig_*`, `ic_*`). Magic extracted them cleanly and they pair one to one with the reference; no library SPICE is needed. Models are the plain `nfet_03v3` / `pfet_03v3` (the PDK's ngspice decks have no DNWELL variant) |
| Capacitors | 2639: every extracted net pair, 3453.8 fF in all (1953.4 fF to avss, 1500.4 fF between nets; was 3222.7 = 1913.3 + 1309.4: the doubled cuts and their landings inside the blocks), top wiring and block-internal alike |
| Pruning | a coupling below 20 aF becomes one capacitor of that value from each net to avss (1 aF for vramp, vref, vin, vrlo, vmid, bot / top / dout / s0 / s1 / s2 of each cell): 1816 pairs, 6.63 fF of coupling moved, every net's total kept |
| Planned pin stubs | left out. Their 10.4 fF to neighbours (1.1 to 2.0 fF each) is counted to avss at the neighbour |
| Ammeters | the schematic's eight 0 V sources `VMBG VMREF VMVRLO VMRAMP VMC0..3`. The layout has one avdd net; the 227 avdd terminals of each block's devices sit on the schematic's branch node (`avdd_bg`, `avdd_c0`, ...), by the block prefix of the device name |
| Not in it | wiring resistance; substrate resistance; n-well / DNWELL junctions (the schematic has none either); capacitance of the resistor bodies (Magic reports none; the PDK model carries its own) |

Names: the reference's, lower case, `.` written `_` (`cmp0_outa`,
`dig_xg0_a1`, `ic_ct`). Per cell k: `bot_k`, `top_k` (= `sw<k>.top`),
`dout_k`, `s0_k`, `s1_k`, `s2_k`, `sw<k>_s0b`, `sw<k>_s1b`; `vramp`, `vref`,
`vrlo`, `vmid` (= `midref.vin`), `pbias0..3`, `pbias_r`, `ivref`, `ivrlo`,
`q0..3`. `build/analog_top_pex_probes.csv` maps the 70 vectors of
`tb_measure.inc`; `build/probes_analog_top_pex.tsv` is the same in the
post-layout bench's form (65 rows, none `-`), copied to
`mixed_signal/Analog_top/pex/probes_analog_top_pex.tsv`. That bench's
generator `gen_tb.py` accepts both netlists with it.

Every bench measure can be taken. The eight ammeter currents are device
currents only: displacement current of the capacitors on avdd is in
`i(vavdd)` but in no branch. At 1 us the branches read as the schematic's to
0.2 % and add up to the pin current (327.56 / 327.55 uA). bias_gen's output
devices are `xbias_oc0..3`, `xbias_or`, `xbias_ov_0`, `xbias_ol`, `xbias_mn1`.

**Critical nets** (Magic, fF; `data/pex_caps.csv` has every pair,
`data/pex_summary.json` the tables).

| Net | Total C | Was | Largest partners | kpex / Magic |
| --- | --- | --- | --- | --- |
| `bot_k` | 12.468 x 3 / 12.464, spread 0.03 % | 11.52, 0.04 % | avdd 3.23, avss 2.77, vref 1.91, `top_k` 1.37 | 0.72 |
| `top_k` | 4.625 / 4.623 x 3, 0.03 % | 4.45, 0.10 % | `bot_k` 1.37, avss 1.21 to 1.36, `s2_k` 0.55 | 1.12 to 1.13 |
| `dout_k` | 4.646 x 3 / 4.650, 0.07 % | 4.41, 0.23 % | avss 2.50 (cell 3: 2.70), avdd 0.52, `cmp<k>_outc` 0.30 | 0.97 to 0.99 |
| `s0_k` | 10.164 / 10.210 x 3, 0.45 % | 9.68 to 9.72, 0.38 % | `s1_k` 3.21, avss 2.83 to 2.92, dvdd 1.53 | 0.93 to 0.95 |
| `s1_k` | 13.28 to 13.32, 0.28 % | 12.57 to 12.59, 0.11 % | `s0_k` 3.21, avss 3.0, `s2_k` 2.54 | 0.89 |
| `s2_k` | 10.61 to 10.62, 0.07 % | 10.21 to 10.22, 0.05 % | avss 3.29, `s1_k` 2.54, dvdd 1.22 | 0.88 |
| `vref` | 148.10 | 135.65 | avss 56.3, avdd 31.8, `midref_p` 9.6 | 0.88 |
| `vramp` | 128.04 | 125.57 | avss 106.0, vref 7.25, vin 4.07 | 1.08 |
| `vin` | 54.46 | 53.25 | avss 34.4, avdd 8.5, vramp 4.07 | 1.03 |
| `vrlo` | 40.85 | 38.23 | avss 26.2, avdd 5.6 | 0.90 |
| `vmid` | 34.84 | 25.13 | avss 13.9, avdd 6.3, `midref_n` 6.0 | 0.66 |
| `pbias0..3` | 42.60 / 40.61 / 35.73 / 36.12 (wires differ) | 41.06 / 39.06 / 34.22 / 34.56 | avss, the neighbouring pbias 6.9 to 10.1 | 0.92 to 0.94 |
| `pbias_r`, `ivref`, `ivrlo` | 39.20, 55.42, 38.76 | 37.81, 51.92, 37.57 | avss, avdd, `bias_pb` | 0.91 (`pbias_r`) |
| `ramp_rst` | 17.63 | 17.42 | avss 16.4 | 0.99 |
| `cnt_clk` | 67.18 | 60.94 | dvss 20.7, dvdd 17.2, avss 10.4 | 0.98 |

The top wiring of the analog nets is the same as before; what moved is in
the blocks: `vref` +12.4 fF (`midref.out` 37.0 -> 43.9 fF, and the pins of
the cells), `vmid` +9.7 fF (inside `midref`), `bot_k` +0.94 fF (inside
`comparator_sk` and `atop_sw`), `cnt_clk` +6.2 fF (the island, and the two
new digital rails above it).

| Coupling | Magic | Was | kpex |
| --- | --- | --- | --- |
| `bot_k` to `s2_k` / `s1_k` / `s0_k` | 128.6 / 12.3 / 9.5 aF, the same in the four cells | 128 / 11.4 / 8.9 | `s2_k` 33.3 aF |
| `bot_k` to `sw<k>_s0b`, `s1b`, `s2b` | 0.4, 0.4, 0.2 aF | 0.4, 0.4, 0.1 | |
| `bot_k` to `dout_k` | 0 | 0 | |
| `bot_k` to vramp | 2.1 aF | 1.6 | |
| `bot_k` to vin | 1.6 aF (cell 0: 13.1 aF) | 1.4 (12.9) | |
| `bot_k` to vref / `top_k` (wiring, beside the MIM) | 1913 to 1922 / 1374 aF | 1873 to 1882 / 1375 | 1515 / 1482 aF |
| vramp to `ramp_rst` / `cnt_clk` | 58 aF / 0 | 57 / 0 | 48 aF |
| vramp to vref / vin | 7.25 / 4.07 fF | 7.15 / 3.96 | 7.07 / 4.01 fF |
| vin to vref | 1.94 fF | 1.94 | 2.02 fF |
| vref / vin / vramp to all 255 digital nets | 0.70 / 2.15 / 0.10 fF (vin: dvdd 0.90, `s0_0` 0.38, dvss 0.28; vref: `s2_k` 0.17 each) | 0.41 / 1.68 / 0.08 | |
| avdd to dvdd / dvss; avss to dvdd / dvss | 2.9 / 9.3 fF; 181.8 / 48.3 fF | 2.9 / 9.0; 181.9 / 45.5 | |

**Macro against the blocks' own extractions** (Magic totals of each block's
`data/pex_summary.json`). Block-internal nets come out as in the block; the
difference on a top-level net is its top wire.

| Net | Macro fF | Blocks fF | Difference | Top wire |
| --- | --- | --- | --- | --- |
| `vramp` | 128.04 | 67.43 (`ramp_simple.vramp` 62.20 + `ic_source.iout` 5.23) | +60.60 | 420 um, 0.14 fF/um; the four `atop_sw` pins are in the difference |
| `vref` | 148.09 | 43.86 (`midref.out`) | +104.23 | 317 um of 3 um track, 0.33 fF/um; four S2 and four `inn` are in the difference |
| `vmid` | 34.84 | 34.71 (`midref.vin`) | +0.12 | none |
| `vrlo` | 40.85 | 35.52 (`vrlo_ref` 34.32 + `ramp_simple` 1.20) | +5.33 | 50 um |
| `ramp_rst` | 17.63 | 0.70 | +16.93 | 120 um with avss on both sides |
| `pbias_r` | 39.20 | 15.78 (`ic_source.ibias`) | +23.42 | 161 um; `bias_gen_s` has no extraction of its own |
| `ivref`, `ivrlo` | 55.42, 38.76 | 4.64, 2.83 | +50.8, +35.9 | 140, 216 um, and the `bias_gen_s` end |
| `cnt_clk` | 67.18 | 4.52 (`ic_source.clk`) | +62.65 | 237 um, and the island's clock tree |
| `ic_ct`, `ic_a`, `ic_vg`, `ic_nb`, `ic_vref` | 1.83, 36.55, 101.56, 85.50, 36.94 | 1.81, 36.54, 101.29, 85.25, 36.94 | 0.00 to +0.27 | none |
| `midref_p`, `_n`, `_a`, `_b` | 22.01, 17.47, 18.88, 14.34 | 21.99, 17.45, 18.84, 14.33 | +0.01 to +0.04 | none |
| `cmp<k>_outa`, `outb`, `outc` | 8.21, 4.61, 4.76 (four alike; was 7.20, 3.97, 4.27) | 6.28, 3.56, 3.05 | +1.9, +1.1, +1.7 | none; the block figures are kpex 2.5D of the single-cut cell as this flow reads them from `misc/REPORT_SK.md`, not Magic and not the cut-redundant cell |

**RC variant `build/analog_top_pex_rc.spice`: estimated, not extracted.**
Magic `extresist` (tolerance 10, the blocks' recipe) splits the four supply
nets and one net of `bias_gen_s` (`bias_pb`; on the first macro also
`bias_nb`, `bias_ns`) and
none of vref, vramp, vin, `bot_k`, `dout_k`: it gives no resistance for the
nets asked for. The variant is the C netlist plus 26 lumped resistors from
`data/matching.csv` (sheet resistance of the drawn top wires, vias not
counted): vref to S2 and to `inn` of each cell (1.2 to 3.7 ohm), vramp from
`ramp_simple` (9.1 ohm) and from `ic_source` (12.4 ohm) to the trunk centre
and from there to each cell (5.0 / 6.9 ohm), vin pin to each cell (5.3 to
10.9 ohm), avdd to each block (0.9 to 4.6 ohm, cells 1 and 2 interpolated).
All capacitance stays on the net's main node. Not split: avss, `bot_k`
(1.1 ohm), `dout_k` (2.0 ohm), the switch controls (3.6 to 5.8 ohm), the
bias lines (22 to 39 ohm, DC currents). Checked only by the smoke test:
same 1 us, node voltages within 0.1 mV of the C netlist. Same node names,
same probe map.

**Smoke test.** 1 us of the macro bench from the cold supply, 27 measures
each on schematic, extracted and RC netlists, no ngspice error. At 1 us:
vref 1.6457 V and vmid 1.650 V on all three, AVDD 327.7 uA schematic /
327.5 uA extracted, DVDD 18.4 / 27.4 uA (the extracted clock and control
nets), vramp 0.3816 / 0.3785 V and vrlo 0.3783 / 0.3753 V (still starting
up). 35 s schematic, 46 s extracted. This is a parse and convergence check,
not a functional result.

**Doubtful or missing.**

- kpex and Magic differ by more than 20 % on `bot_k` (8.98 against
  12.47 fF), `vmid` (0.66, as in midref's own extraction) and on the
  `bot_k` to `s2_k` coupling (33.3 against 128.6 aF, a factor 4). Neither is
  calibrated against a field solver here. The netlist carries Magic's
  values, the larger ones for the sampling node.
- No wiring resistance is extracted; the RC variant is an estimate.
- The 2 ohm-class supply and substrate network, well junctions and the
  DNWELL diode of the island are not modelled.
- The seven planned stubs are left out, so nothing in the netlist stands
  for test access or decoupling.
- Device order differs from the schematic's, so a same-seed Monte Carlo
  comparison with the schematic is not meaningful.
- The functional post-layout simulation has not been run here.

## Files

| File | |
| --- | --- |
| `extract.py`, `run_extract.sh`, `check-analog-top-extract.awk` | the extraction, its container steps (`all flat magic emit smoke kpex rc`), its gates |
| `build/analog_top_pex.spice`, `build/analog_top_pex_rc.spice` | extracted netlist (C), and the same with estimated wire resistors |
| `build/analog_top_pex_probes.csv`, `build/probes_analog_top_pex.tsv` | bench vector to extracted vector |
| `build/extract.txt`, `data/pex_caps.csv`, `data/pex_caps_kpex.csv`, `data/pex_summary.json` | result lines; every net pair (Magic, kpex); tables |
| `analog_top_layout.py` | the generator: placement, wires, pins, connectivity, renders, DRC / antenna / density, controls |
| `make_lvs_ref.py` | LVS reference from the schematic + the block references, with its checks |
| `lvs.py` | KLayout LVS and what it found (shorts, opens, names, unmatched objects) |
| `run_layout.sh` | steps `build`, `drc`, `lvs`, `controls`, `all`, `probe`, `py` in the container |
| `check-analog-top-layout.awk` | the gates |
| `probe.py` | bbox, layer extents, pin labels and pin shapes of a GDS |
| `build/gds/wsa_analog_top.gds` | the macro (chip flow input) |
| `build/gds/wsa_analog_top_labelled.gds` | the same with the net labels in the top cell (LVS, extraction) |
| `build/wsa_analog_top_lvs.spice` | the LVS reference |
| `build/wsa_analog_top.pins.csv`, `data/floorplan.json` | pin contract, block and pin coordinates |
| `data/connectivity.csv`, `data/matching.csv` | per-net and per-path tables |

## Open

- Post-layout simulation of the macro: not run (the extracted netlist and
  its probe map are there, see Extraction). Wiring resistance not extracted.
  The sampling node `bot_k` carries 0.94 fF more than on the first macro
  (12.47 against 11.52 fF beside the 54.52 fF hold capacitor) and `vref`
  12.4 fF more; their effect on the codes is not simulated.
- Physical-robustness audit: passes (`AUDIT.md`); 154 single source / drain
  contacts on fingers of 0.22 to 0.5 um stay as recorded exceptions, one of
  them on the node of `ic_source`'s unit capacitor.
- Test access (`ext_ramp`, `amon`, `cmp_out`, `ramp_sel`, `amon_sel0/1`,
  `cmp_sa_en`) and decoupling: not designed; the pins are stubs.
- Chip re-integration (`chip_integration/merged_analog`): not re-run with
  this macro. It will see the same outline, names and north / west pins, the
  south pins at new x, and Metal5 inside the macro (rails, `ramp_rst`).
- The macro's abstract carries no antenna gate data for `ramp_rst`,
  `cnt_clk`, `acq`; the chip-level antenna check has to see the GDS.
- Resistances above are sheet-value estimates; the vref arms and the vin
  drops are not equal by construction.
- `vin` is kept from the switch controls by distance and by the avss tracks
  in the channel, not by a closed shield.
- Signal wires of 0.44 um (Metal2 drops) are 1.6 x the 0.28 um minimum, not 2 x.
