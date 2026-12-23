# bias_gen — slides

Block: `mixed_signal/bias_gen` (cell `bias_gen`; the macro's variant `bias_gen_s` = `bias_gen` − XOB + XOL, ADR 0017).
Record for every [M] number below unless another run is named: `runs/bias-gen/20261222T015024Z`
(full default phases, PDK `792ef670`, **45 PASS / 0 FAIL**). The requirement and the delay check use the
macro's 11-device `comparator` (ADR 0033, plate on inp, V_REF on inn) at all 45 PVT cells
(`../comparator/data/bias_req.csv`, variant sw, drawn geometry); it needs at most 0.8× its nominal current.
bias_gen's sizing is unchanged.
Data: `extract.py` → `data/`; it asserts every re-derived figure against that record's `metrics.json` and that
every gate of the record passes.

Rebuild: `ASIC_ROOT=<checkout that holds runs/> python extract.py && cd .. && python make_all.py bias_gen`
(host venv). `runs/` is not in the repository. The waveforms come from `waves.py` (container, see slide 3);
their `data/wave_*.csv` are kept.

---

## 1. Circuit

![](fig/bias_gen_01_circuit.png)

**NMOS-defined beta multiplier, one mirror leg per consumer**

- Core: XMN1 (10 fingers) / XMN2 (80, K = 8) on a 5 × 4.08 kΩ = 20.4 kΩ ppolyf_u string [M, opdev replica]; PMOS 1:1 mirror XMP1 / XMP2 (14 each); every MOS L 0.9 µm, finger W 4 µm [D, `bias_gen.spice`].
- Branch currents 3.58 / 3.42 µA; XMN1 gm/Id 21.9 (moderate/weak inversion, I ∝ T/R) [M].
- Outputs: four comparator sinks XOC0..3 3.24 µA each, ramp sink XOR 3.25 µA, V_DD/2-buffer source XOV 11.17 µA [M, device Id at typical / 27 °C / res_typical / 3.3 V].
- XOB (port `ivref2`, renamed from `ivbl` 2026-11-18) is in the block deck for the old two-buffer midref; the macro's `bias_gen_s` removes it and adds XOL (V_RLO bias) [D, `mixed_signal/CLAUDE.md`, ADR 0021].
- Start-up: 4 PMOS diodes bleed `su`; XSU5 kicks `pb` low from the dead state, XSU4 turns it off once `nb` rises. Decaps 1.02 pF MIM on `pb` and on `nb` [M].

## 2. Design recipe and Pareto frontier

![](fig/bias_gen_01b_pareto.png)

**855 Stage A table candidates → 33 Stage B ngspice runs (135 PVT cells) → kneedle optimum `a016`**

- Method [M, `bias_gen/size_bg.py`]: Stage A enumerates (L < 1 µm, W_f, K, even n_a, n_r, n_pm [U]) from ngspice gm/Id LUTs + Pelgrom matching (855 feasible → 33 on the Stage A Pareto front, `bias_gen/data/stage_a*.csv`). Stage B tunes each of the 33 front designs in ngspice, evaluates all **135 PVT × resistor cells**, sets comparator fingers n_c to cover s_pvt × (1 + 3σ × 1.06), and measures ramp-line noise (`bias_gen/data/stage_b.csv`).
- Objective [U/D]: minimise `(row + resistor footprint area, comparator system power P_sys = 2 V_DD I_c + 4 P_cmp,1x s_c)`, selecting the **kneedle knee** (`argmax(1 − a_n − p_n)`) of the noise-passing Stage B Pareto front (16 points).
- Constraints [C/A/U]: L < 1 µm, even fingers (symmetric palindrome rows), core gm/Id ∈ [8, 24], mirror gm/Id ≥ 5, ramp current within ±5 % of 3.1314 µA, comparator output covers 135 PVT cells + 3σ mismatch, ramp-bias noise ≤ **0.099 LSB** (0.9 × 0.110 allocation).
- (a) Optimal pick **`a016`** (L = 0.9 µm, W_f = 4 µm, K = 8, n_a = 10, n_r = 8, n_c = 8): **2811 µm², 675.0 µW** (σ = 4.76 %, noise 0.0954 LSB) sits at the sharp knee. Moving left (`a007`, 2336 µm²) costs +93.5 µW (+14 % power); doubling area to the right (`a032`, 5995 µm², +113 % area) saves only 18.9 µW (−2.8 % power) [M].
- (b) Binding Stage B filter: 9 of 33 candidates (every design below 2336 µm²) fail the 0.099 LSB ramp-bias noise gate; past `a016`, both noise and σ_tot flatten out with diminishing return [M].

## 3. Start-up waveforms

![](fig/bias_gen_02_startup.png)

**Starts from any supply ramp and from the forced dead state**

- Typical / 27 °C / res_typical: the core current reaches 90 % at −0.010 µs (100 ns ramp), −5.33 µs (10 µs ramp: before the supply's end) and +0.020 µs after the dead-state release [M]; every run ends on the operating point (3.5772 µA, deviation < 0.001 %) [M].
- Control: with the kick device removed, the forced dead state stays dead (core ≤ 0.29 pA) [M].
- The supply edge charges the `pb` decap: I_REF peaks at 211 µA (100 ns ramp) and 234 µA (release) for tens of ns [M, waveform re-run].
- Waveforms: `waves.py` re-simulates the record's own startup deck (`verify_bg.startup_deck`, same cell) with `wrdata`, through `mixed_signal/bias_gen/container.sh` (not a `sim.sh` target; the record keeps only final values and t90). Its final core currents equal the latest record's for all four cases (asserted in `extract.py`); the generator and the start-up bench did not change on 2026-11-18.
- Finding [M]: the bench's 0 V ammeter currents ring step to step after the release (3.10 / 3.39 µA at a constant `nb`; mean 3.2454 µA = the operating point), a trapezoidal-integration artefact of the bench; plotted as the two-step mean. The core current (device Id, the gated quantity) does not ring.

## 4. Typical results vs gates

![](fig/bias_gen_03_results.png)

**All gates pass with the ADR 0033 comparator**

- Comparator sink 3.245 µA = 1.681 × 1.931 µA; ramp sink 3.257 µA (+4.0 % of 3.131 µA); buffer source 11.17 µA = 0.903 × 12.36 µA; core 3.577 µA; supply 45.57 µA incl. 22.33 µA sourced; own power 76.7 µW [M].
- PASS: comparator current ÷ requirement, worst 1.501 at ss/0 °C/res_ss/3.0 V against the 1 + 3 × 4.74 % = 1.142 gate, 135 / 135 cells [M].
- PASS: comparator on this generator, delay from its static trip typ 4.88 ns, worst 8.03 ns (ss/0 °C/res_ss/3.0 V) ≤ 12.5 ns [C, ADR 0015] at 135 / 135 cells; dout fall ≤ 2.11 ns; power 101.7 µW typ [M].
- Pass: saturation margin ≥ 50 mV [A] worst +382 mV (XMN1, ff/85 °C/res_ss/3.0 V); bleeder ≤ 126.8 nA (≤ 1000 nA [A]); start-up 180 / 180; crosstalk 0.0000 LSB ≤ 0.1 LSB (shared pbias −0.165) [M].
- Ramp mirror-line noise 22.8 µV rms in 1 Hz–12.4 kHz (old shared-pbias generator 19.3 µV); ramp-bias share 0.0953 LSB ≤ 0.099 LSB [M, scaled from the old ramp_gen share, 5.86 mV LSB of that record]. Line regulation 14.2 %/V [M]; footprint 2872 µm² [D, pitch [A], estimate; the drawn layout is 87.24 × 51.20 µm].

## 5. PVT output currents

![](fig/bias_gen_04_pvt.png)

**135 cells, untrimmed: the comparator requirement is met everywhere**

- Axes: 5 MOS corners × resistor typ/ss/ff (rows) × 0/27/85 °C × 3.0/3.3/3.6 V (columns) [U, 135-cell definition].
- (a) Comparator current ÷ its requirement (0.8× at every cell [M, `bias_req.csv`]): 1.501–3.26; worst at ss/0 °C/res_ss/3.0 V; no cell below 1.142 [M].
- (b) Ramp sink ÷ 3.131 µA: 0.743 (ss/0 °C/R ss/3.0 V) – 1.617 (ff/85 °C/R ff/3.6 V) [M]; no gate. It biases `ic_source`, whose current is C_UNIT × V_REF × F_CLK, so it no longer sets the ramp slope [D, ADR 0025 / 0026].
- (c) Buffer source ÷ 12.36 µA: 0.664 – 1.378 [M]; no gate here. The midref buffer (frozen previous copy) on this generator keeps follower headroom ≥ +41 mV and V_DD/2 error ≤ 9.45 mV at all 135 cells [M].
- Comparator power on the generator up to 197.7 µW (ff/85 °C/R ff/3.6 V) vs 101.7 µW typical: the price of no trim [M].

## 6. Monte Carlo

![](fig/bias_gen_05_mc.png)

**Local mismatch 4.74 %, as Pelgrom predicted; the 3σ margin is met**

- 200 draws, typical / 27 °C / 3.3 V, `.options seed` per draw, reproduced by a second run [M].
- Comparator outputs σ 4.74 % (Pelgrom 4.76 % [D, sizing]); common (core) 3.42 %, per output 2.32 % [M].
- Ramp sink σ 4.98 %, buffer sources σ 2.80 % [M].
- PASS gate: the comparator current at −3σ must meet the requirement at all 135 cells; worst 1.501 ≥ 1.142 [M]. ppolyf_u has no local-mismatch term in the PDK model [P]: resistor mismatch is not in this figure.

## 7. Start-up over PVT and the comparator delay

![](fig/bias_gen_06_pvt_startup_delay.png)

**180 / 180 start-ups; comparator delay ≤ 8.03 ns at 135 / 135 cells**

- 45 cells (5 corners × 3 T × 3 resistor corners) × {100 ns, 10 µs, 1 ms ramp, dead state}: all end within 1 % of the operating point (worst 3.7e-4 %) [M]; slowest t90 +0.028 µs (dead state, ss/0 °C/R ff) [M].
- Kick device removed: core current ≤ 0.29 pA at 3 typical cells — the recovery is the start-up circuit's doing [M].
- (c) The 11-device comparator (ADR 0033, drawn S/D geometry, plate on inp, V_REF on inn) on icmp0, delay from its static trip, larger of 4.5 / 40.5 LSB: ≤ 12.5 ns [C, ADR 0015] at 135 / 135; worst 8.03 ns at ss/0 °C/R ss/3.0 V [M].

## Not covered / open

- Layout and post-layout results are in `SLIDES_PEX.md`. The macro uses the variant `bias_gen_s`, which has its own two-cut layout.
- Resistor local mismatch (no PDK model).
- Ramp-bias noise re-run through the ramp kernel on this generator (scaled figure only); the macro now feeds `ic_source`, whose own noise record is separate.
- Untrimmed spread (comparator power ×1.9, sink 0.74–1.62×): a resistor trim is an ADR-level change.
