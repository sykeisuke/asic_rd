# midref (`midrail_ref`) — Post-Layout (PEX) Slides

Block: `mixed_signal/midrail_ref` (`midref` = `midref_div` + one `midref_buf`, 4 ports: `out ib vdd vss`; ADR 0016 sizing, ADR 0021 single shared `V_REF` output).
Layout & PEX flow: `mixed_signal/analog_layout/midrail_ref/` (`REPORT.md`, GDS `build/gds/midref.gds`, primary drop-in `build/midref_pex.spice`, `kpex` cross-check `build/midref_pex_kpex.spice`, PDK `gf180mcuD` Ciel `792ef670`).
Verification baseline: **Pre-layout 20 / 20 PASS**, **PEX 21 / 21 PASS (0 FAIL)** (`analog_layout/midrail_ref/sim_pex.py`, PDK `792ef670`).

**Layout revision**: two cuts per connection (2026-12-17). Numbers are for that GDS unless a line says "single-cut".

**Comparator**: the 11-device one of ADR 0033, the same as in `SLIDES.md` (`runs/midrail-ref/20261217T013936Z`, 44 / 44 PASS). Pre-layout and PEX ran through the same benches.

Labels: `[M]` measured (this PEX run), `[U]` user decision, `[P]` PDK / drawn sizes, `[D]` derived, `[A]` assumed, `[C]` contract, `[B]` noise budget. Bench LSB = `1.5 V / 256 = 5.859 mV` (`bench.py`).

Data & rebuild: `extract_pex.py` → `data/` asserts every re-derived metric against `analog_layout/midrail_ref/data/{pre,pex,sens}/` and `build/layout-signoff.txt`. Rebuild figures inside the container:

```sh
mixed_signal/midrail_ref/container.sh 'cd /foss/designs/mixed_signal/block_report/midrail_ref && python3 extract_pex.py && for f in fig_pex_*.py; do python3 "$f"; done'
```

---

## 1. Layout & Parasitic Breakdown

![](fig/midref_pex_01_layout.png)

**50.8 × 23.4 µm (1,188.7 µm²) 2D common-centroid layout: DRC 0, LVS match, 0.0000 µm centroid error**

- Compact 2D floorplan: **`50.800 × 23.400 µm = 1,188.7 µm²`** (`2.17:1`) [D, `midref_layout.py`]:
  - Left column: **`8 + 2` `1.00 × 16.245 µm` `ppolyf_u_3k` strips** (`4 × 16.245 = 64.980 µm` exact per branch) in an **Order-2 Thue–Morse** sequence `D | T B B T B T T B | D` (exact **`0.0000 µm`** centroid & exact zero linear + quadratic gradient error!) inside a continuous `vss` P-sub guard ring, stacked under `XCD` (`11.70 × 11.70 µm`) and `XCT` (`5.00 × 5.00 µm`, at the **`MIMTM.8a ≥ 25 µm²`** minimum) on a shared grounded `vss` M4 bottom plate (`161.9 << 10,000 µm²` `MIMTM.11`, **0 `Via2`/`Via3` under `FuseTop`**, **0 MIM above any MOS**).
  - Right column: **`11` MOSFETs** (`99` active + `18` hard-off dummies = `117` fingers, `0.0000 pA` leakage [M]); **exact `0.0000 µm` 2D centroid** on both `XM1:XM2` (`10–10` quad) and `XM4:XM5` (`13–13` continuous Euler-path quad, zero diffusion breaks); `XM2/XM5` `out` gates face inside into shared central M1/M2 `out` buses while `XM1/XM4` `vin` gates sit on the outer edges (`0` parallel `out–vin` M1 run).
- Signoff: KLayout DRC (`all,-density`) **0 violations** (`7` chip-level density rules waived), KLayout 5LM `poly_res=3k` LVS **match**, **`29 / 29`** combined devices verified by name, `out ↔ ib` negative control **rejected** [M].
- Dual-extractor PEX: Magic CC (`.ext`, `152.15 fF`) cross-checked against KLayout 5LM `kpex` 2.5D CC (`106.4 fF`, `5.60 fF` fake M4–M5 MIM overlap deduplicated from `kpex` only): **`0.000000 %`** MOS S/D area deviation across all `11` MOS, internal FVF nodes (`a, b, p, n`) agree **`0.98×–1.02×`**, `a/b` `18.84 / 14.33 fF`: no longer symmetric since the two-cut change (`a–out` `0.87 → 8.97 fF`), and Magic `extresist` splits **0 signal nets** (`R_out = 13.1 Ω`, `R_vin = 0.050 %` of `102 kΩ`, `τ_FVF = 1.3–2.0 ps`) [M, P].

