# `midref` (`midrail_ref`) — 2D Common-Centroid Layout, Dual-Extractor PEX & Post-Layout Verification Report

- **Cell**: `midref` (`mixed_signal/midrail_ref/midref.spice` = `midref_div` + one `midref_buf`, 4 ports: `out ib vdd vss`)
- **Process / PDK**: GlobalFoundries `gf180mcuD` (5LM, 11K top metal, MIM option B 2.0 fF/µm², high-R poly option `ppolyf_u_3k`, Ciel commit `792ef670`)
- **Final GDS**: [`build/gds/midref.gds`](build/gds/midref.gds) (`50.800 × 23.400 µm = 1,188.7 µm²`, aspect `2.17:1`, SHA-256 `ab864a0a7a0f23ad`; the cut-redundant layout of 2026-12-16 with dog-bone S/D on the single-finger devices, section 2a. The single-cut layout it replaces, SHA-256 `c682d47c4544808b`, is kept with its generator and results in [`data/prev_single_cut/`](data/prev_single_cut/))
- **Primary PEX drop-in**: [`build/midref_pex.spice`](build/midref_pex.spice) (exports `.subckt midref` & `.subckt midref_tap`; plus KLayout 5LM `kpex` 2.5D cross-check [`build/midref_pex_kpex.spice`](build/midref_pex_kpex.spice))
- **Signoff & Verification Verdict**:
  - **KLayout DRC** (`gf180mcu.drc`, `all,-density`): **0 violations** (`7` chip-level density fill rules waived at cell level: `DCF.1b, M1.4, M2.4, M3.4, M4.4, M5.4, MT.3`). `XCT` is `5.000 × 5.000 µm` (`25.00 µm²`, the `MIMTM.8a` floor) in the layout and, since the back-annotation of 2026-12-16, in the schematic: `build.py` checks both MIMs exactly against `midref.spice`, there is no legalisation step any more.
  - **Cut redundancy** (`cut_census.py`, section 2a): **`0` single-cut connections** on Via1..Via4, gate contacts and resistor heads (was `243`: 117 gate heads, 104 Via1, 22 Via2). The single-finger devices `XMIB`, `XMBN2`, `XMBN`, `XM6` have dog-bone S/D with two contacts. 58 single S/D contacts remain, all on the 52 fingers of `XM4` / `XM5` (allowed exception).
  - **KLayout LVS** (`gf180mcu.lvs`, `5LM`, `11K`, `MIM B 2f0`, `poly_res=3k`, `--combine`): **match**, **`29 / 29`** combined devices verified (`mos:(24,0,0) res:(3,0,0) cap:(2,0,0)`), `0` unmatched, `0` short; swapped-pin (`out` ↔ `ib`) negative control **rejected** (`mismatch`, `6` unmatched, `8` short).
  - **Pre-layout simulation** (`sim_pex.py` across all 7 `verify.py` phases with current ADR 0033 11-device comparator): **20 / 20 PASS (0 FAIL)**, on the live `midref.spice` (`XCT` 5.000 µm since 2026-12-16; the figures of the 4.423 µm schematic are in `data/prev_single_cut/sim_pex.txt`).
  - **PEX simulation** (same suite + dummy-off leakage check, cut-redundant layout): **21 / 21 PASS (0 FAIL)** — all 45 PVT + 6 bias-span OP cells pass, all 47 × 2 S2 kick cells pass (typical peak `172.9 mV` against `194.4 mV` pre-layout, worst settling `16.81 ns ≤ 250 ns`), all 3 noise corners pass (`0.03410 LSB ≤ 0.080 LSB` typical), all comparator-on-node gates pass (`+0.00288 LSB` trip shift, `15.47 µV` pre-trip), all 200-draw MC and MCHR gates pass with **`r = 1.000000`** 1:1 seed correlation, and all `13` dummy groups (`18` fingers) measure **`0.0000 pA`** leakage.

---

## Quick Start

```sh
cd mixed_signal/analog_layout/midrail_ref
./run_layout.sh    # draw GDS, KLayout DRC/LVS, 29/29 net names, swapped-pin control, renders (~25 s)
./run_extract.sh   # Magic CC (.ext) + kpex 2.5D CC cross-check + Magic extresist RC (~45 s)
./run_pex.sh       # full Pre vs PEX verification suite + 6-stage ablation (JOBS=12, ~2.5 min)
```

Every script runs inside the pinned IIC-OSIC-TOOLS container (`hpretl/iic-osic-tools:2026.07`) with `gf180mcuD` pinned to Ciel commit `792ef670` via `scripts/docker-pdk.sh`. Outputs land in `build/` and `data/` without touching `mixed_signal/midrail_ref/`.

---

## 1. Circuit Inventory, Precision Matching & Physical Floorplan

`midref` generates the single shared `V_DD/2` reference (`V_REF`, ADR 0021) driving both every unit cell's S0′ (netlist S2) tracking level and every comparator's reference input (`inn`). It comprises a matched `ppolyf_u_3k` resistor divider (`XRT`, `XRB`) filtered by `XCT`, feeding a class-AB flipped-voltage follower (`XM1..XM6` + `XCD`) biased from a `12.36 µA` current input (`ib`). Every passive and MOSFET dimension sits **exactly on the 5 nm manufacturing grid**.

### Complete Device & Matching Inventory

