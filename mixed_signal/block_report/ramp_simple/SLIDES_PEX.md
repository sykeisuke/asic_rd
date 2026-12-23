# `ramp_simple` — post-layout (PEX) and co-PEX slides

Block: `mixed_signal/ramp_simple` (`ramp_simple` = `73 × 5.00 × 5.00 µm` unit MIM array + `0.50 / 0.28 µm` NMOS reset switch `XRST`, 4 ports: `vramp rst vrlo vss`; ADR 0025 grid `LSB = 6.702 mV`, `50 ns` count).
Layout & PEX flow: `mixed_signal/analog_layout/ramp_simple/` (`REPORT.md`, GDS `build/gds/ramp_simple.gds`, primary drop-in `build/ramp_simple_pex.spice`, `kpex` cross-check `build/ramp_simple_pex_kpex.spice`, PDK `gf180mcuD` Ciel `792ef670`).
Results: DRC 0, LVS match (swapped-pin control rejected). **Stand-alone bench at an ideal fixed current: 12 PASS / 3 FAIL** (slope in two cases, range with a 2 % slow current). Four-cell macro `adc4` with the extracted ramp: 16 / 16 PASS. Co-PEX macro `src` (extracted `ic_source` + extracted ramp): 9 / 9 PASS, **provisional, see the note below** (`analog_layout/ramp_simple/sim_pex.py`).

**Layout revision**: two cuts per connection (2026-12-17). Numbers are for that GDS unless a line says "single-cut".

**Co-PEX note**: the co-simulations ran with an intermediate `ic_source` extraction (0.577 µA typical). The final `ic_source` layout gives 0.5715 µA. Every line and figure marked co-PEX has to be re-run with it.

Labels: `[M]` measured (this PEX / Co-PEX run), `[U]` user decision, `[P]` PDK / drawn sizes, `[D]` derived, `[A]` assumed, `[C]` contract.

Data & rebuild: `extract_pex.py` → `data/` asserts every metric against `analog_layout/ramp_simple/data/` and `build/layout-signoff.txt`. Rebuild figures inside the pinned container:

```sh
mixed_signal/ramp_simple/container.sh 'cd /foss/designs/mixed_signal/block_report/ramp_simple && python3 extract_pex.py && for f in fig_pex_*.py; do python3 "$f"; done'
```

---

## 1. Layout & Dual-Extractor Parasitic Breakdown

![](fig/ramp_simple_pex_01_layout.png)

**99.8 × 38.4 µm (3,832.3 µm²), 73-unit MIM array and guarded XRST: DRC 0, LVS match**

- Compact 5LM floorplan: **`99.800 × 38.400 µm = 3,832.3 µm²`** (`2.60:1`) [D, `ramp_simple_layout.py`] — fits inside `Analog_top`'s `146.0 × 51.2 µm` slot with **`48.7%` spare area**:
  - Top region: **`73` identical `5.000 × 5.000 µm` unit MIMs** (`1,825 µm² << 10,000 µm²` `MIMTM.11`) arranged `15 × 4 + 13` (`6.00 µm` pitch, `1.00 µm` `FuseTop` gap `>> 0.60 µm MIMTM.6`, `4.30 × 4.30 µm` M5 top plates matching `ic_source` `XCU` verbatim, minimal `0.50 µm` 2D M5 mesh bridges, **exact `0.0000 µm` X-centroid symmetry**).
- Signoff: KLayout DRC (`all,-density`) **0 violations** (`6` chip-level density rules waived), KLayout 5LM LVS **match** (`4 / 4` combined devices), `vramp ↔ vrlo` negative control **rejected** [M].
- Two extractors: Magic CC `63.91 fF` total; KLayout `kpex` 2.5D CC `75.34 fF` (`54.80 fF` of M4–M5 overlap inside `FuseTop` removed from `kpex` only). 73 / 73 MIMs extracted. **`C(vramp, vss) = 62.05 fF`** (`0.852 fF/unit`, 1.53 % of `4.056 pF`; `kpex` `73.63 fF`), `C(rst, vramp) = 46.9 aF`. Wiring R is not in the netlist: `R_vramp = 21.2 Ω = 0.42 %` of the `XRST` on-resistance, `τ_rst = 0.024 ps` [M, D].

---

## 2. Typical Waveform, Release at TR & Linearity Residual (Pre, PEX, co-PEX)

