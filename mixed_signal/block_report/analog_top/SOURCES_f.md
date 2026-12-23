# Sources of the open-item slides (`f01`..`f90`)

Check: `python3 claims_f.py` (`--list` prints every claim). It reads the records again and compares them, at the digits
shown, with the text on the slides. Slow case = ss / 85 C / 3.0 V.

| Slide | Record |
| --- | --- |
| f01 | `analog_layout/ic_source/data/pex/check.txt`; the items of the pages it lists |
| f02 | `runs/analog-top-pex/20261217T181508Z` (slow, fast), `20261217T181502Z` (typical), `20261217T181349Z` (schematic); `Analog_top/data/pvt_cells.csv`; the stim run |
| f03 | the same three runs (reference at the sampling instants) |
| f04 | the stim run; swings and dips from the waveforms, `data/f_ref.json` |
| f05-f08 | the stim run `runs/analog-top-pex-stim/20261221T070058Z`; schematic slow cases `Analog_top/data/pvt_cells.csv` |
| f10-f12 | `analog_layout/ic_source/data/{pre,pex}/check.txt`, `pvt.csv`, `data/pex_summary.json`, `data/sens/ablation.json`, `REPORT.md`; `ic_source/size_ic.py`; macro slope from the runs of f02 |
| f13 | `runs/comparator-pvt/20261130T191715Z`; `comparator/data/pvt_offset_lin.csv`; ADR 0025 (78.2 mV below the input range) |
| f15, f16 | `Analog_top/data/pvt_cells.csv` (`runs/analog-top-pvt/20261130T083549Z`); ADR 0034 (waiver); `Analog_top/tb_params.inc`; runs of f02 |
| f17 | `runs/cell-trannoise/20261130T083549Z`, `runs/cell-trannoise-pex-mars/20261222T063422Z`, `analog_layout/ramp_simple/REPORT.md`, `runs/chip-floorplan/20261119T004832Z`, `runs/lvs/20261106T133311Z` |
| f18 | `runs/ramp-simple/20261113T173433Z`, `analog_layout/ramp_simple/REPORT.md`, `analog_layout/vrlo_ref/REPORT.md`, runs of f02, `ic_source` as f10 |
| f90 | the pages above |

## Not checked by `claims_f.py`

- Definitions and limits typed on the slides (0.25 step, 60 degrees, 1.5 %, 2.0 %, 3.3 V, 10 MHz, 0.545 uA).
- f04: "gone in about 15 ns" and "about 50 mV per volt" (read from the waveforms).
- f12: "about 1 us more start-up", "no area" (reasoned in the layout report, not simulated).
- f15: "not looked up" is a statement, not a number.
- f07, f08: values marked computed or estimate are arithmetic on the stim run, recomputed here; none is simulated.
- Page numbers: computed by the deck.