| Functional Group | Devices | Model | Drawn Size (`L / W_f`) | Active Units / Fingers | Dummies | Physical Placement & Matching Strategy |
| :--- | :--- | :--- | :--- | ---: | ---: | :--- |
| **VDD/2 divider** | `XRT0..3` (4), `XRB0..3` (4) | `ppolyf_u_3k` | `1.00 × 16.245 µm` (`4× = 64.980 µm` exact) | 8 strips | 2 strips (`vss`) | Left column `10`-strip array inside continuous `vss` P-sub guard ring; **Order-2 Thue–Morse** sequence `D \| T B B T B T T B \| D` — **exact `0.0000 µm` centroid and exact zero linear + quadratic gradient error**; 100 % topologically symmetric M1/M2 routing (`0` `Via2`/`Via3` under MIMs) |
| **MIM capacitors** | `XCD` (`out–vss`), `XCT` (`vin–vss`) | `cap_mim_2f0_m4m5_noshield` | `11.70²` / `5.00² µm²` | 2 MIMs (`161.9 µm²`) | — | Shared grounded `vss` M4 bottom plate (`161.9 << 10,000 µm²` `MIMTM.11`) stacked over the resistor array (`0` MOS underneath, `0` `Via2`/`Via3` under `FuseTop`, `2.50 µm` `FuseTop` spacing); `XCT` at the `MIMTM.8a` floor of `25 µm²`, as in the schematic |
| **PMOS FVF pair** | `XM1` (`vin`, `b`, `p`), `XM2` (`out`, `out`, `p`) (`P0, P1`) | `pfet_03v3` | `0.34 / 2.00 µm` | 40 fingers (`20+20`) | 4 (`vdd` gate, `p` S/D) | **10–10 2D common-centroid quad** (`M1×10\|M2×10` over `M2×10\|M1×10`, exact **`0.0000 µm`** X & Y centroid); `XM2` `out` gates face inside into a shared central `out` M1/M2 bus with direct M1 diode ties; `XM1` `vin` gates sit on the outer edges (`0` parallel `out–vin` M1 run) |
| **NMOS FVF pair** | `XM4` (`vin`, `a`, `n`), `XM5` (`out`, `out`, `n`) (`N0, N1`) | `nfet_03v3` | `0.34 / 0.50 µm` | 52 fingers (`26+26`) | 4 (`vss` gate, `a`/`out` S/D) | **13–13 continuous Euler-path 2D common-centroid quad** (`M4×13\|M5×13` over `M5×13\|M4×13`, zero diffusion breaks, exact **`0.0000 µm`** X & Y centroid); `XM5` `out` gates face inside into a shared central `out` M1/M2 bus; `XM4` `vin` gates sit on outer edges |
| **FVF loop shunts** | `XM3` (`b`, `p`, `vdd`, `P2B`), `XM6` (`a`, `n`, `vss`, `N2C`) | `pfet / nfet_03v3` | `0.36 / 2.00 µm`, `0.36 / 0.50 µm` | 2 fingers (`1+1`) | 4 (`2+2`) | Placed immediately east of `P0` (`XM3`) and above `N1` (`XM6`) for ultra-short `p`, `b`, `n`, `a` interconnects |
| **Bias mirrors** | `XMBN` (1), `XMBN2` (1), `XMIB` (1) (`N2A, N2B`); `XMBP` (1), `XMIT` (1) (`P2A`) | `nfet / pfet_03v3` | `0.34 / 0.50 µm`, `0.34 / 2.00 µm` | 5 fingers (`3+2`) | 6 (`2+2+2`) | Co-aligned NMOS (`N2B`, `N2A`) sharing one continuous `ib` M1 gate bus & `T_N1` tap; PMOS (`P2A`) sharing central `vdd` inside the unified analog N-well beside `P1` |
| **Totals** | **11 MOS + 8 res strips + 2 MIM** | `gf180mcuD` | 5 nm grid exact | **99 MOS fingers, 8 res, 2 MIM** | **18 MOS + 2 res** | **Worst centroid error across all 3 matched pairs = `0.0000 µm`**; `429` tap contacts, vias `[203, 91, 32, 290]` (Via1..Via4; `[142, 48, 32, 290]` before the cut-redundancy change) |

### Floorplan Architecture (`50.800 × 23.400 µm = 1,188.7 µm²`)

```text
y = 22.80 um ── [PR_bndry 50.800 x 23.400 um = 1,188.7 um^2 (2.17:1)]
  vss M4     ┌─────────────────────────┐  out  vin   [T_P1 vdd tap rail (y=20.95)]             vdd M4
  strap      │  ┌───────────┐  XCT     │  M3   M3    P1: [D | XM2 x 10 | XM1 x 10 | D]  P2A:[D|MBP|MIT|D]  strap
 (x=1.20)    │  │ 10-strip  │ 5x5 um   │ (1um)       ── shared central P0/P1 out bus (y=16.60) ──          (x=49.60)
             │  │ Order-2   └──────────┤             P0: [D | XM1 x 10 | XM2 x 10 | D]  P2B:[D|XM3|D]
             │  │ Thue-Morse           │             [T_P0 vdd tap rail (y=12.25) / N-well bot y=11.55]
             │  │ ppolyf_u_3k  ┌───────┤             [T_N2 vss tap rail (y=10.55)]
             │  │ D|TBBTBTTB|D │  XCD  │             N2:         N2B:[D|MIB|D] N2A:[D|MBN2|MBN|D] N2C:[D|XM6|D]
             │  │ (1x16.245um) │11.7um │             [T_N1 vss tap rail (y=7.35)]
             │  │              │  sq.  │             N1: [D | XM5 x 13 | XM4 x 13 | D]
             │  │ vss guard    │       │             ── shared central N0/N1 out bus (y=3.90) ──
             │  │   ring       └───────┤             N0: [D | XM4 x 13 | XM5 x 13 | D]
             └──┴──────────────────────┘             [T_N0 vss tap rail (y=0.20)]
y = -0.60 um ─────────────────────────── [out pin] ──────────────────────── [ib pin] ──────────────────
```

