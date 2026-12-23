# I/C current source (`ic_source`) — post-layout (PEX) slides

Block: `mixed_signal/ic_source` (`ic_source.spice`, 7 ports: `iout ibias clk avdd avss dvdd dvss`).
Layout & PEX flow: `mixed_signal/analog_layout/ic_source/` (`REPORT.md`, GDS `build/gds/ic_source.gds`, primary drop-in `build/ic_source_pex.spice`, `kpex` cross-check `build/ic_source_pex_kpex.spice`, PDK `gf180mcuD` Ciel `792ef670`).
Results: schematic 20 / 20 PASS (`runs/ic-source/20261106T052524Z`). **Extracted layout: 18 PASS / 3 FAIL** — typical current `+4.83 %` (limit `± 1.5 %`, R1), phase margin at ff `57.5°` (limit `≥ 60°`, R6), slowest-current sum `2.33 %` (limit `≤ 2.0 %`). Output resistance, ripple and noise (R3 / R4 / R5), 45 / 45 PVT cells (R2, R7, R8) and 100 / 100 Monte Carlo draws pass.

**Layout revision**: two cuts per connection (2026-12-17). Numbers are for that GDS unless a line says "single-cut".

Labels: `[M]` measured (this PEX run), `[U]` user decision, `[P]` PDK / drawn sizes, `[D]` derived, `[A]` assumed, `[C]` contract (ADR 0025). LSB = `6.70 mV`.

Data & rebuild: `extract_pex.py` → `data/` asserts every re-derived metric against `analog_layout/ic_source/data/{pre,pex,sens}/` and `build/layout-signoff.txt`. Rebuild figures inside the container:

```sh
cd mixed_signal/block_report/ic_source
python3 extract_pex.py && for f in fig_pex_*.py; do python3 "$f"; done
```

---

## 1. Layout & Parasitic Breakdown

![](fig/ic_source_pex_01_layout.png)

**109.1 × 69.5 µm (7,582.5 µm²): DRC 0, LVS match, digital part in its own deep N-well, matched pairs share a centroid**

- Floorplan: **`109.100 × 69.500 µm = 7,582.5 µm²`** (`1.57:1`) [D, `ic_source_layout.py`]:
  - Left column: **`49 + 7` `1.00 × 20.00 µm` `ppolyf_u_3k` strips** in 2 × 28 rows (`33`-strip pure-M1 divider + `16`-strip **Order-3 Thue–Morse** `A B B A B A A B B A A B A B B A` `XRS1:XRS2` no linear, quadratic or cubic gradient error) inside a continuous `avss` guard ring, stacked under `8 XCT + 48 XCG`.
  - Top shelf: remaining `31 XCG + 4 XCF` + **physically isolated `XCU` (`ct`)** (`2.85–4.30 µm` from `XCF`, `9.95 µm` from `XCG`) beside dog-bone SC switches `XSA/XSG` (`0.30/0.28 µm`). Total **`92` unit `5 × 5 µm` MIMs** (`2,300 µm² << 10,000 µm²` `MIMTM.11`), **zero `Via2`/`Via3` under any `FuseTop`**, **zero MIM above any analog MOS**.
  - Bottom-right: **`28` analog MOSFETs** (`258` active + `52` hard-off dummies = `310` fingers, `0.0000 pA` leakage [M]); **exact `0.0000 µm` 2D centroid** on `XIA:XIR` (`14–14`), `XN1:XN2` (`14–14`, placed directly beneath `XIA:XIR`), `XM1:XMO` (`2×2` quad), `XNB:XNCS`, and `XPL1:XPL2`; `XM1C` (west) / `XMOC` (east) split for `R4` isolation.
  - Top-right: **`7` frozen stdcells** (`5×inv_2 + 2×nor2_2 + 6×tap_2`, `36` digital MOS) in 2 MY-abutted rows inside **`DNWELL + LVPWELL`** + closed `avss` `PCOMP` guard ring (`avdd–dvdd = 0.000 fF`).
- Signoff: KLayout DRC (`all,-density`) **0 violations**, KLayout 5LM `poly_res=3k` LVS **match** (`dnwell_isolated = 1`), `78 / 78` devices verified, `iout ↔ ibias` negative control **rejected** [M].
- Two extractors: Magic CC (444 pairs, `604.7 fF`) and KLayout `kpex` 2.5D CC (363 pairs, `421.0 fF`; `78.73 fF` of M4–M5 MIM overlap removed from `kpex` only). MOS source / drain area agrees with the layout to `0.0000 %` [M].
- Coupling, first layout → this layout: `a–iout` **`0.631 → 0.048 fF` (`−92 %`, `13×`)**, `fh1–fh2` `8.91 → 2.15 fF` (`−76 %`), `a–phi1` `0.79 → 0.19 fF` (`−76 %`), `ct–vg` `0.323 → 0.000 fF`. Wiring R is not in the netlist; bounds: `τ_ct = 4.53 ps`, `R_vref = 0.0142 %`, `τ_vg = 0.202 ns` [M, D].

