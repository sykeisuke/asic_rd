"""wave_slides -- the text of the block waveform / PVT / Monte Carlo slides (fig_oNNb_*.py, fig_oNNc_*.py).

Each slide is two figures of the block's own report (block_report/<block>/fig/<name>.svg, drawn from that
block's records by its extract.py and fig*.py) with a few lines under each. The figures go into the PDF as
vector graphics (ok.vec, make_pdf.py). A fig_oNNx_<key>.py is one line: wave_slides.make("NNx", "<key>").
Numbers in the notes: claims.py, slides 9b .. 16c, and the figures themselves.
"""
import ok

RED = {"color": ok.K.RED, "weight": "bold"}
S = {}

# ------------------------------------------------------------------ comparator
S["comparator_waves"] = dict(
    title="Comparator waveforms: the output falls 4.9 ns after its trip point",
    split=0.36,
    left=dict(head="One decision, schematic, typical", fig="comparator/fig/comparator_03_waveform", notes=[
        "Top: the plate (inp) ramps through the reference.\nBottom: the output falls once.",
        "4.89 ns at the macro's 3.25 µA bias, 6.42 ns at the\n1.931 µA the cell was sized for. Limit 12.5 ns."]),
    right=dict(head="Schematic against layout with extracted parasitics", fig="comparator/fig/comparator_07_pex", notes=[
        "Black: before layout. Blue: the layout comparator_sk, extracted.",
        "After layout the same decision takes 8.09 ns typical and 10.89 ns in the slowest of\nthe four conditions simulated (slow transistors, 85 °C, 3.0 V): still under 12.5 ns,\na quarter of a clock period."],
        take="The layout costs about 3 ns of delay; the decision\nstays one clean edge.", th=0.085),
    foot="Delay is counted from the moment the input passes the comparator's own static trip point. More: block_report/comparator/comparator_slides.pdf")
S["comparator_pvt"] = dict(
    title="Comparator over 45 conditions and with mismatch",
    split=0.47,
    left=dict(head="5 corners × 3 temperatures × 3 supplies, schematic", fig="comparator/fig/comparator_05_pvt",
              crop=(0, 0, 1, 0.975), notes=[
        "Green maps have a limit and pass in all 45 cases: delay 4.18 to 8.33 ns\nat 1.931 µA, 3.23 to 6.53 ns at the macro's 3.25 µA (limit 12.5);\nnoise at most 0.192 mV (limit 1.2). Red frame: worst case.",
        "Grey maps are reported: trip offset −2.4 to +2.1 mV, power 52 to 80 µW."]),
    right=dict(head="Random mismatch at 7 conditions", fig="comparator/fig/comparator_06_mc", notes=[
        "Left: 100 samples per condition; offset spread 8 to 10 mV at the pins, about\n1.5 to 2 code steps.",
        "Right: 30 samples per condition; each line is one sample's offset against the\ninput level. The lines are flat: the offset does not depend on the input, so it\ncalibrates out as pedestal.",
        ("Red crosses: at two slow, 3.0 V cases one sample has not decided at the lowest\nlevel tested, 4.5 steps above the ramp start. That is the failing check; the level\nis below the input range.", RED)]),
    foot="Grey bars: the earlier 12-device comparator on the same bench, for comparison. The macro result with this comparator is on the macro slides.")

# ------------------------------------------------------------------ latch
S["latch_waves"] = dict(
    title="Latch waveforms: one clean edge at any data timing",
    split=0.5,
    left=dict(head="Normal operation, typical", fig="latch/fig/latch_02_waveform", notes=[
        "(a) The output q takes the comparator output at each falling clock edge.",
        "(b) Clock to output 0.49 ns, output fall time 0.20 ns into 50 fF."]),
    right=dict(head="Data edge moved onto the sampling instant", fig="latch/fig/latch_05_aperture", notes=[
        "(a) The comparator edge 10 ps, 0.1 ps and 1 fs before the latch's sampling\ninstant: q still falls cleanly on this edge. 1 fs after it: on the next edge.",
        "(b) Clock to output grows only slowly as the edge approaches the instant:\nabout 1.0 ns at 1 fs, typical."],
        take="No half-level or double edge was found down to 1 fs:\nthe digital part reads one clean fall per cell.", th=0.085),
    foot="Schematic-level simulation of the library flip-flop with its extracted netlist from the cell library. More: block_report/latch/SLIDES.md")
