# Sizing the ADC comparator with geometric programming

**Study, not the chip's cell.** The 10-device comparator sized here is retired
(`comparator_bkp/comparator_10dev`); the chip uses the 11-device cell of ADR 0033
(`../../comparator/`).

Five slides. The comparator's topology is fixed: a PMOS five-transistor OTA, a
current-starved inverter and an output inverter. A geometric program (GP)
picks every width, length and bias to minimise power and area against the
comparator's specs. SPICE then checks the result. Throughout, the GP design is
compared with a reference sizing of the same circuit.

<!--
Sources (not shown on the slides). Every number is read from comparator_gp/data/,
which extract.py writes from the comparator-gp run records (all pass: true):
  runs/comparator-gp/20261117T000531Z  GP flow, fits, solve, ngspice typical (25 checks PASS)
  runs/comparator-gp/20261117T003434Z  reference vs GP: 45 PVT cells, bias sweep, paired MC (7/7 PASS)
  runs/comparator-gp/20261117T213457Z  re-solve at the kept lengths, duals, sweeps (2/2 PASS)
"Reference" = the 10-device sizing f003; "GP" = loop-3 pick of the study.
The offset cap 11.7 mV is 2 LSB of the 1.5 V / 256 = 5.86 mV grid this sizing used
(the macro's grid is now 6.70 mV). Figures: fig_s1..fig_s5 (+ slide_kit.py);
rebuild with `python make_all.py studies/comparator_gp/fig_s` from mixed_signal/block_report.
-->

## 1. The task

![](fig/comparator_gp_s1_task.png)

**Design a fast, low-power comparator for the Wilkinson ADC cell**

- The ramp pushes the sampling capacitor's floating plate up through V_DD/2.
  The comparator output falls t_d later, and the latch stops the counter. The
  count it stops on is the code.
- t_d has to stay under 12.5 ns, a quarter of one 50 ns count. The other specs
  are fall time, noise, cell-to-cell offset, tail headroom at 3.0 V, and short
  channels (L ≤ 0.36 µm).
- Starting point: a reference sizing of the same 10 transistors, at 96.9 µW and
  39.4 µm². The goal is less of both with every spec still met.

## 2. Model the circuit in gm/Id

![](fig/comparator_gp_s2_model.png)

**Every device is described by its gm/Id, its width and its length; every spec becomes an equation in those**

- The devices form three groups (input pair, load + inverters, bias mirror). Two
  currents set the bias. That gives 9 sizes and currents plus 3 lengths to
  choose.
- The gm/Id method: at a fixed length, W/I_D, V_GS and the capacitances depend
  only on g = g_m/I_D. Each one is fitted from the PDK transistor table as a
  monomial or a sum of monomials. The core fits are within 5.4 %.
- Power, area, delay (OTA + starved inverter + output stage), Pelgrom offset
  and noise are all written with these fits. Each comes out as a monomial or a
  posynomial, which is exactly what a geometric program needs.

## 3. Solve it as a geometric program

![](fig/comparator_gp_s3_solve.png)

**CVXPY finds the global optimum; offset is the spec that costs the most**

- Objective: power and area, each divided by the reference value and given
  equal weight. The constraints are the specs (plus gain and a dead-zone
  check) and the minimum widths: 30 in all. The
  delay and fall models are calibrated against SPICE.
- A geometric program is convex in log space, so every solve returns the global
  optimum with no starting guess. All 125 length combinations are tried. The
  optimum uses L = 0.30 / 0.36 / 0.28 µm (pair / load / bias).
- Sensitivities come from the solver's dual values. Loosening offset by 1 %
  saves 2.3 % of the cost. Fall time and headroom also bind. Delay and noise
  have slack, so loosening them saves nothing.
- The key move: the bias mirror goes into stronger inversion (gm/Id ≈ 7.6 S/A),
  which gives the same current from much smaller devices.

## 4. Result

![](fig/comparator_gp_s4_result.png)

**Same circuit, 10 % less power and 20 % less area**

- After rounding to whole fingers, the bias side and the pair length change: 5 tail
  fingers instead of 11, 2 starve fingers instead of 5, pair L 0.30 µm instead of 0.32. The load and
  inverters stay at minimum size.
- Static power drops from 96.9 to 86.8 µW, and transistor area from 39.4 to
  31.7 µm². Nearly all of the saved area comes from the tail and starve sources.
- Rounding costs something. Before rounding, the optimum is 74.1 µW. The
  starve source then rounds from 1.2 µm up to 2 fingers.
- Power here is the worst static state. Averaged over a whole conversion in
  SPICE, power moves only from 65.7 to 64.6 µW, because the starve current
  flows mostly around the decision.

## 5. Check with SPICE

![](fig/comparator_gp_s5_spice.png)

**Typical specs are met in ngspice, with the Monte Carlo offset right at its limit; the price is a larger bias current**

- At typical (27 °C, 3.3 V), delay is 10.62 ns (spec 12.5), fall is 5.42 ns
  (spec 6), noise is 0.176 mV (spec 1.2). Speed matches the reference.
- Offset, 200 Monte Carlo runs with the same random draws for both designs:
  σ = 11.7 mV, 1 % below the reference. It sits right at the 11.7 mV limit
  because offset is the spec that binds.
- Over 45 PVT corners at fixed bias, 42 meet 12.5 ns, the same count as the
  reference. The three slow-hot corners (ss, 85 °C) miss it, and the GP needs
  7 % more bias there (the reference needs 4 %).
- Costs: the bias reference rises from 1.93 to 3.60 µA, so the bias generator
  must change with it. Noise is 5 % higher, still about 7× below its limit.
- Not taken further: the chip moved to the 11-device cell of ADR 0033, so this
  sizing has no layout, no extraction and no run on the on-chip bias generator.
