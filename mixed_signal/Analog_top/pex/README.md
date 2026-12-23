# Analog_top post-layout bench (simulated on Mars)

The functional record of the macro (`../tb_analog_top.spice`, the `func`
phase of `analog-top`: power-up, four samples, one ramp, four codes) with the
DUT netlist as a parameter, simulated on the group machine Mars and reduced
and judged here by the local flow's own `../func_reduce.py` and
`../check-func.awk`.

```sh
./scripts/sim.sh analog-top-pex DUT=schematic                 # the pipeline on today's analog_top.spice
./scripts/sim.sh analog-top-pex DUT=<extracted netlist>       # post-layout (needs probes_<name>.tsv, below)
./scripts/sim.sh analog-top-pex DUT=<...> MODE=fetch          # after a dropped connection: wait, fetch, reduce
./scripts/sim.sh analog-top-pex MODE=decim-check TAG=decim_check PROBES=mixed_signal/Analog_top/pex/probes_schematic.tsv
./scripts/sim.sh analog-top-pex DUT=<...> WHERE=local         # no Mars: ngspice in the pinned container (below)
```

Result: `runs/analog-top-pex/latest/metrics.json` (the measures, the
reducer's scalars, the checker's `PASS:` / `FAIL:` lines, `REPORT:` lines for
the DUT and its sha256, the run on Mars, the data sizes and the comparison
with the local schematic record). Needs the UH VPN.

## What it does

| Step | Where | By |
| --- | --- | --- |
| Deck set from the bench files + the DUT + the probe map | here (host python) | `gen_tb.py` |
| Send one tar (deck, includes, DUT, standard-cell SPICE, `.spiceinit`), start detached | Mars | `run_mars.sh start` -> `mars_job.sh` under `nohup setsid` |
| ngspice, measures to `name = value`, waveforms through `decimate.awk` | Mars | `mars_job.sh` |
| Wait for the `DONE` marker (one ssh call per `POLL` = 60 s), fetch `results.tar` | here | `run_mars.sh fetch` |
| Header back to the bench's names, reducer, checker, comparison | here (container) | `canon.py`, `../func_reduce.py`, `../check-func.awk`, `compare.py` |

The bench is not a copy: `gen_tb.py` reads `../tb_analog_top.spice`,
`../tb_params.inc` and `../tb_measure.inc` every time and changes only the
model path, the four includes (made relative), the case's model sections and
`.temp`, the `.save` line and the probe names. `.options`, `.tran`, stimulus,
timeline and every measure are the local bench's. A change of the local bench
arrives here by itself; a new probe in it stops the generator until the probe
map has a row for it.

Variables: `DUT`, `TOP` (the subckt name in the netlist, default
`analog_top`), `TAG` (names the run, default the netlist's file name),
`PROBES` (default `pex/probes_<TAG>.tsv`), `CASES`, `MODE`
(`all start status fetch reduce clean decim-check`), `POLL`, `MAX_WAIT`,
`WAIT=0` (do not wait in `fetch`), `FORCE=1` (start although a run of this
DUT is still going).

Cases: `corner_temp_vdd`. Default `tt_27_3.3`. Defined but not run by
default: `ss_85_3.0`, `ff_0_3.6` (`CASES=all`, or name them); the corner
convention and the ratiometric grid at another supply are `../pvt_bench.py`'s.
Several cases run in parallel on Mars (one ngspice each, at most 6); every
line then carries its case (`PASS: [ss_85_3.0] ...`, `code0__ss_85_3p0`).

## Without Mars: `WHERE=local`

`WHERE=local` runs the same thing with ngspice in the pinned container
instead of on Mars (no VPN, no ssh). Nothing of the bench changes: the deck
set is `gen_tb.py`'s (model path `/foss/pdks`, the pinned PDK commit bound
there by `scripts/docker-pdk.sh`), the job is the same `mars_job.sh` (named
`.save`, `wrdata` through `decimate.awk` on a FIFO, `.spiceinit` with
`set num_threads=1` in the run directory), and `results.tar` goes through
the same reduce / check / compare. The metrics carry
`REPORT: pex run LOCAL, in the pinned container (not on Mars): ...` and the
run facts as `local_*` (on Mars: `mars_*`).