![](fig/ramp_simple_pex_02_waveform.png)

**INL 0.0024 LSB (PEX) and 0.0069 LSB (co-PEX) against 0.20 LSB; drop at TR moves by +0.0006 LSB; co-PEX reaches 2.208 V**

- (a) Full cycle (`nom`, real `vrlo_ref`, 4-cell S1 load): `V_RAMP(255)` is `2.136 V` Pre, **`2.109 V`** stand-alone PEX (`≥ 2.100 V`, R4 PASS), **`2.208 V`** co-PEX (extracted `ic_source`, ramp and `vrlo_ref`; `+108 mV`) [M].
- (b) Release at `T_R`: `V_RAMP − V_RLO` drop moves only **`+0.0006 LSB`** (`0.2759 → 0.2765 LSB` PEX, `0.2938 LSB` co-PEX; `0.3043 LSB` at `1.1× I`, gate `≤ 0.50 LSB` `R8a`); S1 residual at `T_R` **`0.0881 mV`** (`≤ 0.335 mV`, `R8b`); reset recovery **`428.0 ns`** (`≤ 1000 ns`, `R11`) [M].
- (c) Best-fit residual over counts `11..255`: end-point INL `0.00052 LSB` Pre → **`0.00237 LSB`** PEX (`84×` below the `0.20 LSB` R6 gate) → **`0.00694 LSB`** co-PEX (`29×` below); start transient settled at **`count 0`** in all three [M].

---

## 3. Results Against SPEC Gates & Trip-Kick Crosstalk

![](fig/ramp_simple_pex_03_results.png)

**Stand-alone PEX at a fixed current: 12 PASS / 3 FAIL; macro `adc4` 16 / 16 and co-PEX `src` 9 / 9 PASS**

- **Stand-alone bench at a fixed `0.5452 µA`: 12 of 15 `check-ramp.awk` gates pass, 3 FAIL**: slope deviation **`−1.563 %`** against `± 0.5 %` in two cases (`nom`, `level`), and `V_RAMP(255)` with a 2 % slow current **`2.075 V`** against `≥ 2.100 V`. Cause: `73 × 0.85 fF` of MIM-edge and wiring capacitance. In the chain it is partly offset by the higher current of the extracted `ic_source`, which overshoots: the co-PEX slope is `+4.4 %` [M].
- 4-cell macro **`adc4` PEX (`16 / 16 PASS`, `0 FAIL`)**: gain error **`+1.502 %`** (`≤ 1.80 %`, R1/R7), conversion INL **`0.1227 LSB`** (*better* than Pre `0.1249`, `≤ 0.30`), S1 crosstalk **`−0.0523 LSB`** (`≤ 0.10`), window top code **`240 ≤ 254`** (`R3`) [M].
- (b) Trip-kick crosstalk against aggressor distance (`0.25 .. 64 LSB`): PEX is within `0.0022 LSB` of Pre at all 7 distances (`0.2809` against `0.2831 LSB` at `24 LSB`); co-PEX `0.2692 LSB` (Pre `src` `0.2796`), limit `0.30 LSB` (R9) [M].

---

## 4. PEX Over 135 PVT Cells (`5 Corners × 3 T × 3 AV_DD × 3 MIM`)

![](fig/ramp_simple_pex_04_pvt.png)

**45 / 45 typical-MIM cells pass range, INL, drop and start settling; the slope is 1.54 % slower than the schematic at every cell**

- (a) Typical-MIM slope at an ideal fixed current: **`−1.350 .. −1.245 %`** over the 45 cells (Pre `+0.193 .. +0.299 %`, shifted by `−1.544 %` by the `62.05 fF` of fixed metal capacitance). This is outside the `± 0.5 %` slope gate of the stand-alone bench [M].
- (b) Drop at `T_R`: worst **`0.4018 LSB`** at `ss / 85 °C / 3.0 V` (`+0.0006 LSB` vs Pre `0.4012`, gate `≤ 0.50 LSB` `R8a`) — **`45 / 45` PASS** [M].
- (c) `V_RAMP(255)` margin above `2.100 V`: **`+7.5 .. +9.6 mV`** across all 45 cells (worst `2.1074 V` at `ff / 85 °C / 3.6 V`) — **`45 / 45` PASS** at the nominal current; with a 2 % slow current it fails (slide 3) [M].
- (d) End-point INL: worst **`0.00254 LSB`** at `ff / 85 °C / 3.3 V` (`79×` below `0.20 LSB` `R6` gate), start settled at **count 0** in all 45 cells — **`45 / 45` PASS** [M].
- Fixed-current MIM corners (45 cells each): `ss` `−10.04 .. −9.94 %`, `ff` `+9.20 .. +9.31 %` [M].