---

## 2. Typical Waveform (Pre-layout vs PEX)

![](fig/ic_source_pex_02_waveform.png)

**Start-up 25.1 µs (+0.8 µs); 20 MHz ripple 43.7 nA = 0.0115 LSB, 4.9× below the first layout; the settled current is 4.8 % high (FAIL)**

- Cold start-up (`AV_DD 0 → 3.3 V`, `27 °C`, ramp held at `1.2 V`, `clk` from `150 ns`): within `1 %` in **`25.08 µs`** PEX against `24.30 µs` Pre (limit `60 µs`, R7) [M].
- Settled current: **`571.5 nA`**, `+4.83 %` against the ideal `545.2 nA` (**FAIL**, limit `± 1.5 %`) and `+3.86 %` above Pre (`550.3 nA`), from the parasitic capacitance on `ct`; node `a` mean `+1.314 mV` against `V_REF` (`≤ 2 mV` PASS), `67.3 mV` peak-to-peak sawtooth (`74.7 mV` Pre) [M].
- 20 MHz ripple: **`43.67 nA` peak to peak = `0.0115 LSB`** (limit `0.05 LSB`, R4, `4.3×` below), against `215.15 nA` (`0.0566 LSB`, FAIL) in the first layout; `XM1C` and `XMOC` now sit on opposite sides. `kpex` gave `30.19 nA` on the single-cut layout [M].

---

## 3. Results Against the Gates, Loop Bode & Noise PSD

![](fig/ic_source_pex_03_results.png)

**18 PASS / 3 FAIL: current +4.83 % (≤ 1.5 %), phase margin at ff 57.5° (≥ 60°), slowest-current sum 2.33 % (≤ 2.0 %)**

- Gates set by the ramp pass: output resistance **`115.7 GΩ`** (`≥ 2 GΩ`, R3; Pre `124.0`; bow `0.0008 LSB`), ripple **`0.0115 LSB`** (`≤ 0.05`, R4), noise at code 255 **`0.0219 LSB`** (`≤ 0.11`, R5; `0.237 pA/√Hz` at 1 kHz) [M].
- Tracking and power pass: MIM `ss/ff` **`0.561 %`** (`≤ 1.0 %`, R2), clock duty **`0.1456 %/%`** (`≤ 0.2`, R9), `AV_DD` `3.0/3.6 V` **`0.0259 %`** (`≤ 0.5 %`, R10), power **`57.60 µW`** (`≤ 80 µW`, R12; `24.32 AV_DD + 33.28 DV_DD`), headroom `328.1 mV` typical and `124.2 mV` at the top of the ramp (`+11.6 mV` over Pre, R8); 23 dummy groups (52 fingers) `0.0000 pA` [M].
- Loop: typical `63.80°` (`165.3 kHz`), `ss` `68.90°` (`125.9 kHz`), **`ff/85 °C/3.6 V` `57.54°` (`215.4 kHz`), FAIL against `60°`** (Pre `62.26°`) [M].
- The three FAILs: R1 `+4.83 %` against `1.5 %`; R6 at ff `57.54°` against `60°`; slowest-current sum `2.329 %` against `2.0 %` (Pre `1.956 %`). Not waived; slide 6 shows where they come from [M].

---

## 4. PEX Over 45 PVT Cells

![](fig/ic_source_pex_04_pvt.png)

**45 / 45 PEX PVT cells PASS R2 (≤ 1.0 % about mean), R7 (≤ 60 µs), and R8 (≥ 0 mV headroom)**

- Grid: `5` corners (`tt, ff, ss, fs, sf`, poly resistor tied to process corner, `MIM ss/ff` tied at `ss/ff`) × `0 / 27 / 85 °C` × `3.0 / 3.3 / 3.6 V`, cold start-up `70 µs` transients [U].
- Current error **`+4.25 .. +5.43 %`** (mean `+4.82 %`, spread `1.18 %`); distance from the mean `≤ 0.60 %` (`ff/85 °C/3.3 V`), inside the `1.0 %` R2 gate. The mean itself fails R1 [M].
- Headroom `≥ 124.2 mV` over the 45 cells (`XPLC2` at `ff/85 °C/3.0 V`; `+11.6 mV` over Pre) [M].
- Cold start-up `≤ 29.17 µs` (`fs/85 °C/3.0 V`; Pre `28.12 µs`), limit `60 µs` (R7) [M; U].

