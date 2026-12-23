# `atop_dig` — the analog macro's standard-cell island

The sampling sequencer `sample_seq` (4 x `dfxtp_2` + 4 x `seq_clkgen`) and the
four cell latches (4 x `dfxtn_2`, the `latch` of every `atop_cell`), 132
frozen `gf180mcu_as_sc_mcu7t3v3` cells in one DNWELL island with a closed
`avss` P+ guard ring. Source of the netlist:
`mixed_signal/Analog_top/analog_top.spice` (subcircuits `sample_seq`,
`seq_clkgen`, `seq_dly`, `latch`). Nothing is synthesised, resized or buffered.

```sh
mixed_signal/analog_layout/atop_dig/run_layout.sh     # ~15 min (./scripts/sim.sh atop-dig-layout)
```

Result: `build/layout-signoff.txt` (scalars), `build/gds/atop_dig.gds` (flat),
`build/atop_dig_lvs.spice` (flat LVS reference), `build/pins.json`,
`assets/atop_dig.png`, `assets/atop_dig_nowell.png`.

![atop_dig](assets/atop_dig_nowell.png)

## How it is built

| Step | Script | What |
| --- | --- | --- |
| netlist | `gen_netlist.py` | flattens the SPICE, proves the four groups (flop `XF<k>` + `XG<k>` + latch `XC<k>.XFF`) are one circuit under renaming, writes the structural Verilog of one group and the flat transistor-level LVS reference |
| placement, pins | `gen_pnr.py` | every cell at a fixed site (`ROWS`), pins on tracks, LibreLane `config.yaml` |
| route | `harden.sh` | LibreLane 3.1 (OpenROAD) on the group `atop_dig_grp`: elaborate, floorplan, tap cells, manual placement, legality check, PDN, global + detailed route, fill cells, stream-out. No mapping, resizer, CTS, buffer or diode step is in the step list |
| check | `collect.py` | cells moved by the flow (must be 0), tap columns, cell count per type, routed length per net |
| second cuts | `redundant_vias.py` | a second cut on the router's single-cut vias of the group (see "Via redundancy"); the router's cell is kept as `build/gds/atop_dig_grp_routed.gds`, `build/gds/atop_dig_grp.gds` is the cell placed four times |
| island | `wrap.py` | four instances of the routed group at 41.0 um, rail bridges, `t<k>` chain, `clk` trunk, `acq`, pin extensions, DNWELL, guard ring, labels |
| signoff | `../signoff.py drc`, `lvs_check.py` | PDK `gf180mcu.drc` (`all,-density`; density recorded), PDK `run_lvs.py --combine`, negative control (`s0_0` <-> `s1_0`) |

Why one group routed once and placed four times: the four channels then have
the same cells at the same places and the same wires (the XOR of each group's
Metal1..Metal4 against group 0 is 0 um2), which a router run over all four
would not give. The top level needs no router: the groups chain by abutment.

LibreLane run directories are under `work/` (git-ignored).

## Interface

Size 175.92 x 28.28 um. Group k's die origin is at (6.30 + 41.0 k, 6.30).
Exact coordinates: `build/pins.json` and the `atop_dig_pin` lines.

| Pins | Edge | Layer | x in group k (+ 41.0 k) |
| --- | --- | --- | --- |
| `s2_k`, `s0_k`, `s1_k`, `d_k` | north | Metal2 wire with a 0.6 x 1.2 um Metal2 + Via2 + Metal3 landing | 9.94, 14.98, 21.14, 30.66 |
| `dvdd`, `dvss` | north | Metal4, 1.6 um wide, one pair per group | 23.40, 26.70 |
| `acq` | south | Metal2 | 4.50 (once) |
| `clk` | south | Metal2 | 28.98 (once) |
| `q_k` | south | Metal2 | 40.18 |
| `avss` | ring | Metal1 (COMP + P+ ring, 0.40 um, 0.25 um inside the boundary) | all four sides |

The library's Metal3 is horizontal (Metal2 and Metal4 vertical), so the north
pins arrive in Metal2; the Metal3 landing is there for a Metal3 connection.

- `dvdd` / `dvss` are labelled on group 0's straps only; the other three pairs
  are the same nets (the Metal1 rails are bridged between the groups, LVS
  checks it) and should be strapped too.
- Metal5 is not used. Metal4 carries only the eight supply straps. Metal2 and
  Metal3 are used over the rows and for the pin wires in the margins; Metal1
  is the ring.
