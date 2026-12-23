# comparator/pex — the comparator after layout

Extracts the layout of `comparator_d` (the skewed-inverter comparator: PMOS
5T OTA + three plain skewed inverters INV1..INV3, + XREFP, as
`Analog_top/analog_top.spice` instantiates it since 2026-11-29; plate on inp)
and simulates it against the pre-layout `comparator_d` on the same benches.

```sh
STAGE=sk ./scripts/sim.sh comparator-layout   # the layout first
./scripts/sim.sh comparator-pex
```

- Layout: `comparator_sk`
  (`analog_layout/misc/gfp_misc/cells/comparator_sk.py`). Report, with the
  numbers and how the layout got there:
  [`analog_layout/misc/REPORT_SK.md`](../../analog_layout/misc/REPORT_SK.md).
- `extract.py`: kpex 0.3.12 2.5D CC; fingers merged back per device (W, nf,
  drawn AS/AD/PS/PD); C by partner net, by kind and by layer pair (every
  partner of the plate inp). Magic RC and a geometric RC bound are reported
  only.
- `sim.py`: DC trip / gain, the cell's charge path at 4.5 / 40.5 / 128.5 /
  250.5 LSB (ADR 0025 grid), AC + noise at the trip. Corners tt / ss85-3.0 /
  ff0-3.6 at the macro's 3.25 uA, and `tti` = tt at the block's 1.931 uA.
  `sensitivity()`: the typical delay with one net's, or one capacitor pair's,
  wiring capacitance removed (`SENS_PAIRS`: the plate's partners, the pairs
  across each gain stage, each moving node to the supplies).
- `check-pex.awk`: gates (extraction, RC bound, one dout fall, noise
  < 1.2 mV, offset spread <= 0.1 LSB, delay <= 12.5 ns at tt / 3.25 uA) and
  REPORT lines.
- `JOBS` (default 6) ngspice runs in parallel.

Adapted on 2026-11-29 from the 12-device comparator's flow (layout
`comparator_opt12`, [`REPORT_OPT12.md`](../../analog_layout/misc/REPORT_OPT12.md)),
which came from the 10-device record's (`comparator_bkp/comparator_10dev/pex`);
nothing here reads either. Their `comparator-pex-pvt` (worst PVT cells) was
not carried over.

Figures in `assets/`, drawn by `plots.py`: `fig_delay.png` (delay per
corner), `fig_cell.png` (alpha, code offset, kick), `fig_transient.png`
(plate and dout at 128.5 LSB), `fig_dc.png`, `fig_ac.png`, `fig_noise.png`,
`fig_caps.png` (extracted C per net), `layout_sk.png`.
