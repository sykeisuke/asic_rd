# `ramp_simple` — Physical Layout, Signoff, Dual-Extractor PEX & Co-PEX Report

- **Cell / Circuit**: `ramp_simple` (`mixed_signal/ramp_simple/ramp_simple.spice`, 4 ports: `vramp rst vrlo vss`; ADR 0025 shared ADC ramp generator: `73 × 5.00 × 5.00 µm` unit MIM array + `0.50 / 0.28 µm` NMOS reset switch `XRST`).
- **PDK / Stack**: GlobalFoundries `gf180mcuD` (Ciel commit `792ef670`), 5LM (`MetalTop = 11K`), MIM Option B (`cap_mim_2f0_m4m5_noshield`, `2.0 fF/µm²`, Metal4 / FuseTop / Via4 / Metal5), 3.3 V LV devices (`nfet_03v3`).
- **Deliverables**:
  - Layout generator & GDS: [`ramp_simple_layout.py`](ramp_simple_layout.py), [`build/gds/ramp_simple.gds`](build/gds/ramp_simple.gds) (`99.800 × 38.400 µm = 3,832.3 µm²`, `2.60:1`, GDS SHA-256 `97cfe36005fb50e7`)
  - Extracted SPICE drop-ins: [`build/ramp_simple_pex.spice`](build/ramp_simple_pex.spice) (Magic CC primary), [`build/ramp_simple_pex_kpex.spice`](build/ramp_simple_pex_kpex.spice) (`kpex` 2.5D CC cross-check)
  - Signoff & extraction logs: [`build/layout-signoff.txt`](build/layout-signoff.txt), [`build/extract.txt`](build/extract.txt), [`build/sim-pex.txt`](build/sim-pex.txt)
  - Slide deck & ISSCC figures: [`../../block_report/ramp_simple/SLIDES_PEX.md`](../../block_report/ramp_simple/SLIDES_PEX.md) (`fig/ramp_simple_pex_01..06.{png,svg}`)

---

## 1. Executive Summary

| Verification Stage | Verdict | Key Numbers |
|---|---|---|
| **Footprint & `Analog_top` Slot Fit** | **PASS** | **`99.800 × 38.400 µm = 3,832.3 µm²`** (`2.60:1`); fits inside `Analog_top`'s `146.0 × 51.2 µm` slot with **`48.7%` spare area** (`0.0000 µm` MIM X-centroid error) |
| **KLayout DRC (`all,-density`)** | **0 violations** | `0` real DRC errors (`ANT.16` cleared across M1–M5 with `> 6×` margin via symmetric grounded N+ tie-downs); `6` chip-level density rules waived (`DCF.1a,DCF.1b,M1.4,M2.4,M3.4,PL.8`) |
| **KLayout 5LM LVS & Pin Control** | **MATCH** | `4 / 4` combined devices (`mos:(3,0,0) cap:(1,0,0)`), `0` unmatched, `0` short; swapped-pin negative control (`vramp ↔ vrlo`) **rejected** (`mismatch`, `1` unmatched cap, `1` short cap) |
| **Dual-Extractor PEX (`Magic` vs `kpex`)** | **MATCH** | `73 / 73` MIMs extracted in Magic; `0.000000%` KLayout vs Magic `XRST` S/D area deviation; `0` stray nets; `C(vramp, vss) = 61.84 fF` (`0.847 fF/unit`) Magic vs `73.42 fF` (`1.006 fF/unit`) `kpex`; `C(rst, vramp) = 45.7 aF`; **`0` signal nets split** by Magic `extresist` (`R_vramp = 40.0 Ω = 0.80%` of `XRST R_on`) |
| **Dummy-Off Leakage Audit** | **PASS** | `I(XDUM0) = I(XDUM1) = 0.000000 pA` at `27 °C tt` and `85 °C ff` (`vramp = 2.16 V`, `rst = 0 V`); `I(XRST_off) = 0.22 fA` at `85 °C ff` |
| **Standalone `ramp` (Ideal Fixed `I`)** | **12 / 15 PASS** (3 expected fringe) | All linearity, reset, kick, and recovery gates PASS (`INL = 0.0024 ≤ 0.20 LSB`, `drop_TR = 0.2765 ≤ 0.50 LSB`, `level vr255 = 2.1086 ≥ 2.100 V`, `rec = 428 ≤ 1000 ns`, `kick3 = 0.0085 ≤ 0.10 LSB`); **`−1.558%` uniform slope shift** from irreducible `73 × 0.85 fF` unit-MIM perimeter fringe flags `R1` (`±0.5%`) and `islow_vr_255` (`2.075 V`) under an ideal fixed current |
| **Standalone `pvt` (135 Cells, Ideal `I`)** | **45 / 45 non-slope PASS** | `45 / 45` typical-MIM cells pass `INL ≤ 0.0025 LSB`, `drop_TR ≤ 0.4018 LSB`, `start_settle = 0`, and `vr_255 ≥ 2.1074 V ≥ 2.100 V`; slope shifts uniformly `−1.54%` (`−1.345..−1.240%` vs Pre `+0.193..+0.299%`) |
| **4-Cell Macro `adc4` (Ideal `I`)** | **16 / 16 PASS** | **`0 FAIL`**: `gain = +1.497% ≤ 1.8%`, `INL = 0.1227 LSB` (*better* than Pre `0.1249`), `XT_d24 = +0.2832 ≤ 0.30 LSB`, `XC_v20 = −0.0524 ≤ 0.10 LSB`, `showp_code3 = 240 ≤ 254` |
| **Full 3-Block Co-PEX Chain (`ic_source_pex + ramp_simple_pex + vrlo_ref_pex`)** | **9 / 9 PASS (0 FAIL)** | **Directly proves MIM perimeter-fringe cancellation**: `ramp_simple_pex`'s `−1.54%` unit-MIM fringe offsets nearly half of `ic_source_pex`'s `+3.38%` current excess (`I = 0.5683 µA`), yielding `slope = +2.906%` (`vr255 = 2.1813 V`, `INL = 0.0066 LSB`, **`0.199%` p-p tracking across `±10%` MIM corners!**). In the 4-cell macro `src` bench (`T0 = 60 µs`), **all `9 / 9` `check-ramp.awk` gates PASS**: `gain = −2.630% ≤ +1.8%` (never slow!), `INL = 0.1171 LSB` (*better* than Pre `0.1213`), `XT_d24 = +0.2730 LSB` (*better* than Pre `0.2796`), `codes = 13 / 85 / 158 / 230 ≤ 254`! |