| Full 5LM Layout (`assets/midref.png`) | Active Devices & M1–M3 Routing (`assets/midref_nomim.png`) |
| :---: | :---: |
| ![midref full](assets/midref.png) | ![midref active](assets/midref_nomim.png) |

*(The N-well layer `21/0` is hidden in both renders only; it is present in `build/gds/midref.gds` and verified by DRC and LVS.)*

---

## 2. Layout Signoff Summary

Generated headlessly by [`run_layout.sh`](run_layout.sh) (full log in [`build/layout-signoff.txt`](build/layout-signoff.txt)):

| Check | Tool / Deck | Result | Details |
| :--- | :--- | :---: | :--- |
| Device & finger match | `build.py` vs `midref.spice` | **PASS** | `11` MOS (`99` active + `18` dummy = `117` fingers), `8 + 2` `ppolyf_u_3k` (`4 × 16.245 = 64.980 µm` exact per branch), `2` MIMs (`XCD` and `XCT` exact); `0` mismatches |
| Centroid matching | `midref_layout.py` | **PASS** | **All 3 matched pairs exact `0.0000 µm`** (X & Y): `XM1:XM2` (`10–10` 2D quad), `XM4:XM5` (`13–13` Euler 2D quad), Order-2 Thue–Morse `XRT:XRB` |
| DRC (`all,-density`) | KLayout `gf180mcu.drc` (`gf180mcuD`, deep) | **0 violations** | `none` (`MIMTM.1..11` incl. `MIMTM.8a`, `HRES.1..12b`, `CO.*`, `V*.*`, `M1..MT` all 0) |
| DRC (`density`, record) | KLayout `gf180mcu.drc` (`density`) | 7 rules (waived) | `DCF.1b, M1.4, M2.4, M3.4, M4.4, M5.4, MT.3` (chip-top dummy fill) |
| LVS | KLayout `gf180mcu.lvs` (`5LM`, `11K`, `MIM B 2f0`, `poly_res=3k`, `--combine`) | **match** | `29 / 29` combined devices verified (`mos:(24,0,0) res:(3,0,0) cap:(2,0,0)`); series `XRT0..3` & `XRB0..3` combine to exact `64.98 µm` |
| Device net-name check | `pin_names.py` | **PASS** | `29 / 29` devices verified (`0` unmatched, `0` short), all `4` ports + `6` internal net labels verified |
| Swapped-pin control | `out` ↔ `ib` label swap (`--control`) | **REJECTED** | LVS `mismatch`, `6` unmatched (`5` MOS + `1` MIM), `8` short (`7` MOS + `1` MIM) |
| Cut census | `cut_census.py` on the GDS | **0 single cuts** | Via1..Via4, gate contacts, resistor heads; 58 single S/D contacts on `XM4` / `XM5` reported (section 2a) |
| Interface | outline and pins against `data/prev_single_cut/cut-census.txt` | **identical** | outline `50.800 × 23.400`; `out` Metal3 `20.600..21.600 × 0..0.600`, `ib` Metal3 `41.010..41.390 × 0..0.600`, `vss` / `vdd` Metal4 straps; the six internal net labels at the same points |

All rows above are from the last `run_layout.sh` run of 2026-12-16 (cut-redundant layout with dog-bones).

---

## 2a. Cut redundancy (2026-12-16)

The macro audit (`../Analog_top/AUDIT.md`, finding 5) found one cut per via and one contact per gate head in this block. The generator now makes every connection with at least two cuts. The previous generator, GDS and results are in [`data/prev_single_cut/`](data/prev_single_cut/). The intermediate state (cut-redundant, before the dog-bones) is in `data/prev_cut_redundant_no_dogbone/` (generator and result texts).

A connection is the set of cuts inside one connected overlap region of the lower and the upper conductor (S/D COMP split at the gates). `cut_census.py` counts them on the finished GDS; `run_layout.sh` appends its output to `build/layout-signoff.txt`.

| Layer | Before: 1 cut / 2 / more | After: 1 cut / 2 / more | Cuts before → after |
| :--- | :---: | :---: | :---: |
| Contact, gate poly | 117 / 0 / 0 | **0** / 23 / 8 | 117 → 138 |
| Contact, resistor head | 0 / 20 / 0 | 0 / 20 / 0 | 40 → 40 |
| Contact, S/D | 71 / 0 / 55 | 58 / 13 / 55 | 291 → 304 |
| Contact, tap | 0 / 0 / 6 | 0 / 0 / 6 | 429 → 429 |
| Via1 | 104 / 0 / 7 | **0** / 58 / 14 | 142 → 203 |
| Via2 | 22 / 3 / 5 | **0** / 18 / 14 | 48 → 91 |
| Via3 | 0 / 1 / 7 | 0 / 1 / 7 | 32 → 32 |
| Via4 (Metal4–Metal5) | 0 / 0 / 5 | 0 / 0 / 5 | 44 → 44 |
| Via4 on the MIM top plates | 0 / 0 / 2 | 0 / 0 / 2 | 246 → 246 |
| **`midref_single_cut_connections`** (all rows except S/D and tap) | **243** | **0** | |