---

## 2. S0′ Kick and Recovery Waveforms (Pre-layout vs PEX)

![](fig/midref_pex_02_waveform.png)

**PEX cuts the V_REF kick peak by −11 % (172.9 vs 194.4 mV) and the divider tap kick by −15 / −18 %, settling in 10.4 ns (≤ 250 ns)**

- Bench `tb_kick.spice` at typical / `27 °C` / `3.3 V` (`54.52 fF` MIM + `17.12 fF` plate parasitic; c1 sinks `−89.7 fC`, c2 sources `+80.6 fC`) [D, M]:
  - Peak `|ΔV_REF|` drops from `194.42 / 173.18 mV` (Pre) to **`172.86 / 153.46 mV` (PEX, `−11 % / −11 %`)** due to drawn `XM2/XM5` S/D + `43.9 fF` `out` wiring C damping [M].
  - Return within `±½ LSB` (`2.93 mV`): **`10.41 / 10.22 ns`** PEX vs `9.95 / 10.02 ns` Pre (`+0.46 / +0.20 ns`, **`24×` margin** below the `250 ns` gate [C]); residual at `250 / 300 ns` **`≤ 0.00036 mV`** (Pre `0.00042 mV`) [M].
  - Internal divider tap `vin` excursion drops **`−15 % / −18 %`** (`38.86 / 40.34 mV` Pre → **`32.87 / 33.10 mV`** PEX) with `34.7 fF` of tap wiring C + isolated dual-sided `vin/out` gates [M].

---

## 3. Results Against Gates & Noise PSD (Pre-layout vs PEX)

![](fig/midref_pex_03_results.png)

**21 / 21 PEX checks PASS (0 FAIL); integrated one-node noise improves by −5.1 % to −8.4 % across the corners**

- Operating point & power (Pre in parentheses): `V_REF − V_DD/2` **`−3.978 mV`** (`−3.981 mV`), worst 45 PVT **`−8.581 mV`** (`−8.584 mV ≤ 50 mV` [A]), total power **`259.99 µW`** (`260.26 µW`, `−0.10 %` from symmetrical `4×16.245 µm` `R_XRT = R_XRB = 206.08 kΩ`), follower headroom worst **`+70.9 mV`** (`+70.8 mV ≥ 0`), `13` dummy groups (`18` fingers) **`0.0000 pA`** [M].
- Noise `V_REF(decision) − V_REF(TS)` on the one node (`≤ 0.080 LSB` [B]): **`0.0341 / 0.0348 / 0.0339 LSB`** PEX (`tt/27/3.3`, `ss/85/3.0`, `ff/0/3.6`) vs `0.0365 / 0.0367 / 0.0370 LSB` Pre (**`−6.6 % / −5.1 % / −8.4 %`**, `2.3×` margin); typical total RMS `10 Hz–1 GHz` **`142.6 µV`** (`154.4 µV` Pre), divider share **`36.4 µV`** (`41.9 µV` Pre, `−13 %`) [M].
- ADR 0033 11-device comparator on the shared node (`tb_cmp.spice`): trip shift **`+0.00288 LSB`** (`0.00000 LSB` delta vs Pre, gate `≤ 0.05 LSB` [C]), pre-trip 200 ns **`15.47 µV`** (`15.51 µV` Pre, `≤ 1465 µV` [C]), full-conversion peak **`3,719 µV`** (`−222 µV` vs Pre `3,941 µV`), neighbour S0′ hold shift **`≤ 2.0e-5 LSB`** (`≤ 0.25 LSB` [C]) [M]. *(Low-code 2 LSB sourcing hold case still reports `dout_min = −0.019 V`; forbidden by the frozen timeline.)*

---

## 4. PEX Over 45 PVT Cells + 0.69× / 1.77× Bias

![](fig/midref_pex_04_pvt.png)

**All 51 OP cells and all 47 × 2 S0′ kick cells PASS with > 14× settling margin and identical DC margins to Pre-layout**

- Grid: `5` corners (`tt, ff, ss, sf, fs`) × `0 / 27 / 85 °C` × `3.0 / 3.3 / 3.6 V`, plus `tt / 27 °C` at `0.69×` and `1.77×` `I_B` (`3.0/3.3/3.6 V` OP, `3.3 V` kick) [C, U].
- (a) PEX follower headroom `XM1/XM4`: worst **`+70.9 mV`** at `ff/85 °C/3.6 V/1×` (`+209 mV` at `0.69×/3.6 V`, gate `≥ 0`); `IB` sources `≥ +1,032 mV`, diodes `≥ +591 mV` [M].
- (b) PEX `V_REF − V_DD/2`: **`−0.6 … −8.58 mV`**, worst **`−8.581 mV`** at `fs/85 °C/3.6 V` (`≤ 50 mV` [A], `+0.003 mV` vs Pre) [M].
- (c) PEX S0′ kick return to `±½ LSB` (slower direction): **`6.7 … 16.81 ns`**, worst **`16.81 ns`** at `ss/85 °C/3.0 V` (`+1.73 ns` vs Pre `15.08 ns`, **`14.9×` below `250 ns` gate** [C]), worst residual at `250 / 300 ns` **`0.0005 mV`** (`≤ 2.93 mV`) [M].