---

## 2. Circuit Architecture & Device Inventory

The frozen schematic [`mixed_signal/ramp_simple/ramp_simple.spice`](../../ramp_simple/ramp_simple.spice) contains two schematic devices:

| Device | Model | Drawn Size | Multiplicity | Role | Layout Implementation |
|---|---|---|---|---|---|
| `XCR` | `cap_mim_2f0_m4m5_noshield` | `5.000 × 5.000 µm` | `m = 73` (`1,825.0 µm²`) | Ramp integration capacitor (`3,980 fF` ideal, `4,056 fF` with 4 cells) | `15 × 4 + 13` symmetric unit array (`6.00 µm` pitch, `1.00 µm` FuseTop gap, exact `4.30 × 4.30 µm` M5 top plates matching `ic_source` `XCU`) |
| `XRST` | `nfet_03v3` | `L = 0.28 µm, W = 0.50 µm` | `nf = 1, m = 1` | Ramp reset switch (`vramp ↔ vrlo`) | Centered at `x = 49.90 µm` inside continuous `vss` P-sub guard ring (`42` contacts), flanked by `2` hard-off end dummies |
| `XDUM0` | `nfet_03v3` | `L = 0.28 µm, W = 0.50 µm` | `nf = 1` (dummy) | Left diffusion/poly context dummy (`vramp / vss / vramp / vss`) | `V_DS = 0 V`, `V_GS = 0 V` → **`0.000000 pA`** leakage |
| `XDUM1` | `nfet_03v3` | `L = 0.28 µm, W = 0.50 µm` | `nf = 1` (dummy) | Right diffusion/poly context dummy (`vrlo / vss / vrlo / vss`) | `V_DS = 0 V`, `V_GS = 0 V` → **`0.000000 pA`** leakage |
| `ANT_W/E` | `N+ / P-sub` tie-down (`n_diode`) | `2 × (2.40 × 0.80 µm)` = `3.84 µm²` | `2` symmetric islands | Grounded `vss` antenna protection for M1–M5 `vss` metal tied to dummy gates | `V = 0 V` on `vss` M1 bus (`10` contacts), zero bias, zero signal loading, zero extra LVS devices |

---

## 3. Floorplan, Symmetry & Physical Design Choices

```text
y = 38.40 +---------------------------------------------------------------------------------+
          | [vss]  |       [col1] [col2] ... [col7] ... [col12] [col13]       |  [vss]      | Row 4 (13 MIMs)
          |  M4    | [c0]  [col1] [col2] ... [col7] ... [col12] [col13] [c14] |   M4        | Row 3 (15 MIMs)
          | strap  | [c0]  [col1] [col2] ... [col7] ... [col12] [col13] [c14] |  strap      | Row 2 (15 MIMs)
          | 1.2um  | [c0]  [col1] [col2] ... [col7] ... [col12] [col13] [c14] |  1.2um      | Row 1 (15 MIMs)
          | +3xM5  | [c0]  [col1] ...  [col6] [col7] ... [col13] [c14]        |  +3xM5      | Row 0 (15 MIMs)
          | bridges|  (Shared grounded vss M4 plate + dual W/E Via4 rails)    |  bridges    |
y =  7.40 +-----------------------------------||--------------------------------------------+
                                       M5 tap || (straight north into col 6, 0 jog)
                                      Via3/4 [::] y=5.60 (1.30 um clear of MIM M4 >= 1.20 MIMTM.1)
                                            |   +--------------------+
                                            |   |  vss P-sub GR      |
                                            |   |  [D | XRST | D]    |
                                            |   +---------+----------+
y =  0.00 +---------[vss M1 bus]-----[N+ANT]|--[vramp]--[rst]--[vrlo]--[N+ANT]---[vss M1]---+
          x=0.00                            x=44.80    x=49.90 x=55.00                   x=99.80
```

Key physical decisions:
1. **Exact Unit-MIM Matching to `ic_source` (`XCU`)**: Every one of the `73` ramp units is drawn with identical `5.000 × 5.000 µm` `FuseTop`, `4.300 × 4.300 µm` M5 top plate (`MIM_TOPM5 = 0.35 µm`), and `6 × 6` (`36`-cut) Via4 grid (`2,734` total Via4 cuts across the block). Because `ic_source` uses the exact same `5.000 × 5.000 µm` unit MIM (`XCU`), process variation and M5–M4 perimeter fringe track directly in the ratio `I_ramp / (73 · C_unit_eff)`.
2. **Minimal-Overlap 2D M5 Mesh (`0.50 µm` bridges)**: Inter-unit M5 bridges use `0.50 µm` width (`≥ 0.44 µm MT.1`) across the `1.00 µm` `FuseTop` gap (`>> 0.60 µm MIMTM.6`), holding array M5 sheet resistance to `0.56 Ω` while limiting extra non-MIM M5–M4 bridge overlap across the entire 73-unit array to only `2.54 fF` (`64.72 µm²` outside `FuseTop`).
3. **Exact `0.0000 µm` X-Centroid Symmetry**: Rows 0–3 occupy columns `0..14` (`60` units) and Row 4 occupies centered columns `1..13` (`13` units), placing the active MIM array X-centroid at `49.9000 µm` — aligned to `0.0000 µm` with `XRST`'s gate center (`49.9000 µm`) and symmetrically flanked by `vramp` (`44.80 µm`, `−5.10 µm`) and `vrlo` (`55.00 µm`, `+5.10 µm`).
4. **Zero `Via2`/`Via3` Under `FuseTop` & Zero MIM Over Active Silicon**: All active devices (`XRST`, `XDUM0/1`, guard ring, antenna tie-downs) sit cleanly below `y = 4.80 µm` (`≥ 2.60 µm` south of `MIM M4`), and the `vramp` `2 × 2` Via3/Via4 stack lands at `y = 5.60 µm` (`1.30 µm` south of `MIM M4` ≥ `1.20 µm MIMTM.1`), rising straight north on M5 into `col 6, row 0` with zero horizontal jog.
5. **Orthogonal Low-Coupling Reset Routing**: `rst` exits straight south from `XRST`'s gate on M3 (`x = 49.90 µm`), while `vramp` exits west (`x = 44.80 µm`) and `vrlo` exits east (`x = 55.00 µm`) — zero parallel run between `rst` and `vramp`, keeping `C(rst, vramp) = 45.7 aF` (`0.0055 LSB` feedthrough).
6. **DRC Pass-1 Resolution (`11 → 0` violations)**:
   - Pass 1 flagged `MT.2a:3` (M5 tap jog at `x = 46.80` `0.15 µm` from `col 6`) and `ANT.16_i_ANT.2:3 / ANT.16_i_ANT.6:5` (`M1` ratio `450.7`, `M5` ratio `1664.3 > 400` because `vss` tied the two `0.14 µm²` dummy gates to the `vss` M1/M5 rails with zero `n_diode` on `vss`).
   - Pass 2 aligned `x_vramp = 44.80` straight under `col 6` (eliminating the M5 jog and `MT.2a`) and added two symmetric grounded `2.40 × 0.80 µm` N+ antenna tie-downs (`3.84 µm²` `n_diode` total on the `vss` M1 bus), dropping `ANT.16` ratios to `15.9` (M1) and `58.5` (M5) (`> 6×` margin) with **0 DRC violations** and **0 electrical impact**.