S["latch_pvt"] = dict(
    title="Latch over 45 conditions: every timing limit held with wide margin",
    split=0.56,
    left=dict(head="5 corners × 3 temperatures × 3 supplies", fig="latch/fig/latch_04_pvt", crop=(0, 0, 1, 0.945), notes=[
        "(a) Clock to output at most 0.67 ns (limit 20).  (b) Fall time at most 0.27 ns (limit 2.15).",
        "(c) Clock to output with the data edge on the sampling instant: at most 1.49 ns (limit 75).",
        "(d) Supply power while clocked, reported: 4.3 to 9.5 µW.  Red frame: worst case."]),
    right=dict(head="Typical results against their limits", fig="latch/fig/latch_03_results", notes=[
        "Bars: value as a fraction of its limit; all far left of the limit line.",
        "The comparator sees 3.57 fF of load from the latch (limit 10 fF)."]),
    foot="In all 2025 timing runs of the 45 cases the output falls exactly once and stays low.")

# ------------------------------------------------------------------ sequencer
S["sequencer_waves"] = dict(
    title="Sequencer waveforms: the switch order holds in all 45 conditions",
    split=0.47,
    left=dict(head="One acquisition, schematic, typical", fig="sample_seq/fig/sample_seq_02_waveform", notes=[
        "(a) The sampling level (acq) falls; the four cells switch one clock\nperiod, 50 ns, apart.",
        "(b) In one cell: the reference-plate switch opens 0.76 ns after the clock edge,\nthe input switch 0.41 ns later, the ramp switch closes 0.27 ns after that.",
        "(c) Back to tracking: the ramp switch opens first, then the reference\nand input switches close."]),
    right=dict(head="5 corners × 3 temperatures × 3 supplies", fig="sample_seq/fig/sample_seq_04_pvt", notes=[
        "(a) Gap between switch edges in units of the four-inverter delay that makes it:\nat least 1.53 (limit 1.0, red line).  (b) No two edges overlap.",
        "(c) First switch at most 1.13 ns after the clock (limit 2).  (d) Cells 50 ns apart\nwithin 12.4 ps (limit 50).  (e) Power, reported."],
        take="After layout, in the macro: gaps 1.47 × the inverter\ndelay, typical (macro comparison slide).", th=0.085),
    foot="On the block's drawings the reference-plate switch is S0′ (S2 in the netlists), the input switch S0, the ramp switch S1. More: block_report/sample_seq/SLIDES.md")

# ------------------------------------------------------------------ ramp
S["ramp_waves"] = dict(
    title="Ramp waveforms: a straight line from 0.42 V, before and after layout",
    split=0.5,
    left=dict(head="One ramp, schematic, typical", fig="ramp_simple/fig/ramp_simple_02_waveform", notes=[
        "Left: held at the start level, released at count 0, 2.136 V at count 255,\nreset after count 259.",
        "Middle: at the release the ramp sits 0.276 step above the start level\n(limit 0.5).",
        "Right: deviation from a straight line, in thousandths of a step."]),
    right=dict(head="Schematic against layout", fig="ramp_simple/fig/ramp_simple_pex_02_waveform", notes=[
        "Grey: schematic. Orange: the ramp layout with an ideal current. Blue: the ramp\nlayout fed by the layouts of its current source and start-level regulator.",
        "(c) The line stays straight after layout: a few thousandths of a step\nagainst a limit of 0.2 step."],
        take="Layout changes the slope (ramp slower, current\nhigher), not the straightness.", th=0.085),
    foot="Slope in the macro, typical: +1.41 % after layout, +1.56 % in the schematic. More: block_report/ramp_simple/SLIDES.md, SLIDES_PEX.md")