- One detached container per case, `atop_pex_<TAG>_<case>`, in
  `work/<TAG>/<case>/run/`. It does not depend on the calling shell: if the
  `sim.sh` wrapper is lost, `MODE=fetch WHERE=local` waits for the container
  and reduces; `MODE=reduce` re-judges a finished run (as for Mars).
- `MODE=status WHERE=local` prints one line per case: running / done / dead
  and the simulated time reached (the last `Reference value` of ngspice).
- `MODE=clean WHERE=local` stops this DUT's containers and deletes the run
  directories. `MAX_WAIT` only ends the waiting; it does not stop a container.
- Cases of one call run in parallel. Two calls at the same time need
  different `TAG`s (the tag names the work directory and the call's log).

## Pointing it at an extracted netlist

1. The netlist must be ngspice-ready (devices as the PDK's subcircuits,
   `X... nfet_03v3 ...`; `../../comparator/pex/extract.py` is the precedent
   for turning a kpex netlist into one) and define the macro:
   `.subckt analog_top vin ramp_rst cnt_clk acq q0 q1 q2 q3 avdd avss dvdd dvss`.
   Another top name (`TOP=`) or port order is accepted if the port NAMES are
   these twelve: `gen_tb.py` then adds a wrapper subckt, and the netlist's
   nets are `xdut.xw.<net>` instead of `xdut.<net>`.
   The standard-cell library SPICE is always included (`stdcell.spice`), so
   the netlist may keep the latch and the sequencer as standard-cell calls.
2. Copy `probes_schematic.tsv` to `probes_<name>.tsv` (`<name>` = the
   netlist's file name without extension, or `PROBES=`) and replace the third
   column by that netlist's names. An optional probe the netlist does not
   have gets `-`.
3. `./scripts/sim.sh analog-top-pex DUT=<path>`.

## Probe map

One row per vector of `../tb_measure.inc` that lies inside the macro:
`<vector in the bench>  <must|opt>  <vector in this DUT | ->`.

Must-have (a gate of `check-func.awk` reads it; 48 vectors):

| What | Schematic name (k = 0..3) | Gate |
| --- | --- | --- |
| Floating plate, driven plate | `v(xdut.xc<k>.bot)`, `v(xdut.xc<k>.top)` | sample, plate, armed, rails, codes |
| Comparator output | `v(xdut.xc<k>.dout)` | armed, latch, transfer |
| Switch controls | `v(xdut.s0_<k>)`, `v(xdut.s1_<k>)`, `v(xdut.s2_<k>)` | sequencer |
| Their complements in the cell | `v(xdut.xc<k>.s0b)`, `v(xdut.xc<k>.s1b)` | sequencer (10/90 clearance) |
| The sequencer's four-inverter chain, in and out | `v(xdut.xseq.xg<k>.n1)`, `v(xdut.xseq.xg<k>.a1)` | sequencer (the gap yardstick, ADR 0031) |
| Ramp, reference, divider tap, reset level | `v(xdut.vramp)`, `v(xdut.vref)`, `v(xdut.vmid)`, `v(xdut.vrlo)` | range, references, vrlo, all crossings |
| Comparator bias diodes | `v(xdut.pbias0..3)` | bias |

`q0..q3`, `vin`, `acq`, `cnt_clk`, `ramp_rst`, `avdd`, `dvdd` and the supply
currents `i(vavdd)`, `i(vdvdd)` (total AVDD / DVDD power) are the bench's own
and need no row.

Optional (reported only; `-` removes their measures and gives the reducer a
`nan` column, so the power split and the bias currents read `nan`; 17 vectors):

| What | Schematic name |
| --- | --- |
| Ramp bias diode | `v(xdut.pbias_r)` |
| AVDD per block: the eight 0 V ammeters of `analog_top.sch` | `i(v.xdut.vmbg)`, `vmref`, `vmvrlo`, `vmramp`, `vmc0..3` |
| bias_gen's output devices' drain currents | `@m.xdut.xbg.xoc0..3.m0[id]`, `xor`, `xov`, `xol`, `xmn1` |

An extracted netlist has no ammeters (AVDD is one net) and its devices are
fingers with other names: expect all 16 of the last two rows to be `-`
unless the extraction keeps a per-block supply net. Net names with
characters other than letters, digits, `_ . # $` may be read as operators
inside a measure; `gen_tb.py` reports them.

## Data-size rule

Nothing in the gigabyte range on Mars or coming back.

- No `.save all`, no `savecurrents`: the generator writes one `.save` of
  exactly the vectors the measures and `wrdata` read (77 for the schematic)
  and stops if a `.save all` survives. Memory then does not grow with the
  number of nodes of the DUT.
- ngspice's `wrdata` goes into a FIFO read by `decimate.awk`; the
  full-resolution CSV is never on disk. Kept: full resolution from 150 ns
  before the first sample to 200 ns after the ramp release; one row per 20 ns
  during power-up and per 2 ns over the ramp; and every row where a voltage
  moved more than 20 mV since the last kept row, with the row before it (so
  edges and glitches of `dout`, `q` and the controls survive). The measures
  do not depend on this: ngspice takes them from its own vectors.
- Only `results.tar` is fetched: `measures.txt`, `measfail.txt`,
  `errors.txt`, `manifest.txt`, `wave_dec.csv.gz`. `ngspice.out` stays on
  Mars (cut to 4000 lines if over 5 MB).
- `MODE=clean` deletes the DUT's run directories on Mars
  (`$MARS_BASE/<TAG>/`).

`MODE=decim-check` measures what the decimation costs, without Mars: the
local `func` record's full CSV through `decimate.awk`, the reducer on both.

## Record: the pipeline on the schematic netlist (2026-12-16)

`DUT=schematic`, tt / 27 C / 3.3 V, against the local record
`runs/analog-top/20261217T014027Z` (`../data/func_measures.txt`):

| | Mars (`runs/analog-top-pex/20261217T025059Z`) | Local |
| --- | --- | --- |
| Codes | 16 / 79 / 158 / 237 | 16 / 79 / 158 / 237 |
| ngspice measures | 325, all equal as printed (6 digits) | 325 |
| Time points | 171788 | 171788 |
| Gates of `check-func.awk` | 13 / 13 PASS | 13 / 13 PASS |
| Reducer scalars | 134 of 160 equal; 26 differ by the decimation only | from the full CSV |
| Wall time | 918 s (one thread) | 1050 s (with `.save all`) |
| Peak memory | 279 MB | not measured |
| Waveform data | 12.9 MB CSV, 2.3 MB gzip fetched; 2.7 MB left on Mars | 168 MB CSV |

The 26 differing reducer scalars are the same 26, with the same values, when
the local full CSV goes through `decimate.awk` (`MODE=decim-check`,
`runs/analog-top-pex/20261217T031008Z`): `n_timepoints`, `q_max_after3`
(0.38 -> 0.05 mV, a residue after q's fall), settling times (at most 3 %),
and last-digit changes of ramp fit values. No gate value moves.

A second run with the macro's top renamed, its ports permuted (wrapper) and
every optional probe `-` gave the same codes, 288 of 288 measures equal and
13 / 13 gates (not recorded under `runs/`; its files were deleted). In that
mode `check-func.awk`'s REPORT lines print `0.0` for the power split and the
bias currents: read them as "not measured".

## Record: the final layout, simulated locally (2026-12-17)

`WHERE=local` (Mars unreachable). Netlist
`../../analog_layout/Analog_top/build/analog_top_pex.spice`, sha256
`cbf9ec32d186...` (GDS `58e0f52f...`, `runs/analog-top-extract/20261217T180613Z`),
probe map `probes_analog_top_pex.tsv`; RC = `analog_top_pex_rc.spice`
(sha256 `de28d052...`, 26 estimated wire resistors). Schematic column: the
local record `runs/analog-top/20261217T014027Z`; "previous layout": the
C-only run on Mars `runs/analog-top-pex/20261217T032547Z`.

| | Schematic (local mode) | C-only tt | RC tt | C-only ss/85/3.0 | C-only ff/0/3.6 | Previous layout, C-only tt |
| --- | --- | --- | --- | --- | --- | --- |
| Run (`runs/analog-top-pex/`) | `20261217T181349Z` | `20261217T181502Z` | `20261217T181513Z` | `20261217T181508Z` | `20261217T181508Z` | `20261217T032547Z` |
| Gates | 13 / 13 | 13 / 13 | 13 / 13 | 12 / 13 | 13 / 13 | 13 / 13 |
| Codes | 16 / 79 / 158 / 237 | 18 / 81 / 160 / 239 | 18 / 81 / 160 / 239 | 16 / 79 / 158 / 237 | 18 / 81 / 160 / 239 | 18 / 81 / 160 / 239 |
| Transfer residual, LSB (<= 0.5) | 0.055 | 0.034 | 0.033 | 0.177 | 0.020 | 0.032 |
| Plate error, LSB | 0.967 .. 1.019 | 2.024 .. 2.181 | 2.024 .. 2.181 | 1.867 .. 2.317 | 2.190 .. 2.281 | 2.014 .. 2.168 |
| Its spread, LSB (<= 0.25) | 0.052 | 0.157 | 0.157 | **0.451 FAIL** | 0.092 | 0.155 |
| S2 -> S0 / S0 -> S1, ns | 0.386 / 0.258 | 0.479 / 0.303 | 0.479 / 0.303 | 0.708 / 0.448 | 0.360 / 0.228 | 0.471 / 0.302 |
| Min gap / four-inverter delay | 1.51 x (0.171 ns) | 1.47 x (0.207) | 1.47 x (0.207) | 1.45 x (0.308) | 1.47 x (0.155) | 1.49 x (0.203) |
| 10/90 clearance, ns (> 0) | 0.200 | 0.100 | 0.100 | 0.200 | 0.100 | 0.200 |
| S2 after its clock edge, ns (<= 2) | 0.759 | 0.975 | 0.975 | 1.415 | 0.745 | 0.953 |
| Ramp gain error | +1.56 % | +1.41 % | +1.41 % | +1.22 % | +1.45 % | +1.22 % |
| VREF kick peak, mV | 79.8 | 66.9 | 66.9 | 58.8 | 72.1 | 67.4 |
| Bottom plate max, V | 3.038 | 2.846 | 2.846 | 2.600 | 3.090 | 2.859 |
| AVDD / DVDD over the ramp, uW | 717.0 / 60.4 | 729.2 / 89.5 | 729.2 / 89.5 | 558.0 / 74.1 | 1085.0 / 108.8 | 728.7 / 87.1 |
| Comparator delay from the plate crossing, ns | -17.9 | -13.9 | -13.9 | -33.7 | -10.3 | -14.6 |
| Wall time, peak memory | 1384 s, 280 MB | 1553 s, 297 MB | 1617 s, 297 MB | 1289 s, 289 MB | 1466 s, 300 MB | 1008 s, 292 MB (Mars) |

- Local mode against the local record: 325 of 325 measures equal, the same
  26 reducer scalars differ by the decimation as on Mars.
- The one FAIL, ss / 85 C / 3.0 V: `plate: input-referred error at the
  crossing (vramp - vin) 1.8669 .. 2.3174 LSB over the four cells, spread
  0.4505 <= 0.25 LSB: bps_err spread 0.4505 LSB`. Per cell +1.867 / +2.317 /
  +2.238 / +2.090 LSB. The schematic at this PVT cell: 0.139 LSB
  (`runs/analog-top-pvt/20261130T083549Z`). The same run reports vref 1.61 /
  1.22 / 0.56 mV from its final value at TS1..3 (tt: 0.57 / 0.46 / 0.23 mV).
  Cause not analysed.
- The RC run finished (on Mars the previous layout's RC run did not in
  2 h 10 min) and differs from the C-only run in the last digit only.
- The four runs were simulated at the same time, one thread each.
- Not run: other PVT cells, the RC variant at the corners, mismatch.

## Input variants: the reference between samples (2026-12-18..21)

```sh
./scripts/sim.sh analog-top-pex-stim                  # every row of stim_jobs.tsv, in the local container
./scripts/sim.sh analog-top-pex-stim PHASE=collect    # after a lost wrapper: wait, reduce, judge (starts nothing)
./scripts/sim.sh analog-top-pex DUT=<...> STIM=sine:45 CASES=ss_85_3.0 WHERE=local    # one variant alone
```

`STIM` (`gen_tb.py --stim`) changes the input of the bench and nothing else;
`base` (default) is the bench's own four levels and leaves the deck set as it
was. A variant is its own run (`TAG` gets `__<stim>`).

| `STIM` | Input | Changed in the deck set |
| --- | --- | --- |
| `equal:<pos>` | four equal, steady inputs at `<pos>` LSB above `VR_LO` | `POS0..3` in `tb_params.inc` |
| `step:<pos0>:<pos>` | cell 0 samples `<pos0>`; one step at `TS0 + TSTEP` to `<pos>`, sampled by cells 1..3 30 / 80 / 130 ns later | `POS0..3` |
| `sine:<deg>` | 10 MHz sine over 16.5 .. 240.5 LSB, phase `<deg>` at `TS0` (cells alternate `<deg>`, `<deg>` + 180) | `POS0..3` (the sine at the clock edge), the `VVIN` line |

`run_stim.sh` runs the rows of `stim_jobs.tsv` (at most `JOBS` = 12 ngspice at
once), collects them through `run_mars.sh` and judges with `stim_summary.py`.
The gates of `check-func.awk` were written for the bench's own input (with
equal inputs `order` fails by construction): for a variant their count is a
`REPORT:`, and the verdict is `stim_summary.py`'s:

| Test | Runs | Judged |
| --- | --- | --- |
| A | `equal:` at 16.5 / 80.5 / 160.5 / 240.5 | spread of the plate error over the four cells <= 0.25 LSB at every level |
| B | `step:16.5:240.5`, `step:240.5:16.5` | reported: error of cells 1..3 minus the same cell's error in A |
| C, CS | `sine:` 0 / 45 / 90 / 135, layout and schematic | the 16 sampled values against the best-fit 10 MHz sine (offset, amplitude, phase free), residual peak to peak <= 0.25 LSB |
| D | `base` at the eight other ss cells; the RC netlist at ss / 85 C / 3.0 V | the bench's own gates; spread of the plate error <= 0.25 LSB |

### Record (`runs/analog-top-pex-stim/20261221T070058Z`, 109 PASS / 20 FAIL lines)

C-only netlist `analog_top_pex.spice` (sha256 `cbf9ec32d186...`), ss / 85 C /
3.0 V unless said; LSB 6.092 mV at 3.0 V. Reference: the bench's own input
there, spread 0.4505 LSB (`runs/analog-top-pex/20261217T181508Z`).

| Test | Result | Verdict |
| --- | --- | --- |
| A | error 1.924 .. 1.938 LSB in every cell at every level; spread over the cells 0.003 / 0.005 / 0.007 / 0.008 LSB; cell k at level k: 0.012 LSB | PASS |
| (A against the reference) | what the moving input adds, cell by cell: -0.071 / +0.386 / +0.310 / +0.166 LSB, spread 0.457 | the 0.45 LSB is the bench's input steps, entirely |
| B, +224 LSB | cells 1 / 2 / 3: +1.349 / +0.011 / -0.010 LSB (0.60 % of the step in the sample 30 ns after it); VREF 5.64 mV low at TS1; codes 16 / 238 / 237 / 237 | reported |
| B, -224 LSB | -1.162 / -0.031 / -0.008 LSB (0.52 %); codes 237 / 15 / 16 / 16 | reported |
| C | residual 5.92 LSB peak to peak (rms 1.73); with one offset per cell 5.76; with amplitude and phase free per cell 0.49 (rms 0.16). The cells hold the input of 1.68 / 1.17 / 1.08 / 0.64 ns before their clock edge (1.04 ns between cells 0 and 3); VREF off by 39.6 / 28.8 / 20.0 / 9.5 mV at the clock edge on the steepest part (4 / 3 / 2 / 1 cells tracking) | **FAIL** |
| CS (schematic netlist) | residual 4.88 LSB peak to peak; per-cell instants 1.65 / 1.16 / 1.15 / 0.72 ns (0.93 ns); VREF off 34.2 / 26.1 / 17.1 / 8.8 mV | **FAIL**: a property of the design, not of the layout |
| D | spread, LSB, at 0 C: 0.409 / 0.324 / 0.273 (3.0 / 3.3 / 3.6 V); 27 C: 0.425 / 0.335 / 0.282; 85 C: (0.4505) / 0.356 / 0.296. Every other gate passes at the eight cells | **FAIL** at 8 of 8 (9 of 9 ss cells with the reference) |
| D, RC netlist, ss / 85 C / 3.0 V | spread 0.4504 LSB, the C-only value | **FAIL** |

- With a steady input the four cells agree to 0.008 LSB: no cell, level or
  static reference error. The failure is the input moving while other cells
  still track: each tracking cell's capacitor current flows into `vref`
  through its closed S2.
- A 10 MHz sine of the full range is far worse than the bench's steps, on the
  schematic too: `vref` follows the input's slope, by about 10 mV per
  tracking cell at the steepest point, so each cell samples as if at its own
  instant. From 39.6 mV and 4 x 54.52 fF x 42.9 mV/ns: about 4 kOhm at 10 MHz
  (computed here, not simulated).
- ss / 0 C / 3.6 V needed 11 h of CPU (the other cells 25..50 min at this
  load); two `sim.sh` wrappers were lost during the collection (`set -e`
  inherited from `eda-common.sh`, fixed; then the host's low-memory reaper)
  and `PHASE=collect` resumed them. The simulations were not affected.
- Not run: variants at other PVT cells, other sine frequencies or amplitudes,
  mismatch, any change of the reference.

## Files

| File | |
| --- | --- |
| `gen_tb.py` | the deck set for one DUT and case |
| `probes_schematic.tsv` | the probe map of `DUT=schematic`, the template for any other |
| `run_mars.sh` | start / status / fetch / reduce / clean / decim-check |
| `mars_job.sh`, `decimate.awk` | run on Mars, or in the container with `WHERE=local` |
| `canon.py`, `compare.py` | header restore; record against the local schematic record |
| `run_stim.sh`, `stim_jobs.tsv`, `stim_summary.py` | `analog-top-pex-stim`: the input-variant runs, their list, their record |
| `data/<TAG>/<case>/` | `func_measures.txt`, `func_reduce.txt`, `func_cells.csv`, `func_timeline.csv`, `mars_manifest.txt` |
| `work/<TAG>/<case>/` | deck set sent, fetched tar, the waveform CSV (git-ignored) |