---

## 5. Monte Carlo Local Mismatch (Pre vs PEX)

![](fig/ic_source_pex_05_mc.png)

**100 draws with the same seeds (`r = 0.99988`): 3σ = 1.46 % (≤ 2.0 %, R13), slowest start-up 50.9 µs (≤ 60 µs, R7)**

- `ic_source_pex.spice` keeps the schematic's device order, so each seed gives the same draw (seeds `20261029..20261128`): `r = 0.99988` on the current error, `Δ = +3.892 ± 0.013 %` [M].
- Spread: **`σ = 0.488 %` (`3σ = 1.464 %`)** against `0.478 %` (`1.433 %`) Pre; per part (Pre / PEX): OTA loop `0.344 / 0.343 %`, mirror `0.286 / 0.276 %`, switched capacitor `0.012 / 0.011 %` [M].
- Start-up: median `25.08 µs` (Pre `24.32 µs`), slowest **`50.91 µs`**, the same draw `mc_2` as Pre (`49.35 µs`) [M; U].
- **Slowest-current sum (`3σ + (μ − min)_PVT + 2 % × R9`): `2.329 %`, FAIL against `2.0 %`** (Pre `1.956 %`, `+0.373 %`). `+0.361 %` of it (97 %) is the PVT term (`0.574 %` against `0.213 %`): the fixed parasitic capacitance on `ct` does not follow the MIM corner [M; D].

---

## 6. Where the failures come from (single-cut layout)

![](fig/ic_source_pex_06_ablation.png)

**The current error and the phase-margin loss start with the drawn source / drain areas and grow with wiring capacitance**

- Single-cut layout; the steps were not repeated on the two-cut layout (now `+4.83 %`, `57.5°`, `43.7 nA`, `0.0115 LSB`).

- (a) Steps from schematic to layout (schematic, drawn source / drain, 52 dummies, first layout, second layout with Magic, with `kpex`):
  - **Even at `CPEX = 0` (`+drawn S/D`)**, minimum-width `XSA/XSG` shared diffusion junction C (`0.20 µm²`) already lifts `I_err` from `+0.935 % → +1.707 %` (`> 1.5 %` R1 gate), and the 112-finger OTA's S/D junctions consume `−1.15°` (`62.26° → 61.11°`) of the schematic's `2.26°` `loopff` margin [M].
  - Magic and `kpex` on the single-cut layout: current `+4.48 / +4.33 %`, phase margin at ff `57.9 / 58.7°`, ripple `38.2 / 30.2 nA`, noise `0.0219 / 0.0218 LSB`, `DV_DD` power `32.2 / 31.1 µW` [M].
- (b) Ripple, single-cut: moving `XM1C` away from `XMOC` cut it from `215.1 nA` (`0.0566 LSB`, FAIL) to `38.2 nA` (`0.0101 LSB`, PASS) [M].
- **Proposed fixes in `size_ic.py` (not done, not simulated on the two-cut layout)**:
  1. R1 and the slowest-current sum: include about `1.8 fF` on `ct` in the sizing and give `XCU` the same surroundings as the ramp's unit MIMs.
  2. R6 at ff: 4 more `XCG` units (`79 → 83`); estimated `≥ 60.5°` on the single-cut layout, about `+1.2 µs` start-up [D].

---

## Not covered / open

- **Fill and antenna**: density rules (`DCF.1a, DCF.1b, M1.4, M2.4, M3.4, M5.4, MT.3`) are left to the chip-level fill; antenna is 0 on the macro (`runs/analog-top-layout/20261217T175304Z`), not run on this block alone.
- **Resistor local mismatch**: Not modeled in `gf180mcuD` `ppolyf_u_3k` SPICE cards [P]; relies on the uniform 2 × 28-strip array with 7 grounded dummies and the Order-3 Thue–Morse `XRS1:XRS2` sequence.
- **In the macro**: the block benches use an ideal `3.25 µA` bias and a `1.2 V` load. The whole extracted macro, with this layout, was simulated: PASS at tt and ff/0/3.6, FAIL at the ss cells (plate error spread; `runs/analog-top-pex/20261217T181508Z`). The ramp co-simulation used an intermediate extraction of this block (0.577 µA) and has to be re-run.
- **Wiring R**: not in the simulated netlist; bounded by geometry (`τ_ct = 4.53 ps`, `R_vref = 0.0142 %`, `τ_vg = 0.202 ns`, `R_s12 = 0.0066 %`).
