# chip_integration — digital-on-top chip assembly

This folder builds the full chip as one flow: the wafer.space GF180MCU
**1x0p5** pad ring (die 3.932 x 2.531 mm), with the hardened **digital
top** and the **analog top** placed inside as hard macros. It follows the
digital-on-top flow of the CPAD talk figure
([`flow/fig11_digital_on_top.svg`](flow/fig11_digital_on_top.svg)):

![digital-on-top flow](flow/fig11_digital_on_top.png)

The step-by-step results are in **[REPORT.md](REPORT.md)**: every picture
the flow draws, which script made it, and the sign-off numbers.

## Quick start

From the repository root, on the host with Docker. Every EDA tool runs in
the pinned IIC-OSIC-TOOLS container; nothing is installed on the host.

```sh
make pdk                                  # once: the 3.3 V libraries (as_sc, ocd_io)
chip_integration/scripts/run.sh           # everything: macros, chip, renders (~35 min)
```

`run.sh` prints one PASS / FAIL line per criterion and exits non-zero on
any FAIL. It writes its result lines to `final/results-<stage>.txt` and
refreshes `renders/` and `final/`. To run one stage at a time:

```sh
chip_integration/scripts/run.sh macros    # step 3: analog GDS -> hard macro, macro DRC (~3 min)
chip_integration/scripts/run.sh chip      # steps 4-6: LibreLane Chip flow + sign-off (~30 min)
chip_integration/scripts/run.sh renders   # redraw every step picture from the last run (~3 min)
chip_integration/scripts/run.sh collect   # re-read the last run's figures
```

The folder needs only `scripts/eda-common.sh` from the rest of the
repository (the container image, the Docker CLI, the library path).
Optionally, to get a `runs/<target>/<stamp>/metrics.json` record from
`scripts/sim.sh`, add a make target that calls `chip_integration/scripts/run.sh $(STAGE)`.

To refresh the input copies, for example after a new digital layout or a
real analog GDS:

```sh
chip_integration/scripts/fetch_inputs.sh                       # re-copy all three inputs
ANALOG_GDS=x.gds ANALOG_PINS=x.pins.csv chip_integration/scripts/fetch_inputs.sh
```

## What is where

```text
chip_integration/
├── flow/          the flow figure (copied from mixed_signal/cpad_talk/fig_updt)
├── inputs/        the three inputs, copied, with MANIFEST.sha256 (inputs/README.md)
│   ├── digital/     asic_digital_top: GDS, LEF, gate netlist, SDC
│   ├── analog/      wsa_analog_top: GDS + pin contract (the wired analog macro)
│   └── template/    wafer.space template @ 0de7e394: slot, config, PDN, ID cells (ip/)
├── src/           chip_top.sv (pad ring), chip_core.sv (pad map + glue), black box of the digital top
├── librelane/     the LibreLane Chip-flow configuration and its Tcl hooks
├── scripts/       every script of the flow (table below)
├── renders/       one SVG + PNG per step (REPORT.md shows them)
├── final/         the last run's metrics.csv / metrics.json and result lines
└── work/, librelane/runs/   build output, git-ignored
```