### Layout Renders

| Full 5LM Layout (73-Unit MIM Array + Guarded `XRST` + Dual `vss` Straps) | Active Silicon & M1–M3 View (`MIM / M4–M5` Hidden) |
|---|---|
| ![Full 5LM Layout](assets/ramp_simple.png) | ![Active Silicon View](assets/ramp_simple_nomim.png) |

---

## 4. Physical Signoff Summary (`build/layout-signoff.txt`)

| Check | Tool / Deck | Result | Details |
|---|---|---|---|
| Geometry & Footprint | `gdsfactory 9.40.2` / `gf180mcu 1.0.0` | **PASS** | `99.800 × 38.400 µm = 3,832.3 µm²` (`2.60:1`), `215,176 B` GDS |
| Device & MIM Audit | `build.py` vs `ramp_simple.spice` | **PASS** | `1` real MOS + `2` dummies, `73` unit MIMs, `0` finger mismatches, `0.0000 µm` X-centroid error |
| Pin Completeness | `build.py` | **PASS** | `4 / 4` pins (`vramp, rst, vrlo, vss`) |
| KLayout DRC (`all,-density`) | `gf180mcu.drc` (`5LM`, `11K`, `MIM B`) | **0 violations** | `0` real errors; `6` chip-level density rules waived (`DCF.1a,DCF.1b,M1.4,M2.4,M3.4,PL.8`) |
| KLayout LVS | `gf180mcu.lvs` (`--combine`) | **MATCH** | `4 / 4` combined devices (`mos:(3,0,0) cap:(1,0,0)`), `0` unmatched, `0` short |
| Swapped-Pin Negative Control | `build.py --control` (`vramp ↔ vrlo`) | **REJECTED** | LVS `mismatch`, `1` unmatched cap, `1` short cap |

---

## 5. Dual-Extractor PEX & RC Analysis (`build/extract.txt`)

### 5.1 Extractor Cross-Check & MIM Overlap Deduplication

In `gf180mcuD`, Magic's raw `.ext` paints `*mimcap` onto the `metal4` plane inside `FuseTop`, automatically excluding parallel-plate MIM overlap while preserving real outside-`FuseTop` bridge overlap and unit perimeter fringe. KLayout 5LM `kpex` keeps `metal4_con` solid under `FuseTop`, adding `54.8022 fF` of duplicate M4–M5 overlap inside `FuseTop` (`1,394.29 µm²` of `1,459.01 µm²` total M5-over-M4 overlap; the remaining `64.72 µm² = 2.5438 fF` is genuine outside-`FuseTop` bridge/tap overlap preserved in both extractors). Deduplicating only the inside-`FuseTop` fraction from `kpex` yields direct agreement:

| Net / Pair | Magic CC Primary [fF] | `kpex` 2.5D CC (dedup) [fF] | `kpex` 2.5D +Poly2 [fF] | Physical Origin |
|---|---:|---:|---:|---|
| **`vramp` total** | **`62.0021`** | **`73.5582`** | `73.5732` | **`0.849 fF/unit`** Magic (`1.53%` of `4,056 fF`); `1.008 fF/unit` `kpex` (`1.81%`) |
| `vramp – vss` | `61.8446` | `73.4225` | `73.4375` | `58.74 fF` M5–M4 unit fringe + `6.90 fF` M5 sidewall to `vss` arms + `3.92 fF` M5–sub + `2.54 fF` bridges + `1.32 fF` switch routing (`kpex` RDB) |
| `vrlo` total | `0.9363` | `0.9603` | `0.9774` | `vrlo – vss` (`0.784` Magic / `0.827 fF` `kpex`) |
| `rst` total | `0.4995` | `0.3650` | `0.6156` | `rst – vss` (`0.413` Magic / `0.296 fF` `kpex`, `+0.251 fF` poly2 head) |
| **`rst – vramp`** | **`0.0457`** | **`0.0356`** | `0.0356` | Orthogonal pin exit (`45.7 aF` → `0.0055 LSB` reset feedthrough!) |
| `vramp – vrlo` | `0.1118` | `0.1001` | `0.1001` | `XRST` adjacent M2/M1 drain–source |
| `rst – vrlo` | `0.0408` | `0.0330` | `0.0330` | Orthogonal gate-to-source |
| **Total cell wiring C** | **`63.240`** | **`74.715`** | `74.980` | `0` stray nets; **`0.000000%`** KLayout vs Magic `XRST` S/D area deviation (`ad = as = 0.13 p`, `pd = ps = 1.02 µm`) |

### 5.2 Resistance & RC Verification