---

## 5. Monte Carlo Local Mismatch (Pre-layout vs PEX)

![](fig/midref_pex_05_mc.png)

**200 seed-matched draws (`r = 1.000000`): PEX |μ| + 3σ = 17.07 mV typ (20.34 / 14.68 mV at ff85 / ss0) ≤ 50 mV**

- Preserving exact schematic MOS declaration order (`XMBN..XM5`) in `midref_pex.spice` gives exact 1:1 seed correspondence across all 200 draws (`.options seed` `20261008..20261207`, verified identical across 2 independent runs): **`r = 1.000000`** on `typ`, `ff/85/3.6`, and `ss/0/3.0` (`Δ = +0.0020 ± 0.0025 mV`) [M].
- Typical (200 draws): **`σ = 4.255 mV`**, **`μ = −4.304 mV`**, **`|μ| + 3σ = 17.07 mV ≤ 50 mV`** (Pre `17.07 mV`; worst PVT + 3σ = `21.35 mV ≤ 50 mV`) [M, A].
- Follower window ends: `ff/85 °C/3.6 V` `|μ| + 3σ = 20.34 mV` (`3 / 200` draws `< 0` headroom, worst `−12.0 mV`, exact match to Pre); `ss/0 °C/3.0 V` `14.68 mV` (`0 / 200 < 0`, worst `+689.1 mV`) [M].

---

## 6. Six-Stage Physical Ablation, Dual-Extractor Convergence & Real-Bias Check

![](fig/midref_pex_06_ablation.png)

**Wiring C damps the kick and lowers the noise; Magic CC and kpex 2.5D agree to 1–3 %; the real bias_gen PEX passes**

- (a–b) **6-stage ablation (`pre → +4-strip R → +drawn S/D → +18 dummies → PEX Magic CC` vs `kpex 2.5D`)**:
  - Stage 2 (`4×16.245 µm` Order-2 Thue–Morse divider) changes little: settling `10.02 → 10.20 ns` typ, `15.08 → 15.24 ns` `ss85`, divider noise `41.9 → 43.1 µV`, `0.000 mV` DC shift [M]. `XCT` is already 5 × 5 µm in the schematic.
  - Stages 3–5 (drawn S/D + dummies + `43.9 fF` `out` wiring C) damp the kick peak by **`−21.6 mV` (`−11 %`)** and cut one-node noise to **`0.0341 LSB` (`−6.6 %`)** at `+1.73 ns` worst-case settling cost [M].
- (c) **Dual-extractor & real-bias cross-checks**:
  - Magic CC vs `kpex` 2.5D CC: `V_err` `−3.977` vs `−3.977 mV`, kick peak `172.9` vs `175.4 mV`, `t_s` typ `10.41` vs `10.26 ns`, `t_s` `ss85` `16.81` vs `16.44 ns`, noise `0.0341` vs `0.0346 LSB`, CMP `Δt` `+0.00288` vs `+0.00288 LSB` [M].
  - Real `bias_gen` PEX bias (`I_VREF = 11.168 µA = 0.904×`): `V_REF − V_DD/2 = −4.283 mV`, power **`240.05 µW`**, headroom **`+400.3 mV`**, kick `t_s = 10.92 / 10.73 ns` [M].

---

## Not covered / open

- **Chip-level fill & antenna**: density rules (`DCF.1b, M1.4..M5.4, MT.3`) are left to the chip-level fill; antenna is 0 on the macro (`runs/analog-top-layout/20261217T175304Z`), not run on this block alone.
- **Resistor local mismatch**: Not modeled in `gf180mcuD` `ppolyf_u_3k` SPICE cards [P]; relies on the uniform 10-strip Order-2 Thue–Morse array (`D | T B B T B T T B | D`) inside a continuous `vss` guard ring.
- **Status in the macro**: `XCT = 5.000 µm` is in the schematic; `midref.gds` (`50.8 × 23.4 µm`) is placed and wired in `wsa_analog_top`. Not run: four S0′ closing at once on this block alone.