| Script | Runs where | Role |
| --- | --- | --- |
| `scripts/fetch_inputs.sh` | host | copies the digital views, the analog GDS and the template files into `inputs/` and writes the manifest |
| `scripts/run.sh` | host | entry point: checks the manifest, runs `build.sh` in the container, judges the result |
| `scripts/container.sh` | host | starts the pinned container with this folder as the working directory |
| `scripts/build.sh` | container | the stages: `macros`, `chip`, `collect`, `renders` |
| `scripts/macros.py` | container (KLayout Python, OpenSTA) | **step 3**: analog GDS → LEF / liberty / Verilog / SPICE black box; digital liberty models; LEF pictures |
| `scripts/digital_timing_model.tcl` | container (OpenSTA) | liberty timing model of the digital top per corner |
| `scripts/macro_check.py` | container (KLayout, Magic) | KLayout `gf180mcu.drc` on the analog GDS; the Magic bbox LibreLane needs |
| `librelane/config.yaml`, `slot_1x0p5.yaml`, `macros.yaml` | container (LibreLane) | **steps 1, 4**: the Chip flow: pad ring, macros, PDN, placement, CTS, routing, fill, sign-off |
| `librelane/pad_cfg.tcl` | inside OpenROAD.PadRing | **step 1**: places the pad ring, adds the AVDD rail-break cells |
| `librelane/pdn_cfg.tcl` | inside OpenROAD.GeneratePDN | **step 4**: power grid, and the hook for the two drawn-wire scripts |
| `librelane/analog_routes.tcl` | inside OpenROAD.GeneratePDN, before pdngen | **step 5**: draws the four analog pad → macro wires |
| `librelane/power_routes.tcl` | inside OpenROAD.GeneratePDN, after pdngen | **step 5**: draws the AVDD / AVSS / DVDD / DVSS straps of the analog macro |
| `scripts/drc_summary.py`, `lvs_summary.py`, `flow-errors.awk`, `step-errors.awk` | container / host | **step 6**: turn DRC, XOR, LVS reports and failures into short lines |
| `scripts/check-chip.awk` | host | acceptance: one PASS / FAIL line per criterion |
| `scripts/render_steps.py` | container (`openroad -python`) | the step pictures, from each step's own OpenROAD database |
| `scripts/render_gds.py` | container (KLayout Python) | GDS pictures of the inputs and of the final chip |
| `scripts/lef_probe.py` | anywhere | size / pins / obstructions of a LEF macro, without reading the LEF |

## Relation to `mixed_signal/top_placement`

`mixed_signal/top_placement` builds the same chip inside the analog tree
and draws its own analog macro. This folder is the stand-alone version.
It reads copied inputs only. It derives the analog macro's LEF from the
analog **GDS**, which is the figure's `macros.py` box, rather than from
the generator: the LEF made from the GDS is byte-identical to the
generator's LEF (REPORT.md). It also draws a picture of every step. The
LibreLane configuration and the Tcl hooks started as copies of
`top_placement`'s, with paths moved to `inputs/`.

## The 19 macro pins at chip level

| Macro pin | Side, layer | Connects to | How |
| --- | --- | --- | --- |
| `vin` | west, Metal3 | pad `analog[3]` (VIN, `asig_5p0`) | drawn wire, straight |
| `ext_ramp` | west, Metal3 | pad `analog[2]` (EXT_RAMP, `bi_a` ANA) | drawn wire; **stub in the macro** |
| `amon` | west, Metal3 | pad `analog[1]` (AMON, `bi_a` ANA) | drawn wire; **stub in the macro** |
| `cmp_out` | west, Metal3 | pad `analog[0]` (CMP_OUT, `bi_a` ANA) | drawn wire; **stub in the macro** |
| `acq` | south, Metal2 | digital top `acq` (also out on `bidir[8]`) | routed |
| `ramp_rst` | south, Metal2 | digital top `ramp_rst` (also out on `bidir[10]`) | routed |
| `cnt_clk` | south, Metal2 | digital top `cnt_clk` | routed |
| `q0`..`q3` | south, Metal2 | digital top `q[0..3]` through the `test_mode` mux (`test_mode ? ext_q : q`); the mux output also on `bidir[11..14]` | routed |
| `ramp_sel` | south, Metal2 | pad `bidir[23]` (input) | routed; **stub in the macro** |
| `amon_sel0`, `amon_sel1` | south, Metal2 | pads `bidir[24]`, `bidir[25]` (inputs) | routed; **stub in the macro** |
| `cmp_sa_en` | south, Metal2 | pad `bidir[26]` (input) | routed; **stub in the macro** |
| `dvdd` | north, Metal4 | core `VDD` grid | drawn strap to the VDD Metal5 strap at y 1582.11 |
| `dvss` | north, Metal4 | core `VSS` grid | drawn strap to the VSS Metal5 strap at y 1513.11 |
| `avdd` | north, Metal4 | `AVDD`: `avdd_pad` (template `bidir[45]`), own net, `brk5` on both sides of the pad | drawn strap, never on the core grid |
| `avss` | north, Metal4 | `VSS`: own strap from `avss_pad` (template `bidir[44]`) | drawn strap; ground is common with the core |