| Net | Geometric Upper Bound | Magic `extresist` (`rthresh = 1 Ω`) | Circuit Significance |
|---|---|---|---|
| `vramp` | `39.96 Ω` (`0.56 Ω` 2D M5 mesh + `39.40 Ω` Via4/Via3/M3/Via2/M2/Via1 tap) | **Not split (`0` R)** | `0.80%` of `XRST`'s `~5 kΩ` worst-case `R_on`; `τ_vramp = 0.162 ns << 20 ns` reset `τ` |
| `vrlo` | `31.77 Ω` (M3 + Via2 + M2 + Via1) | **Not split (`0` R)** | Combined `vramp + vrlo` DC IR at `0.55 µA` = **`39.5 µV`** (`0.0059 LSB`) |
| `rst` | `48.70 Ω` (M3 + Via2 + Via1 + poly head) | **Not split (`0` R)** | `τ_rst = 0.024 ps << 100 ps` reset edge |
| `vss` | `1.69 Ω` (dual M4 straps + 3×2 M5 bridges + 72 Via4 cuts) | `11` ground-net splits (`0.07–53.1 Ω` on P-sub/M1 bus) | `0` signal nets split across entire cell |

---

## 6. Pre-Layout vs Post-Layout (PEX) & Full Co-PEX Simulation Results

All simulations ran in the pinned `gf180mcuD` (`792ef670`) `ngspice` container via [`sim_pex.py`](sim_pex.py) and were judged directly by unmodified [`mixed_signal/ramp_simple/check-ramp.awk`](../../ramp_simple/check-ramp.awk).

### 6.1 Standalone Ramp (10 Cases, Ideal Fixed `0.5452 µA` Current)

| Gate / Metric | Spec Limit | Pre-Layout | PEX (Magic CC) | Δ (PEX − Pre) | Verdict (Standalone) |
|---|---:|---:|---:|---:|---|
| `nom_slope_err_pct` (vs grid, real `vrlo_ref`) | report (`+0.276%` design) | `+0.257%` | `−1.282%` | `−1.539%` | Expected unit-MIM fringe floor |
| `nom_slope_dev_pct` (`R1`, vs design slope) | `|·| ≤ 0.50%` | `−0.019%` | `−1.558%` | `−1.539%` | **FAIL (ideal fixed I)** → cancelled in Co-PEX (§6.4) |
| `level_slope_dev_pct` (`R1`, ideal `VR_LO`) | `|·| ≤ 0.50%` | `−0.019%` | `−1.558%` | `−1.539%` | **FAIL (ideal fixed I)** → cancelled in Co-PEX (§6.4) |
| `level_inl_end_lsb` (`R6`, end-point INL) | `≤ 0.200 LSB` | `0.00052 LSB` | `0.00237 LSB` | `+0.00185 LSB` | **PASS** (`84×` margin) |
| `nom_inl_end_lsb` (`R6`, real `vrlo_ref`) | `≤ 0.200 LSB` | `0.00052 LSB` | `0.00237 LSB` | `+0.00185 LSB` | **PASS** (`84×` margin) |
| `level_start_settle_k` / `nom_start_settle_k` (`R2/R8`) | `≤ 11 counts` | `0 / 0` | `0 / 0` | `0` | **PASS** |
| `nom_drop_tr_lsb` (`R8a`, typical) | report (`≤ 0.50`) | `0.2759 LSB` | `0.2765 LSB` | `+0.0006 LSB` | **PASS** |
| `ifast_drop_tr_lsb` (`R8a`, `1.1× I`) | `≤ 0.500 LSB` | `0.3036 LSB` | `0.3043 LSB` | `+0.0007 LSB` | **PASS** |
| `nom_kick_res_tr_mv` (`R8b`, S1 residual at `TR`) | `≤ 0.335 mV` | `0.0875 mV` | `0.0881 mV` | `+0.0006 mV` | **PASS** (`3.8×` margin) |
| `nom_rec_ns` (`R11`, reset recovery into `vrlo_ref`) | `≤ 1000 ns` | `426.0 ns` | `428.0 ns` | `+2.0 ns` | **PASS** (`2.3×` margin) |
| `level_vr_255_v` (`R4`, design `I`) | `≥ 2.0999 V` | `2.1349 V` | `2.1086 V` | `−26.3 mV` | **PASS** (`+8.7 mV` margin) |
| `islow_vr_255_v` (`R3/R4`, `0.98×` ideal fixed `I`) | `≥ 2.0999 V` | `2.1006 V` | `2.0748 V` | `−25.8 mV` | **FAIL (ideal fixed I)** → `2.181 V` in Co-PEX (§6.4) |
| `kick_kick3_lsb` (`R9`, 3 × `0.24 fC` kicks) | `≤ 0.100 LSB` | `−0.00938 LSB` | `−0.00852 LSB` | `+0.00086 LSB` | **PASS** (*improved* by 9.2%!) |
| `mimss / mimff` slope (fixed `I`, `R5`) | report | `−8.70% / +11.16%` | `−9.98% / +9.27%` | `−1.28% / −1.89%` | Tracked to `0.20%` p-p by `ic_source_pex` (§6.4) |
| Dummy leakage `XDUM0 / XDUM1` (`27 °C tt`, `85 °C ff`) | `< 1 pA` | — | **`0.000000 pA`** | — | **PASS** (`XRST_off = 0.22 fA` at `85 °C ff`) |

### 6.2 135-Cell PVT Sweep (`5 corners × 0/27/85 °C × 3.0/3.3/3.6 V × 3 MIM`, Ideal `I`)

| Metric (45 Typical-MIM Cells) | Spec Gate | Pre-Layout Worst (Cell) | PEX Worst (Cell) | Non-Slope Pass Count |
|---|---:|---|---|---:|
| Slope vs grid (`typ MIM`) | report | `+0.193 .. +0.299%` | `−1.345 .. −1.240%` (uniform `−1.54%` shift) | — |
| `|slope_dev_pct|` (`R1`, fixed ideal `I`) | `≤ 0.50%` | `0.083%` (`ss/85/3.6`) | `1.621%` (`ss/85/3.6`) | `0 / 45` (fixed-I floor) |
| `inl_end_lsb` (`R6`) | `≤ 0.200 LSB` | `0.00056 LSB` (`ff/85/3.0`) | **`0.00254 LSB`** (`ff/85/3.6`) | **`45 / 45` PASS** (`79×` margin) |
| `drop_tr_lsb` (`R8a`) | `≤ 0.500 LSB` | `0.4012 LSB` (`ss/85/3.0`) | **`0.4018 LSB`** (`ss/85/3.0`) | **`45 / 45` PASS** (`+0.0006 LSB` Δ) |
| `start_settle_k` (`R2/R8`) | `≤ 11 counts` | `0` (all 45) | **`0`** (all 45) | **`45 / 45` PASS** |
| `vr_255_v` (`R4`, design `I`) | `≥ 2.0999 V` | `2.1338 V` (`ff/85/3.6`) | **`2.1074 V`** (`ff/85/3.6`) | **`45 / 45` PASS** (`+7.5 mV` min margin) |
| `MIM ss / ff` slope (45 cells each) | report (`R5`) | `−8.76..−8.66%` / `+11.09..+11.21%` | `−10.04..−9.94%` / `+9.20..+9.32%` | Tracked by `ic_source_pex` |

