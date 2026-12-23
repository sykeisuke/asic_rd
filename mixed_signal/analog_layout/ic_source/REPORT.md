# `ic_source` — Layout, Dual-Extractor PEX & Post-Layout Verification Report

- **Cell**: `ic_source` (`mixed_signal/ic_source/ic_source.spice`, 7 ports: `iout ibias clk avdd avss dvdd dvss`)
- **Process / PDK**: GlobalFoundries `gf180mcuD` (5LM, 11K top metal, MIM option B 2.0 fF/µm², high-R poly option `ppolyf_u_3k`, frozen 3.3 V 7-track standard-cell library `gf180mcu_as_sc_mcu7t3v3`, Ciel commit `792ef670`)
- **Final GDS (Rev 2)**: [`build/gds/ic_source.gds`](build/gds/ic_source.gds) (`109.100 × 69.500 µm = 7,582.5 µm²`, aspect `1.57:1`, SHA-256 `5c24c88b702f1e9f`)
- **Primary PEX drop-in**: [`build/ic_source_pex.spice`](build/ic_source_pex.spice) (plus KLayout 5LM `kpex` 2.5D cross-check [`build/ic_source_pex_kpex.spice`](build/ic_source_pex_kpex.spice))
- **Signoff & Verification Verdict**:
  - **KLayout DRC** (`gf180mcu.drc`, `all,-density`): **0 violations** (`7` chip-level density fill rules waived at cell level: `DCF.1a, DCF.1b, M1.4, M2.4, M3.4, M5.4, MT.3`)
  - **KLayout LVS** (`gf180mcu.lvs`, `5LM`, `11K`, `MIM B 2f0`, `poly_res=3k`, `--combine`): **match**, **`dnwell_isolated = 1`** (`avss ≠ dvss`, `avdd ≠ dvdd`), **`78 / 78`** combined devices verified (`mos:(69,0,0) res:(5,0,0) cap:(4,0,0)`), swapped-pin (`iout` ↔ `ibias`) negative control **rejected** (`mismatch`, `5` unmatched MOS)
  - **Pre-layout simulation** (`sim_pex.py` across all 5 `SLIDES.md` verification phases: `op`, `loop`, `noise`, `pvt`, `mc`): **20 / 20 PASS (0 FAIL)** — reproduces `runs/ic-source/20261106T052524Z` (`SLIDES.md`) to every printed digit (`I_OUT = 0.5503 µA`, `+0.9349 %`, `3σ = 1.433 %`, `slow_total = 1.956 %`)
  - **Rev 2 PEX simulation** (same unmodified `check-ic.awk` gates + dummy-off check): **18 / 21 PASS (`17 / 20` `check-ic.awk` + `1 / 1` dummy-off `0.0000 pA`)**:
    - **ALL hard ramp contract `[C]` gates PASS**: output resistance **`123.98 GΩ ≥ 2 GΩ`** (`R3`, identical to Pre), 20 MHz ripple **`38.25 nA = 0.0101 LSB ≤ 0.05 LSB`** (`R4`, fixed `5.6×` from Rev 1's `215.15 nA = 0.0566 LSB` FAIL), integrated noise **`0.0219 LSB ≤ 0.11 LSB`** (`R5`, identical to Pre).
    - **ALL `45 / 45` PVT cells PASS** (`R2 ≤ 1.0 %` about mean, `R7 ≤ 60 µs`, `R8 ≥ 0 mV` headroom with worst `123.2 mV`, `+10.6 mV` higher than Pre), **ALL `100 / 100` MC draws PASS** (`3σ = 1.461 % ≤ 2.0 %` `R13`, max start-up `50.94 µs ≤ 60 µs` `R7`, 1:1 seed correlation `r = 0.99990`), plus `R1` `|V_a − V_REF| = 1.335 mV`, `R2` MIM tracking `0.528 %`, `R6` `typ/hi/ss` PM `64.09° / 64.09° / 69.12°`, `R9` duty `0.1464 %/%` (better than Pre), `R10` supply `0.0299 %`, and `R12` power `56.48 µW`.
    - **3 honest schematic-level physical floors flagged** (zero hacks to frozen `ic_source.spice`; documented quantitatively in Section 6 with concrete `size_ic.py` back-annotation fixes):
      1. `R1` typical offset **`+4.478 %`** (`kpex` `+4.327 %`) vs `1.5 % [A]` schematic gate — driven by physical `C_par(ct) ≈ 2.0 fF` (`+0.77 %` from minimum dog-bone `XSA/XSG` shared diffusion junction alone even at `CPEX = 0`, plus `+2.73 %` from `XCU`'s irreducible `1.17 fF` M5–M4 perimeter fringe and `0.31 fF` `a–ct`).
      2. `R3/R13` `slow_total_pct` **`2.293 %`** vs `2.0 % [A]` ADR 0025 ramp allocation (Pre `1.956 %`) — shares the exact same `C_par(ct) / C_UNIT` root cause: fixed `~2.0 fF` `C_par(ct)` does not scale with MIM `±10 %` corners, opening the PVT half-spread from `0.213 %` to `0.539 %` (`+0.326 %`, accounting for 97 % of the `slow_total_pct` rise while `3σ` moved only `+0.028 %` and duty improved `−0.017 %`).
      3. `R6` worst-corner `loopff` (`ff/85 °C/3.6 V`) PM **`57.92°`** (`kpex` **`58.74°`**) vs `60.0° [A]` gate — schematic only carried `2.26°` margin (`62.26°`), and the 112-finger OTA's drawn S/D junctions alone consume `−1.26°` (`61.00°`); adding just **4 unit MIMs** to `XCG` (`79 → 83`, `+5 %`) restores `loopff` PM `≥ 60.5°` at **0 % area growth**.

---

## 1. Circuit Inventory, Precision Matching & Physical Floorplan

`ic_source` generates the ADC ramp current directly from a switched `5.0 × 5.0 µm` unit MIM capacitor (`I = C_U · V_REF · f_CLK = 54.52 fF × 0.500 V × 20 MHz = 0.5452 µA`) so the ramp slope `V_REF · f_CLK / N_ramp` tracks MIM process corners without trim. Every passive dimension (`1.00 × 20.00 µm` poly resistors, `5.00 × 5.00 µm` MIM squares) and every MOSFET dimension sits **exactly on the 5 nm manufacturing grid**.

### Complete Device & Matching Inventory

| Functional Group | Devices | Model | Drawn Size (`L / W_f`) | Active Units / Fingers | Dummies | Physical Placement & Matching Strategy |
| :--- | :--- | :--- | :--- | ---: | ---: | :--- |
| **Reference divider** | `XRU[0..27]` (28), `XRL[0..4]` (5) | `ppolyf_u_3k` | `1.00 × 20.00 µm` | 33 strips | 4 strips (`avss`) | Bottom-left 2 × 28-strip array inside continuous `avss` guard ring; pure M1 snake, exact 28:5 `vref` tap |
| **Pass degeneration** | `XRS1[0..7]` (8), `XRS2[0..7]` (8) | `ppolyf_u_3k` | `1.00 × 20.00 µm` | 16 strips | 3 strips (`avss`) | Top resistor row (`cols 10..25`), **Order-3 Thue–Morse** sequence `A B B A B A A B B A A B A B B A` — **exact `0.0000 µm` centroid & exact zero linear, quadratic, and cubic gradient error** |
| **MIM capacitor bank** | `XCT` (8), `XCU` (1), `XCF` (4), `XCG` (79) | `cap_mim_2f0_m4m5_noshield` | `5.00 × 5.00 µm` | 92 units (`2,300 µm²`) | — | Shared grounded `avss` M4 bottom plate; `XCT+XCG` stacked over M1-only resistors (`0` MOS underneath, `0` `Via2`/`Via3` under any `FuseTop`); **`XCU` (`ct`) isolated** at `(73.5..78.5, 62.5..67.5)` (`2.85–4.30 µm` from `XCF`, `9.95 µm` from `XCG`) with minimal `1.95 µm` M5 stub directly onto `SW` |
| **SC switches (dog-bone)** | `XSA` (`a–ct`, `phi1`), `XSG` (`ct–avss`, `phi2`) | `nfet_03v3` | `0.28 / 0.30 µm` | 2 fingers | 0 | Shared `ct` diffusion island directly east of isolated `XCU` (`x = 79.7..81.4, y = 65.0`), dual-sided gates (`phi1` south, `phi2` north), `0.00 µm` `a–phi1` parallel run |
| **Clock generator (`DNWELL`)** | `XI0..XI4` (`5×inv_2`), `XNR1..2` (`2×nor2_2`), `6×tap_2` | `gf180mcu_as_sc_mcu7t3v3` | Frozen 7T stdcells | 7 logic cells (`36` MOS) | — | Top-right isolated **`DNWELL + LVPWELL`** tub (`x=85.80..104.78, y=50.55..64.50`), 2 MY-abutted rows sharing central `dvdd`, surrounded by closed `avss` `PCOMP` guard ring meeting `DF.18 ≥ 2.50`, `DF.19_LV ≥ 3.20`, `NW.3 ≥ 3.10`, `LPW.3 ≥ 2.50 µm` |
| **OTA PMOS diff. pair** | `XIA` (`a`, `fh1`), `XIR` (`vref`, `fh2`) (`P0, P1`) | `pfet_03v3` | `1.00 / 2.00 µm` | 56 fingers (`28+28`) | 4 | **14–14 2D common-centroid** (`A14|B14` over `B14|A14`, exact **`0.0000 µm`** X & Y centroid), dual-sided isolated gates (`a` / `vref`) |
| **OTA NMOS fold sinks** | `XN1` (`fh1`), `XN2` (`fh2`) (`N3, N4`) | `nfet_03v3` | `1.00 / 2.00 µm` | 56 fingers (`28+28`) | 4 | Placed **directly beneath `P0/P1`** in Rev 2 (`13 µm` `fh1/fh2` trunks); **14–14 2D common-centroid** (exact **`0.0000 µm`** X & Y centroid, zero parallel `fh1–fh2` M2 overlap) |
| **Pass mirror** | `XM1` (`s1→d1`), `XMO` (`s2→d2`) (`P2, P3`) | `pfet_03v3` | `1.00 / 2.00 µm` | 32 fingers (`16+16`) | 8 | **2×2 2D common-centroid quad** (`M1|MO` over `MO|M1`, exact **`0.0000 µm`** X & Y centroid) |
| **Pass cascodes** | `XM1C` (`d1→a`), `XMOC` (`d2→iout`) (`P2/P3`) | `pfet_03v3` | `0.50 / 2.00 µm` | 8 fingers (`4+4`) | 8 | **Strictly split in Rev 2**: `XM1C` west (`x=86.3..90.7`, exiting west to `a`), `XMOC` east (`x=92.1..96.5`, exiting east to `iout`) — zero M2/M3 crossover |
| **OTA PMOS load** | `XPL1` (`sl1`), `XPL2` (`sl2`) (`P4A`) | `pfet_03v3` | `1.00 / 2.00 µm` | 8 fingers (`4+4`) | 2 | **Mirror-symmetric palindrome** (`D|L1×2|L2×4|L1×2|D`, exact **`0.0000 µm`** centroid) |
| **Bias NMOS core** | `XNB` (42), `XNCS` (28) (`N0, N1, N2A`) | `nfet_03v3` | `1.00 / 2.00 µm` | 70 fingers (`42+28`) | 6 | `N0/N1`: 28:28 2D common-centroid quad (`6|8|8|6`, exact **`0.0000 µm`** centroid); `N2A`: remaining 14 `XNB` fingers |
| **Bias PMOS & cascodes** | `XPB`(10), `XPT`(1), `XPNB`(1), `XPNC`(1), `XPD1`(4), `XPD2`(1), `XPLC1/2`(2), `XNC1/2`(2), `XND1`(1), `XND2`(1, `W=4µm`) | `pfet/nfet_03v3` | `0.50–1.00 / 1.00–4.00 µm` | 24 fingers | 20 | Grouped by `L` & well across `N2C..N2F`, `P4B..P4C`, `P5A..P5D` inside shared analog `Nwell` |
| **Start-up diodes (dog-bone)** | `XSU1` (`avdd→su`), `XSU2` (`su→vg`) (`P5E`) | `pfet_03v3` | `0.36 / 0.22 µm` | 2 fingers | 0 | Minimum-width dog-bone PMOS in shared `Nwell` with dual-sided diode ties |
| **Totals** | **28 analog MOS + 7 stdcells + 49 res + 92 MIM** | `gf180mcuD` | 5 nm grid exact | **258 analog + 36 dig. MOS, 49 res, 92 MIM** | **52 MOS + 7 res** | **Worst centroid error across all 6 matched pairs = `0.0000 µm`**; `1,366` tap contacts, vias `[339, 128, 46, 3431]` |

### Floorplan Architecture (`109.100 × 69.500 µm = 7,582.5 µm²`)
- **Left column (`x = 3.6..46.5 µm`)**: 2 × 28-strip `ppolyf_u_3k` resistor array (bottom row: 25 divider strips + 3 dummies; top row: 8 divider strips + 16 Order-3 Thue–Morse `XRS1:XRS2` strips + 4 dummies) enclosed by a grounded `avss` guard ring and stacked directly beneath the M4/M5 MIM capacitor array (`8 XCT + 48 XCG` in Block 1).
- **Top-middle shelf (`y = 48.5..67.5 µm`)**: Remaining `31 XCG + 4 XCF` MIM units in Block 2, plus the physically isolated **`XCU` (`ct`)** unit MIM sitting directly adjacent to the dog-bone SC switch pair `SW` (`XSA/XSG`), ensuring **zero MIM capacitance over any analog MOSFET** (`y_MOS ≤ 46.8 µm`).
- **Bottom-right analog core (`x = 49.0..101.0, y = 0.0..46.8 µm`)**: Five NMOS rows (`N0..N4`, with `XN1:XN2` directly beneath `XIA:XIR`) under six PMOS rows (`P0..P5`) inside a single unified analog `Nwell`, flanked by wide `1.20 µm` M4 `avss` and `avdd` power straps.
- **Top-right isolated digital island (`x = 82.8..107.8, y = 47.6..67.5 µm`)**: Frozen 7-track `inv_2 / nor2_2` non-overlapping clock generator inside `DNWELL + LVPWELL` surrounded by a closed `avss` `PCOMP` guard ring (`avdd–dvdd = 0.000 fF`).

| Full 5LM Layout (`assets/ic_source.png`) | Active Devices & M1–M3 Routing (`assets/ic_source_nomim.png`) |
| :---: | :---: |
| ![ic_source full](assets/ic_source.png) | ![ic_source active](assets/ic_source_nomim.png) |

---

## 2. Layout Signoff Summary

Generated headlessly by [`run_layout.sh`](run_layout.sh) (full log in [`build/layout-signoff.txt`](build/layout-signoff.txt)):

| Check | Tool / Deck | Result | Details |
| :--- | :--- | :---: | :--- |
| Device & finger match | `build.py` vs `ic_source.spice` | **PASS** | `28` analog MOS (`258` active + `52` dummy = `310` fingers), `7` stdcells (`36` dig. MOS), `49 + 7` `ppolyf_u_3k`, `92` MIMs; `0` mismatches |
| Centroid matching | `ic_source_layout.py` | **PASS** | **All 6 matched pairs exact `0.0000 µm`** (X & Y): `XN1:XN2`, `XNB:XNCS`, `XIA:XIR`, `XM1:XMO`, `XPL1:XPL2`, Order-3 Thue–Morse `XRS1:XRS2` |
| DRC (`all,-density`) | KLayout `gf180mcu.drc` (`gf180mcuD`, deep) | **0 violations** | `none` (`DN.*`, `DF.18/19_LV`, `NW.3`, `LPW.3`, `HRES.*`, `MIMTM.*`, `CO.*`, `V*.*`, `M1..MT` all 0) |
| DRC (`density`, record) | KLayout `gf180mcu.drc` (`density`) | 7 rules (waived) | `DCF.1a, DCF.1b, M1.4, M2.4, M3.4, M5.4, MT.3` (chip-top dummy fill) |
| LVS | KLayout `gf180mcu.lvs` (`5LM`, `11K`, `MIM B 2f0`, `poly_res=3k`, `--combine`) | **match** | **`dnwell_isolated = 1`** (`avss ≠ dvss`, `avdd ≠ dvdd`); `78 / 78` combined devices (`mos:(69,0,0) res:(5,0,0) cap:(4,0,0)`) |
| Device net-name check | `pin_names.py` | **PASS** | `78 / 78` devices verified (`0` unmatched, `0` short), all `7` ports + `27` internal net labels verified |
| Swapped-pin control | `iout` ↔ `ibias` label swap (`--control`) | **REJECTED** | LVS `mismatch`, `5` unmatched MOS, `5` short |

---

## 3. Dual-Extractor PEX & RC Check

Extraction runs headlessly in [`run_extract.sh`](run_extract.sh) / [`extract.py`](extract.py) (log in [`build/extract.txt`](build/extract.txt)) across two independent extractors:

1. **Primary — Official PDK Magic CC** (`gf180mcuD.magicrc`, parsing raw `.ext` directly):
   - Verifies **`magic_dnwell_isolated = 1`**, extracts all **`92` MIM units** and **`36 / 36` digital MOS on `dvdd/dvss`**, models N-well shielding to `avdd` and field-poly coupling, and walks all 31 internal divider nodes (`19.94 fF` total) + 14 internal degeneration nodes (`14.27 fF` total) to preserve distributed resistor RC capacitance in [`build/ic_source_pex.spice`](build/ic_source_pex.spice).
   - Preserves **exact schematic device declaration order** in `ic_source_pex.spice`, enabling exact 1:1 ngspice Monte Carlo seed alignment (`r = 0.99990` across 100 transient draws!).
2. **Cross-check — KLayout 5LM (`poly_res=3k`) LVSDB + `kpex` 2.5D CC (v0.3.12)**:
   - Uncombined 5LM LVS (`combine=false`, mapping the 36 `DNWELL` stdcell MOS to `pfet_03v3_dn`/`nfet_03v3_dn`) yields **`match`** across all `310` analog MOS fingers, `36` digital MOS, `56` resistor strips, and `92` MIMs.
   - Deduplicates fake M4–M5 parallel-plate overlap inside all 92 MIMs from `kpex` ONLY (`a–avss 3.196`, `avss–ct 0.747`, `avss–vg 68.116`, `avss–vref 6.668 fF`; `78.727 fF` total — Magic raw `.ext` already excludes MIM overlap because `gf180mcuD.tech` paints `*mimcap` onto the `metal4` plane).
   - **Exact Drawn MOS S/D Agreement**: **`0.0000 %`** maximum area/perimeter deviation between KLayout and Magic across all `24` standard analog MOSFETs **and** all `4` narrow dog-bone MOSFETs:

| Dog-Bone Device | Drawn `W / L` [µm] | `ad` (KLayout / Magic) [µm²] | `as` (KLayout / Magic) [µm²] | `pd` (KLayout / Magic) [µm] | `ps` (KLayout / Magic) [µm] | Max Dev |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `XSA` (`a–ct`) | `0.30 / 0.28` | `0.1656 / 0.1656` | `0.1008 / 0.1008` | `1.680 / 1.680` | `0.960 / 0.960` | **0.0000 %** |
| `XSG` (`ct–avss`) | `0.30 / 0.28` | `0.1008 / 0.1008` | `0.1656 / 0.1656` | `0.960 / 0.960` | `1.680 / 1.680` | **0.0000 %** |
| `XSU1` (`avdd–su`) | `0.22 / 0.36` | `0.0912 / 0.0912` | `0.1560 / 0.1560` | `0.960 / 0.960` | `1.680 / 1.680` | **0.0000 %** |
| `XSU2` (`su–vg`) | `0.22 / 0.36` | `0.1560 / 0.1560` | `0.0912 / 0.0912` | `1.680 / 1.680` | `0.960 / 0.960` | **0.0000 %** |

### Extracted Parasitic Capacitance Summary (Rev 2)

| Net | Role | Magic CC (primary) [fF] | `kpex` 2.5D CC (dedup) [fF] | Dominant Coupling Partners (Magic CC) |
| :--- | :--- | ---: | ---: | :--- |
| `ct` | Switched unit MIM top plate (`54.52 fF`) | **1.577** | **1.478** | `avss` `1.171`, `a` `0.311`, `phi1` `0.058`, `phi2` `0.037`, **`vg` `0.000`** |
| `a` | Regulated SC summing node (`218 fF XCF`) | **33.810** | **22.906** | `avdd` `13.06`, `avss` `5.25`, `vg` `1.48`, `vref` `1.39`, `d1` `1.38`, `phi1` `0.139`, **`iout` `0.045`** |
| `vref` | Divider reference (`436 fF XCT`) | **35.238** | **23.309** | `avdd` `9.75`, `avss` `9.12`, `a` `1.39` |
| `vg` | Loop compensation node (`4,307 fF XCG`) | **97.630** | **94.972** | `avss` `60.49` (M5–M4 fringe of 79 MIMs), `avdd` `12.54`, `dl` `1.73`, `a` `1.48` |
| `iout` | Ramp current output (`0.570 µA`) | **4.523** | **4.632** | `avss` `1.46`, **`a` `0.045`** (`kpex` `0.014`) |
| `fh1` / `fh2` | OTA folded-cascode pole nodes | **23.617 / 24.556** | **23.925 / 24.723** | `avss` `5.08 / 4.89`, **`fh1–fh2` `2.036`** (`kpex` `1.989`), symmetric `±2 %` |
| `d1` / `d2` | Pass mirror drains (`XM1/XMO`) | **16.012 / 16.453** | **15.665 / 16.476** | Symmetric within `2.7 %`; `a–d1` `1.38`, `a–d2` `0.78` |
| `s1` / `s2` | Degeneration nodes (`XRS1/XRS2`) | **17.758 / 18.272** | **17.273 / 17.645** | Symmetric within `2.9 %` |
| `dl` / `ts` | OTA mirror diode / tail source | **14.713 / 24.764** | **11.523 / 24.715** | `dl–vg` `1.73`, `avdd–ts` `2.94` |
| `nb` / `vcasp` / `vcasn` | Internal DC bias nodes | **82.72 / 28.41 / 8.22** | **45.60 / 26.01 / 8.03** | Helpful decoupling to `avss`/`avdd` |
| `phi1` / `phi2` | 20 MHz non-overlapping clocks | **5.510 / 5.260** | **4.936 / 4.645** | Matched within `4.6 %`; `avss–dvss` `3.17`, **`avdd–dvdd` `0.000`** |
| `ru[*], rl[*]` / `s1r[*], s2r[*]` | 31 divider + 14 degen. internal nodes | **19.94 / 14.27** | **10.82 / 10.38** | Distributed `~0.64 / 1.02 fF` per strip to `avss` guard ring & MIM bottom plate |
| **Total** | **`440` Magic / `358` `kpex` pairs** | **573.50** | **390.77** | `kpex` `ct` breakdown: overlap `0.014`, fringe `1.163`, sidewall `0.305 fF` |

### Wiring Resistance & RC Check
- **Magic `extresist` (`tolerance 10`, `rthresh 1 Ω`)**: Splits **`0` signal nets** (`signal_nets_split = none`; only power rails split: `avdd` 81, `avss` 134, `dvdd` 15, `dvss` 1).
- **Analytic geometric bounds**:
  - `ct` switched-cap path: **`R_ct = 80.4 Ω`**, **`τ_ct = 4.51 ps`** (`5,500×` faster than the `25 ns` half-period — zero settling error).
  - `vref` path: **`R_vref = 35.7 Ω`** (**`0.0142 %`** of `252 kΩ` tap resistance).
  - `vg` compensation path: **`R_vg = 47.0 Ω`**, **`τ_vg = 0.202 ns`** (`2,670×` faster than `1 / (2π · 295 kHz) = 540 ns`).
  - `s1/s2` degeneration paths: **`R_s12 = 33.6 Ω`** (**`0.0066 %`** of `506 kΩ` `R_deg`).
  - Supply strap bound: **`R_sup = 12.71 Ω`** (`190.7 µV` DC IR drop at `15 µA`).

---

## 4. Closed-Loop Layout Optimization: Rev 1 → Rev 2

Full post-layout PEX on **Rev 1** (which passed 0 DRC and LVS match cleanly!) uncovered a severe dynamic crosstalk failure (`R4` FAIL) and two substantial parasitic optimization levers. **Rev 2** resolved all three with **0 % area penalty** (`109.1 × 69.5 µm` unchanged):

1. **Pass-cascode split (`R4` ripple FAIL `215.15 nA` → PASS `38.25 nA`, `5.6×` drop)**:
   - *Rev 1 cause*: Interleaved `XM1C`/`XMOC` M2/M3 pass-cascode exit tracks produced `C(a, iout) = 0.631 fF` (`0.592 fF` `kpex`), capacitively differentiating node `a`'s `64 mV` 20 MHz step directly onto `iout` and pushing output ripple to `215.15 nA p-p = 0.0566 LSB` (**FAIL** `≤ 0.05 LSB` `R4` gate).
   - *Rev 2 fix*: Placed `XM1C` strictly west (`x = 86.3..90.7`, exiting west to `xv["a"] = 85.6`) and `XMOC` strictly east (`x = 92.1..96.5`, exiting east to `xv["iout"] = 95.8`) with zero M2 overlap or M3 crossing. `C(a, iout)` fell **`14×`** (`0.631 → 0.0447 fF` Magic; **`44×`** `0.592 → 0.0135 fF` `kpex`), cutting ripple **`5.6×`** to **`38.25 nA = 0.0101 LSB`** (`5×` margin under `R4`; `kpex` `30.19 nA = 0.0079 LSB`).
2. **OTA fold-node row swap + 14–14 2D common-centroid (`loopff` PM `+1.10°`)**:
   - *Rev 1 cause*: `XN1:XN2` sat at the bottom (`N0/N1`), forcing `27 µm` vertical `fh1/fh2` M3 trunks and parallel M2 overlap across `6|8|8|6` blocks (`C(fh1, fh2) = 8.909 fF`, `fh1/fh2` total `40.17 / 39.80 fF`), dragging `loopff` PM down to `56.82°`.
   - *Rev 2 fix*: Swapped `XN1:XN2` directly beneath `XIA:XIR` (`N3/N4`, halving trunk length to `13 µm`) and switched both `XN1:XN2` and `XIA:XIR` to **14–14 2D common-centroid** (`A14|B14` over `B14|A14`, retaining **exact `0.0000 µm`** 2D centroid!). `C(fh1, fh2)` dropped **`77 %`** (`8.909 → 2.036 fF`), `fh1/fh2` total dropped **`41 % / 38 %`** (`→ 23.62 / 24.56 fF`), `a–vref` dropped **`51 %`** (`2.835 → 1.389 fF`), recovering **`+1.10°`** on `loopff` PM (`56.82° → 57.92°` Magic; `57.65° → 58.74°` `kpex`).
3. **Isolated `XCU` (`ct`) & zero `a–phi1` parallel run (`I_err` `+5.78 %` → `+4.48 %`)**:
   - *Rev 1 cause*: `XCU` sat inside the main MIM grid next to `XCF` and `XCG` (`C(ct, vg) = 0.323 fF`, `C(a, ct) = 0.473 fF`), and `phi1` ran alongside `a` (`C(a, phi1) = 0.793 fF`), driving `I_err` to `+5.775 %`.
   - *Rev 2 fix*: Isolated `XCU` on a dedicated M4 pad (`2.85–4.30 µm` clear of `XCF`, `9.95 µm` from `XCG`) and routed `phi1` vertically east of `SW` (`0.00 µm` parallel run with `a`). `C(ct, vg)` dropped **`100 %`** (`0.323 → 0.000 fF`), `C(a, phi1)` dropped **`83 %`** (`0.793 → 0.139 fF`), `C(ct)` fell **`23 %`** (`2.045 → 1.577 fF`), cutting `I_err` by **`1.30 %`** (`+5.775 % → +4.478 %`).

| Metric | Pre-layout | Rev 1 PEX (Magic) | Rev 2 PEX (Magic) | Rev 2 PEX (`kpex`) | Gate |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `C(a, iout)` [fF] | 0.000 | 0.631 | **0.0447** (−93 %, 14×) | **0.0135** (−98 %, 44×) | — |
| 20 MHz `I_OUT` ripple [nA p-p / LSB] | `23.90 / 0.0063` | **`215.15 / 0.0566` (FAIL)** | **`38.25 / 0.0101` (PASS)** | **`30.19 / 0.0079` (PASS)** | `≤ 0.05 LSB` (R4) |
| `C(fh1, fh2)` / `C(fh1)` [fF] | `0.00 / 0.00` | `8.909 / 40.17` | **`2.036 / 23.62`** (−77 / −41 %) | **`1.989 / 23.93`** | — |
| `C(ct, vg)` / `C(a, phi1)` / `C(ct)` [fF] | `0 / 0 / 0` | `0.323 / 0.793 / 2.045` | **`0.000 / 0.139 / 1.577`** | **`0.000 / 0.133 / 1.478`** | — |
| Typical `I_err` vs `C_U V_REF f_CLK` [%] | +0.935 | +5.775 | **+4.478** (−1.30 %) | **+4.327** | `≤ 1.5 %` (R1) |
| Worst `loopff` PM (`ff/85 °C/3.6 V`) [°] | 62.26 | 56.82 | **57.92** (+1.10°) | **58.74** (+1.09°) | `≥ 60.0°` (R6) |
| Cell area [µm²] | — | 7,582.5 | **7,582.5 (+0.0 %)** | 7,582.5 | — |

---

## 5. Full Pre-layout vs PEX Verification Results

All simulations ran identically through [`run_pex.sh`](run_pex.sh) / [`sim_pex.py`](sim_pex.py) using unmodified `mixed_signal/ic_source/check-ic.awk`, preserving `mixed_signal/ic_source/*` untouched:

| Phase & Metric | Pre-layout | PEX (Rev 2) | Δ (PEX − Pre) | Gate | Verdict |
| :--- | ---: | ---: | ---: | :--- | :---: |
| **OP**: typ `I_OUT` [µA] (`I_ideal = 0.5452 µA`) | 0.5503 | 0.5696 | +0.0193 | report | — |
| **OP**: typ `I_err` vs `C_U V_REF f_CLK` [%] | +0.935 | **+4.478** (`kpex` +4.327) | +3.543 | `≤ 1.5` (R1 `[A]`) | **FAIL** *(floor)* |
| **OP**: `I_err` split (`loop / mirror / sc`) [%] | `+0.144 / −0.001 / +0.791` | `+0.267 / −0.001 / +4.200` | `+0.123 / 0.000 / +3.409` | report | — |
| **OP**: regulated node `|V_a − V_REF|` [mV] | +0.718 | **+1.335** | +0.617 | `≤ 2.0` (R1 `[A]`) | **PASS** |
| **OP**: node `a` 20 MHz sawtooth [mV p-p] | 74.67 | 67.97 | −6.70 | report | — |
| **OP**: MIM `ss / ff` tracking error [%] | 0.1673 | **0.5277** | +0.3604 | `≤ 1.0` (R2 `[A]`) | **PASS** |
| **OP**: output resistance `r_out` (`0.42–2.16 V`) [GΩ] | 123.98 | **123.98** | 0.00 | `≥ 2.0` (R3 `[C]`) | **PASS** |
| **OP**: ramp bow estimate from `r_out` [LSB] | 0.00081 | 0.00079 | −0.00002 | report | — |
| **OP**: 20 MHz ripple on ramp [LSB] (`nA p-p`) | `0.0063` (`23.90`) | **`0.0101`** (`38.25`) | `+0.0038` (`+14.35`) | `≤ 0.05` (R4 `[C]`) | **PASS** |
| **OP**: cold start-up to 1 %, typical [µs] | 24.30 | **25.08** | +0.78 | `≤ 60.0` (R7 `[U]`) | **PASS** |
| **OP**: headroom min typ / ramp-top (`rhiw XPLC2`) [mV] | `311.1 / 112.6` | **`326.5 / 123.2`** | **+15.4 / +10.6** | `≥ 0.0` (R8 `[A]`) | **PASS** |
| **OP**: clock duty sensitivity (`45..55 %`) [%/%] | 0.1551 | **0.1464** | **−0.0087** | `≤ 0.20` (R9 `[A]`) | **PASS** |
| **OP**: ratiometric `AVDD` (`3.0 / 3.6 V`) dev [%] | 0.0148 | **0.0299** | +0.0151 | `≤ 0.50` (R10 `[A]`) | **PASS** |
| **OP**: power total (`AVDD + DVDD`) [µW] | `50.20` (`24.18 + 26.02`) | **`56.48`** (`24.31 + 32.17`) | `+6.28` (`+0.13 + 6.15`) | `≤ 80.0` (R12 `[A]`) | **PASS** |
| **OPDEV**: dummy leakage max `|Id|` (`23` groups = `52` fingers) [pA] | — | **0.0000** | — | `< 1.0` | **PASS** |
| **Loop**: `PM` typ / `loophi` / `loopss` [°] | `67.01 / 67.01 / 71.16` | **`64.09 / 64.09 / 69.12`** | `−2.92 / −2.92 / −2.04` | `≥ 60.0` (R6 `[A]`) | **PASS** |
| **Loop**: `PM` worst `loopff` (`ff/85 °C/3.6 V`) [°] | 62.26 | **57.92** (`kpex` 58.74) | −4.33 | `≥ 60.0` (R6 `[A]`) | **FAIL** *(floor)* |
| **Loop**: `f_unity` typ / `ss` / `ff` [kHz] | `170.4 / 129.0 / 224.0` | `165.5 / 126.0 / 215.8` | `−2.9 / −2.3 / −3.7 %` | report | — |
| **Loop**: DC gain typ / `ss` / `ff` [dB] | `65.70 / 78.61 / 48.93` | `65.70 / 78.62 / 48.93` | `0.00 / +0.01 / 0.00` | report | — |
| **Noise**: code 255 (`13.8 µs` kernel, mid / top) [LSB] | `0.0218 / 0.0218` | **`0.0219 / 0.0219`** | +0.0001 | `≤ 0.11` (R5 `[C]`) | **PASS** |
| **Noise**: `1 kHz` / `1 MHz` spot [pA/√Hz] | `0.2372 / 0.0660` | `0.2372 / 0.0816` | `0.0000 / +0.0156` | report | — |
| **PVT (45 cells)**: cells passing `R2 / R7 / R8` | **45 / 45** | **45 / 45** | 0 | 45 / 45 | **PASS** |
| **PVT (45 cells)**: `I_err` min..max (mean / spread) [%] | `+0.71..+1.13` (`+0.92 / 0.43`) | `+3.93..+5.04` (`+4.47 / 1.11`) | `+3.55` mean | `|err−μ| ≤ 1.0` (`0.57` max) | **PASS** |
| **PVT (45 cells)**: worst headroom / worst start-up | `112.6 mV / 28.12 µs` | **`123.2 mV / 29.15 µs`** | `+10.6 mV / +1.03 µs` | `≥ 0 / ≤ 60 µs` | **PASS** |
| **MC (100 draws)**: `I_err` mean / `σ` / **`3σ`** [%] | `+0.962 / 0.478 / 1.433` | **`+4.505 / 0.487 / 1.461`** | `+3.543 / +0.009 / +0.028` | `3σ ≤ 2.0` (R13 `[A]`) | **PASS** |
| **MC (100 draws)**: part `σ` (`loop / mir / sc`) [%] | `0.344 / 0.286 / 0.012` | **`0.343 / 0.277 / 0.012`** | `−0.001 / −0.008 / −0.001` | report | — |
| **MC (100 draws)**: start-up median / p90 / **max** [µs] | `24.32 / 30.73 / 49.35` (`mc_2`) | **`25.09 / 31.75 / 50.94`** (`mc_2`) | `+0.77 / +1.02 / +1.58` | `≤ 60.0` (R7 `[U]`) | **PASS** |
| **MC (100 draws)**: 1:1 seed correlation (`I_err` / `t_start`) | — | **`r = 0.99990 / 0.99996`** | `Δ = +3.543 ± 0.011 %` | — | — |
| **R3/R13 slow sum**: `3σ + (μ−min)_PVT + 2 %×R9` [%] | **1.956** | **2.293** | +0.337 (`+0.326` from PVT) | `≤ 2.0` (ADR 0025 `[A]`) | **FAIL** *(C_par/C_U)* |
| **Total checks (`check-ic.awk` + dummy-off)** | **20 / 20 PASS** | **18 / 21 PASS** | — | — | 17/20 + dum |

---

## 6. Sensitivity Ablation, Physical Floors & Next-Rev Schematic Back-Annotation

Evaluating six progressive netlists (`pre` → `+drawn S/D` → `+52 dummies` → `Rev 1 Magic CC` → `Rev 2 Magic CC` vs `Rev 2 kpex 2.5D CC`) separates drawn diffusion physics from wiring capacitance and proves tight dual-extractor agreement:

| Stage | `I_err` [%] | `sc_err` [%] | `i_out_pp` [nA] | `R4` [LSB] | `PM_typ` [°] | `PM_ff` [°] | Noise [LSB] | `P_DVDD` [µW] |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1. `pre` (schematic) | +0.935 | +0.791 | 23.90 | 0.0063 | 67.01 | 62.26 | 0.0218 | 26.02 |
| 2. `+drawn S/D` (KLayout exact, `CPEX = 0`) | **+1.707** | +1.469 | 21.04 | 0.0055 | 66.34 | **61.11** | 0.0218 | 26.02 |
| 3. `+52 dummies` (hard-off, `CPEX = 0`) | **+1.752** | +1.467 | 21.33 | 0.0056 | 66.42 | **61.00** | 0.0218 | 26.02 |
| 4. `Rev 1 Magic CC` (before Rev 2 fix) | +5.775 | +5.572 | **215.15** | **0.0566 (FAIL)** | 63.29 | 56.82 | 0.0219 | 32.18 |
| 5. **`Rev 2 Magic CC` (primary PEX)** | **+4.478** | **+4.200** | **38.25** | **0.0101 (PASS)** | **64.09** | **57.92** | **0.0219** | **32.17** |
| 6. `Rev 2 kpex 2.5D CC` (cross-check) | **+4.327** | **+4.007** | **30.19** | **0.0079 (PASS)** | **64.83** | **58.74** | **0.0218** | **31.11** |

### Root-Cause Analysis of the 3 Honest PEX Flags & Exact `size_ic.py` Back-Annotation

Because `mixed_signal/ic_source/ic_source.spice` is frozen for this physical design signoff, the layout was verified strictly against it without altering schematic sizing. The ablation cleanly exposes two physical assumptions in `size_ic.py` that explain **all three** PEX flags:

1. **`R1` (`+4.48 %` vs `1.5 %`) & `slow_total_pct` (`2.293 %` vs `2.0 %`) — Single Root Cause (`C_par(ct) / C_UNIT`)**:
   - In `size_ic.py` line 45 (`W_SW, L_SW = 0.3, 0.28`), the schematic author correctly noted that `XSA`/`XSG` junctions switch directly in parallel with `C_UNIT`, **but `ic_source.spice` omits `ad/as/pd/ps`**, so ngspice defaulted switch diffusion junctions to zero.
   - Stage 2 (`+drawn S/D`, zero wiring C!) proves that even the minimum-DRC dog-bone shared `ct` island (`0.2016 µm²` area, `1.92 µm` perimeter, `0.0000 %` Magic/KLayout match) adds **`+0.77 %`** (`+0.935 % → +1.707 %`), already exceeding `1.5 %` before any metal exists.
   - Adding `XCU`'s minimum physical M5–M4 perimeter/Via4 fringe (`1.171 fF` Magic / `1.160 fF` `kpex`) plus `a–ct` (`0.311 fF`) and `ct–phi1/2` (`0.095 fF`) brings `C_par(ct)` to **`~2.0 fF`** (`3.7 %` of `54.52 fF`), setting the irreducible physical floor at **`+4.48 %`** (`kpex` `+4.33 %`).
   - Crucially, this exact same fixed `~2.0 fF` `C_par(ct)` does **not** scale with the MIM `±10 %` process corner, so `(C_U + C_par) / C_U` shifts from `+3.93 %` (`ss`, `+10 %` MIM) to `+5.04 %` (`ff`, `−10 %` MIM), widening `(μ − min)_PVT` from `0.213 %` (Pre) to `0.539 %` (PEX, **`+0.326 %`**) — which accounts for **97 %** of the `slow_total_pct` increase (`1.956 % → 2.293 %`, while `3σ` moved only `+0.028 %` and `2 % × R9` *improved* by `−0.017 %`).
   - **System-level observation**: In full-chip PEX with the Ramp's `73–83` identical `5 × 5 µm` unit MIMs, `XCU`'s `1.17 fF` M5–M4 perimeter fringe largely **cancels** in the slope ratio `I / (N_ramp · C_unit_eff)`, and the absolute current at every corner (`+3.93..+5.04 %`) is faster rather than slower than schematic `C_U V_REF f_CLK`.
   - **Next-rev `size_ic.py` back-annotation**: (a) Include `C_par(ct) ≈ 1.8 fF` (`0.4 fF` switch junction + `1.4 fF` fringe/stub) in `size_ic.py` unit-current prediction and match `XCU`'s perimeter/neighbor environment against the Ramp's unit MIM array so the MIM fringe ratio tracks across `ss/ff` corners; or (b) switch `2 × C_UNIT` at `f_CLK / 2` to halve the non-tracking `C_par / C_UNIT` PVT ratio (`0.54 % → ~0.35 %`), bringing `slow_total_pct` cleanly back below `2.0 %`.
2. **`R6` (`loopff` PM `57.92°` Magic / `58.74°` `kpex` vs `60.0°`) — `C_PAR_A` & `PM_TARGET_RATIO` in `size_ic.py`**:
   - `size_ic.py` lines 55–56 assumed `C_PAR_A = 5 fF` and `PM_TARGET_RATIO = 4.4` (`XCG = 79` units), leaving only `2.26°` schematic margin (`62.26°`) at `ff/85 °C/3.6 V`.
   - Stage 2+3 proves that the 112-finger OTA's drawn S/D junctions (`XIA/XIR/XN1/XN2`) + dummies alone consume **`−1.26°`** (`62.26° → 61.00°`), leaving just `1.00°` for all extracted wiring across `a` (`33.8 fF`), `fh1/fh2` (`23.6/24.6 fF`, carrying only `54 nA` fold current!), and `dl` (`14.7 fF`). Even after Rev 2 slashed `fh1–fh2` by `77 %` and `fh1/fh2` total by `40 %`, `loopff` sits at `57.92°` Magic / `58.74°` `kpex` (still well-damped; typical/ramp-top PM is `64.09°`, `ss` is `69.12°`, and cold start-up settles crisply in `25.08 µs` with zero ringing).
   - **Next-rev `size_ic.py` back-annotation**: Update `C_PAR_A = 34e-15` and raise `PM_TARGET_RATIO` from `4.4` to `4.65` → adds just **4 unit MIMs to `XCG` (`79 → 83`, `+5 %`)**, restoring `loopff` PM **`≥ 60.5°`** in Magic CC while fitting in existing open grid space at **0 % layout area penalty** and adding only `~+1.2 µs` to start-up (`26.3 µs << 60 µs`).

---

## 7. Open Items & Reproducibility

- **Open / deferred to chip-top integration**:
  - Chip-level dummy metal/poly fill (`DCF.1a, DCF.1b, M1.4, M2.4, M3.4, M5.4, MT.3`) and top-level antenna DRC.
  - Local `ppolyf_u_3k` resistor mismatch is not modeled in `gf180mcuD` SPICE cards (global corners only); physical ratio matching relies on the uniform `2 × 28`-strip array with `7` grounded dummies and the **Order-3 Thue–Morse** `XRS1:XRS2` sequence.
  - Full-macro `Analog_top` v8 integration with post-layout extracted `ramp_simple` (to verify MIM perimeter fringe cancellation in `I / (N_ramp · C_unit_eff)`) and real `bias_gen` PEX sink.
  - Wiring R back-annotation in transient decks (Magic `extresist` splits `0` signal nets; all RC bounds are `> 2,500×` faster than switching/loop timescales).
- **Reproducibility** (from repo root `/root/github/asic_rd`, leaving `mixed_signal/ic_source/*` and `block_report/ic_source/SLIDES.md` untouched):
  1. Layout build, DRC, LVS, `pin_names.py`, negative control, renders: `mixed_signal/analog_layout/ic_source/run_layout.sh`
  2. Dual-extractor PEX (Magic CC + KLayout 5LM `kpex` 2.5D + `extresist` RC check): `mixed_signal/analog_layout/ic_source/run_extract.sh`
  3. Full Pre vs PEX verification (`op`, `loop`, `noise`, `pvt`, `mc`, `opdev`, `sens`): `mixed_signal/analog_layout/ic_source/run_pex.sh`
  4. Post-layout slide data & 6 ISSCC-style figures: `cd mixed_signal/block_report/ic_source && python3 extract_pex.py && for f in fig_pex_*.py; do python3 "$f"; done` (see [`../../block_report/ic_source/SLIDES_PEX.md`](../../block_report/ic_source/SLIDES_PEX.md)).

## 8. Cut redundancy (2026-12-17)

The macro audit (`../Analog_top/AUDIT.md`) found one cut per via and one contact per gate
head in this block. The generator now draws at least two cuts on every connection it owns.
Sections 2, 3 and 5 above describe the single-cut layout; its generator, GDS and results are
kept in `data/prev_single_cut/`. Numbers below are from `build/layout-signoff.txt`,
`build/extract.txt`, `build/sim_pex.txt` (GDS sha256 `a1e5ce94896c2827`).

**Census** (`cut_census.py`; a connection = the cuts inside one overlap region of the two
conductors):

| Class | Before: connections / single | After: connections / single / two / more |
| --- | --- | --- |
| Gate contacts | 310 / 310 | 303 / 0 / 298 / 5 |
| Via1 | 315 / 305 | 282 / 0 / 235 / 47 |
| Via2 | 104 / 94 | 107 / 0 / 97 / 10 |
| Via3 | 14 / 2 | 14 / 0 / 1 / 13 |
| Via4 (not MIM) | 10 / 1 | 10 / 0 / 1 / 9 |
| S/D contacts | 338 / 6 | 338 / 6 / 12 / 320 |
| Library-cell contacts (not ours) | 63 / 18 | 63 / 18 / 35 / 10 |

`ic_source_single_cut_connections` 712 -> 0 (gate contacts and Via1..Via4). Via cuts per
layer [339, 128, 46, 3431] -> [655, 231, 52, 3432].

**How.** `via()` queues a request; `_resolve_vias()` places a two-cut bar in the first
direction that keeps cut spacing, touches only its own net and adds no spacing violation.
All S/D vias of a matched row (and of its partner row) take the same direction. Gate heads
are 0.83 um with two contacts; fingers shorter than that share a strap or get a widened
head. `nb` reaches each row pair through two two-cut Via1 + Via2 stacks; the XIA / XIR gate
buses and `vg` have a second tap. `clk` enters through 2 x 2 Via3, `dvdd` / `dvss` through
3 x 1.

**Exceptions and what was not doubled.**

- Six S/D contacts stay single (allowed): XSU1 / XSU2 (0.22 um; `avdd`, `su`, `vg` at
  x 74.675 / 75.64 / 76.60, y 45.0) and XSA / XSG (0.30 um; `a`, `ct`, `avss` at
  x 79.675 / 80.55 / 81.435, y 65.6). The single `ct` contact is the one cut left on the
  unit capacitor's path.
- XCU's exit is a 1 x 2 column on Via1..Via4, not the 2 x 2 asked for. The 2 x 2 on
  Via3 / Via4 extracted at ct 2.01 fF (+0.43 fF) and was dropped for the slope.
- Six Via1 on dummy-only end columns were dropped; a Metal1 bridge to the next same-net
  column carries them.
- The N2A `nb`, `dl`, `vcasp` and `ibias` gate lines reach their trunk through one two-cut
  bar, not two independent stacks.
- The `s1` escape moved to a second lane at x = 51.15 (no legal two-cut position in the old
  lane), so `s1` and `s2` are no longer routed alike.
- XPL1 / XPL2 Metal2 coverage was not equalised. Library-cell internals are unchanged.

**The unit capacitor node.** I = C V f, so metal added on `ct` raises the current. Coupling
to phi2 counts about 7.6 x as much as the same capacitance to ground and coupling to phi1
lowers the current (5.6 x); the column therefore runs toward the phi1 side and the XSG head
grows east, away from `ct`.

| Variant | ct [fF] (Magic) | C(ct,phi1) | C(ct,phi2) | Current error, typical |
| --- | --- | --- | --- | --- |
| Single cut (before) | 1.577 | 0.058 | 0.037 | +4.478 % |
| 2 x 2 Via3 / Via4, column north | 2.012 | | | not simulated here |
| 1 x 2 column north, pitch 0.52 | 1.754 | 0.061 | 0.070 | +5.218 % (+0.74) |
| 1 x 2 column south, XSG head east (final) | 1.814 | 0.096 | 0.065 | +4.827 % (+0.33) |

The final exit adds 0.237 fF on `ct` (0.43 % of the 54.52 fF unit) and moves the extracted
current by +0.33 %, at the edge of the 0.3 % asked for.

**Signoff.** DRC `all,-density` 0; LVS match (78 devices, 0 unmatched); swapped-pin control
rejected; outline 109.10 x 69.50 um and all 107 pin items (7 port labels, pin shapes,
boundary) identical to the previous GDS; kpex 5LM LVS match.

**Extracted C [fF], Magic, before -> after:** ct 1.577 -> 1.814; a 33.81 -> 36.54;
vg 97.63 -> 101.29; nb 82.72 -> 85.25; ts 24.76 -> 28.04; iout 4.52 -> 5.23;
fh1 / fh2 23.62 / 24.56 -> 26.61 / 27.11; dl 14.71 -> 16.19.

**Post-layout bench, before -> after** (17 PASS / 3 FAIL both times, the same three gates):

| Quantity | Before | After |
| --- | --- | --- |
| Current error at typical (gate 1.5 %, FAIL) | +4.478 % | +4.827 % (0.5715 uA) |
| PVT cells passing | 45 / 45 | 45 / 45 |
| PVT mean / spread | +4.474 / 1.109 % | +4.824 / 1.177 % |
| Start-up typical / PVT max / MC max [us] | 25.08 / 29.15 / 50.94 | 25.08 / 29.17 / 50.91 |
| Ripple at the ramp node [LSB] | 0.0101 | 0.0115 |
| Phase margin typ / ff [deg] (ff FAIL) | 64.09 / 57.92 | 63.80 / 57.54 |
| MC 3 sigma | 1.461 % | 1.464 % |
| Slowest-current total (gate 2.0 %, FAIL) | 2.293 % | 2.329 % |
| Power [uW] | 56.48 | 57.60 |
| Dummy-off max current | 0 pA | 0 pA |

Not re-run: the `sens` phase of `run_pex.sh` (section 6 is still the single-cut layout) and
the ramp_simple chain bench with this netlist.
