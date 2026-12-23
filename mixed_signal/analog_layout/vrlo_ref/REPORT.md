# `vrlo_ref` — Layout, Dual-Extractor PEX & Post-Layout Verification Report

- **Cell**: `vrlo_ref` (`mixed_signal/vrlo_ref/vrlo_ref.spice`, identical to `Analog_top/analog_top.spice`; 4 ports: `vrlo ib avdd avss`)
- **Process / PDK**: GlobalFoundries `gf180mcuD` (5LM, 11K top metal, MIM option B 2.0 fF/µm², high-R poly option `ppolyf_u_3k`, Ciel commit `792ef670`)
- **Final GDS**: [`build/gds/vrlo_ref.gds`](build/gds/vrlo_ref.gds) (`79.000 × 48.800 µm = 3,855.2 µm²`, SHA-256 `bf9fbbf27081d2bb`; cut-redundancy revision of 2026-12-16, §8. Sections 1–6 give the Rev 2 numbers of 2026-12-01, SHA-256 `ea404ccd700088e2`; §8 gives what changed)
- **Primary PEX drop-in**: [`build/vrlo_ref_pex.spice`](build/vrlo_ref_pex.spice) (plus loop-broken [`build/vrlo_ref_pex_lb.spice`](build/vrlo_ref_pex_lb.spice) and `kpex` cross-check [`build/vrlo_ref_pex_kpex.spice`](build/vrlo_ref_pex_kpex.spice))
- **Signoff & Verification Verdict**:
  - **KLayout DRC** (`gf180mcu.drc`, `all,-density`): **0 violations** (`5` chip-level density rules waived at cell level: `DCF.1a, DCF.1b, M1.4, M2.4, M3.4`)
  - **KLayout LVS** (`gf180mcu.lvs`, `5LM`, `11K`, `MIM B 2f0`, `poly_res=3k`, `--combine`): **match** (`25/25` device net names verified, `0` unmatched, `0` short; `vrlo` ↔ `ib` swapped negative control **rejected**: `mismatch`, `7` unmatched, `9` short)
  - **Pre-layout simulation** (`sim_pex.py` across all `SLIDES.md` phases + waveform + OP device check): **38 / 38 PASS (0 FAIL)**
  - **PEX simulation** (Rev 2, same suite + dummy-off check): **39 / 39 PASS (0 FAIL)**

---

## 1. Circuit Inventory & Physical Floorplan

`vrlo_ref` is a ratiometric shunt voltage regulator holding the ADC ramp reset floor at `7/55 AVDD = 0.4200 V` (at `3.3 V`). Every passive dimension in `vrlo_ref.spice` lies **exactly on the 5 nm manufacturing grid** (zero quantization error):

| Group | Devices | Model | Drawn Size | Active Units | Dummies | Matching / Placement |
| :--- | :--- | :--- | :--- | ---: | ---: | :--- |
| Divider | `XR1..XR48` (top), `XR49..XR55` (bot) | `ppolyf_u_3k` | `1.00 × 20.00 µm` | 55 strips | 5 end strips | 2 × 30-strip array in continuous `avss` guard ring, pure M1 snake, exact 48:7 boundary tap |
| Decap / Filter | `XCD` (`vrlo–avss`), `XCT` (`tap–avss`) | `cap_mim_2f0_m4m5_noshield` | `41.50²` / `22.40² µm²` | 2 MIMs | — | `avss` M4 bottom-plate shield; `XCD` over divider, `XCT` above MOS; **0 `Via2`/`Via3` under `FuseTop`** |
| Shunt | `XMS` (`N0`, `N1`) | `nfet_03v3` | `L=1.0`, `W_f=1.0 µm` | 18 fingers (`9+9`) | 4 (`2+2`) | 2 aligned rows beside `XCD`, low-R `1.0 µm` M3 `vrlo` trunk & `2×3` `Via4→Via3` stack |
| OTA NMOS mirror | `XM3` (6), `XM4` (4), `XM5` (2) (`N2`) | `nfet_03v3` | `L=1.0`, `W_f=1.0 µm` | 12 fingers | 2 | **14-finger mirror-symmetric palindrome**, exact **`0.0000 µm`** X & Y centroid error |
| Bias NMOS mirror | `XMBN` (1), `XMBN2` (1) (`N3`) | `nfet_03v3` | `L=1.0`, `W_f=1.0 µm` | 2 fingers | 2 | Shared central `avss` source, pure M1 diode tie, `ib` M3 pin at bottom-right |
| OTA PMOS pair | `XM1` (7), `XM2` (7) (`P0`) | `pfet_03v3` | `L=0.5`, `W_f=2.0 µm` | 14 fingers | 2 | Continuous 16-finger interdigitated diffusion (`±0.0729 µm` optimal odd-`nf=7` X centroid, `0.0000 µm` Y, exact 5:5 `d1:g` drain symmetry); **dual-sided isolated gates** (`vrlo` south, `tap` north) |
| Bias PMOS mirror | `XMBP` (1), `XMT` (2), `XMK` (3) (`P1`) | `pfet_03v3` | `L=1.0`, `W_f=2.0 µm` | 6 fingers | 2 | Continuous 8-finger diffusion sharing the single PMOS N-well with `P0` |