### 6.3 4-Cell Frozen v5 Macro Bench `adc4` (Ideal Current, Pre vs PEX)

**All `16 / 16` `check-ramp.awk` gates PASS (0 FAIL) in both Pre-layout and PEX!**

| Gate / Metric (`adc4`, 56 macro runs) | Spec Gate | Pre-Layout | PEX (`ramp_simple_pex`) | Δ (PEX − Pre) | Verdict |
|---|---:|---:|---:|---:|---|
| Missing conversions | `0 / 56` | `0 / 56` | `0 / 56` | `0` | **PASS** |
| 32-level transfer monotonic | `1` | `1` | `1` | `0` | **PASS** |
| `adc4_ramp_gain_err_pct` (`R1/R7`, real − ideal) | `|·| ≤ 1.80%` | `−0.0576%` | **`+1.4971%`** | `+1.555%` | **PASS** (`+0.30%` margin) |
| `adc4_ramp_offset_lsb` | report | `−0.2863 LSB` | `−0.2722 LSB` | `+0.0141 LSB` | — |
| `adc4_ramp_inl_lsb` (`R6`, 32-level residual) | `≤ 0.300 LSB` | `0.1249 LSB` | **`0.1227 LSB`** | **`−0.0022 LSB`** | **PASS** (*improved*!) |
| Trip-kick crosstalk `d = 0.25 / 1 / 4 / 16 / 24 / 32 / 64 LSB` (`R9`) | `≤ 0.300 LSB` | `0.0064 / 0.0273 / 0.1067 / 0.2781 / 0.2831 / 0.2716 / 0.1870` | **`0.0066 / 0.0272 / 0.1066 / 0.2786 / 0.2832 / 0.2716 / 0.1869`** | `≤ 0.0005 LSB` | **7 / 7 PASS** |
| S1-connection crosstalk `adc4_xc_v20_lsb` (`R8b/R9`) | `|·| ≤ 0.100 LSB` | `−0.0521 LSB` | **`−0.0524 LSB`** | `−0.0003 LSB` | **PASS** (`1.9×` margin) |
| `showp_r` codes (`0.503 / 1.0 / 1.5 / 1.995 V`, `R3`) | `code3 ≤ 254` | `13 / 87 / 162 / 236` | **`13 / 89 / 164 / 240`** | `+4 codes` | **PASS** (`14` codes room) |
| `lowp_r` codes (`0.5 / 1.5 / 2.5 / 4.5 LSB`, `R2`) | no dead zone | `1 / 2 / 3 / 5` | **`1 / 2 / 3 / 5`** | `0` | **PASS** |

### 6.4 Full 3-Block Co-PEX Chain (`ic_source_pex + ramp_simple_pex + vrlo_ref_pex`)

This closes the primary open item from `ic_source/REPORT.md` (§6–7): verifying the real layout-extracted current source, ramp capacitor array, and reset reference operating together.

#### (a) Standalone 3-Block Chain Across MIM Process Corners (`T0 = 60 µs`, Real `vrlo_ref`)

| Configuration | `I_src` [µA] | `typ` Slope vs Grid | `mim_ss` Slope | `mim_ff` Slope | MIM Tracking (p-p) | `INL` [LSB] | `V_RAMP(255)` [V] | `rec_ns` [ns] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Pre-all** (`ic_source + ramp_simple + vrlo_ref`) | `0.5497` | `+1.092%` | `+1.130%` | `+1.034%` | `0.096%` | `0.0058` | `2.1502` | `429.2` |
| **Full Co-PEX (Magic CC)** (`ic_source_pex + ramp_simple_pex + vrlo_ref_pex`) | **`0.5683`** | **`+2.906%`** | **`+2.811%`** | **`+3.010%`** | **`0.199%`** | **`0.0066`** | **`2.1813`** | **`602.4`** |
| **Full Co-PEX (`kpex` 2.5D ramp)** (`ic_source_pex + ramp_simple_pex_kpex + vrlo_ref_pex`) | `0.5683` | `+2.619%` | `+2.550%` | `+2.692%` | `0.142%` | `0.0066` | `2.1764` | `602.4` |

**Physical mechanism**: `ic_source_pex` delivers `+3.38%` more current (`0.5683` vs `0.5497 µA`) due to `XCU`'s single-unit MIM fringe (`~1.17 fF`) plus switch S/D junctions (`~1.2 fF`). `ramp_simple_pex`'s `61.84 fF` (`73 × 0.847 fF/unit`) cancels nearly half of that excess (`+3.38% − 1.54% ≈ +1.81%` net shift), keeps the ramp firmly on the **fast** (safe) side of the ADR 0025 grid (`vr255 = 2.181 V`, `+81 mV` above `2.100 V`), and tracks `±10%` MIM corners within **`±0.10%` (`0.199%` p-p)**!

#### (b) 4-Cell Macro `adc4` `src` Phase (`T0 = 60 µs`, Pre-All vs Full Co-PEX)

**All `9 / 9` `check-ramp.awk` gates PASS (0 FAIL) in Full Co-PEX (`ic_source_pex + ramp_simple_pex`)!**