---

## 5. In the four-cell conversion (Pre, PEX, co-PEX)

![](fig/ramp_simple_pex_05_conversion.png)

**32-level conversion INL: 0.1227 LSB (PEX) and 0.1177 LSB (co-PEX) against 0.1249 / 0.1213 LSB Pre, limit 0.30 LSB**

- (a) Raw input-referred error over 32 levels (`4.5 .. 252.5 LSB`, frozen v5 macro):
  - Stand-alone PEX (`adc4`, ideal fixed current): gain **`+1.502 %`** (`≤ 1.8 %`, R1/R7 PASS), offset `−0.272 LSB`, monotonic, codes `13 / 89 / 164 / 240` for `0.503 / 1.0 / 1.5 / 1.995 V` (R3 PASS) [M].
  - **Co-PEX (`src`, intermediate `ic_source`, `T0 = 60 µs`)**: gain **`−3.304 %`** (the ramp is fast; limit `+1.8 %`, `5.10 %` away), offset `−0.194 LSB`, monotonic, quarter-LSB staircase spread `0.0129 LSB`, codes **`13 / 85 / 157 / 228`** (26 codes below `254`) [M].
- (b) Ramp share after gain and offset are removed: `0.1249 LSB` Pre `adc4`, **`0.1227 LSB`** PEX `adc4`, `0.1213 LSB` Pre `src`, **`0.1177 LSB`** co-PEX `src` (limit `0.30 LSB`, R6) [M].

---

## 6. Where the slope error comes from, and the co-PEX with the extracted current source

![](fig/ramp_simple_pex_06_copex_ablation.png)

**Co-PEX slope +4.4 % (typical), +3.6 % / +3.9 % at MIM ss / ff: the ramp is fast; 9 / 9 macro gates pass (intermediate `ic_source`)**

- (a) **Steps from schematic to layout** (slope against the ADR 0025 grid):
  - Schematic `+0.257 %`; drawn `XRST` source / drain `+0.253 %`; hard-off dummies `+0.226 %`; Magic CC **`−1.287 %`** (`62.05 fF` of MIM-edge and wiring capacitance); `kpex` instead of Magic `−1.563 %`; **co-PEX `+4.443 %`**, `V_RAMP(255) = 2.208 V` [M].
- (b) **Slope at the ±10 % MIM corners**:
  - Fixed current: `−9.98 %` (`ss`) to `+9.27 %` (`ff`), `19.25 %` peak to peak.
  - Co-PEX: `+3.58 %` (`ss`), `+4.44 %` (typical), `+3.93 %` (`ff`), `0.86 %` peak to peak (`0.10 %` on the schematics). The extracted `ic_source` gives `0.5768 µA` typical, `+4.93 %` over its schematic; the ramp's extra capacitance takes back about 1.5 % of it [M].
- (c) **Four-cell macro transfer (`src`, `T0 = 60 µs`)**: 9 / 9 `check-ramp.awk` gates (codes `13..228`; slow inputs read 1 / 2 / 3 / 5, no dead zone; INL `0.1177 LSB`; crosstalk `0.2692 LSB`) [M].

---

## Not covered / open

- **Chip-level fill**: 6 density rules (`DCF.1a, DCF.1b, M1.4, M2.4, M3.4, PL.8`) are left to the chip-level fill.
- **Co-PEX with the final `ic_source`** (0.5715 µA instead of 0.577 µA): not run.
- **Fast slope**: the co-PEX ramp is `+4.4 %` fast (`V_RAMP(255) = 2.208 V`, top code 228). Two free places in the `15 × 5` array could take extra unit MIMs; how many has to be worked out again after the co-PEX re-run.
- **In the macro**: this layout is placed and wired in `wsa_analog_top` (DRC 0, LVS match, `runs/analog-top-layout/20261217T175304Z`). The extracted macro reads 18 / 81 / 160 / 239 at typical (`runs/analog-top-pex/20261217T181502Z`); it fails the plate-spread gate at the ss cells.