### Area Packing Efficiency
- Bare sum of schematic device areas (`sizing.json`): `3,382.0 µm²` (`MOS 58.0 + poly 1,100.0 + MIM 2,224.0 µm²`).
- Full DRC/LVS-clean cell footprint: **`79.000 × 48.800 µm = 3,855.2 µm²`** (**`1.14×`** raw device area, `1.62:1` aspect ratio), including the continuous 640-contact guard ring and substrate/well taps, 12 hard-off MOS dummies, 5 dummy poly strips, M4 power straps, and all routing.
- Stacking `XCD` (`41.5 × 41.5 µm`) directly over the M1-only 2-row resistor divider (`44.5 × 44.5 µm` poly footprint) saves `~1,720 µm²` while keeping **zero active MOS or OTA wiring beneath either MIM capacitor** (`XCT` sits above the PMOS N-well in the top-right quadrant).

| Full 5LM Layout (`assets/vrlo_ref.png`) | Active Devices & M1–M3 Routing (`assets/vrlo_ref_nomim.png`) |
| :---: | :---: |
| ![vrlo_ref full](assets/vrlo_ref.png) | ![vrlo_ref active](assets/vrlo_ref_nomim.png) |

---

## 2. Signoff Summary

Generated headlessly by [`run_layout.sh`](run_layout.sh) (full log in [`build/layout-signoff.txt`](build/layout-signoff.txt)):

| Check | Tool / Deck | Result | Details |
| :--- | :--- | :--- | :--- |
| Device & finger match | `build.py` vs `vrlo_ref.spice` | **PASS** | `11` MOS (`52` active + `12` dummy fingers), `55 + 5` `ppolyf_u_3k`, `2` MIMs; `0` mismatches |
| Centroid matching | `vrlo_ref_layout.py` | **PASS** | `XM3/XM4/XM5`: `0.0000 µm` (X & Y); `XM1/XM2`: `±0.0729 µm` (X), `0.0000 µm` (Y) |
| DRC (`all,-density`) | KLayout `gf180mcu.drc` (`gf180mcuD`, deep) | **0 violations** | `none` (`HRES.1..12b`, `MIMTM.1..11`, `CO.*`, `V*.*`, `M1..MT` all 0) |
| DRC (`density`, record) | KLayout `gf180mcu.drc` (`density`) | 5 rules (waived) | `DCF.1a, DCF.1b, M1.4, M2.4, M3.4` (chip-top dummy fill) |
| LVS | KLayout `gf180mcu.lvs` (`5LM`, `11K`, `MIM B 2f0`, `poly_res=3k`, `--combine`) | **match** | Note: `run_lvs.py --variant=D` hardcodes `poly_res=1k`; invoking unmodified `gf180mcu.lvs` with `poly_res=3k` extracts exact `ppolyf_u_3k` |
| Device net-name check | `pin_names.py` | **PASS** | `25 / 25` combined devices (`20` MOS, `3` resistor groups `48:7 + 5D`, `2` MIM), `0` unmatched, `0` short |
| Swapped-pin control | `vrlo` ↔ `ib` label swap (`--control`) | **REJECTED** | LVS `mismatch`, `7` unmatched, `9` short |

