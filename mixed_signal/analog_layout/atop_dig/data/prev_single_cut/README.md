# `atop_dig` — the analog macro's standard-cell island

The sampling sequencer `sample_seq` (4 x `dfxtp_2` + 4 x `seq_clkgen`) and the
four cell latches (4 x `dfxtn_2`, the `latch` of every `atop_cell`), 132
frozen `gf180mcu_as_sc_mcu7t3v3` cells in one DNWELL island with a closed
`avss` P+ guard ring. Source of the netlist:
`mixed_signal/Analog_top/analog_top.spice` (subcircuits `sample_seq`,
`seq_clkgen`, `seq_dly`, `latch`). Nothing is synthesised, resized or buffered.

```sh
mixed_signal/analog_layout/atop_dig/run_layout.sh     # ~4 min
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

## Not done here

- No timing run and no extraction: the S2 -> S0 -> S1 gaps after layout
  (ADR 0031) are not verified by this flow.
- Antenna: OpenROAD's check on the group is clean; `d_k`, `clk` and `acq` are
  gate inputs that get their wire in the macro.
- In the schematic the latch sits inside `atop_cell`; here it is in this
  island. The macro's LVS reference has to take the latch out of the cell.
