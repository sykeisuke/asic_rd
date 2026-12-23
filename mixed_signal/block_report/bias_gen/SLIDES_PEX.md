# bias_gen — Post-Layout (PEX) Slides

Block: `mixed_signal/bias_gen` (cell `bias_gen`; the macro's variant `bias_gen_s` = `bias_gen` − XOB + XOL, ADR 0017 / ADR 0021).
Layout & PEX flow: `mixed_signal/analog_layout/bias_gen/` (`REPORT.md`, GDS `build/gds/bias_gen.gds`, drop-in `build/bias_gen_pex.spice`, PDK `gf180mcuD` Ciel `792ef670`).
Verification baseline: **Pre-layout 21 / 21 PASS**, **PEX 22 / 22 PASS** (`analog_layout/bias_gen/sim_pex.py`, PDK `792ef670`).

**Which layout**: this GDS is the single-cut `bias_gen`. The macro uses `bias_gen_s` (two cuts per connection, `runs/bias-gen-s-layout/20261217T040536Z`, 9 / 9). `bias_gen_s` has no stand-alone post-layout simulation; it was simulated only inside the extracted macro.

**Comparator**: the 11-device one of ADR 0033, as in `SLIDES.md` (`runs/bias-gen/20261222T015024Z`, 45 / 45). It needs at most `0.8×` at all 45 PVT cells (`bias_req.csv`, `sw`, `geom=1`). Pre-layout and PEX ran through the same benches; the older 12-device comparator is kept only as an extra crosstalk stress test.

Data & rebuild: `extract_pex.py` → `data/` asserts every re-derived metric against `analog_layout/bias_gen/data/{pre,pex}/summary.json` and `build/layout-signoff.txt`. Rebuild figures (host venv):

```sh
source /root/github/asic_rd/asic/bin/activate
cd mixed_signal/block_report/bias_gen
python extract_pex.py && for f in fig_pex_*.py; do python "$f"; done
```

---

## 1. Layout & Parasitic Breakdown

![](fig/bias_gen_pex_01_layout.png)

**2D common-centroid 4P+4N folded layout: 4,466.7 µm², DRC 0, LVS match, 0.0000 µm centroid error**

- Compact 2D folded floorplan: **`87.240 × 51.200 µm = 4,466.7 µm²`** (`1.70:1`), 20 % smaller than `floorplan.py`'s `213.12 × 26.19 µm` (`5,582 µm²`) 1D two-row slot [D, `bias_gen_layout.py`].
- Matching & dummies: **298 MOS fingers** (252 active + 46 hard-off dummies, `0.000 pA` leakage [M]), **exact `0.0000 µm` 2D centroid error** in X and Y across all 11 matched MOS devices (`XMN1, XMN2, XOC0..3, XOR, XMP1, XMP2, XOV, XOB`), 5 + 2 `ppolyf_u` strips inside a continuous `vss` guard ring, 2 × `22.360 µm` 5LM MIM decaps (`XCP` on `vdd/pb`, `XCN` on `vss/nb`) with M4 bottom plates tied to AC ground and zero `Via2`/`Via3` beneath `FuseTop` [D].
- Signoff: KLayout `gf180mcu.drc` (`all,-density`) **0 violations**, KLayout LVS (`--combine`) **match**, `pin_names.py` **30 / 30** device net names verified, swapped-pin (`icmp0` ↔ `ivref`) negative control rejected [M].
- Dual-extractor PEX: Magic CC (`.ext`, physically modeling N-well shielding to `vdd` and field-poly vs all-poly separation) cross-checked against KLayout 5LM `kpex` 2.5D CC: **`0.000 %`** MOS area deviation across all 17 schematic devices and **`0.998×–1.024×`** total wiring C agreement across all 7 outputs (`icmp0..3` `8.9–10.8 fF`, `iramp` `7.1 fF`, `ivref/ivref2` `36.2/34.6 fF`) and `ns` (`61.4 fF`); `18.50 fF` fake M4–M5 MIM overlap deduplicated [M].
- Shielding & RC: grounded M3 shields flank every comparator/ramp sink (`icmp_i–icmp_j` `0.63–0.91 fF`); Magic `extresist` splits **0 signal nets**; conservative geometric bound gives `τ_out ≤ 7.80 ps`, `R_ns ≈ 69.2 Ω` (`0.34 %` of `20.41 kΩ`), supply IR drop `≤ 1.13 mV` typ [M, P].

---

## 2. Start-up Waveforms (Pre-layout vs PEX)

![](fig/bias_gen_pex_02_startup.png)

**Clean start-up preserved under PEX; dead-state recovery shifts by only +2.8 ns**

- Typical / 27 °C / `res_typical` / 3.3 V: PEX `I_core` reaches 90 % at **`−0.011 µs`** (100 ns ramp, Pre `−0.010 µs`), **`−5.15 µs`** (10 µs ramp, Pre `−5.33 µs`), and **`+0.022 µs`** after dead-state release (Pre `+0.020 µs`) [M].
- Every run converges onto the exact PEX operating point (`3.5780 µA`, end deviation `< 0.001 %`) with `su` pulled down (`< 15 mV` across all 135 PVT cells) [M].
- Control (`dead_nokick`, `XSU5` removed from PEX netlist): stays dead (`I_core ≤ 0.33 pA` across 3 typical temperatures), proving recovery is exclusively due to the start-up circuit [M].
- Supply-edge `I_REF` charging peak through `XCP` remains brief (tens of ns) and matches pre-layout closely [M].

---

## 3. Typical Results vs Gates & Ramp-Line Noise

![](fig/bias_gen_pex_03_results.png)

**22 / 22 PEX checks PASS; Pre → PEX shift is < 0.03 % on all DC currents and 0.0000 LSB on noise**

- Typical PEX currents (Pre in parentheses): comparator sink `I_CMP` **`3.2460 µA`** (`3.2453 µA`, `+0.022 %`), ramp sink `I_RAMP` **`3.2573 µA`** (`3.2565 µA`, `+0.024 %`), buffer source `I_REF` **`11.1677 µA`** (`11.1651 µA`, `+0.023 %`), core `3.5780 µA`, supply `45.58 µA`, own power `76.70 µW` [M].
- Drawn 5 nm passives (`opdev` replicas): `XR1..5 = 20.4134 kΩ` (`−0.022 %` vs pre `20.4179 kΩ` from `10.7324 → 10.730 µm`), `XCP = XCN = 1016.28 fF` (`−0.007 %` from `22.3607 → 22.360 µm`) [M].
- Ramp mirror-line voltage noise (1 Hz–12.4 kHz): **`22.816 µV rms`** PEX vs `22.815 µV rms` Pre (`19.308 µV` old shared-pbias, `×1.182`); scaled code-255 ramp-bias share **`0.0953 LSB ≤ 0.099 LSB`** (PASS) [M].
- Saturation margin worst **`+382.0 mV`** (`XMN1`, `ff/85 °C/R ss/3.0 V`, gate `≥ 50 mV`), bleeder `≤ 126.8 nA` (`≤ 1000 nA`), startup node `su ≤ 14.99 mV` (`≤ 300 mV`), line regulation `14.17 %/V` — all unchanged from pre-layout [M].

---

## 4. PEX Output Currents Over 135 PVT Cells

![](fig/bias_gen_pex_04_pvt.png)

**135 / 135 PVT cells PASS the ADR 0033 comparator margin gate (`≥ 1 + 3σ = 1.142`)**

- Axes: 5 MOS corners × 3 resistor corners (15 rows) × 3 temperatures (`0 / 27 / 85 °C`) × 3 supplies (`3.0 / 3.3 / 3.6 V`) [U].
- (a) PEX comparator sink ÷ ADR 0033 requirement (`bias_req.csv` `sw, geom=1`, grid `0.8×`): **`1.501–3.26`** — **135 / 135 PASS** with worst cell `1.501` at `ss/0 °C/R ss/3.0 V` (`+31 %` headroom above the `1 + 3σ = 1.142` gate; Pre worst `1.501`) [M].
- (b) PEX ramp sink ÷ `3.1314 µA`: **`0.743`** (`ss/0 °C/R ss/3.0 V`) – **`1.618`** (`ff/85 °C/R ff/3.6 V`) [M].
- (c) PEX `V_DD/2` buffer source ÷ `12.36 µA`: **`0.664`** – **`1.378`** [M]; `midref_prev` OP on PEX holds follower headroom `≥ +41.4 mV` and `V_DD/2` error `≤ 9.45 mV` across all 135 cells (PASS) [M].
- Across all 135 PVT cells, PEX `I_CMP` tracks Pre-layout within **`+0.022 % .. +0.024 %`** (entirely the 5 nm resistor length snap) [M].

---

## 5. Monte Carlo Local Mismatch (Pre vs PEX)

![](fig/bias_gen_pex_05_mc.png)

**PEX mismatch σ = 4.75 % matches Pre-layout (4.74 %) and Pelgrom (4.76 %); 3σ margin PASS**

- 200 local-mismatch draws at typical / 27 °C / `res_typical` / 3.3 V (`.options seed` per draw), reproduced identically across two independent runs on both Pre and PEX [M].
- Comparator outputs `I_CMP0..3`: **PEX σ = `4.75 %`** (`4.748 %`) vs Pre `4.74 %` (`4.742 %`) and Pelgrom `4.76 %` [M, D]; common (core `XMN1`) **`3.42 %`** (Pre `3.42 %`), per-output pair **`2.33 %`** (Pre `2.32 %`) [M].
- Ramp sink **`4.98 %`** (Pre `4.98 %`), midref buffer sources **`2.80 %`** (Pre `2.80 %`) [M].
- **PASS** `mc + op` gate: worst 135-PVT margin **`1.501 ≥ 1 + 3 × 4.75 % = 1.142`** at every cell [M]. (`ppolyf_u` has no local-mismatch term in the PDK model [P]; physical 2D common-centroid placement suppresses systematic gradient mismatch beyond what point-SPICE MC models.)

---

## 6. PEX Start-up Over PVT & ADR 0033 Comparator Delay

![](fig/bias_gen_pex_06_pvt_startup_delay.png)

**180 / 180 PEX start-ups PASS; ADR 0033 comparator delay ≤ 8.02 ns across all 135 PVT cells**

- (a)–(b) 45 PVT cells × 4 cases (`ramp100n`, `ramp10u`, `ramp1m`, `dead`): **180 / 180 PASS** within `±1 %` of the operating point (worst end deviation `< 5×10⁻⁴ %`) [M]; slowest PEX `t90 = +0.034 µs` (`ss/0 °C/R ff`, dead state) vs Pre `+0.028 µs` (`+6.1 ns` from drawn S/D + dummy + wiring C) [M].
- (c) Current ADR 0033 comparator (`comparator.spice`, drawn S/D geometry) driven by PEX `bias_gen` `icmp0` on the ADR 0025 grid (`4.5` & `40.5 LSB`): **135 / 135 PASS** (`≤ 12.5 ns` [C, ADR 0015]) — typical **`4.88 ns`** (Pre `4.88 ns`), worst **`8.02 ns`** at `ss/0 °C/R ss/3.0 V` (Pre `8.03 ns`, **`4.48 ns` inside budget**); `dout` fall `≤ 2.11 ns`; average power `101.7 µW` typ / `197.7 µW` max [M].

---

## 7. Pre → PEX Sensitivity, Crosstalk & Midref S2 Kick

![](fig/bias_gen_pex_07_sens_xtalk_midref.png)

**Zero layout-induced degradation: 0.0000 LSB crosstalk, 7.8 ns midref kick, Magic & kpex agree**

- (a) **Ablation study (`pre → +5 nm snap → +drawn S/D → +46 dummies → +Magic CC` vs `kpex 2.5D CC`)**: 100 % of the `+0.72 nA` (`+0.022 %`) DC shift and `−3 ps` comparator delay delta is explained by the 5 nm resistor snap (`10.7324 → 10.730 µm`). Drawn S/D junctions (2.63–2.75× xschem estimate), 46 dummies, and 86 extracted wiring capacitors add only `+2.8 ns` to typical dead-state `t90` (`20 → 22 ns`). Magic CC and `kpex` 2.5D CC agree to `< 0.001 %` on DC, noise, comparator delay, and crosstalk, and within `2 ns` on `t90` [M].
- (b) **4-comparator crosstalk** (3 aggressors deciding 1 LSB before victim at 40.5 LSB, 3 corners `tt/ss/ff`, gate `≤ 0.1 LSB` [C]): PEX achieves **`0.0000 LSB`** on ADR 0033 (`V(nb)` excursion `≤ 1 µV`) and **`0.0002 LSB`** even under the harsher 12-device-comparator stress test (vs `−0.165 LSB` shared-pbias reference) — **500× below the gate**, validating the grounded M3 output shields [M].
- (c) **Midref S2 kick** (`midref_prev` at 5 extreme-current corners): **5 / 5 PASS** — worst return to ½ LSB **`7.8 ns`** (Pre `7.8 ns`, limit `250 ns`), worst `V_REF` crosstalk **`0.4 µV`** (Pre `0.5 µV`, limit `1.46 mV`) [M].

---

## Not covered / open

- **Macro variant `bias_gen_s`** (`XOB` removed, `XOL` added for `V_RLO`): drawn, DRC / LVS clean and placed in the macro; no post-layout simulation of it alone.
- **Metal density fill & antenna**: density rules (`M1.4..M5.4, MT.3`) are left to the chip-level fill. Antenna is 0 on the macro (`runs/analog-top-layout/20261217T175304Z`); it was not run on this stand-alone GDS.
- **Resistor local mismatch**: Not modeled in `gf180mcuD` `ppolyf_u` SPICE models [P]; physical matching relies on the 5-strip serpentine + 2 dummies + continuous `vss` guard ring.
- **Wiring resistance in transient**: Magic `extresist` splits 0 signal nets; wiring R is bounded analytically (`R_ns ≈ 69.2 Ω = 0.34 %`, `τ_out ≤ 7.80 ps`, typ supply IR drop `< 1.13 mV`) rather than back-annotated into transient decks.
- **Untrimmed process spread**: Comparator power varies `1.94×` over PVT (`101.7 → 197.7 µW`) without a trim; adding trim remains an ADR-level architecture decision.