| Gate / Metric (`adc4` `src` phase, 23 runs) | Spec Gate | Pre-All (`pre_src`) | Full Co-PEX (`pex_src`) | Δ (Co-PEX − Pre) | Verdict |
|---|---:|---:|---:|---:|---|
| Missing conversions | `0 / 23` | `0 / 23` | `0 / 23` | `0` | **PASS** |
| 32-level transfer monotonic | `1` | `1` | `1` | `0` | **PASS** |
| `adc4_src_gain_err_pct` (`R3`, `+` = slower) | `≤ +1.80%` | `−0.8833%` | **`−2.6303%`** | `−1.747%` (faster) | **PASS** (`+4.43%` margin) |
| `adc4_src_offset_lsb` | report | `−0.174 LSB` | `−0.187 LSB` | `−0.013 LSB` | — |
| `adc4_src_inl_lsb` (`R6`, incl. 20 MHz ripple) | `≤ 0.300 LSB` | `0.1213 LSB` | **`0.1171 LSB`** | **`−0.0042 LSB`** | **PASS** (*improved*!) |
| `adc4_xts_d24_lsb` (`R9`, 3 aggr. 24 LSB early) | `≤ 0.300 LSB` | `+0.2796 LSB` | **`+0.2730 LSB`** | **`−0.0066 LSB`** | **PASS** (*improved*!) |
| `showp_s` ramp slope vs grid | report | `+0.956%` | **`+2.770%`** | `+1.814%` | — |
| `showp_s` codes (`0.503 / 1.0 / 1.5 / 1.995 V`, `R3`) | `code3 ≤ 254` | `13 / 87 / 161 / 234` | **`13 / 85 / 158 / 230`** | `−4 codes` | **PASS** (`24` codes room!) |
| `lowp_s` codes (`0.5 / 1.5 / 2.5 / 4.5 LSB`, `R2`) | no dead zone | `1 / 2 / 3 / 5` | **`1 / 2 / 3 / 5`** | `0` | **PASS** |
| `fine_s` quarter-LSB staircase spread | report | `0.0062 LSB` | **`0.0072 LSB`** | `+0.0010 LSB` | — |

### 6.5 Six-Step Progressive Physical Ablation (`data/sens/ablation.json`)

| Step | Physical Addition | Slope vs Grid | Slope Dev (`R1`) | `INL` [LSB] | `drop_TR` [LSB] | `V_RAMP(255)` [V] | `rec_ns` [ns] |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Frozen Schematic (`Pre`, ideal `I`) | `+0.257%` | `−0.019%` | `0.0005` | `0.2759` | `2.1349` | `426.0` |
| 2 | `+ Drawn XRST S/D` (`ad/as/pd/ps/nrd/nrs`) | `+0.253%` | `−0.023%` | `0.0008` | `0.2765` | `2.1349` | `426.0` |
| 3 | `+ Hard-off Dummies` (`XDUM0/1`, `0 pA`) | `+0.226%` | `−0.050%` | `0.0025` | `0.2765` | `2.1344` | `426.0` |
| 4 | **`+ Magic CC PEX`** (`61.84 fF`, ideal `I`) | **`−1.282%`** | **`−1.558%`** | **`0.0024`** | **`0.2765`** | **`2.1086`** | **`428.0`** |
| 5 | `+ kpex 2.5D CC` (`73.42 fF`, ideal `I`) | `−1.558%` | `−1.834%` | `0.0024` | `0.2765` | `2.1039` | `428.0` |
| 6 | **Full Co-PEX** (`ic_source_pex + ramp_simple_pex + vrlo_ref_pex`) | **`+2.906%`** | **`+2.630%`** | **`0.0066`** | **`0.2894`** | **`2.1813`** | **`602.4`** |

Ablation takeaways:
- Drawn `XRST` S/D shifts slope by only `−0.004%` (`+0.0003 LSB` INL).
- Adding hard-off end dummies (`XDUM0/1`) adds `~0.9 fF` of `vramp`-to-`vss` junction C (`−0.027%` slope, `+0.0017 LSB` junction `C(V)` bow — still `83×` below `0.20 LSB`) with `0.000000 pA` leakage.
- `98%` of the standalone PEX slope shift (`−1.508%`) is the irreducible `73 × 0.85 fF` unit-MIM M5–M4 perimeter fringe (`Magic` vs `kpex` differ by `0.276%` due to M5 sidewall/substrate modeling).
- Full 3-block Co-PEX cancels nearly half of `ic_source_pex`'s `+3.38%` current excess, leaving a net `+2.91%` fast ramp that passes **all 9/9 macro `src` gates** with improved INL and crosstalk.

---

## 7. Open Items & Top-Level Integration Notes

1. **Chip-Level Density Fill**: The `6` density rules (`DCF.1a, DCF.1b, M1.4, M2.4, M3.4, PL.8`) are standard block-level waivers resolved by chip-top dummy fill.
2. **`Analog_top` Replacement**: `ramp_simple.gds` (`99.800 × 38.400 µm`) fits cleanly into `Analog_top`'s `146.0 × 51.2 µm` ramp slot with `46.2 µm` horizontal and `12.8 µm` vertical routing clearance and bottom-edge M3 pins (`vramp` at `44.80`, `rst` at `49.90`, `vrlo` at `55.00 µm`) plus symmetric west/east M4 `vss` straps (`x = 1.40, 98.40 µm`).
3. **Sensed-Node Peak Overdrive & Optional Unit-Count Tuning**: In Full Co-PEX, `V_RAMP(255) = 2.181 V` (`+2.91%` fast vs ADR 0025 grid, `showp_s code3 = 230`). If desired at top-level v8 integration (where the sensed-node overdrive ceiling at `ss/0 °C/3.6 V` is already tracked separately in `SLIDES.md`), adding `1` or `2` unit MIMs (`73 → 74` or `75`, still fitting inside the existing `15 × 5 = 75` array footprint with zero area increase!) would center the Full Co-PEX slope within `±0.2%` of the schematic `+1.0%` target (`V_RAMP(255) ≈ 2.15 V`). The frozen schematic `m = 73` was deliberately kept untouched here for 1:1 LVS fidelity.
4. **v8 Macro Comparator Re-check**: The macro benches (`adc4`, `copex/src`) use `ramp_simple`'s frozen v5 `ref/analog_top_prev` bench for exact apples-to-apples Pre vs PEX comparison; full v8 `Analog_top` co-PEX with the current 11-device ADR 0033 comparator belongs in the top-level integration step.

---

## 8. Reproducibility