S["ramp_pvt"] = dict(
    title="Ramp over 45 conditions, and inside a four-cell conversion",
    split=0.5,
    left=dict(head="5 corners × 3 temperatures × 3 supplies, schematic", fig="ramp_simple/fig/ramp_simple_04_pvt",
              crop=(0, 0, 1, 0.94), notes=[
        "All 45 cases pass: slope within 0.083 % of the design slope (limit 0.5 %),\nstart offset at most 0.40 step (limit 0.5), straightness far inside 0.2 step.",
        "Black frame: worst case of each map."]),
    right=dict(head="The ramp measuring four cells at 32 input levels", fig="ramp_simple/fig/ramp_simple_05_conversion", notes=[
        "(a) Error of the conversion referred to the input, with an ideal ramp (grey)\nand with this ramp (orange).",
        "(b) What the ramp adds after gain and offset are removed: 0.125 step at most\n(limit 0.30). The jumps are a cell deciding and disturbing the others: 0.28 step."],
        take="Thin margin: crosstalk through the ramp 0.28 step\nagainst 0.30 allowed.", th=0.085),
    foot="These maps use an ideal current; the current's own variation is on the next slides.")

# ------------------------------------------------------------------ ramp current source
S["current_waves"] = dict(
    title="Ramp current waveforms: settled 24 µs after power-up",
    split=0.5,
    left=dict(head="Start-up and settled switching, schematic, typical", fig="ic_source/fig/ic_source_02_waveform", notes=[
        "Left: from a cold supply the current is within 1 % of its final value after\n24.3 µs (limit 60 µs).",
        "Right: the unit capacitor is charged and emptied every clock period; the\noutput current averages 550.3 nA, +0.93 % against C × V × f."]),
    right=dict(head="Schematic against layout", fig="ic_source/fig/ic_source_pex_02_waveform", crop=(0, 0, 1, 0.93), notes=[
        "Same start-up shape and time after layout.",
        ("The settled current is higher after layout: +4.83 % in the final layout\n(limit 1.5 %). Cause: stray capacitance on the switched node (previous slide).", RED)],
        take="In the macro the ramp is 1.41 % steep (schematic\n1.56 %) and the conversion passes.", th=0.085),
    foot="First conversion is allowed 60 µs after power-up. More: block_report/ic_source/SLIDES.md, SLIDES_PEX.md")
S["current_pvt"] = dict(
    title="Ramp current over 45 conditions and with mismatch, schematic",
    split=0.5,
    left=dict(head="5 corners × 3 temperatures × 3 supplies", fig="ic_source/fig/ic_source_04_pvt", crop=(0, 0, 1, 0.94), notes=[
        "Current +0.71 to +1.13 % against C × V × f; around its mean it moves by at\nmost 0.21 % (limit 1.0 %).",
        "Start-up at most 28.1 µs (limit 60). Every device keeps at least 113 mV of\nheadroom."]),
    right=dict(head="Random mismatch, 100 samples, typical", fig="ic_source/fig/ic_source_05_mc", notes=[
        "(a) Current spread 0.48 % (1 sigma); 3 sigma 1.43 % (limit 2.0 %). The slowest\ncurrent counting corners and mismatch: 1.956 % (limit 2.0 %).",
        "(b) Start-up time: median 24.3 µs, worst 49.4 µs (limit 60 µs)."],
        take="Thin margin before layout; after layout the slowest-\ncurrent sum is 2.33 % and fails (two slides back).", th=0.085),
    foot="The slowest current sets whether the ramp still reaches the top of the input range before the counter ends.")

