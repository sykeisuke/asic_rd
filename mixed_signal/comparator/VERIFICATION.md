# comparator — verification record

Cell `comparator` (PMOS 5T OTA + three skewed inverters, 11 devices, plate on
inp, dout falls; ADR 0033). Ideal bias 1.931 uA into one tail finger unless
noted; ADR 0025 grid; 10 fF on dout. `base` = the previous 12-device
comparator (frozen in `ref/comparator_12dev.spice`, subckt `comparator_12dev`)
through the same benches; variant `sw` in the metric lines is this cell.

Until 2026-11-29 this folder was `mixed_signal/comp_swap` (cell `comp_swap`,
targets `comp-swap*`); the rows of 2026-11-21 below keep their original
commands and run paths. The 12-device comparator's own record is in
`../comparator_bkp/comparator_12dev/VERIFICATION.md`.

## 2026-11-29 — adopted as the comparator (ADR 0033), renamed

| # | Command | Acceptance | Result | Record |
| --- | --- | --- | --- | --- |
| 7 | `./scripts/sim.sh comparator` | every gate of `check-comparator.awk` (size, verify, lin, bias) under the new names | **PASS** 16/16, values identical to row 3: delay 5.92 ns, noise 0.163 mV, MC 200/200, harness 13.4439 ns, offset_lin <= 0.0028 LSB at 3 cells, 0.8 x bias at 45/45 cells | `runs/comparator/20261130T034438Z` |
| 8 | `./scripts/sim.sh comparator-schematic` | as row 5 | **PASS** 50/50 (a first run, `runs/comparator-schematic/20261130T034438Z`, failed only its `xtb` comparison because row 7 was deleting `data/values_verify.txt` at the same time; re-run alone) | `runs/comparator-schematic/20261130T083601Z` |
| 9 | `JOBS=6 ./scripts/sim.sh comparator-pvt` | as row 4 | **FAIL** (offset_lin only), as row 4: spread <= 0.010 ns, armed, polarity 45/45 (plate max 3.405 V on the bench), noise <= 0.192 mV, MC complete at 7 cells PASS; offset_lin level dependence <= 0.0058 LSB but not every sample decided (the -4.8 LSB samples at ss/3.0 V decide before the ramp at 4.5 LSB) | `runs/comparator-pvt/20261130T191715Z` |
| 10 | `STAGE=sk ./scripts/sim.sh comparator-layout` | layout `comparator_sk` of `comparator_d` (as in `Analog_top/analog_top.spice`): every finger on its device's nets, pins, KLayout DRC 0 (density apart), KLayout LVS match, nets by name, swapped-pin control rejected | **PASS** 7/7: 521.7 um², 62 fingers (13 dummies), DRC 0, LVS match, 18/18 on their nets; `../analog_layout/misc/REPORT_SK.md` | `runs/comparator-layout/20261130T090226Z` |
| 11 | `./scripts/sim.sh comparator-pex` | extracted (kpex 2.5D CC) vs pre-layout at tt / ss / ff (3.25 uA) and tt at 1.931 uA: one dout fall per transient, noise < 1.2 mV, offset spread <= 0.1 LSB; delay from the static trip <= 12.5 ns at tt / 3.25 uA | **PASS** 29/29: extracted 7.74 ns at tt / 3.25 uA (pre 4.89 ns); reported 10.44 ns ss/85/3.0, 5.68 ns ff/0/3.6, 10.27 ns tt / 1.931 uA (pre 6.83 / 3.45 / 6.42); noise 135-152 uV; offset spread <= 0.0006 LSB; plate kick 1.20 mV (pre 0.28); outa's wiring C is 1.46 of the 2.85 ns the layout adds | `runs/comparator-pex/20261130T090339Z` |
| 12 | `STAGE=sk ./scripts/sim.sh comparator-layout` (2026-12-17, cut redundancy) | as 10, plus the cut census read from the GDS: no Via1..Via4 or gate-contact connection on a single cut | **PASS** 8/8: every via connection and every gate connection has 2 or more cuts (gate 0 / 19 / 7, Via1 0 / 62 / 7, Via2 0 / 33 / 3, Via3 0 / 0 / 2 connections with 1 / 2 / more cuts; was 62, 75, 34, 0 single); 20 S/D contacts of the 0.5 um NMOS fingers and the 0.22 um devices stay single (listed in the run); outline 26.77 x 19.49 um and all pin rectangles unchanged; DRC 0, LVS match, 18/18 on their nets, control rejected; Metal3 over the two loads' gates equal (0.09 / 0.09 um). Single-cut generator with the same census: `runs/comparator-layout/20261217T040123Z` (171 single) | `runs/comparator-layout/20261217T050124Z` |
| 13 | `./scripts/sim.sh comparator-pex` (2026-12-17, the two-cut layout) | as 11 | **PASS** 29/29: extracted 8.09 ns at tt / 3.25 uA (single cuts 7.74, +0.36); reported 10.89 ns ss/85/3.0 (+0.46), 5.95 ns ff/0/3.6 (+0.27), 10.75 ns tt / 1.931 uA (+0.48); one fall 16/16; noise 134-154 uV; offset spread <= 0.0005 LSB; plate kick 1.29 mV (1.20); C of inp 5.19 (4.72), outa 7.16 (6.28), outb 4.11 (3.56), outc 3.41 (3.05), tail 14.65 (12.90), dout 2.23 (2.06) fF; `../analog_layout/misc/REPORT_SK.md`, "Cut redundancy" | `runs/comparator-pex/20261217T050211Z` |

