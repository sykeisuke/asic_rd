# block_report

Slides for every block of the waveform sampler. Results in one place:
[`FINAL_RESULTS.md`](FINAL_RESULTS.md) (result, limit, PASS / FAIL and run
path; what failed; what was not run).

## Folders

| Folder | Content |
| --- | --- |
| `analog_top/` | Analog macro: function, blocks, schematic and post-layout results, cell noise, chip, and every failing check with its cause |
| `digital_top/` | Digital block and chip top: controller, capture, serial readout, timing, layout, pad ring, chip checks |
| `config_register/` | Configuration register for test access: how it works, the bits, bring-up. A proposal, not in the chip |
| `comparator/` | Comparator (ADR 0033, 11 devices) and its layout |
| `latch/` | Output latch (library flip-flop `dfxtn_2`) |
| `sample_seq/` | Sampling sequencer |
| `midrail_ref/` | V_DD/2 reference `midref` |
| `bias_gen/` | Bias generator |
| `vrlo_ref/` | Ramp start level |
| `ramp_simple/` | Ramp |
| `ic_source/` | Ramp current source |
| `studies/comparator_gp/` | Sizing study of the old 10-device comparator; not in the macro |
| `studies/layout_flow/` | How the comparator layout is generated and checked |
| `studies/layout_compare/` | The comparator laid out three ways |
| `studies/pdk_compare/` | Old PDK `f6eeac7d` against `792ef670` |

A block folder holds:

- `SLIDES.md`: schematic results, one section per figure. Labels: [M] measured,
  [U] user decision, [P] PDK, [D] derived, [A] assumed.
- `SLIDES_PEX.md`: layout and post-layout results (`midrail_ref`, `bias_gen`,
  `vrlo_ref`, `ramp_simple`, `ic_source`).
- `extract.py`, `extract_pex.py`: read the run records, check the numbers and
  write `data/`.
- `fig*.py`: read only `data/` and write `fig/`.

## Rebuild a deck

Figures only (no run records needed), from `mixed_signal/block_report/`:

```sh
source <venv with numpy, matplotlib, schemdraw, pillow>/bin/activate
python make_all.py bias_gen/        # one folder; no argument = all
```

After a new run, refresh the data first. `runs/` is not in git, so this needs
a checkout that has the records:

```sh
cd bias_gen
ASIC_ROOT=<checkout with runs/> python extract.py   # ASIC_ROOT: bias_gen only
python extract_pex.py                                # needs analog_layout/<block>/ build files
```

Then correct the text of `SLIDES.md` / `SLIDES_PEX.md`: it is typed by hand and
does not follow the data. `analog_top/`, `digital_top/` and `config_register/`
have their own build and PDF scripts in the folder.

The layout figures (`*_pex_01_layout.png`) come out above 5 MB; reduce them to
256 colours before a commit.

## Rules

- `style.py` and `parts.py` are shared by all figures.
- Circuit figures show devices, net names, currents and R / C values only.
- On slides the bottom-plate switch is S0' (netlists: S2).
- No number without a record; a missing one is marked "not run".