# ------------------------------------------------------------------ V_DD/2 reference
S["reference_waves"] = dict(
    title="Reference waveforms: a switch kick is gone within 17 ns",
    split=0.5,
    left=dict(head="A cell's switch closes onto the reference, schematic", fig="midrail_ref/fig/midref_02_waveform",
              crop=(0, 0, 1, 0.94), notes=[
        "The switch delivers charge in either direction: the reference jumps by\n194 or 173 mV and is back within half a step after 10 ns (limit 250 ns).",
        "Settled level: 3.98 mV below V$_{DD}$/2, the same for all four cells."]),
    right=dict(head="Schematic against layout", fig="midrail_ref/fig/midref_pex_02_waveform",
               crop=(0, 0.06, 0.62, 1), notes=[
        "Left: after layout the kick is 11 % smaller, 173 against 194 mV (more capacitance\non the reference).",
        "Right: the tail on a logarithmic scale against the half-step limit: back after\n10.4 ns typical; worst of 47 cases 16.8 ns, 15.1 ns before layout."],
        take="This is the block alone. In the macro a moving input\ndisturbs the reference more: open item 1.", th=0.085),
    foot="This bench counts in steps of 5.86 mV (1.5 V / 256); the chip's code step is 6.70 mV. More: block_report/midrail_ref/SLIDES.md, SLIDES_PEX.md")
S["reference_pvt"] = dict(
    title="Reference over 45 conditions and with mismatch, schematic",
    split=0.5,
    left=dict(head="45 conditions and the bias extremes", fig="midrail_ref/fig/midref_04_pvt",
              crop=(0, 0, 1, 0.80), notes=[
        "(a) Headroom of the output stage: at least 71 mV.  (b) Error against V$_{DD}$/2:\nat most 8.6 mV (limit 50).  (c) Kick back within half a step: at most 15.1 ns\n(limit 250).",
        "Bottom rows: the bias current at 0.69 and 1.77 times nominal."]),
    right=dict(head="Random mismatch, 200 samples", fig="midrail_ref/fig/midref_05_mc", crop=(0, 0, 1, 0.90), notes=[
        "(a) Typical: spread 4.25 mV, mean −4.31 mV; mean plus 3 sigma 17.1 mV\n(limit 50 mV).  (b) The same at the two extreme cases.",
        ("(c) Reported: at fast / 85 °C / 3.6 V, 3 of 200 samples leave the output stage\nwithout headroom (worst −12 mV).", {"color": "#9A6A00", "weight": "bold"})],
        take="A shift of the reference is common to all four cells:\nit is pedestal and calibrates out.", th=0.085),
    foot="Block record of 17 December: 44 of 44 checks. Steps here are the block bench's 5.86 mV (1.5 V / 256); the chip's code step is 6.70 mV.")

# ------------------------------------------------------------------ ramp start level
S["startlevel_waves"] = dict(
    title="Start-level waveforms: settled before the ramp is released",
    split=0.5,
    left=dict(head="Three events, schematic, typical", fig="vrlo_ref/fig/vrlo_ref_02_waveform", notes=[
        "(a) Power-up: at 0.420 V within 0.05 step after 2.9 µs.",
        "(b) Four cells connect to the ramp line: a 30 mV kick that has decayed\nbefore the ramp is released 300 ns later.",
        "(c) End of the ramp: the 4 pF ramp capacitor is dumped onto the regulator,\nwhich pulls the line back to the start level."]),
    right=dict(head="Schematic against layout", fig="vrlo_ref/fig/vrlo_ref_pex_02_waveform", crop=(0, 0, 1, 0.94), notes=[
        "Grey: schematic. Layout with parasitics: orange the regulator output, blue the\nramp line. Schematic and layout lie on each other in all three events.",
        "What is left of the kick at the release is about 0.1 mV, under the limit of\n0.29 mV (0.05 step)."],
        take="The 300 ns wait before the ramp exists for event (b):\nthe digital part waits these 6 clock periods.", th=0.085),
    foot="This bench counts in steps of 5.86 mV (1.5 V / 256); the chip's code step is 6.70 mV. More: block_report/vrlo_ref/SLIDES.md, SLIDES_PEX.md")