## 2026-11-21 — first design (as `comp_swap`)

| # | Command | Acceptance | Result | Record |
| --- | --- | --- | --- | --- |
| 1 | `./container.sh 'PHASE=B JOBS=10 python3 -u size.py'` | sizing search runs; at least one combination keeps the single fall | 128/128 keep it; best INV1 `n3_p0.22`, INV2 `p2_n0.22`, INV3 `n3_p0.22`: 5.92 ns typ, 8.33 ns ss/85/3.0 | `data/stage_a.csv`, `data/stage_b.csv` (no run record: a search, not a gate) |
| 2 | `./scripts/sim.sh comp-swap PHASES='size verify'` | every gate of `check-comparator.awk` (verify) + size | **PASS** 14/14: delay 5.92 ns (<= 12.5), spread 0, armed, polarity 1 fall at 4 levels, noise 0.163 mV, MC 200/200, harness 13.4439 ns, faster | `runs/comp-swap/20261121T183140Z` |
| 3 | `./scripts/sim.sh comp-swap` | + offset_lin (3 cells) <= 0.1 LSB, bias table at 45 cells | **PASS** 16/16: offset_lin <= 0.0028 LSB, 0 undecided; 12.5 ns met at 0.8 x I_B at 45/45 cells (base 1.4-1.6 x at the named cells) | `runs/comp-swap/20261121T185317Z` |
| 4 | `./scripts/sim.sh comp-swap-pvt` | spread, armed, polarity, noise at 45 cells; MC at 7; offset_lin at 7 cells, every sample decided | **FAIL** (offset_lin): spread / armed / polarity / noise 45/45 PASS, MC PASS; offset_lin level dependence <= 0.0058 LSB but 1 of 30 samples undecided at ss/85/3.0 and at ss/0/3.0 (offset -4.8 LSB: decided before the ramp at 4.5 LSB, inside the pre-roll; the same failure as the 12-device comparator) | `runs/comp-swap-pvt/20261121T185828Z` |
| 5 | `./scripts/sim.sh comp-swap-schematic` | drawing netlists back device for device, ports in order; drawn currents within 20 %; four testbenches equal their decks and reproduce the bench record; renders | **PASS** (0 FAIL) | `runs/comp-swap-schematic/20261121T193324Z` |
| 6 | rows 2 and 5 again after comment-only deck edits and the drawn inverter currents | as rows 2 and 5 | **PASS**, values identical to row 2 | `runs/comp-swap/20261121T193557Z`, `runs/comp-swap-schematic/20261121T193606Z` |

Reported (not gated), from rows 2-5:

- Delay over 45 PVT cells 4.18..8.33 ns (worst ss/85/3.0); at the macro's
  3.25 uA 3.23..6.53 ns. base: 12.01..15.03 ns, 5/45 <= 12.5 ns.
- dout fall 10-90 % <= 1.83 ns (ff/85/3.6).
- sigma(Vos) at the ADC input 1.35..1.94 LSB over 7 cells (base 1.38..1.84).
- Systematic trip offset over PVT -2.41..+2.08 mV (base +0.24..+0.51 mV):
  INV1's trip tracks V_GS(load) to ~100 mV over PVT, divided by the OTA gain.
- Gain at the macro bias (typ): OTA 44.9 x INV1 36.5 x INV2 31.7 x INV3 32.9.
- Power while tracking (inp = inn, typ): 185 uW at 3.25 uA (base 283 uW),
  239 uW at 1.931 uA; converting (+-50 mV) 108 uW (base 108-109 uW).
- Drawn S/D geometry adds ~0.45 ns at typical (6.37 vs 5.92 ns, xtb).

Not run in this folder: VACASK MC and transient noise of the cell alone (the
cell's noise in its real surroundings is `../cell_trannoise`).