---

## 3. Dual-Extractor PEX & RC Check

Extraction runs in [`run_extract.sh`](run_extract.sh) / [`extract.py`](extract.py) using two independent extractors:

1. **Primary — Official PDK Magic CC** (`gf180mcuD.magicrc`, parsing raw `.ext` directly to avoid `ext2spice` shorted-dummy diffusion and `ext2spice lvs` ground-cap bugs):
   - Physically models N-well shielding to `avdd` on `P0/P1` and separates field-poly coupling from active MOS gate channels.
   - **Important MIM-plane behavior verified in `gf180mcuD.tech`**: Magic paints `*mimcap` (top-plate net) onto the `metal4` plane (`paint mimcap m4 mimcap`), so `M5` over `*mimcap` is same-net and Magic raw `.ext` **already excludes** the MIM parallel-plate overlap. Conversely, KLayout 5LM LVS keeps `metal4_con` (`avss`) solid underneath `FuseTop`, so `kpex` adds `65.575 fF` (`XCD`) and `18.575 fF` (`XCT`) of fake M4–M5 ILD overlap that must be deduplicated from `kpex` only.
   - Walks both unlabelled series divider branches (`avdd → r1..r47 → tap` and `tap → r49..r54 → avss`) so all **53 internal divider nodes** retain their distributed parasitic capacitance (`32.28 fF` total across 53 nodes) in `vrlo_ref_pex.spice`.
2. **Cross-check — KLayout 5LM (`poly_res=3k`) LVSDB + `kpex` 2.5D CC (v0.3.12)**:
   - Uncombined LVS matches all `64` MOS fingers, `60` `ppolyf_u_3k` strips, and `2` MIMs (`match`), with `0` stray nets.
   - KLayout vs Magic drawn S/D area agreement across all `11` schematic MOSFETs: **`0.000000 %`** maximum deviation.

### Extracted Parasitic Capacitance Summary (Rev 2)

| Net | Role | Magic CC (primary) [fF] | `kpex` 2.5D CC (dedup) [fF] | Dominant Coupling Partners (Magic CC) |
| :--- | :--- | ---: | ---: | :--- |
| `vrlo` | Output / decap (`3,445 fF XCD`) | **31.95** | 28.41 | `avss` `19.95`, `avdd` `4.03`, `g` `2.37`, `tap` `1.13`, `d1` `1.05` |
| `tap` | Divider tap (`1,004 fF XCT`) | **20.48** | 15.04 | `avss` `14.14`, `avdd` `2.47`, `vrlo` `1.13`, `pb` `0.74` |
| `g` | Shunt gate / OTA output | **16.02** | 10.31 | `avss` `8.40`, `vrlo` `2.37`, `ts` `2.35`, `d1` `1.53`, `avdd` `0.83` |
| `d1` | OTA mirror diode node | **13.35** | 10.78 | `avss` `6.96`, `ts` `2.21`, `g` `1.53`, `vrlo` `1.05`, `avdd` `0.96` |
| `ts` | OTA tail source | **6.76** | 6.61 | `g` `2.35`, `d1` `2.21`, `vrlo` `0.82`, `avdd` `0.37` |
| `pb` | PMOS bias mirror gate | **6.54** | 4.28 | `avdd` `3.68`, `avss` `1.20`, `tap` `0.74` |
| `ib` | Bias current input | **2.56** | 1.97 | `avss` `1.86` |
| `r1..r54` | 53 internal divider nodes (sum) | **32.28** | 17.11 | Distributed `~0.61 fF`/node to `avss` guard ring & `XCD` shield |
| **Total** | **216 capacitors (`> 0.1 aF`)** | **144.82** | **91.67** | Symmetric OTA coupling: `d1–ts = 2.21 fF` vs `g–ts = 2.35 fF` |