What changed in `midref_layout.py`:

- **Vias.** `vgrid()` draws two or more cuts on one landing; the single-cut `via()` is only used in the three N2 rows, where the two S/D columns either side of the end dummy are one Metal1 plate and their two Via1 are one connection.
- **Gate heads.** The gates of one device group share one poly strap with a contact over every gate (10 or 13 contacts for `XM1`, `XM2`, `XM4`, `XM5` per row, 2 for `XMBN2`/`XMBN` and `XMBP`/`XMIT`). A gate that stands alone (18 dummies, `XMIB`, `XM6`, `XM3`) has a 0.83 µm head with two contacts.
- **N0 / N1 (`XM4`, `XM5`).** The `n` and `a` S/D columns no longer go up to Metal2 one by one. They end in Metal1 bars (`n` along the whole row on the outer side, `a` along the `XM4` half on the inner side), so no column depends on a via of its own. To make room, the outer gate strap of each row moved 0.28 µm away from the COMP, and the divider's `vdd` Metal2 moved 0.20 µm south. The rows remain mirror images about the `out` bus.
- **Single-finger devices (`XMIB`, `XMBN2`, `XMBN`, `XM6`; N2 rows).** Dog-bone S/D: every S/D of the three rows widens, 0.10 µm beyond the gate poly (`PL.5b`), to a 0.36 × 0.83 µm landing with two contacts. The channel is unchanged: LVS extracts `W = 0.5 µm`, `L = 0.34 / 0.36 µm` and matches. The landing is the same on every column, so `XMBN`, `XMBN2` and `XMIB` (one gate net `ib`) stay identical. For it the gate pitch of these rows grew from 0.86 to 0.90 µm (S/D 0.56, end 0.46), the dummy heads moved 0.08 µm south and the active heads 0.10 µm north. Extracted per device: `AD = AS = 0.1994 µm²` (was 0.13), `PD = PS = 1.39 µm` (was 1.02), the same for all four.
- **Follower tails.** `n`: each row's bar goes to Metal3 through a Via1 pair and a Via2 pair at two places 14 µm apart (the lane at x = 44.0 and a second lane at x = 30.0). `p`: two Via1 per S/D column (24 columns) onto 0.84 µm Metal2 tracks, 2×2 Via2 per row onto a 0.90 µm Metal3 lane.
- **`vin` gates.** Per row a poly strap with 10 or 13 contacts, two Via1 pairs into Metal2, one Via2 pair onto the Metal3 lane, which is widened to the east only (the 0.61 µm gap to the `out` trunk is unchanged). Divider tap and `XCT`: Via1 pair, Via2 pair, 2×2 Via3 / Via4.
- **`ib`.** Three Via1 and three Via2 from the pin's Metal3 onto the gate bus (was 1 + 1); the pin shape is unchanged.
- **`out`.** `XM2` / `XM5` drains reach the two central buses in Metal1 (no via). The buses go to Metal2 through 10 + 8 Via1 pairs (36 cuts, was 18) and to the 1.0 µm Metal3 trunk through 2×2 Via2 each (8 cuts, was 4). The trunk is the pin; `XCD` joins it through 2×3 Via3 and 2×3 Via4.
- **`a`, `b`, `pb`.** `a`: three Via1 pairs per bar, Via2 pairs, 2×2 at `XMIT`. `b`: two Via1 per column, 2×2 Via2 at three places. `pb`: Via1 pair, Via2 pairs (its Metal3 lane stays 0.38 µm between `ib` and `p`).

Symmetry: the same code draws `XM1` and `XM2`, `XM4` and `XM5`, and both halves of each quad; finger order, device positions, dummies, MIMs and the Thue–Morse divider (two contacts on each of the 20 heads, as before) are unchanged; centroid error stays `0.0000 µm`.

**Remaining single cuts: 58 S/D contacts**, all on the 0.50 µm fingers of `XM4` / `XM5` (two contacts need 0.83 µm of COMP; no dog-bones there: 52 matched fingers, whose junction load would change). Each is listed as a `REPORT:` line in `build/layout-signoff.txt`.

| Net (device) | Single S/D contacts | Parallel redundancy |
| :--- | ---: | :--- |
| `n` (`XM4` / `XM5` sources) | 26 | 13 columns per row, two rows: a column is shared by two fingers, so losing one contact takes the source from 2 of the 52 fingers |
| `a` (`XM4` drain) | 14 (+ 2 beyond the dummies) | 7 columns per row, each shared by two of the 26 fingers |
| `out` (`XM5` drain) | 14 (+ 2 beyond the dummies) | 7 columns per row, each shared by two of the 26 fingers |