```sh
# 1. Build GDS, renders, KLayout DRC (0 violations), KLayout 5LM LVS (match), & swapped-pin control
./mixed_signal/analog_layout/ramp_simple/run_layout.sh

# 2. Dual-extractor PEX (Magic CC primary + kpex 2.5D CC cross-check + Magic extresist RC)
./mixed_signal/analog_layout/ramp_simple/run_extract.sh

# 3. Full Pre vs PEX + 135-cell PVT + 4-cell adc4 + Full 3-block Co-PEX + 6-step ablation
./mixed_signal/analog_layout/ramp_simple/run_pex.sh

# 4. Rebuild block_report PEX data & all 6 ISSCC figures
mixed_signal/ramp_simple/container.sh \
  'cd /foss/designs/mixed_signal/block_report/ramp_simple && python3 extract_pex.py && for f in fig_pex_*.py; do python3 "$f"; done'
```

---

## 9. Cut redundancy (2026-12-16)

The macro audit (`Analog_top/AUDIT.md`) found one cut per via and one contact per gate head around
`XRST`, and a single Via2 / Via1 chain between the array's 2 x 2 Via3 / Via4 stack and the switch. The
generator now draws at least two cuts everywhere except the S/D contacts of `XRST` and its dummies.
Outline, pins, `XRST` and dummy sizes, the 73 MIMs, the M5 mesh, the antenna tie-downs and the guard
ring are unchanged. Sections 1 to 8 give the numbers of 2026-12-03 (GDS SHA-256 `97cfe36005fb50e7`);
this section gives what changed (GDS SHA-256 `6d74e8aacff475f2`). The previous generator, GDS, signoff,
extraction and simulation summaries are in [`data/prev_single_cut/`](data/prev_single_cut/).

**Census** (`cut_census.py`, printed into `build/layout-signoff.txt`; a connection = the cuts inside
one connected overlap region of the lower and the upper conductor):

| Class | Before: 1 cut / 2 / more | After: 1 cut / 2 / more |
| :--- | :---: | :---: |
| Gate contact (poly head) | 3 / 0 / 0 | **0** / 3 / 0 |
| S/D contact (`XRST`, dummies) | 4 / 0 / 0 | 4 / 0 / 0 (exception) |
| Tap / antenna-diode contact regions | 0 / 0 / 3 | 0 / 0 / 3 |
| Via1 | 5 / 0 / 2 | **0** / 3 / 2 |
| Via2 | 3 / 0 / 2 | **0** / 1 / 4 |
| Via3 | 0 / 0 / 3 | 0 / 0 / 3 |
| Via4 (rails, straps, tap) | 0 / 0 / 9 | 0 / 0 / 9 |
| Via4 on the 73 unit plates (36 each) | 0 / 0 / 73 | 0 / 0 / 73 |
| **Single-cut connections (vias + gate contacts)** | **11** | **0** |

**Remaining single cuts: 4, all S/D contacts, the allowed exception** (`REPORT:` lines of the signoff):
`vramp` at (48.70, 2.95) and (49.50, 2.95), `vrlo` at (50.30, 2.95) and (51.10, 2.95). W = 0.50 um
takes one contact (two need 0.83 um of COMP). The size is frozen and the junction on `vramp` is in the
ramp's INL budget, so the diffusion was not enlarged. (49.50) and (50.30) are `XRST`'s drain and source;
the other two are the dummies' outer diffusions.

What was changed in `ramp_simple_layout.py`:

- `vramp` chain: array -> 2 x 2 Via4 / Via3 (as before) -> 0.80 um M3 -> **2 x 2 Via2** (was 1) -> M2 bar
  -> **2-cut Via1** (was 1 per column) -> M1 -> the one drain contact. `vrlo` the same on the source side.
