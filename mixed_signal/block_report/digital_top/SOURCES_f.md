# Sources of the open-item slides (`f01`..`f05`)

Check: `python3 claims_f.py` (`--list` prints every claim). `CHIP_RUN=<target>/<stamp>` selects the chip build that
`data/chip.json` must equal.

| Slide | Source |
| --- | --- |
| f01 | `digital/parallel_wilkinson_controller/parallel_wilkinson_controller.v`; `chip_integration/src/chip_core.sv` |
| f02 | specification 7.3; `chip_core.sv` |
| f03 | the chip build's record (`data/chip.json`); `chip_integration/scripts/check-chip.awk`; `chip_integration/librelane/chip_top.sdc`; `Analog_top/PIN_LIST.md` (acquire setup) |
| f04 | `chip_core.sv`; controller; `Analog_top/tb_params.inc`; `Analog_top/PIN_LIST.md`; specification header, 4, 5.3, 12 |
| f05 | the pages above; the 0.8 draft, 4 (60 us) |

Ramp end 259 and 60 us after power-up are design values: `Analog_top/tb_params.inc` and the specification 0.8 draft, which is
not yet on main (main has 0.6-draft, without them). Dates and test access: the specification on main.

Not checked by `claims_f.py`: the present / missing judgements of f02, the pre-check history and the pin list's pad count
on f04, and the effort column of f05.