The 13 single S/D contacts of the N2 rows (the only drain or source contact of `XMIB`, `XMBN2`, `XMBN`, `XM6`, and those beyond their dummies) are gone: each of these S/D has two contacts.

**Side effect on parasitics, reported.** The `a` bars lie next to the `out` bus: `a`–`out` coupling rose from `0.87` to `8.97 fF`, and `a` now carries more wiring capacitance than `b` (`18.7` against `14.3 fF`; they were `11.5` / `11.8`). `n`–`out` fell from `7.16` to `3.51 fF`. Every gate still passes after extraction (section 4), with settling slightly faster than before.

| PEX result (Magic CC) | Single-cut layout | Cut-redundant | Cut-redundant + dog-bones (final) |
| :--- | ---: | ---: | ---: |
| Checks passed | 21 / 21 | 21 / 21 | **21 / 21** |
| `V_REF − V_DD/2` typical / worst of 45 [mV] | −3.978 / −8.581 | −3.978 / −8.581 | −3.977 / −8.579 |
| Kick peak typical c1 / c2 [mV] | 175.60 / 154.55 | 172.94 / 153.48 | 172.86 / 153.46 |
| Kick return to ½ LSB typical c1 / c2 [ns] | 11.99 / 11.32 | 10.43 / 10.23 | 10.41 / 10.22 |
| Kick return worst of 47 cells [ns] | 17.50 | 16.81 | 16.81 |
| Noise typical / `ss/85/3.0` / `ff/0/3.6` [LSB] | 0.03374 / 0.03438 / 0.03365 | 0.03411 / 0.03483 / 0.03390 | 0.03410 / 0.03482 / 0.03388 |
| Extracted C on `out` / `vin` [fF] | 37.03 / 25.01 | 43.86 / 34.71 | 43.86 / 34.72 |
| Extracted C on `p` / `n` / `a` / `b` [fF] | 19.10 / 14.49 / 11.45 / 11.78 | 21.99 / 17.39 / 18.72 / 14.29 | 21.99 / 17.45 / 18.84 / 14.33 |
| Extracted C on `ib` / `pb` [fF] | 3.58 / 3.08 | 4.11 / 3.99 | 4.64 / 4.02 |
| Total extracted C [fF] | 129.89 | 151.37 | 152.15 |

The single-cut column is the run of 2026-12-03, made against the 4.423 µm `XCT` schematic; the extracted netlist had the 5.000 µm `XCT` in both, so the PEX columns differ by the layout only. Sections 3 to 5 below carry the cut-redundant run before the dog-bones; the final column here is the dog-bone run, which differs from it by at most 0.02 ns, 0.08 mV of kick peak and 0.53 fF (`ib`).

---

## 3. Dual-Extractor PEX & RC Check

Extraction runs headlessly in [`run_extract.sh`](run_extract.sh) / [`extract.py`](extract.py) (log in [`build/extract.txt`](build/extract.txt)) across two independent extractors:

1. **Primary — Official PDK Magic CC** (`gf180mcuD.magicrc`, parsing raw `.ext` directly):
   - Physically models N-well shielding to `vdd` on `P0/P1/P2` and field-poly coupling, walks all 6 internal unlabelled divider nodes (`rt1..rt3`, `rb3..rb1`, `5.71 fF` total distributed capacitance), and preserves **exact schematic MOS declaration order** (`XMBN..XM5`) in [`build/midref_pex.spice`](build/midref_pex.spice) for 1:1 ngspice Monte Carlo seed correspondence (`r = 1.000000`).
   - Also exports `.subckt midref_tap out vin ib vdd vss` (identical body with `vin` brought out as a probe port) so `tb_noise` injects `IINJ 0 vin` on the intact post-layout netlist without breaking divider–buffer coupling.
2. **Cross-check — KLayout 5LM (`poly_res=3k`) LVSDB + `kpex` 2.5D CC (v0.3.12)**:
   - Uncombined 5LM LVS matches all `117` MOS fingers, `10` resistor strips, and `2` MIMs (`match`, `0` stray nets).
   - Deduplicates fake M4–M5 parallel-plate overlap inside both MIMs from `kpex` ONLY (`out–vss 4.829 fF`, `vin–vss 0.772 fF`; `5.601 fF` total — Magic raw `.ext` already excludes MIM overlap because `gf180mcuD.tech` paints `*mimcap` onto the `metal4` plane).
   - **Exact Drawn MOS S/D Agreement**: **`0.000000 %`** maximum area/perimeter deviation between KLayout and Magic across all `11` schematic MOSFETs (values of the 2026-12-03 run; the device geometry is unchanged: `XM1/XM2` `ad=as=10.40 p`, `XM4/XM5` `ad=as=3.38 p`, `XMBP/XMIT/XM3` `0.52 p`, `XMBN/XMBN2/XMIB/XM6` `0.13 p`).

### Extracted Parasitic Capacitance Summary