- Keep-outs for the integrator are measured from the DNWELL edge, 3.25 um
  inside the boundary on every side: the rules `ic_source` met for its island
  (NW.3 n-well to DNWELL, DF.18 / DF.19_LV COMP to DNWELL, DN.* DNWELL to
  DNWELL) apply to whatever is placed next to this cell and are checked only
  by the macro's DRC. The guard ring is the cell's outer 0.65 um; abut or
  overlap it with `avss` P+ only.
- The n-wells and the DNWELL are on `dvdd`, the cells' p-well (LVPWELL) on
  `dvss`; the substrate outside is `avss`.

## Via redundancy

Run `runs/atop-dig-layout/20261217T063931Z` (12/12): no router via and no
wrapper via with one cut (gated at 0). DRC `all,-density` 0; the deck's 24
`ANT.*` antenna rules of that run's report 0; LVS match 464 devices; control
rejected; groups identical (XOR 0); pins / outline / DNWELL identical to the
single-cut layout (`data/prev_single_cut/`: the scripts and `pins.json`
before this change); 0 cells off the scripted placement; 0 um2 of router
metal removed.

**Wrapper (`wrap.py`).** `via2()` draws two cuts at 0.52 um pitch under one
0.90 x 0.38 um Metal2 + Metal3 pad: the four `clk` taps of the Metal3 trunk
and `acq`. The 16 north landings had two cuts already. Supplies: every Metal1
rail reaches its Metal4 strap through a 3-cut Via1 / Via2 / Via3 stack (PDN
step), the guard ring has 858 contacts. No wrapper connection has one cut.

**Router vias (`redundant_vias.py`, in the group cell, so four times the same
polygons).** OpenROAD's `detailed_route` (26Q3) has no redundant-via option
and LibreLane 3.1's `OpenROAD.DetailedRouting` exposes none; the tech LEF
defines `Via1_2CUT_H/V`, `Via2_2CUT_H/V` but not as `DEFAULT`, so the router
does not use them. Tested (`ATOP_DIG_TWO_CUT_LEF=1`): with a private copy of
the tech LEF in `work/pnr` that marks the four Via1 / Via2 2CUT definitions
`DEFAULT` next to the single ones, the router drew the same 71 + 28
single-cut vias and no two-cut one. Its pin-access options
(`-via_in_pin_bottom_layer`, `-via_in_pin_top_layer`, `-via_access_layer`)
choose layers, not the place of the access via, and LibreLane's `drt.tcl`
passes none of them: not run. So the second cut is added after routing, in
KLayout, cut + metal only, nothing of the router's moved or removed (proved
by a before / after boolean of every layer). Per single-cut connection, in
this order:

1. second cut at 0.52 um E / W / N / S with the LEF 2CUT enclosures;
2. second cut anywhere within 0.8 um (0.01 um grid), metal as an enclosure
   rectangle or an L back to the first cut;
3. the same within 1.6 um;
4. second cut anywhere on the pin within 1.6 um and a minimum-width Metal2
   wire routed to it (fewest bends).

A candidate is taken only if it touches no other net, keeps Mn.2a / Mn.1 /
V.2a locally and is joined to the first cut by full-width metal; the least
added metal wins. Vias that fail go first in a second attempt. The PDK DRC
of the island is the judge. The pass takes about 10 min of the run.

| Per group (x 4 on the island) | single before | doubled | left single | added M1 / M2 / M3, um2 |
| --- | --- | --- | --- | --- |
| `clk` | 4 | 4 | 0 | 0.30 / 0.37 / 0.17 |
| `s2`, `s0`, `s1` | 7 | 7 | 0 | 0.57 / 0.43 / 0.17 |
| `t`, `tin` | 6 | 6 | 0 | 0.26 / 0.68 / 0.15 |
| `d`, `q` | 4 | 4 | 0 | 0.15 / 0.15 / 0.32 |
| `seq_dly` internal nets | 22 | 22 | 0 | 1.34 / 1.54 / 0.63 |
| other `seq_clkgen` nets (`n1`, `a1`, ...) | 63 | 63 | 0 | 3.47 / 8.88 / 2.15 |
| router total (71 Via1 + 35 Via2) | 106 | 106 | 0 | |
| Via1 inside `dfxtp_2` / `dfxtn_2` (library) | 8 | 8 | 0 | 0.82 / 0.64 / 0 |