### Wiring Resistance & RC Check
- **Magic `extresist` (`tolerance 10`, `rthresh 1 Ω`)**: Splits **`0` signal nets** (`none`; only `avdd` 29 segments and `avss` 100 substrate/guard-ring segments).
- **Analytic geometric bounds**:
  - `vrlo` dump path (`XCD` M5 → `2×3` Via4/Via3 → `1.0 µm` M3 → `2×1` Via2 → `0.48 µm` M2 → `XMS`): **`13.7 Ω`** (`13.7 mV` peak drop at `1 mA` dump, `< 1.1 %` of the `1.25 V` peak, decaying to `0` well before `1 µs`).
  - `tap` path: **`36.9 Ω`** (**`0.0096 %`** of the `386 kΩ` divider tap impedance).
  - OTA internal nodes `g` / `d1`: **`R ≤ 93.9 Ω`**, giving **`τ_g = 1.50 ps`**, **`τ_d1 = 1.25 ps`** (`> 10,000×` faster than the `4.9–9.0 MHz` UGB).
  - DC supply rail bound (`15 µA`): **`167 µV`**.

---

## 4. Closed-Loop Layout Optimization: Rev 1 → Rev 2 (`tap–vrlo` Coupling Catch)

A central benefit of running full post-layout PEX verification was catching a real dynamic coupling mechanism that passed 0 DRC and LVS match cleanly in Rev 1:

1. **Root cause in Rev 1**: In Rev 1, `P0` (`XM1:XM2`) placed both active gate buses on the north side of `P0` (`XM1`/`vrlo` at `y = 16.05 µm`, `XM2`/`tap` at `y = 16.75 µm`, `0.32 µm` M1 gap), with `XM2`'s 7 poly fingers crossing directly under the `vrlo` M1 bus. This produced **`C_tap_vrlo = 3.07 fF`** (`2.01 fF` `kpex`, `89 %` from M1 sidewall + poly-M1 crossover). During the `+0.825 V` end-of-ramp dump on `vrlo`, that `3.07 fF` capacitive divider kicked the high-impedance `tap` node (`R_tap = 386 kΩ`, `XCT = 1.0 pF`, `τ_tap ≈ 480 ns` at `ss` `res_ss`) upward by `~+2.5 mV`, leaving **`0.392 mV`** (`40/49` cells pass, **FAIL** `0.293 mV = 0.05 LSB` gate) at `ss/85 °C/3.0 V` after `1 µs`.
2. **Rev 2 fix (zero area penalty, exact same `79.0 × 48.8 µm` box)**:
   - Shifted `P0` active diffusion `+0.75 µm` upward and split the two gate buses to **opposite sides of `P0`**: `XM1` (`vrlo`) exits **south** (`y = 13.70 µm`) and `XM2` (`tap`) exits **north** (`y = 16.80 µm`), separated by `3.10 µm` across the active diffusion and three M2 tracks (`d1/ts/g`), with zero parallel M1 and zero poly-to-M1 crossover.
   - Added a grounded `avss` **M3 Faraday shield** (`1.40 µm` wide) directly over the `tap` M2 escape under `XCD`, tied outside `XCD` to the right guard ring at `(50.50, 22.85)` (zero `Via2` under `FuseTop`).

| Metric | Pre-layout | Rev 1 PEX (Magic) | Rev 2 PEX (Magic) | Rev 2 PEX (`kpex`) | Gate |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `C(tap, vrlo)` [fF] | 0.00 | 3.071 | **1.131** (−63 %) | **0.352** (−82 %) | — |
| `1 µs` dump recovery `rec` (`ss/85 °C/3.0 V`) [mV] | 0.141 | **0.392 (FAIL)** | **0.277 (PASS)** | **0.170 (PASS)** | `≤ 0.293 mV` |
| `rec` 49-cell pass count | 49 / 49 | 40 / 49 | **49 / 49** | 49 / 49 | 49 / 49 |
| Record-to-record `rep` (`ss/85 °C/3.0 V`) [mV] | 0.064 | 0.178 | **0.126 (PASS)** | — | `≤ 0.293 mV` |
| Cell area [µm²] | — | 3,855.2 | **3,855.2 (+0.0 %)** | 3,855.2 | — |