| Net | Role | Magic CC (primary) [fF] | `kpex` 2.5D CC (dedup) [fF] | `kpex` / Magic | Dominant Coupling Partners (Magic CC) |
| :--- | :--- | ---: | ---: | ---: | :--- |
| `out` | Shared `V_REF` output (`283.6 fF XCD`) | **43.86** | **34.80** | 0.793× | `vss` `11.86`, `p` `9.61`, `a` `8.97`, `vdd` `4.82` *(N-well)*, `n` `3.51`, `vin` `3.29`, `b` `1.32` |
| `vin` | Divider tap (`54.5 fF XCT`) | **34.71** | **22.88** | 0.659× | `vss` `14.00`, `vdd` `6.35`, `out` `3.29`, `b` `2.12`, `a` `0.83` |
| `p` | PMOS FVF shared source (`XM1/2/3`) | **21.99** | **22.09** | 1.005× | `out` `9.61`, `b` `7.89`, `vdd` `1.70` |
| `n` | NMOS FVF shared source (`XM4/5/6`) | **17.39** | **17.17** | 0.987× | `a` `4.29`, `out` `3.51`, `vss` `2.91` |
| `b` | PMOS FVF shunt gate (`XM3/XM1/XMIB`) | **14.29** | **14.02** | 0.981× | `p` `7.89`, `vin` `2.12`, `out` `1.32`, `vdd` `1.06` |
| `a` | NMOS FVF shunt gate (`XM6/XM4/XMIT`) | **18.72** | **18.44** | 0.985× | `out` `8.97` *(bars beside the `out` bus, section 2a)*, `n` `4.29`, `vss` `2.72`, `vin` `0.83` |
| `ib` | Bias current input (`12.36 µA`) | **4.11** | **3.55** | 0.864× | `vss` `2.66` |
| `pb` | PMOS bias mirror gate (`XMBP/XMIT`) | **3.99** | **3.78** | 0.949× | `vdd` `1.15` |
| `rt1..3, rb1..3` | 6 internal divider nodes (sum) | **5.86** | **4.18** | 0.714× | Distributed `~0.98 fF`/node to `vss` guard ring & `XCD/XCT` shield |
| **Total** | **`67` Magic pairs (`> 0.1 aF`)** | **151.37** | **105.74** | 0.699× | Internal FVF nets agree within `0.981×–1.005×`; `a` and `b` are no longer equal (`18.72` vs `14.29 fF`, section 2a) |

### Wiring Resistance & RC Check
- **Magic `extresist` (`tolerance 10`, `rthresh 1 Ω`)**: Splits **`0` signal nets** (`signal_nets_split = none`; only power rails split: `vdd` 34 segments, `vss` 70 segments).
- **Analytic geometric bounds**:
  - `out` S2 kick path (`XCD` M5 → `2×3` Via4/Via3 → `1.0 µm` M3 → `2×2` Via2 → `0.60 µm` M2 → `XM2/XM5`; a hand bound in `extract.py`, not re-derived for the added cuts): **`R_out = 13.13 Ω`** (`2.63 mV` peak drop at `0.2 mA` S2 kick current, `< 1.5 %` of the `176 mV` kick peak).
  - `vin` tap path: **`R_vin = 50.7 Ω`** (**`0.0497 %`** of `102 kΩ` tap resistance).
  - FVF loop internal nodes (`a, b, p, n`): **`R ≤ 90.8 Ω`**, giving **`τ_a = 1.70 ps`**, **`τ_b = 1.30 ps`**, **`τ_p = 2.00 ps`**, **`τ_n = 1.58 ps`** (`> 10,000×` faster than the `11–18 ns` settling timescale).
  - Supply strap bound (`80 µA` total DC current): **`R_sup = 9.26 Ω`** (**`740 µV`** worst-case DC IR drop).

---

## 4. Full Pre-Layout vs PEX Verification Results

All simulations ran identically through [`run_pex.sh`](run_pex.sh) / [`sim_pex.py`](sim_pex.py) using the current repo ADR 0033 11-device comparator (`mixed_signal/comparator/comparator.spice`), leaving `mixed_signal/midrail_ref/*` untouched. Run of 2026-12-16: pre-layout is the live `midref.spice` (`XCT` 5.000 µm), PEX is the cut-redundant layout:

| Phase & Metric | Pre-layout | **PEX (Magic CC)** | Δ (PEX − Pre) | Gate | Verdict |
| :--- | ---: | ---: | ---: | :--- | :---: |
| **OP**: `V_REF − V_DD/2` typical [mV] | −3.981 | **−3.978** | +0.003 | report | — |
| **OP**: `V_REF − V_DD/2` worst (45 PVT) [mV] | −8.584 (`fs/85/3.6`) | **−8.581** (`fs/85/3.6`) | +0.003 | `≤ 50.0` `[A]` | **PASS** |
| **OP**: supply current typ / max [µA] | `78.87 / 87.22` | **`78.79 / 87.12`** | `−0.08 / −0.10` | report | — |
| **OP**: total power (incl. ideal `I_B`) [µW] | 260.26 | **259.99** | −0.26 (−0.10 %) | report | — |
| **OP**: follower headroom worst (51 cells) [mV] | +70.8 (`ff/85/3.6/1×`) | **+70.9** (`ff/85/3.6/1×`) | +0.1 | `≥ 0` | **PASS** |
| **OP**: `IB` sources / output diodes headroom [mV] | `+1032.5 / +591.5` | **`+1032.2 / +591.5`** | `−0.3 / 0.0` | `≥ 0` | **PASS** |
| **OP**: shunts `M3/M6` worst (triode allowed) [mV] | −135.2 (`tt/27/3.0/1.77×`) | −135.3 (`tt/27/3.0/1.77×`) | −0.1 | reported | — |
| **OPDEV**: divider `R_XRT = R_XRB` [kΩ] | 204.125 | **206.083** (`4×16.245 µm`) | +1.958 (+0.96 %) | exact 1:1 | **PASS** |
| **OPDEV**: MIM `C_XCD` / `C_XCT` [fF] | `283.57 / 54.52` | **`283.57 / 54.52`** | `0.00 / 0.00` | exact | **PASS** |
| **OPDEV**: dummy leakage max `\|Id\|` (`13` grps, `18` f) [pA] | — | **0.0000** | — | `< 1.0` | **PASS** |
| **Kick (47 cells × 2)**: passing cells | 47 / 47 | **47 / 47** | 0 | 47 / 47 | **PASS** |
| **Kick**: typical c1 / c2 peak `\|ΔV_REF\|` [mV] | `194.42 / 173.18` | **`172.94 / 153.48`** | **−21.47 / −19.70 (−11.0 %)** | report | — |
| **Kick**: typical c1 / c2 tap peak `\|ΔV_in\|` [mV] | `38.86 / 40.34` | **`32.93 / 33.15`** | **−5.93 / −7.19** | report | — |
| **Kick**: typical c1 / c2 return to `½ LSB` [ns] | `9.95 / 10.02` | **`10.43 / 10.23`** | `+0.48 / +0.21` | `≤ 250` `[C]` | **PASS** |
| **Kick**: worst return to `½ LSB` (47 cells) [ns] | 15.08 (`ss/85/3.0`) | **16.81** (`ss/85/3.0`) | +1.73 (`14.9×` margin) | `≤ 250` `[C]` | **PASS** |
| **Kick**: worst residual at `250 / 300 ns` [mV] | 0.00071 | **0.00054** | **−0.00017** | `≤ 2.93` `[C]` | **PASS** |
| **Noise**: `tt/27/3.3` one-node (`v2` 2-buf) [LSB] | `0.03650` (`0.03827`) | **`0.03411`** (`0.03600`) | **−0.00239 (−6.5 %)** | `≤ 0.080` `[B]` | **PASS** |
| **Noise**: `ss/85/3.0` / `ff/0/3.6` one-node [LSB] | `0.03670 / 0.03698` | **`0.03483 / 0.03390`** | **−5.1 % / −8.3 %** | `≤ 0.080` `[B]` | **PASS** |
| **Noise**: typical output / divider `10 Hz–1 GHz` [µV] | `154.36 / 41.94` | **`142.65 / 36.50`** | **−7.6 % / −13.0 %** | report | — |
| **CMP (ADR 0033)**: trip shift vs ideal node [LSB] | +0.00288 | **+0.00288** | 0.00000 | `≤ 0.05` `[C]` | **PASS** |
| **CMP**: pre-trip 200 ns / full-conv excursion [µV] | `15.51 / 3941.2` | **`15.40 / 3720.0`** | **−0.11 / −221.2** | `≤ 1465` `[C]` | **PASS** |
| **CMP**: neighbour S2 hold shift (mid / low) [LSB] | `2e-5 / 2e-5` | **`2e-5 / 2e-5`** | `0` | `≤ 0.25` `[C]` | **PASS** |
| **MC (200 draws ×2, typ)**: `μ / σ / \|μ\|+3σ` [mV] | `−4.306 / 4.255 / 17.07` | **`−4.304 / 4.255 / 17.07`** | `+0.002 / 0.000 / 0.00` | `≤ 50.0` `[A]` | **PASS** |
| **MCHR (200 draws, `ff/85/3.6`)**: `\|μ\|+3σ` [mV] / triode | `20.34` / `3/200` (`−12.0 mV`) | **`20.34`** / `3/200` (`−12.0 mV`) | `0.00` / `0` | `≤ 50.0` `[A]` | **PASS** |
| **MCHR (200 draws, `ss/0/3.0`)**: `\|μ\|+3σ` [mV] / triode | `14.68` / `0/200` (`+689.0 mV`) | **`14.68`** / `0/200` (`+689.1 mV`) | `0.00` / `0` | `≤ 50.0` `[A]` | **PASS** |
| **MC 1:1 correlation** (`typ / ff85 / ss0`) | — | **`r = 1.000000`** | `Δ = +0.002 ± 0.0025 mV` | — | — |
| **Total checks** | **20 / 20 PASS** | **21 / 21 PASS** | — | **0 FAIL** | **PASS** |

*(Note: Just as in pre-layout `VERIFICATION.md`, the reported-not-gated low-code `2 LSB` sourcing neighbour S2 hold case still sees `dout_min = −0.019 V` (pre-layout −0.016 V); the frozen ADC timeline never closes S0′ while another cell holds.)*

---

## 5. Six-Stage Physical Ablation, Dual-Extractor Cross-Check & Real-Bias Check

Evaluating six progressive netlists separates the 4-strip folded divider, drawn MOS diffusion geometry, hard-off dummies, and extracted metal parasitics (Magic CC vs `kpex` 2.5D CC):