The eight Via1 inside the two flops are the library's. They are doubled too,
on purpose: the second cut and its metal are drawn in the group cell above
the library cell, on that cell's own net only, and the library cell itself is
not edited. The library's contacts are not touched: 692 single-contact
connections on the island.

Island census (`atop_dig_cuts_*`, connections with 1 / 2 / more cuts):
Via1 0 / 316 / 20, Via2 0 / 161 / 20, Via3 0 / 0 / 20; wrapper 0 single.

**What it took to reach 0 (`gen_pnr.py`).** The pass alone left 5 Via1 per
group single (`data/prev_94_of_99/`), all access vias on the 0.57 x 0.535 um
Metal1 input pin of a cell, which holds one cut. Two changes of the group's
inputs closed them; each is followed by a full re-route, which moves other
wires too:

- `OBSTRUCTIONS`: four Metal2 routing obstructions, one track wide and
  0.6 - 1.0 um long, keep the track beside a pin free for the second cut of
  that pin's access via (`Odb.AddRoutingObstructions` before global routing).
- `ROWS`: an inverter's input pin directly east of a `nand2_2` has that
  cell's Metal1 0.49 um away and no room for a second cut in any routing, and
  a nand input pin had none in two of the routings. So `XG_XI2` now sits west
  of `XG_XN1` in row 0, and row 1 has one free site (a fill cell) on each side
  of `XG_XN3` and `XG_XN2`. Outline, rows, tap columns, pins, cell types
  and instances are unchanged; each delay chain's cells stay adjacent and in
  order.

| Cell | row | first site before -> now | moved |
| --- | --- | --- | --- |
| `XG_XI2` (inv_2) | 0 | 30 -> 23 | 7 sites west |
| `XG_XN1` (nand2_2) | 0 | 23 -> 27 | 4 sites east |
| `XG_XN3` (nand2_2) | 1 | 32 -> 33 | 1 site east |
| `XG_XN2` (nand2_2) | 1 | 39 -> 41 | 2 sites east |
| `XG_XL2_XD1..4` (inv_2, the `XL2` delay chain) | 1 | 46, 50, 54, 58 -> 49, 53, 57, 61 | 3 sites east each |

| Routing | router vias | left single per group |
| --- | --- | --- |
| first placement, no obstruction (`data/prev_94_of_99/`) | 99 | 5: `XG_clkinb`, `XG_n2`, `XG_x2`, `XG_XL3_d2`, `XG_k3` |
| 2CUT vias `DEFAULT` in a private tech LEF | 99, all single-cut as before | not run further |
| 3 obstructions (`XG_k3`, `XG_XL3_d2`, `XG_x2`) | 103 | 3: `XG_clkinb`, `XG_n2`, `s1` |
| 4 obstructions (+ `s1`) (`data/prev_96_of_99/`) | 99 | 3: `XG_clkinb`, `XG_n2`, `XG_b1` |
| 5 obstructions (+ `XG_b1`) | 103 | 5: `XG_clkinb`, `XG_n2`, `XG_b1` (another pin), `XG_a1`, `t` |
| 4 obstructions + the placement above - **used** | 106 | 0 |

Routed centre-line length per group (`grp_wire_um_*`, the router's wires
without the second-cut metal), um:

| Net | first placement, 4 obstructions | now |
| --- | --- | --- |
| `s2` / `s0` / `s1` | 10.64 / 4.48 / 11.20 | 10.64 / 4.48 / 11.20 |
| `d` / `q` | 0.84 / 16.80 | 0.84 / 12.32 |
| `clk` | 17.36 | 16.24 |
| `tin` / `t` | 26.32 / 19.04 | 26.88 / 19.04 |
| internal nets, total / longest | 181.86 / 25.62 (`XG_a1`) | 191.38 / 26.18 (`XG_a1`) |

`build/redundant_vias.json` has every via with its result.

The added metal is the same in the four groups and is in the macro's
extraction; no timing was run here.

## Not done here

- No timing run and no extraction: the S2 -> S0 -> S1 gaps after layout
  (ADR 0031) are not verified by this flow.
- Antenna: OpenROAD's check on the group is clean (run on the routed cell,
  before the second cuts), and the PDK deck's `ANT.*` rules are clean on the
  finished island; `d_k`, `clk` and `acq` are
  gate inputs that get their wire in the macro.
- In the schematic the latch sits inside `atop_cell`; here it is in this
  island. The macro's LVS reference has to take the latch out of the cell.