*(Note: Rev 2's remaining `1.13 fF` in Magic vs `0.35 fF` in `kpex` is dominated by the intrinsic `0.43 fF` poly-to-poly sidewall + `0.21 fF` M1-to-poly fringe between the 7 tightly interdigitated `XM1`/`XM2` gate fingers inside `P0`.)*

---

## 5. Pre-layout vs PEX Verification Results

All simulations ran identically through [`run_pex.sh`](run_pex.sh) / [`sim_pex.py`](sim_pex.py) on `gf180mcuD` (`792ef670`), preserving `mixed_signal/vrlo_ref/data/*` untouched:

| Phase & Metric | Pre-layout | PEX (Rev 2) | Δ (PEX − Pre) | Gate | Verdict |
| :--- | ---: | ---: | ---: | :--- | :---: |
| **OP**: typ `V_RLO − 7/55 AVDD` [mV] | +0.975 | +0.975 | 0.000 | `≤ 11.72` | **PASS** |
| **OP**: worst 49-cell `|V_RLO − 7/55 AVDD|` [mV] | 7.079 (`ss/85/3.0`) | 7.079 (`ss/85/3.0`) | 0.000 | `≤ 11.72` (2 LSB) | **PASS** |
| **OP**: typ power (incl. `I_B`) [µW] | 36.76 | 36.76 | 0.00 | report | **PASS** |
| **OP**: worst headroom `XMT/XMK/XM1/XM2/XM5` [V] | `+1.07/+2.40/+0.69/+0.68/+0.42` | `+1.07/+2.40/+0.69/+0.68/+0.42` | 0.000 | `≥ 0` | **PASS** |
| **OP**: dummy leakage max `|Id|` (`12` fingers) [pA] | — | **0.000** | — | `< 1 pA` | **PASS** |
| **Tran (49 cells)**: start-up at `T0 = 10 µs` [mV] | 0.0000 | 0.0010 (`ss/27/3.0`) | +0.0010 | `≤ 0.293` (0.05 LSB) | **PASS** |
| **Tran (49 cells)**: S1 kick residual at `TR` [mV] | 0.1240 (`ss/85/3.0`) | **0.1050** (`ss/85/3.0`) | **−0.0190** | `≤ 0.293` (0.05 LSB) | **PASS** |
| **Tran (49 cells)**: recovery `1 µs` after dump [mV] | 0.1410 (`ss/85/3.0`) | **0.2770** (`ss/85/3.0`) | +0.1360 | `≤ 0.293` (0.05 LSB) | **PASS** |
| **Tran (49 cells)**: record 2 − record 1 `rep` [mV] | 0.0640 (`ss/85/3.0`) | **0.1260** (`ss/85/3.0`) | +0.0620 | `≤ 0.293` (0.05 LSB) | **PASS** |
| **Tran (49 cells)**: dump peak max `V_RLO` [V] | 1.2444 (`ff/85/3.6`) | 1.2454 (`ff/85/3.6`) | +0.0010 | report | **PASS** |
| **Loop (49 cells)**: `PM_reset` min / typ [°] | 87.05 / 90.80 | **80.73 / 85.71** | −6.32 / −5.09 | `≥ 45°` | **PASS** |
| **Loop (49 cells)**: `PM_ramp` min / typ [°] | 60.59 / 66.72 | **52.62 / 59.40** | −7.97 / −7.32 | `≥ 45°` | **PASS** |
| **Loop (49 cells)**: `UGB_reset` / `UGB_ramp` typ [MHz] | 5.01 / 9.67 | 4.87 / 9.02 | −2.9 % / −6.7 % | report | **PASS** |
| **Real 13.8 µs ramp (3 corners)**: worst `rec` / `rep` [mV] | 0.075 / 0.037 | 0.143 / 0.071 | +0.068 / +0.034 | `≤ 0.293` | **PASS** |
| **Real vs forced agreement**: max `|Δrec|, |Δrep|` [mV] | 0.020 / 0.010 | 0.050 / 0.025 | +0.030 / +0.015 | `≤ 0.293` | **PASS** |
| **Noise (`1 Hz–1 GHz`)**: `tt / ss85 / ff0` [µV rms] | `138.5 / 140.3 / 140.9` | **`136.0 / 138.0 / 138.1`** | **−1.8 %** | `≤ 234.4` (0.04 LSB) | **PASS** |
| **PSR (`AVDD → vrlo`, typ)**: `10 Hz / 1 MHz` [V/V] | `0.1270 / 0.0433` | `0.1270 / 0.0416` | `0.0 % / −3.8 %` | ratiometric | **PASS** |
| **MC (200 draws)**: `σ(V_RLO)` [mV / LSB] | `4.592` (`0.7836`) | **`4.593`** (`0.7838`) | +0.001 | `≤ 5.86` (1.0 LSB) | **PASS** |
| **Frozen v5 macro**: codes (`4` cells, real vs ideal) | `17 / 79 / 157 / 235` | **`17 / 79 / 157 / 235`** | `0` codes | `|Δ| ≤ 1` | **PASS** |
| **Frozen v5 macro**: pedestal spread / S1 kick / repeat [LSB] | `0.0011 / -0.0003 / 0.0060` | **`0.0013 / -0.0007 / 0.0041`** | negligible | `≤ 0.05` each | **PASS** |
| **Total checks** | **38 / 38 PASS** | **39 / 39 PASS** | — | 0 FAIL | **PASS** |

---

## 6. Sensitivity Ablation & Extractor Cross-Check

Evaluating five progressive netlists (`pre` → `+drawn S/D` → `+12 dummies` → `+Magic CC (PEX)` vs `+kpex 2.5D CC`) separates every physical effect cleanly:

| Stage | Typ `PM_rst` [°] | Typ `PM_rmp` [°] | Worst `PM_rmp` (`ff/0/3.6`) [°] | Typ Noise [µV] | `rec` (`ss/85/3.0`) [mV] | `kick` (`ss/85/3.0`) [mV] |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1. `pre` (schematic) | 90.80 | 66.72 | 60.59 | 138.53 | 0.141 | 0.124 |
| 2. `+drawn S/D` (KLayout exact) | 89.88 | 65.24 | 58.95 | 138.11 | 0.141 | 0.121 |
| 3. `+12 dummies` (hard-off) | 89.12 | 64.05 | 57.64 | 137.72 | 0.141 | 0.118 |
| 4. **`+Magic CC` (primary PEX)** | **85.71** | **59.40** | **52.62** | **135.95** | **0.277** | **0.105** |
| 5. `+kpex 2.5D CC` (cross-check) | 86.86 | 60.90 | 54.20 | 136.45 | 0.170 | 0.110 |

- **Phase margin attribution (`−7.97°` on worst `PM_ramp`)**: drawn S/D junctions account for `−1.64°`, dummy drain junctions `−1.31°`, and extracted wiring capacitance on `g` (`16.0 fF`) / `d1` (`13.4 fF`) / `g–vrlo` (`2.37 fF`) `−5.02°`. Magic CC and `kpex` 2.5D CC agree to within **`1.5°`** on PM and **`0.5 µV`** on noise (`+7.6°` margin above the `45°` gate at the worst corner).
- **Noise improvement (`−1.8 %`)**: Extra `vrlo` (`+31.9 fF`), `tap` (`+20.5 fF`), and internal OTA capacitance modestly lowers the closed-loop noise bandwidth, improving integrated noise across all three corners.

---

## 7. Open Items & Reproducibility

- **Chip-level fill & antenna**: `gf180mcu.drc` density rules (`DCF.1a, DCF.1b, M1.4, M2.4, M3.4`) are waived for chip-top dummy fill; standalone antenna DRC is deferred to chip-top integration.
- **Resistor local mismatch**: `gf180mcuD` `ppolyf_u_3k` models global corner variation only; physical divider ratio accuracy relies on the 2 × 30-strip uniform array, 5 end dummies, continuous `avss` guard ring, and grounded `XCD` M4 shield.
- **Reproduce end-to-end**:
  ```sh
  ./mixed_signal/analog_layout/vrlo_ref/run_layout.sh    # GDS, renders, DRC, LVS, pin check, control
  ./mixed_signal/analog_layout/vrlo_ref/run_extract.sh   # Magic CC + kpex 2.5D CC + Magic RC
  ./mixed_signal/analog_layout/vrlo_ref/run_pex.sh       # 38 Pre + 39 PEX + sensitivity ablation
  ```

---

## 8. Cut redundancy (2026-12-16)

The macro audit (`Analog_top/AUDIT.md`, row 6 and row 8) found one cut per via and one contact per
gate head. The generator now draws two. Outline, pins, device sizes, finger order, dummies, MIMs and
the divider are unchanged. The previous generator, GDS, signoff, extraction and simulation summaries
are in [`data/prev_single_cut/`](data/prev_single_cut/).

**Census** (`cut_census.py`, printed into `build/layout-signoff.txt`; a connection = the cuts inside
one connected overlap region of the lower and the upper conductor):

| Class | Before: 1 cut / 2 / more | After: 1 cut / 2 / more |
| :--- | :---: | :---: |
| Gate contact (poly head) | 64 / 0 / 0 | **0** / 64 / 0 |
| Divider head contact | 0 / 120 / 0 | 0 / 120 / 0 |
| S/D and tap contact | 0 / 44 / 32 | 0 / 44 / 32 |
| Via1 | 57 / 0 / 6 | **0** / 55 / 6 |
| Via2 | 17 / 2 / 6 | **0** / 19 / 6 |
| Via3 | 0 / 0 / 8 | 0 / 0 / 8 |
| Via4 (plates, straps) | 0 / 0 / 10 | 0 / 0 / 10 |
| **Single-cut connections** | **138** | **0** |

Remaining single-cut connections: none.

What was changed in `vrlo_ref_layout.py`:

- `via()` draws two cuts 0.52 um apart on one 0.38 x 0.90 um pad. S/D columns carry the pair
  horizontally on their M2 track (three tracks at 0.70 um pitch leave no room for a vertical pair);
  line-to-track Via2 pairs lie along the track. Node `g`: the XMS gate bridge has a vertical Via1 +
  Via2 pair, the N2 and P0 `g` tracks a Via2 pair each (was 1 Via1 + 1 Via2 with 17 terminals
  behind). `d1`: both Via2 are pairs. XM1's gate bus: Via1 pair + Via2 pair.
- End S/D columns: the pair sits 0.20 um inward so the M1 pad clears the dummy gate tie. In P0 (1.02 um
  column pitch) the two outer columns (the dummy's outer S/D, same net as the next column) join the
  neighbour's 2-cut pad on M1 across the dummy gate instead of an own pair (`V1.2a`).
- Gate heads, L = 1.0 um rows (N0..N3, P1, 48 heads): two contacts inside the existing 1.0 um head at
  +-0.235 um; on the 10 dummy heads the pair is shifted 0.085 um outward so its M1 clears the
  neighbouring strap by 0.24 um.
- Gate heads, P0 (XM1 / XM2, L = 0.5 um, 16 heads): the head is widened from 0.50 to 0.83 um, even
  fingers to the left and odd fingers to the right, which is mirror symmetric about the row centre
  and identical for XM1 and XM2 (7 heads each, 2 contacts each). To keep `PL.2` to the other device's
  end caps the two head rows moved 0.15 um away from the diffusion (XM1 south 13.70 -> 13.55,
  XM2 north 16.80 -> 16.95; generator coordinates), still 3.40 um apart.
- The shield tie on the right guard ring is a vertical pair placed below the old cut, so the 0.37 um to
  the `tap` M2 is kept.
- The two N0 / N1 `vrlo` Via2 at +-0.31 um were already one 2-cut connection; kept.

**Matching.** The same change on every finger of each matched group: XM3 / XM4 / XM5 (12 heads, pair at
+-0.235), XMBN / XMBN2, XMBP / XMT / XMK likewise; XM1 / XM2 mirrored. All 60 divider strips (55 + 5
dummies) keep their identical heads with 2 contacts each (120 head connections, 0 with one cut). Centroids
unchanged (`XM3/XM4/XM5` 0.0000 um; `XM1/XM2` +-0.0729 um, 0.146 um apart).

**XM1 / XM2 drain split, not changed.** Both devices have four drain columns (three shared by two
fingers, one shared with a dummy), mirror images of each other. The audit's 4/3 against 3/4 is the
drain-left / drain-right orientation count; with 7 fingers per device it cannot be equal, and making
both 4/3 needs a different finger order, which also gives up the mirror placement. Left as recorded.

**Signoff** (`run_layout.sh`, `build/layout-signoff.txt`): DRC `all,-density` 0; density rules the same
five; LVS match, 25 / 25 device net names, same device counts (11 MOS + 12 dummy fingers, 55 + 5
strips, 2 MIMs); swapped-pin control rejected (mismatch, 7 unmatched, 9 short). Outline 79.000 x
48.800 um; every label and pin shape at the same coordinates (`build/pins.txt` against
`data/prev_single_cut/pins_prev.txt`: identical).

**Extraction** (`run_extract.sh`, Magic CC primary / kpex):

| Net | Before [fF] | After [fF] |
| :--- | ---: | ---: |
| `vrlo` | 31.95 / 28.41 | 34.32 / 30.24 |
| `tap` | 20.48 / 15.04 | 21.45 / 15.43 |
| `g` | 16.02 / 10.31 | 17.20 / 11.52 |
| `d1` | 13.35 / 10.78 | 14.56 / 12.09 |
| `ts` | 6.76 / 6.61 | 7.75 / 7.62 |
| `pb` | 6.54 / 4.28 | 7.38 / 5.09 |
| `ib` | 2.56 / 1.97 | 2.83 / 2.26 |
| `C(tap, vrlo)` | 1.131 / 0.352 | 1.035 / 0.298 |
| `C(g, vrlo)` | 2.373 / 1.536 | 2.785 / 1.882 |
| `C(d1, ts)` / `C(g, ts)` | 2.209 / 2.348 | 2.534 / 2.677 |
| Total | 144.82 / 91.67 | 150.61 / 96.60 |

The geometric R bounds in `extract.py` now count two cuts: `tap` path 21.9 ohm, OTA nodes <= 63.9
ohm, `vrlo` dump path 13.1 ohm (were 36.9 / 93.9 / 13.7).

**Post-layout simulation** (`JOBS=4 ./run_pex.sh`, all phases `op opdev tran loop ramp noise mc macro
wave sens`, both variants; 36 min): pre 38 / 38 PASS, PEX **39 / 39 PASS**.

| Metric (PEX, Magic CC) | Before | After | Gate |
| :--- | ---: | ---: | :--- |
| Level error typ / worst of 49 cells [mV] | +0.975 / 7.079 | +0.975 / 7.079 | <= 11.72 |
| S1 kick residual at TR, worst [mV] | 0.105 | 0.104 | <= 0.293 |
| Recovery 1 us after the dump, worst [mV] | 0.277 | 0.275 | <= 0.293 |
| Record 2 - record 1, worst [mV] | 0.126 | 0.125 | <= 0.293 |
| Real ramp: worst rec / rep [mV] | 0.143 / 0.071 | 0.142 / 0.071 | <= 0.293 |
| PM reset, min / typ [deg] | 80.73 / 85.71 | 80.41 / 85.45 | >= 45 |
| PM ramp, min / typ [deg] | 52.62 / 59.40 | 52.29 / 59.08 | >= 45 |
| Noise tt / ss85 / ff0 [uV rms] | 135.95 / 138.01 / 138.12 | 135.79 / 137.87 / 137.95 | <= 234.4 |
| MC sigma (200 draws) [mV] | 4.593 | 4.593 | <= 5.86 |
| Macro codes; pedestal spread / kick / repeat [LSB] | 17 / 79 / 157 / 235; 0.0013 / -0.0007 / 0.0041 | same codes; 0.0013 / -0.0007 / 0.0042 | codes +-1; <= 0.05 |

The recovery margin (0.275 against 0.293 mV at ss / 85 C / 3.0 V) is as thin as it was in Rev 2.

Reproduce: the three commands of §7; `./run_census.sh <gds> <name> <out>` runs the census on any GDS.