| Stage | `V_err` [mV] | Power [µW] | `hr_ff85` [mV] | Kick Peak [mV] | `t_s` typ [ns] | `t_s` `ss85` [ns] | Noise [LSB] | Out / Div Noise [µV] | CMP `Δt` [LSB] |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1. `pre` (schematic) | −3.981 | 260.26 | +70.8 | 194.4 | 10.02 | 15.08 | 0.03650 | `154.4 / 41.9` | +0.00288 |
| 2. `+4-strip folded R` | −3.981 | 260.00 | +70.8 | 194.5 | 10.20 | 15.24 | 0.03660 | (not re-read) | +0.00288 |
| 3. `+Drawn MOS S/D (CPEX=0)` | −3.978 | 259.99 | +70.9 | 187.2 | 10.39 | 15.60 | 0.03569 | (not re-read) | +0.00288 |
| 4. `+18 Hard-Off Dummies (CPEX=0)` | −3.978 | 259.99 | +70.9 | 185.9 | 10.55 | 15.69 | 0.03542 | (not re-read) | +0.00288 |
| 5. **`PEX Magic CC` (primary)** | **−3.978** | **259.99** | **+70.9** | **172.9** | **10.43** | **16.81** | **0.03411** | **`142.7 / 36.5`** | **+0.00288** |
| 6. `PEX kpex 2.5D CC` (cross-check) | **−3.978** | **259.99** | **+70.9** | **175.5** | **10.27** | **16.43** | **0.03461** | (not re-read) | **+0.00288** |

### Key Physical Takeaways
1. **The folded divider changes little**: with `XCT` at 5.000 µm in the schematic too, stage 2 differs from stage 1 only by the `4 × 16.245 µm` strips: same DC offset and headroom, `0.26 µW` less power, kick settling `10.02 → 10.20 ns` typical and `15.08 → 15.24 ns` worst. (The effect of the larger `XCT` itself, recorded on 2026-12-03 against the 4.423 µm schematic, is in `data/prev_single_cut/sim_pex.txt`.)
2. **Extracted parasitics damp the S2 kick and lower the noise**: drawn `XM2/XM5` diffusion (stage 3) plus `43.9 fF` of `out` wiring (stage 5) take the typical kick peak from `194.4` to `172.9 mV` (−11.0 %) and the one-node noise from `0.0365` to `0.0341 LSB`, and add `1.73 ns` to the worst kick settling (`16.81 ns` against the `250 ns` limit).
3. **The two extractors agree**: Magic CC and `kpex` 2.5D CC give the same DC offset, kick peaks of `172.9` and `175.5 mV` (1.5 %), settling `10.43 / 16.81 ns` and `10.27 / 16.43 ns` (typical / worst), noise `0.03411` and `0.03461 LSB`, and the same comparator trip shift.
4. **Real `bias_gen` PEX bias (`I_VREF = 11.1677 µA = 0.904×`)**: `V_REF − V_DD/2 = −4.284 mV`, power `240.05 µW`, follower headroom `+400.2 mV`, S2 kick recovery `10.95 ns`.

---

## 6. Open Items & Reproducibility

- **Closed 2026-12-16**: the single-finger 0.50 µm devices `XMIB`, `XMBN2`, `XMBN`, `XM6` have dog-bone S/D with two contacts each (section 2a), `W` unchanged.
- **Recorded exception**: 58 single S/D contacts on `XM4` / `XM5` (0.50 µm fingers, 7 or 13 parallel columns per net and row).
- **Open / deferred to chip-top integration**:
  - Chip-level dummy metal/poly fill (`DCF.1b, M1.4, M2.4, M3.4, M4.4, M5.4, MT.3`) and top-level antenna DRC.
  - Local `ppolyf_u_3k` resistor mismatch is not modeled in `gf180mcuD` SPICE cards (global corners only); physical ratio matching relies on the uniform 10-strip Order-2 Thue–Morse array (`D | T B B T B T T B | D`) inside a continuous `vss` guard ring.
  - Schematic back-annotation: **done 2026-12-16** for `XCT` (`midref.spice` and `Analog_top/analog_top.spice` carry `5.000 µm`; `runs/midrail-ref/20261217T013936Z` 44/44, `runs/analog-top/20261217T014027Z` 90/90); `XRT/XRB` stay one `64.98 µm` resistor each in the schematic (the `4 × 16.245 µm` series strips are the same resistor).
  - Full-macro `Analog_top` integration replacing the `37 × 28 µm` placeholder with `midref.gds` (`50.8 × 23.4 µm`) and co-simulating all four cells' simultaneous S0′ closing with real `bias_gen` PEX.
- **Reproducibility** (leaving `mixed_signal/midrail_ref/*` and `block_report/midrail_ref/SLIDES.md` untouched):
  1. Layout build, DRC, LVS, `pin_names.py`, negative control, renders: `mixed_signal/analog_layout/midrail_ref/run_layout.sh`
  2. Dual-extractor PEX (Magic CC + KLayout 5LM `kpex` 2.5D + `extresist` RC): `mixed_signal/analog_layout/midrail_ref/run_extract.sh`
  3. Full Pre vs PEX verification (`op`, `opdev`, `kick`, `noise`, `cmp`, `mc`, `mchr`, `sens`): `mixed_signal/analog_layout/midrail_ref/run_pex.sh`
  4. Post-layout slide data & 6 ISSCC-style figures: `cd mixed_signal/block_report/midrail_ref && python3 extract_pex.py && for f in fig_pex_*.py; do python3 "$f"; done` (see [`../../block_report/midrail_ref/SLIDES_PEX.md`](../../block_report/midrail_ref/SLIDES_PEX.md)).
