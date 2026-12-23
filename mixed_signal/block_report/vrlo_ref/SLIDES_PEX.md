# V_RLO regulator (`vrlo_ref`) — Post-Layout (PEX) Slides

Block: `mixed_signal/vrlo_ref` (`vrlo_ref.spice`, identical to `Analog_top/analog_top.spice`; 4 ports: `vrlo ib avdd avss`).
Layout & PEX flow: `mixed_signal/analog_layout/vrlo_ref/` (`REPORT.md`, GDS `build/gds/vrlo_ref.gds`, primary drop-in `build/vrlo_ref_pex.spice`, PDK `gf180mcuD` Ciel `792ef670`).
Verification baseline: **Pre-layout 38 / 38 PASS**, **PEX (Rev 2) 39 / 39 PASS** (`analog_layout/vrlo_ref/sim_pex.py`, reproducing all 72-check `SLIDES.md` verification phases plus typical waveform, per-device OP / dummy-off check, and Pre → PEX sensitivity ablation; original `SLIDES.md` and `mixed_signal/vrlo_ref/data/*` retained untouched).

Allocation unit of this block: `1.5 V / 256 = 5.86 mV` ("LSB" below); the Ramp's grid LSB is `6.70 mV` (ADR 0025).
Labels: `[M]` measured (this PEX run), `[U]` user decision, `[P]` PDK / drawn sizes, `[D]` derived, `[A]` assumed.

Data & rebuild: `extract_pex.py` → `data/` asserts every re-derived metric against `analog_layout/vrlo_ref/data/{pre,pex}/summary.json` and `build/layout-signoff.txt`. Rebuild figures inside the container:

```sh
cd mixed_signal/block_report/vrlo_ref
python3 extract_pex.py && for f in fig_pex_*.py; do python3 "$f"; done
```

**Layout revision**: two cuts per connection (2026-12-17). Numbers are for that GDS unless a line says "single-cut".

---

## 1. Layout & Parasitic Breakdown

![](fig/vrlo_ref_pex_01_layout.png)

**Compact 3,855 µm² layout (`1.14×` raw device area): DRC 0, LVS match, dual-sided `P0` gates & M3 `tap` shield**

- Floorplan: **`79.000 × 48.800 µm = 3,855.2 µm²`** (`1.62:1`, `1.14×` bare device area `3,382 µm²`) [D, `vrlo_ref_layout.py`].
  - Left column: **55 + 5** identical `1.00 × 20.00 µm` `ppolyf_u_3k` divider strips (exact 5 nm grid) in 2 × 30 rows inside a continuous 640-contact `avss` guard ring, pure M1 snake, exact 48:7 boundary tap, stacked cleanly under `XCD` (`41.5 × 41.5 µm`, `3.44 pF`, grounded `avss` M4 bottom plate).
  - Bottom-right: **all 11 MOSFETs** (`52` active + `12` hard-off dummies, `0.000 pA` leakage [M]) — `N2` (`XM3:XM4:XM5`) exact `0.0000 µm` 14-finger palindrome, `P0` (`XM1:XM2`) interdigitated 16-finger diffusion (`±0.0729 µm` optimal odd-`nf=7` X centroid, `0.0000 µm` Y, exact 5:5 `d1:g` symmetry) with **dual-sided isolated gate buses** (`vrlo` south, `tap` north, `3.10 µm` apart).
  - Top-right: `XCT` (`22.4 × 22.4 µm`, `1.00 pF`) sits completely above the MOS array (**zero active MOS routing and zero `Via2`/`Via3` beneath either MIM**).
- Signoff: KLayout `gf180mcu.drc` (`all,-density`) **0 violations**, KLayout `gf180mcu.lvs` (`5LM`, `11K`, `MIM B 2f0`, `poly_res=3k`, `--combine`) **match**, `pin_names.py` **25 / 25** devices verified, swapped-pin (`vrlo` ↔ `ib`) control **rejected** [M].
- Dual-extractor PEX: Magic CC (`.ext`, N-well + field-poly, primary) cross-checked against KLayout 5LM `kpex` 2.5D CC (with `65.58 / 18.58 fF` fake M4–M5 MIM overlap deduplicated from `kpex` only): **`0.000 %`** MOS S/D area deviation across all 11 MOS; `vrlo` `34.32 fF` (`30.24 fF` `kpex`), `tap` `21.45 fF`, `g` `17.20 fF`, `d1` `14.56 fF`, `ts` `7.75 fF`, 53 divider nodes `32.30 fF` [M].
- Shielding & RC: Rev 2 dual-sided `P0` gates + grounded `avss` M3 Faraday shield over `tap` M2 cut `C(tap, vrlo)` from `3.07 → 1.03 fF` (Magic, `3.0×`) and `2.01 → 0.30 fF` (`kpex`, `6.7×`); Magic `extresist` splits **0 signal nets**; geometric bounds `R_vrlo_dump = 13.1 Ω`, `R_tap = 21.9 Ω` (`0.0057 %` of `386 kΩ`), `τ_g = 1.10 ps` [M, P].

---