S["startlevel_pvt"] = dict(
    title="Start level over 49 conditions and with mismatch, schematic",
    split=0.5,
    left=dict(head="5 corners × 3 temperatures × 3 supplies", fig="vrlo_ref/fig/vrlo_ref_04_pvt", crop=(0, 0, 1, 0.78), notes=[
        "Level error at most 7.08 mV (limit 11.72 mV, 2 steps). Kick left at the\nrelease at most 0.124 mV (limit 0.293).",
        "Phase margin of the regulator loop at least 87° with the ramp held and\n60.6° while it runs (limit 45°). Four more cases at bias extremes also pass."]),
    right=dict(head="Random mismatch, 200 samples, typical", fig="vrlo_ref/fig/vrlo_ref_05_mc", maxh=0.40, notes=[
        "Spread of the start level 4.59 mV = 0.78 step (limit 1 step).",
        "The start level is common to all four cells: an error shifts every code by the\nsame amount and is removed with the pedestal."],
        take="All 49 cases pass every check of the block.", th=0.07),
    foot="Phase margin: how far a control loop is from oscillating. Steps here are the block bench's 5.86 mV (1.5 V / 256); the chip's code step is 6.70 mV.")

# ------------------------------------------------------------------ bias generator
S["bias_waves"] = dict(
    title="Bias generator start-up: three ways to power up, one operating point",
    split=0.5,
    left=dict(head="Start-up, schematic, typical", fig="bias_gen/fig/bias_gen_02_startup", crop=(0, 0, 1, 0.92), notes=[
        "Supply ramped in 100 ns, in 10 µs, and the circuit forced into its\nzero-current state and released.",
        "All three end on the same core current, 3.577 µA. Red dashed: without the\nstart-up device the zero-current state stays."]),
    right=dict(head="The same after layout", fig="bias_gen/fig/bias_gen_pex_02_startup", crop=(0, 0, 1, 0.93), notes=[
        "Solid: layout with extracted parasitics. Dashed: schematic.",
        "Same end current (3.578 µA); the times differ by 1 to 3 ns,\nand by 0.18 µs for the slow 10 µs supply ramp."],
        take="180 of 180 start-up runs over corners reach the\noperating point (schematic).", th=0.085),
    foot="Post-layout curves: the stand-alone bias_gen layout. The macro carries its variant bias_gen_s, which is not extracted alone. More: block_report/bias_gen/SLIDES_PEX.md")
S["bias_pvt"] = dict(
    title="Bias currents over 135 conditions and with mismatch, after layout",
    split=0.52,
    left=dict(head="135 cases: transistor, resistor, temperature, supply", fig="bias_gen/fig/bias_gen_pex_04_pvt",
              crop=(0, 0, 1, 0.93), notes=[
        "(a) Comparator current divided by what the comparator needs there: at least\n1.50 in all 135 cases; 1.14 is needed to cover 3 sigma of mismatch.",
        "(b), (c) Ramp-source and reference-buffer currents against nominal, reported:\n0.74 to 1.62 and 0.66 to 1.38."]),
    right=dict(head="Random mismatch, 200 samples", fig="bias_gen/fig/bias_gen_pex_05_mc", crop=(0, 0, 1, 0.915), notes=[
        "(a) Comparator current spread 4.75 % after layout (4.74 % before).",
        "(b) Part of it is common to all outputs (3.4 %), part per output (2.3 %).",
        "(c) Ramp-source current 5.0 %, reference-buffer currents 2.8 %."],
        take="No trimming. The block's own check, re-run on\n22 December for the present comparator: 45 of 45.", th=0.085),
    foot="With this generator the comparator decides within 8.03 ns in all 135 cases (limit 12.5 ns), schematic.")


def make(nn, key):
    d = S[key]
    ok.pair(nn, key, d["title"], d["left"], d["right"], d["foot"], split=d.get("split", 0.5))