No macro pin is left open at chip level. Seven of them (`ext_ramp`,
`amon`, `cmp_out`, `ramp_sel`, `amon_sel0`, `amon_sel1`, `cmp_sa_en`) are
test-access pins with no circuit behind them: inside the macro each is
7.6 um of metal connected to nothing, so three analog pads and four
input pads reach the macro and end there. `mixed_signal/Analog_top/PIN_LIST.md` §4 lists the
test access as proposed and under partly different names (`ATEST`,
`CMP_SA_OUT`, `BIAS_EN`); the chip follows the macro's contract
(`cmp_out`, `cmp_sa_en`), and the pad map has to be settled with the test
access design.

## Result (2026-12-23, wired analog macro + main's digital top)

Record: `runs/chip-integration/20261223T024239Z` (18 / 18, one run of all stages, clean checkout).
PDK `792ef670`, template `0de7e394` (`main` pins `d99f6e1b` in `config/wafer_space_run3.mk`; this chip was not rebuilt on it).

| Item | Result |
| --- | --- |
| Analog macro | `wsa_analog_top.gds` of `mixed_signal/analog_layout/Analog_top` (`runs/analog-top-layout/20261217T175304Z`: DRC 0, antenna 0, LVS match), 19 of 19 pins |
| Digital macro | `digital/asic_digital_top/physical/final_views`, 239.44 x 257.36 um |
| Chip | route DRC 0, KLayout `gf180mcu.drc` 0, XOR 0, antenna 0, density after fill 0, disconnected pins 0 |
| Reported, not gates | Netgen LVS 0 errors **with both macros as black boxes**; setup / hold violations 0, worst slack +6.20 / +0.566 ns |
| Limit reports, all at the pads | 100 capacitance (the 0.2 pF limit of inner wires applied to pads), 14 slew (1.18 ns against 1.0 ns, ss corner), 3 fan-out |

REPORT.md describes the steps on the earlier place-holder build of 2026-11-02.

## Limits

- **Chip LVS does not look inside the analog macro.** Both macros are
  black boxes: the chip LVS proves pads, glue and the two macros' pins
  are connected as `chip_core.sv` says; the macro's contents are proved
  by its own KLayout LVS (`analog-top-layout`). A chip LVS with the
  macro's devices would need the macro's reference netlist in the chip's
  LVS netlist and an extraction of its devices by the chip's extractor
  (Magic + Netgen here, against the KLayout deck the macro was signed
  off with: MIMs, poly resistors and finger combining have to match in a
  second tool), or a flat KLayout LVS of the whole chip. Neither is
  built.
- **Seven test-access pins end on stubs** (table above); test access,
  the CDM stage and decoupling are not designed.
- No post-layout simulation of the chip-level wires (the VIN pad wire,
  the AVDD strap) was run; chip timing has no arcs through the analog
  macro (its liberty has pin directions and a load only), so `cnt_clk`,
  `acq`, `ramp_rst` and `q0..3` are not timed at the macro.
- The dvdd strap reaches the second VDD Metal5 strap above the macro
  (y 1582.11); the first one is cut by the macro.
- The controller releases the ramp 10 clocks after `acq` falls (the macro needs >= 10);
  the controller with the macro's real crossing times is not simulated.
  The provider precheck is open.
- no CDM secondary protection; the brk5 rail-break cells have not been
  seen by the provider precheck.