## 2. Typical Waveform (Pre-layout vs PEX)

![](fig/vrlo_ref_pex_02_waveform.png)

**Cold start-up, S1 charge kick, and end-of-ramp dump overlay closely between Pre-layout and PEX**

- Typical `27 °C / 3.3 V` under the 73-unit Ramp (`ramp_simple` `nom` bench, `I_VRLO = 1.528 µA`) [M]:
  - (a) Cold supply `AV_DD 0 → 3.3 V` in `100 ns`: `V_RLO` settles within `0.05 LSB` of `0.4208 V` at **`2.91 µs`** PEX vs `2.87 µs` Pre (`+42 ns`, well inside `T0 = 10 µs` gate and the macro's `60 µs` wait) [M].
  - (b) Four full-scale cells' S1 charge at `TCONN`: `V_RAMP` (`+29.99 mV` peak) and `V_RLO` (`+11.94 mV` PEX vs `+11.37 mV` Pre) transients overlay closely, returning to **`0.1028 mV`** PEX vs `0.0875 mV` Pre at `TR = +300 ns` (`≤ 0.293 mV` gate) [M].
  - (c) End-of-ramp `4.06 pF` dump from `2.17 V` after count 259: `V_RLO` peak **`1.160 V`** PEX vs `1.158 V` Pre (`+2.0 mV`); `V_RAMP` recovers within `0.05 LSB` in **`415 ns`** PEX vs `440 ns` Pre (gate `1,000 ns`) [M].

---

## 3. Results Against the Gates, Noise & PSR

![](fig/vrlo_ref_pex_03_results.png)

**39 / 39 PEX checks PASS; zero DC shift, `−2.0 %` lower noise, `−16 %` smaller S1 kick residual, dump recovery `0.275 mV` against `0.293 mV`**

- Level error `|V_RLO − 7/55 AV_DD|`: typical **`+0.975 mV`**, worst 49-cell **`7.079 mV`** (`ss/85 °C/3.0 V`, `60 %` of `11.72 mV = 2 LSB` gate, R9) — **`0.000 mV`** Pre → PEX shift (exact 5 nm passives) [M]. Power **`36.76 µW`** typ (Pre = PEX), saturation headroom `≥ +0.424 V` (`XM5`), 12 MOS dummies `0.000 pA` [M].
- Dynamic gates (`≤ 0.293 mV = 0.05 LSB` each across all 49 cells): start-up **`0.001 mV`** (Pre `0.000`), S1 kick **`0.104 mV`** (**−16 %** vs Pre `0.124 mV`), `1 µs` dump recovery **`0.275 mV`** (Magic CC; `0.169 mV` `kpex`; Pre `0.141 mV`; red `×` marks Rev 1 `0.392 mV` FAIL before the Rev 2 fix), repeat **`0.125 mV`** (Pre `0.064 mV`) [M].
- Loop phase margin (49 cells × 2 states, gate `≥ 45°`, R12): reset worst **`80.41°`** (Pre worst `87.05°`; typ `85.45°`), ramp worst **`52.29°`** (Pre worst `60.59°`; typ `59.08°`), both at `ff/0 °C/3.6 V` (`+7.3°` margin) [M].
- Integrated noise `1 Hz–1 GHz` (gate `≤ 0.04 LSB`, R11): **`135.8 / 137.9 / 137.9 µV rms`** = **`0.0232 / 0.0235 / 0.0235 LSB`** PEX (`tt / ss85 / ff0`) vs `138.5 / 140.3 / 140.9 µV rms` Pre (**−2.0 %** typical) [M].
- Supply transfer `AV_DD → V_RLO`: **`0.1270`** at `10 Hz` (`= 7/55` exact ratiometric) and **`0.0415`** at `1 MHz` PEX vs `0.0433` Pre (`−4.2 %`) [M].

---

## 4. PEX Over 49 PVT + Span Cells

![](fig/vrlo_ref_pex_04_pvt.png)

**49 / 49 PEX cells PASS every static, dynamic, and stability gate**

- Grid: 45 PVT cells (`5` MOS/res/MIM corners × `0 / 27 / 85 °C` × `3.0 / 3.3 / 3.6 V`) + 4 span cells (`I_B` `0.69 / 1.77×`, `I_RAMP` `0.74 / 1.62×` at typical) [U].
- Level error rises at `85 °C` (`6.3–7.1 mV`, keep-alive PMOS vs shunt NMOS mirror), worst `7.08 mV` at `ss/85 °C/3.0 V` (identical to Pre); `≤ 1.50 mV` at `0 / 27 °C` [M].
- `1 µs` dump recovery peaks at `ss/85 °C/3.0 V` (`0.275 mV` against `0.293 mV`, highest `R_tap × XCT` time constant `~480 ns` amplifying the residual `tap–vrlo` kick); `≤ 0.22 mV` at every cell outside `ss/85 °C` (`0.263 / 0.251 mV` there at 3.3 / 3.6 V) and `0.266 mV` at the `0.69× I_B` span cell. The margin is thin: 6 % [M].
- Phase margin worst at `ff/0 °C/3.6 V` (`80.4°` reset, `52.3°` ramp, highest OTA `g_m` / UGB); real `13.8 µs` ramp at `tt / ss0 / ff85` passes all gates and agrees with forced bench within `≤ 0.050 mV` [M].

---

## 5. Monte Carlo Local Mismatch (Pre vs PEX)

![](fig/vrlo_ref_pex_05_mc.png)

**PEX σ(V_RLO) = 4.593 mV = 0.784 LSB matches Pre-layout (4.592 mV) to 1 µV (`r = 0.99995`)**

- 200 local-mismatch draws at typical / `27 °C` / `3.3 V` (one ngspice process per draw, `.options seed` per draw; draws `0–10` reproduced identically on both Pre and PEX) [M].
- Preserving exact schematic device order in `vrlo_ref_pex.spice` gives exact 1:1 seed correspondence: **`σ_PEX = 4.593 mV`** (`0.7838 LSB`) vs **`σ_Pre = 4.592 mV`** (`0.7836 LSB`), mean `+0.328 mV` vs `+0.330 mV`, mismatch-free `+0.975 mV` [M].
- Worst systematic + `3σ = 7.08 + 3 × 4.59 = 20.86 mV = 3.56 LSB` (unchanged from `SLIDES.md`) [D].
- Divider strips (`ppolyf_u_3k`) carry global corner variation only in PDK SPICE models [P]; physical ratio matching relies on the 2 × 30-strip uniform array + 5 end dummies + continuous `avss` guard ring.

---

## 6. Sensitivity Ablation, Rev 1 → Rev 2 Fix & Frozen Macro Verification

![](fig/vrlo_ref_pex_06_sens_macro.png)

**PEX closed-loop catch turned a `0.392 mV` Rev 1 fail into `39 / 39` PASS; macro codes 4 / 4 exact**

- (a) **Pre → PEX physical ablation (`pre → +drawn S/D → +12 dummies → Rev 1 Magic → Rev 2 Magic` vs `kpex 2.5D`)**:
  - Worst `PM_ramp` (`ff/0 °C/3.6 V`) shifts from `60.59°` → `58.94°` (`−1.65°` drawn S/D) → `57.64°` (`−1.30°` dummies) → **`52.29°`** (`−5.35°` Magic CC on `g/d1/g–vrlo`) vs **`53.82°`** (`kpex` 2.5D CC, within `1.6°`); `+7.3°` above the `45°` gate [M].
  - **Rev 1 → Rev 2 closed-loop fix**: Rev 1's shared north gate channel on `P0` created `3.07 fF` (`2.01 fF` `kpex`) between `vrlo` and `tap`, kicking `tap` during the `+0.825 V` dump and causing `0.392 mV` recovery (`40/49` pass, **FAIL**). Splitting `XM1` (`vrlo`) south and `XM2` (`tap`) north of `P0` + adding a grounded M3 shield over `tap` M2 cut `C(tap, vrlo)` to `1.03 fF` (Magic) / `0.30 fF` (`kpex`) with **0 % area growth**, bringing `1 µs` recovery down to **`0.275 mV`** (Magic) / **`0.169 mV`** (`kpex`) — **49 / 49 PASS** [M].
- (b) **Frozen v5 macro (`ref_analog_top`, typical, real vs ideal `V_RLO`)**:
  - Four-cell ADC codes: **`17 / 79 / 157 / 235` ideal = Pre = PEX** (`0` code difference) [M].
  - Common pedestal shift **`−0.1482 LSB`** (Pre `−0.1515 LSB`), pedestal spread **`0.0013 LSB`** (`≤ 0.05`), S1 kick residual **`−0.0007 LSB`** (`≤ 0.05`, block bench conservative by `1.75×`), two-record repeat diff **`0.0042 LSB`** (`≤ 0.05`), dump peak `1.1405 V` (Pre `1.1387 V`) [M].

---

## Not covered / open

- **Chip-level fill & antenna**: density rules (`DCF.1a, DCF.1b, M1.4, M2.4, M3.4`) are left to the chip-level fill; antenna is 0 on the macro (`runs/analog-top-layout/20261217T175304Z`), not run on this block alone.
- **Resistor local mismatch**: Not modeled in `gf180mcuD` `ppolyf_u_3k` SPICE cards [P]; relies on the matched 2 × 30-strip layout with 5 dummies and `avss` guard ring.
- **Macro version & bias**: As in `SLIDES.md`, the 49-cell block benches use the 4 pF `ramp_gen/ramp_simple` load and ideal `I_B = 1.37 µA`, and the real-vs-ideal macro comparison uses the frozen v5 `ref_analog_top` at typical. The whole extracted macro was simulated on 2026-12-17: PASS at tt and ff/0/3.6, FAIL at the ss cells (plate error spread, `runs/analog-top-pex/20261217T181508Z`).
- **Wiring R in transient**: Magic `extresist` splits `0` signal nets; wiring R is bounded analytically (`R_vrlo_dump = 13.1 Ω`, `R_tap = 21.9 Ω = 0.0057 %`, `τ_g = 1.10 ps`) rather than back-annotated into transient decks.