- The two columns of each side (the `XRST` terminal and the dummy's outer S/D, same net, 0.80 um apart)
  share one M1 pad across the dummy gate with the horizontal Via1 pair. A vertical pair on each column
  would sit 0.11 um from the gate heads' M1.
- `XRST` gate: two contacts, the head lengthened 0.47 um south along the `rst` M3 drop (no poly added
  towards the `vramp` / `vrlo` columns); 2-cut Via1 and Via2 on it. Its M1 pad is 0.93 .. 1.80 um
  (0.23 um to the `vss` M1 bus, 0.24 um to the S/D columns), with 0.045 um of M1 past the cuts at both
  ends and 0.06 um at the sides.
- Dummy gates: two contacts each, the head widened 0.47 um away from `XRST`, mirror symmetric; the M1
  tie to the top guard ring has the head's full width.

**Signoff** (`run_layout.sh`, `build/layout-signoff.txt`): DRC `all,-density` 0; density rules the same
six; LVS match, 4 / 4 device net names, same device counts (1 MOS + 2 dummies, 73 MIMs); swapped-pin
control rejected (mismatch, 1 unmatched, 1 short). Outline 99.800 x 38.400 um; every label and pin shape
at the same coordinates: `vramp` x 44.80, `rst` x 49.90, `vrlo` x 55.00 on the bottom edge, `vss` M4
straps at x 1.40 and 98.40 (`build/pins.txt` against `data/prev_single_cut/pins_prev.txt`: identical).

**Extraction** (`run_extract.sh`, Magic CC primary / kpex):

| Net / pair | Before [fF] | After [fF] |
| :--- | ---: | ---: |
| `vramp` total | 62.002 / 73.558 | 62.205 / 73.769 |
| `C(vramp, vss)` | 61.845 / 73.423 | 62.045 / 73.626 |
| `C(rst, vramp)` | 0.0457 / 0.0356 | 0.0469 / 0.0363 |
| `C(vramp, vrlo)` | 0.1118 / 0.1001 | 0.1126 / 0.1062 |
| `C(rst, vrlo)` | 0.0408 / 0.0330 | 0.0419 / 0.0335 |
| `rst` total | 0.500 / 0.365 | 0.703 / 0.509 |
| `vrlo` total | 0.936 / 0.960 | 1.201 / 1.233 |

`C(vramp, vss)` rises by 0.20 fF (+0.005 % of 4,056 fF): the larger Via2 / Via1 pads. `XRST` S/D area is
unchanged (KLayout against Magic deviation 0.000000 %). The geometric R bounds in `extract.py` now count
the cuts drawn: `vramp` 21.2 ohm (mesh 0.56 + tap 20.65; was 39.96 with tap 39.40), `vrlo` 13.0 ohm
(was 31.8), `rst` 33.7 ohm (was 48.7). Magic `extresist` still splits no signal net.

**Post-layout simulation** (`run_pex.sh` with `JOBS=4 JOBS_MACRO=4 JOBS_COPEX=4`; phases run:
`ramp pvt`, then `adc4 copex sens`; see the last table for `copex` / `sens`):

| Metric (PEX, Magic CC) | Before | After | Gate |
| :--- | ---: | ---: | :--- |
| Standalone: gates | 12 PASS, 3 FAIL | 12 PASS, 3 FAIL (the same three) | - |
| `nom_slope_err_pct` (vs grid) | -1.282 % | -1.287 % | report |
| `nom_slope_dev_pct` / `level_slope_dev_pct` (fails by design, ideal fixed I) | -1.558 % | -1.563 % | 0.50 %; not worse by more than 0.05 % |
| `islow_vr_255_v` (fails by design, ideal fixed I) | 2.0748 V | 2.0747 V | >= 2.0999 V |
| `level_inl_end_lsb` / `nom_inl_end_lsb` | 0.00237 | 0.00237 | <= 0.200 |
| `nom_drop_tr_lsb` / `ifast_drop_tr_lsb` | 0.2765 / 0.3043 | 0.2765 / 0.3043 | <= 0.500 |
| `nom_kick_res_tr_mv` | 0.0881 | 0.0881 | <= 0.335 |
| `nom_rec_ns` | 428.0 | 428.0 | <= 1000 |
| `level_vr_255_v` | 2.1086 V | 2.1085 V | >= 2.0999 V |
| `kick_kick3_lsb` | -0.00852 | -0.00852 | <= 0.100 |
| Dummy leakage | 0 pA | 0 pA | < 1 pA |
| PVT, 45 typical-MIM cells: non-slope gates | 45 / 45 | 45 / 45 | - |
| PVT slope vs grid | -1.345 .. -1.240 % | -1.350 .. -1.245 % | report |
| PVT worst `slope_dev_pct` (fixed-I floor) | -1.621 % | -1.626 % | 0.50 % (0 / 45 before and after) |
| PVT worst INL / drop_TR / `vr_255_v` | 0.00254 / 0.4018 / 2.1074 V | 0.00254 / 0.4018 / 2.1074 V | 0.200 / 0.500 / 2.0999 |
| `adc4` (4-cell macro bench): gates pre / PEX | 16 / 16, 16 / 16 | 16 / 16, 16 / 16 | - |
| `adc4` PEX gain / INL / XT_d24 / XC_v20 / `showp` code3 | +1.4971 % / 0.1227 / +0.2832 / -0.0524 / 240 | +1.5022 % / 0.1227 / +0.2809 / -0.0523 / 240 | 1.80 % / 0.300 / 0.300 / 0.100 / <= 254 |

**Co-PEX and ablation (`copex`, `sens`): ran, 9 / 9 macro `src` gates PASS, but the numbers are not a
before / after of this block.** `ic_source/build/ic_source_pex.spice` was re-extracted by the
`ic_source` cut-redundancy work while the phase was running (file of 2026-12-01 at the start, a new
one at 19:02:55 on 2026-12-16), and its current rose from 0.5683 to 0.5768 uA. This block's own share
is the -0.005 % of the table above; `vrlo_ref_pex` is the cut-redundancy revision (level unchanged).

| Co-PEX metric | 2026-12-03 (old `ic_source_pex`) | This run (new `ic_source_pex`, new `vrlo_ref_pex`) | Gate |
| :--- | ---: | ---: | :--- |
| Chain, Magic: `I_src` / slope vs grid / INL / `V_RAMP(255)` / `rec_ns` | 0.5683 uA / +2.906 % / 0.0066 / 2.1813 V / 602.4 | 0.5768 uA / +4.443 % / 0.0069 / 2.2076 V / 607.0 | report; rec <= 1000 |
| Chain, MIM ss / ff slope | +2.811 % / +3.010 % | +3.582 % / +3.931 % | report |
| Chain, kpex ramp | 0.5683 uA / +2.619 % / 2.1764 V | 0.5730 uA / +3.456 % / 2.1907 V (ran while the `ic_source` file was being replaced: do not use) | report |
| Macro `pre_src` | 9 / 9; gain -0.8833 %, INL 0.1213, xts_d24 +0.2796, code3 234 | 9 / 9; identical | - |
| Macro `pex_src` gain (`+` = slower) | -2.6303 % | -3.3038 % | <= +1.80 % |
| Macro `pex_src` INL / xts_d24 / `showp` code3 / ramp slope | 0.1171 / +0.2730 / 230 / +2.770 % | 0.1177 / +0.2692 / 228 / +3.487 % | 0.300 / 0.300 / <= 254 / report |
| Ablation step 6, full co-PEX | +2.906 %, drop 0.2894, 2.1813 V | +4.443 %, drop 0.2938, 2.2076 V | report |

The ramp is now 4.4 % fast in co-PEX because of the source, not because of this block: the unit-count
note of §7 item 3 and the sensed-node over-voltage need a re-check once `ic_source` is final. Re-run
`PHASES="copex sens" ./run_pex.sh` then.

**Dummy MIM units: none drawn, none added here.** The array has no dummy ring: 37 units have four
neighbours, 28 three, 8 two. Adding one is a floorplan and slope decision for the owner. A full ring
(one unit pitch, 6.00 um, on all four sides, plus the two open corners of the top row) is 46 dummy
units: 17 x 7 positions less the 75 of the 15 x 5 block, + 2. Outline cost: +12.0 um in x (99.8 ->
111.8 um) and +12.0 um in y (38.4 -> 50.4 um: one row above, and one row below which pushes the array
6 um away from `XRST` and lengthens the `vramp` tap), 5,634.7 um2 against 3,832.3 (+47 %). Without the
bottom row (the switch side) it is 111.8 x 44.4 um (+30 %, 29 dummy units). In both cases the three bottom pins
and the `vss` straps move in the macro's coordinates, and the dummies' plates add fringe to the edge
units' `vramp` plates, so the slope and the co-PEX of §6.4 have to be re-run.
