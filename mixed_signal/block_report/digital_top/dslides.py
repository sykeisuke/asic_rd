"""dslides.py -- the slides of digital_top_slides.pdf: the chip top down, the digital block, pads, chip checks, open items.

Look and helpers: ../analog_top/ok.py and slide_kit.py (only the output folder and file prefix are set here).
Figures: fig01..fig08 of this folder. Numbers of the digital block: data/phys.json; of the chip: data/chip.json only
(phys_data.py writes both). Every other statement is in claims.py, checked by extract.py (SOURCES.md).
The failure slides fig_f*.py are placed by make_pdf.py before slide 90.

    python build.py            all figures, slides, PDF          python build.py 06 07    only those slides
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "analog_top"))
import ok  # noqa: E402

ok.DECK, ok.TAG = "digital", "d"
ok.FIG = os.path.join(HERE, "fig")
os.makedirs(ok.FIG, exist_ok=True)
K = ok.K
ROOT = ok.ROOT
REN = os.path.join(ROOT, "chip_integration", "renders")
DIGPNG = os.path.join(ROOT, "digital", "asic_digital_top", "physical", "final_views", "render", "asic_digital_top.png")
D = "digital_top/fig/digital_"
G, O, B_ = "#00843D", "#E8710A", "#1F6FB2"
AMB = {"color": "#9A6A00"}
P = json.load(open(os.path.join(HERE, "data", "phys.json")))
CH = json.load(open(os.path.join(HERE, "data", "chip.json")))
DONE = CH["status"] == "done"
W_, H_ = P["die_um"]


def s01():
    fig = K.slide("The chip, top down: pads, digital block, analog macro")
    p1 = K.panel(fig, 0.025, 0.505, 1, "Top schematic: what is wired to what")
    p2 = K.panel(fig, 0.520, 0.975, 2, "Layout: the chip, 3.93 × 2.53 mm")
    K.arrow(fig, 0.5125)
    ax = ok.canvas(fig, p1.xl, 0.335, p1.xr, p1.yc - 0.005)
    ok.blk(ax, 30, 52, 40, 42, "", fc="#E7F4EC", ec=G)
    ax.text(50, 88, "digital block", ha="center", fontsize=12.5, weight="bold", color=G)
    ax.text(50, 73, "controller\n8-bit counter\n4 code registers\nserial readout", ha="center", va="center", fontsize=10.5, color=K.INK)
    ok.blk(ax, 30, 4, 40, 30, "", fc="#FDF0E6", ec=O)
    ax.text(50, 28, "analog macro", ha="center", fontsize=12.5, weight="bold", color=O)
    ax.text(50, 14, "4 sampling cells, ramp,\nreferences, sequencer", ha="center", va="center", fontsize=10.5, color=K.INK)
    for y, s in ((88, "clock 20 MHz"), (78, "reset"), (68, "start"), (58, "shift enable")):
        ok.blk(ax, 0, y - 3.5, 20, 7, s, fc="white", ec=G, size=10, weight="normal")
        ok.arr(ax, (20, y), (30, y), color=G)
    ok.blk(ax, 0, 9.5, 20, 7, "signal input", fc="white", ec=O, size=10, weight="normal")
    ok.arr(ax, (20, 13), (30, 13), color=O)
    ok.blk(ax, 0, 38.5, 20, 9, "test mode,\ntest compare", fc="white", ec=B_, size=9.5, weight="normal")
    ok.arr(ax, (20, 43), (32, 43), color=B_)
    ok.blk(ax, 32, 39.5, 8, 7, "mux", fc="white", ec=B_, size=9.5)
    ok.arr(ax, (36, 34), (36, 39.5), color=B_)
    ok.arr(ax, (36, 46.5), (36, 52), color=B_)
    ax.text(34.5, 36.6, "4 decisions", fontsize=9.5, color=B_, va="center", ha="right")
    ok.arr(ax, (55, 52), (55, 34), color=O)
    ax.text(56.5, 43, "clock, sample level,\nramp reset", fontsize=9.5, color=O, va="center")
    for y, s in ((88, "serial data"), (78, "data ready"), (68, "busy, done"), (58, "4 timeout flags")):
        ok.blk(ax, 80, y - 3.5, 20, 7, s, fc="white", ec=B_, size=10, weight="normal")
        ok.arr(ax, (70, y), (80, y), color=B_)
    ok.blk(ax, 80, 7.5, 20, 17, "3 analog +\n4 select pads:\ntest access", fc="white", ec=K.MUTED, size=9.5, weight="normal", ls="--")
    ax.plot([70, 80], [16, 16], color=K.MUTED, lw=1.2, ls="--")
    ok.lines(fig, p1.xl, 0.315, [
        "One 20 MHz clock runs everything; the digital block passes it on to the macro.\nIt tells the macro when to sample and when to start the ramp; the macro returns\none decision per cell.",
        "The mux lets a pad replace the four decisions, to test the digital block alone.",
        ("Dashed: reserved for test access; nothing is behind these pins yet.", AMB),
    ], size=11.5, gap=0.010)
    a, bx = ok.img(fig, os.path.join(REN, "06a_chip_final.png"), p2.xl, 0.26, p2.xr, p2.yc - 0.005, valign="t")
    W, Hh = 3932.0, 2531.0

    def fx(x): return bx[0] + (bx[2] - bx[0]) * x / W
    def fy(y): return bx[1] + (bx[3] - bx[1]) * y / Hh
    from matplotlib.patches import Rectangle
    for x, y, w, h, c in ((492.24, 1310.96, 260.0, 198.0, O), (492.24, 970.48, W_, H_, G)):
        fig.add_artist(Rectangle((fx(x), fy(y)), fx(x + w) - fx(x), fy(y + h) - fy(y), transform=fig.transFigure, fill=False, ec=c, lw=2.2))
    K.txt(fig, fx(820), fy(1430), "analog macro, 260 × 198 µm", size=11.5, color=O, weight="bold", va="center")
    K.txt(fig, fx(820), fy(1100), "digital block, %.0f × %.0f µm" % (W_, H_), size=11.5, color=G, weight="bold", va="center")
    for t in fig.texts[-2:]:
        t.set_bbox(dict(fc="white", ec="none", pad=2.0))
    ok.lines(fig, p2.xl, bx[1] - 0.016, [
        "72 pads around the edge. The two blocks sit at the left edge, next to\nthe analog pads; the rest of the core is supply grid and filler.",
    ], size=11.5)
    K.bottom_takeaway(fig, p2, "Top down: the digital block from function to layout,\nthe pads, the chip checks, then what is open.", h=0.085, size=12.5)
    K.footnote(fig, "The analog macro has its own deck. A serial configuration register is a proposal with its own deck; it is not in this chip.")
    ok.save(fig, 1, "chip")


def s02():
    ok.pair("02", "architecture", "What the digital block does: count, capture, send",
            dict(head="Blocks", fig=D + "01_architecture", notes=(
                "The state machine steps through sampling, wait and conversion.",
                "One 8-bit counter runs during the ramp. Each of the four cells has a\nregister that keeps the counter value of its decision.",
                "The four values leave as one 32-bit serial word."),
                take="One counter for all cells; one small\ncode register per cell.", th=0.085),
            dict(head="How one decision becomes a code", fig=D + "01b_capture", notes=(
                "The comparator can decide at any time. A latch inside the macro\nholds the decision from the next falling clock edge on.",
                "The digital block reads it half a period (25 ns) later, on the rising\nedge, when it is stable. The first time a cell reads low, the present\ncounter value is stored as its code.",
                "No comparator signal is used as a clock."),
                 take="Everything in the digital block runs on one clock.", th=0.065),
            "This is the synchronous capture now in the chip. It replaced an earlier version that captured a Gray-coded count on the comparator edge.", split=0.5)


def s03():
    ok.pair("03", "states", "The controller's six states",
            dict(head="States and what moves between them", fig=D + "02_states", notes=(
                "IDLE: the cells follow the input. A start pulse begins a conversion.",
                "SAMPLE: the four cells sample, one per clock period.",
                "WAIT: the sampled charge settles for 300 ns. CONVERT: ramp and counter run.",
                ("DRAIN: only if a cell has not decided when the counter is full.", {"color": K.RED}))),
            dict(head="Outputs in each state", fig=D + "02b_outputs", notes=(
                "acq high: the macro follows the input. Its fall starts the macro's own\nsampling sequence.",
                "ramp_rst high: the ramp is held at its start level. Its fall releases the\nramp, on the clock edge that starts the counter.",
                "RETRACK: the ramp is reset one clock before the cells follow the input\nagain."),
                 take="Two signals control the analog macro:\nacq and ramp_rst.", th=0.085),
            "The macro makes its twelve switch signals itself from acq and the clock.", split=0.5)


def s04():
    fig = K.slide("Start of a conversion: 10 clock periods, then the ramp")
    ok.figpanel(fig, 0.025, 0.655, 1, "Timing diagram, drawn from the state machine", D + "03a_start")
    q = K.panel(fig, 0.667, 0.975, 2, "Reading it")
    ok.steps(fig, q, [
        ("1", "At time 0 a clock edge sees start\nand acq falls"),
        ("2", "The cells sample at the next four\nclock edges, 50 ns apart"),
        ("3", "Six periods (300 ns) of wait, for\nthe last cell to settle"),
        ("4", "ramp_rst falls at 500 ns; the\ncounter starts on that edge"),
        ("5", "q[0] falls 2.5 periods later:\nthe edge after it stores code 2"),
    ], dy=0.082, size=11.5, num_w=0.10)
    K.bottom_takeaway(fig, q, "1 + 3 + 6 = 10 periods from acq\nto the ramp. The test bench\nchecks this length.", h=0.105, size=12.5)
    K.footnote(fig, "Drawing, not a simulation plot. Decisions in counts 2 and 4 were chosen so that a capture fits on the picture.")
    ok.save(fig, 4, "start")


def s05():
    ok.pair("05", "readout", "A whole conversion, and the 32-bit word that leaves the chip",
            dict(head="Conversion (timing diagram)", fig=D + "03b_conversion", notes=(
                "One ramp serves all four cells. After the last decision the ramp is\nreset, the cells follow the input again and done pulses.",
                "data_ready then rises, and the board clocks out 32 bits with shift_en.")),
            dict(head="The serial word", fig=D + "03c_word", notes=(
                "Order: cell 0 first, then cells 1, 2, 3; within a cell the lowest bit first.",
                "The digital test uses these four codes: 16, 20, 27, 200, the word\n0xC81B1410, and reads them back bit by bit.",
                "One clock period is one count, and one count is 6.70 mV at the input."),
                 take="Each code stays with its cell number.", th=0.065),
            "A conversion takes as long as its highest code: here 200 counts. The longest is 256 counts, 12.8 µs of ramp.", split=0.5)


def s06():
    fig = K.slide("If a cell never decides: code 255 and a timeout flag")
    ok.figpanel(fig, 0.025, 0.655, 1, "End of a full ramp, drawn from the state machine", D + "03d_drain")
    q = K.panel(fig, 0.667, 0.975, 2, "Reading it")
    ok.steps(fig, q, [
        ("1", "The counter stops at 255 and\nthe ramp is reset"),
        ("2", "q[3] fell in the last count: code\n255 is a real result, no flag"),
        ("3", "q[2] never fell. DRAIN gives it\n255 and sets timeout[2]"),
        ("4", "Then the cells follow the input\nagain; done pulses"),
    ], dy=0.088, size=11.5, num_w=0.10)
    ok.lines(fig, q.xl, 0.375, ["Each timeout flag has its own pad, so\nthe board can tell the two cases apart."], size=11.5)
    K.bottom_takeaway(fig, q, "No case leaves the controller\nwaiting: a dead cell costs one\nramp, not the readout.", h=0.105, size=12.5)
    K.footnote(fig, "Drawing, not a simulation plot. Both cases are part of the controller's test bench (next slide).")
    ok.save(fig, 6, "drain")


def s07():
    fig = K.slide("Function checks: what the test benches prove")
    p = K.panel(fig, 0.025, 0.975, "", "Self-checking simulations (they print pass or fail; nobody judges a waveform)")
    k = ("pass", ok.OKC)
    K.table(fig, p.xl, p.xr, p.yc + 0.005, [
        [("Controller", ok.B), "Decisions just after counts 16.5, 80.5, 160.5, 240.5: codes 17, 81, 161, 241", k],
        [("Controller", ok.B), "Decisions 10 ns before and after a falling clock edge, two equal codes, an early one", k],
        [("Controller", ok.B), "One cell never decides: 255 and its timeout flag, the other three codes kept", k],
        [("Controller", ok.B), "Decisions in the last count (255) and in the first (0)", k],
        [("Controller", ok.B), "acq falls and rises once; samples one clock apart; ramp released 6 clocks after the last sample", k],
        [("Controller", ok.B), "The cells follow the input again only after the ramp is reset", k],
        [("Whole digital block", ok.B), "Start to serial word: 16, 20, 27, 200 read back from the 32-bit output", k],
        [("Whole digital block", ok.B), "Mapped to the 3.3 V cell library, before layout: 392 cells, shortest clock period 2.87 ns", ("pass (limit 50 ns)", ok.OKC)],
    ], cols=[(0.0, "left"), (0.17, "left"), (0.865, "left")], dy=0.060, size=11.5, header=["Test bench", "Case", "Result"])
    ok.strip(fig, p, "The benches model the macro's sequencer and latches. The real macro and the controller have not been simulated together.", h=0.058, size=12.5)
    K.footnote(fig, "Results as recorded on 2026-11-03. Not run: simulation of the placed-and-routed netlist with delays; timing rests on static analysis (next slide).")
    ok.save(fig, 7, "checks")


def s08():
    chip_note = ("In the chip: at least %.1f ns setup and %.2f ns hold." % (CH["timing__setup__ws"], CH["timing__hold__ws"])) if DONE else \
        "The same check inside the chip is on the chip slide."
    ok.pair("08", "timing", "Cells and timing of the digital block",
            dict(head="Timing at 20 MHz, 9 corners, after routing", fig=D + "07a_timing", notes=(
                "Setup: at least %.1f ns to spare in a 50 ns period. Hold: at least %.2f ns.\nNo violation at any corner." % (P["setup_ns"], P["hold_ns"]),
                "min, nom, max: three estimates of the wire capacitance.",
                chip_note)),
            dict(head="What it is made of", fig=D + "07b_cells", notes=(
                "%d cells from the 3.3 V standard-cell library, %d of them flip-flops." % (P["stdcells"], P["flops"]),
                "The cells take %.0f %% of the core area; %d filler cells close the rest." % (P["util_pct"], P["fill"])),
                 take="A small, slow block: timing is not a risk.", th=0.065, maxh=0.34),
            "Setup: data arrives before the clock edge. Hold: data stays long enough after it. Slack is the margin.", split=0.56)


def s09():
    fig = K.slide("Digital block layout: placed, routed, checked")
    p1 = K.panel(fig, 0.025, 0.42, 1, "Layout, %.1f × %.1f µm" % (W_, H_))
    p2 = K.panel(fig, 0.435, 0.975, 2, "Result against its limit")
    K.arrow(fig, 0.4275)
    ok.img(fig, DIGPNG, p1.xl, p1.y0 + 0.03, p1.xr, p1.yc - 0.005, valign="t")
    z = P["zero"]
    n = lambda k: ("%d" % z[k], ok.OKC)  # noqa: E731
    K.table(fig, p2.xl, p2.xr, p2.yc + 0.005, [
        ["Routing errors", n("route__drc_errors"), "0"],
        ["Design-rule check, foundry rules (KLayout)", n("klayout__drc_error__count"), "0"],
        ["Layout against netlist (LVS), errors", n("design__lvs_error__count"), "0"],
        ["Antenna check", n("antenna__violating__nets"), "0"],
        ["Unconnected pins", n("design__disconnected_pin__count"), "0"],
        ["Setup / hold violations, 9 corners", ("%d / %d" % (z["timing__setup_vio__count"], z["timing__hold_vio__count"]), ok.OKC), "0 / 0"],
        ["Worst setup / hold margin", "%.2f / %.3f ns" % (P["setup_ns"], P["hold_ns"]), "> 0"],
        ["Core area used by cells", "%.1f %%" % P["util_pct"], "–"],
        ["Wire length / vias", "%.1f mm / %d" % (P["wire_mm"], P["vias"]), "–"],
        ["Power estimate at 20 MHz", "%.2f mW" % P["power_mw"], "–"],
    ], cols=[(0.0, "left"), (0.80, "right"), (1.0, "right")], dy=0.047, size=12, header=["", "value", "limit"])
    K.bottom_takeaway(fig, p2, "Built by the automatic flow from the source on 2026-11-03.\nThis layout is the one used in the chip.", h=0.085, size=12.5)
    K.footnote(fig, "Rows are standard cells; the stripes are the supply grid. The power figure is the tool's estimate, not a measurement.")
    ok.save(fig, 9, "layout")


def s10():
    fig = K.slide("The pad ring: 72 pads, and what each one carries")
    ok.figpanel(fig, 0.025, 0.655, 1, "Pad map, to scale", D + "04_padmap")
    q = K.panel(fig, 0.667, 0.975, 2, "Count")
    K.table(fig, q.xl, q.xr, q.yc + 0.005, [
        ["Clock, reset, 4 control inputs", "6"],
        ["Digital outputs", "14"],
        ["Test-select inputs", "4"],
        ["Analog pads", "4"],
        ["Analog supply pair", "2"],
        ["Core supply pair", "2"],
        ["Pad-ring supply", "14"],
        [("Unused", ok.M), ("26", ok.M)],
    ], cols=[(0.0, "left"), (1.0, "right")], dy=0.047, size=12)
    ok.lines(fig, q.xl, 0.335, [
        "Outputs: serial data, data ready, busy,\ndone, 4 timeout flags; and acq,\nramp_rst, q[0] to q[3] to look inside.",
        ("The 4 test-select inputs and 3 of\nthe analog pads reach reserved\npins of the macro: no circuit yet.", AMB),
    ], size=11.5)
    K.footnote(fig, "Thin lines show which block a pad belongs to, not the wires. Unused pads: driver and receiver off, pull-down on.")
    ok.save(fig, 10, "pads")


def s11():
    fig = K.slide("Between pads, digital block and analog macro")
    ok.figpanel(fig, 0.025, 0.655, 1, "Wiring in the chip", D + "05_connect")
    q = K.panel(fig, 0.667, 0.975, 2, "Reading it")
    ok.lines(fig, q.xl, q.yc + 0.005, [
        ("To the macro", ok.B),
        "The clock, passed on by the digital\nblock; acq (sample now); ramp_rst.",
        ("From the macro", ok.B),
        "q0 to q3, one latched decision per cell.\nEach falls once, on a falling clock edge.",
        ("Test mode", ok.B),
        "ext_compare replaces all four\ndecisions. The pad is not tied to the\nclock, so two flip-flops bring it to the\nclock first; the second one switches on\nthe falling edge, like the macro's latch.",
    ], size=11.5, gap=0.010)
    K.bottom_takeaway(fig, q, "In test mode the digital block\ncan be checked without the\nanalog macro.", h=0.105, size=12.5)
    K.footnote(fig, "The macro's latches and the digital block share the 3.3 V core supply.")
    ok.save(fig, 11, "connect")


def s12():
    ok.pair("12", "padcells", "The pads' circuits and their delay",
            dict(head="What is inside a pad", fig=D + "06a_padcells", notes=(
                "Digital pads: protection diodes, input buffer, output driver.",
                "Three analog test pads: diodes and a series resistor; their digital driver\nand receiver are switched off.",
                ("Signal input: diodes only. A second protection stage at the macro\ninput is not drawn yet.", AMB))),
            dict(head="Delay (library tables)", fig=D + "06b_pad_timing", notes=(
                "Bar: typical, 3.3 V, 25 °C. Whiskers: fast\n(−40 °C, 3.63 V) to slow (125 °C, 2.97 V).",
                "in_s: clock. in_c: control inputs.\nbi_24t: outputs."),
                 take="A few ns per pad, small against\nthe 50 ns period.", th=0.085),
            "Load assumed: 10 pF at an output pad, 50 fF inside the chip.", split=0.60)


def s13():
    title = "Chip build: checks of the whole chip"
    fig = K.slide(title)
    p1 = K.panel(fig, 0.025, 0.40, 1, "The two blocks in the chip")
    p2 = K.panel(fig, 0.415, 0.975, 2, "Checks of the chip build")
    K.arrow(fig, 0.4075)
    a, bx = ok.img(fig, os.path.join(REN, "06b_chip_macros_zoom.png"), p1.xl, 0.20, p1.xr, p1.yc - 0.005, valign="t")
    ok.lines(fig, p1.xl, bx[1] - 0.014, ["Top: analog macro. Below: digital block.\nLeft: the pad ring. Between them: routed\nsignal wires and drawn supply straps."], size=11.5)

    def v(*keys, f="%d", gate=True):
        if not DONE:
            return ("result pending", ok.OPEN)
        if any(k not in CH for k in keys):
            return ("not reported", ok.OPEN)
        s = " / ".join(f % CH[k] for k in keys)
        return (s, (ok.OKC if not any(CH[k] for k in keys) else ok.BAD) if gate else {})
    rows = [
        ["Design-rule check of the whole chip, foundry rules", v("klayout__drc_error__count")],
        ["Routing errors / unconnected pins", v("route__drc_errors", "design__critical_disconnected_pin__count")],
        ["Antenna check", v("klayout__antenna_error__count")],
        ["Metal density after fill", v("klayout__density_error__count")],
        ["Two layout writers give the same layout, differences", v("design__xor_difference__count")],
        ["Setup / hold violations", v("timing__setup_vio__count", "timing__hold_vio__count")],
        ["Worst setup / hold margin (ns)", v("timing__setup__ws", "timing__hold__ws", f="%.2f", gate=False)],
        ["Connectivity (LVS) errors: reported, not a pass criterion", v("design__lvs_error__count", gate=False)],
        ["Load / slew / fan-out limit reports: not a pass criterion", v("design__max_cap_violation__count", "design__max_slew_violation__count", "design__max_fanout_violation__count", gate=False)],
    ]
    K.table(fig, p2.xl, p2.xr, p2.yc + 0.005, rows, cols=[(0.0, "left"), (1.0, "right")], dy=0.049, size=12)
    ok.lines(fig, p2.xl, 0.292, [
        "Timing: the paths to and from the analog macro are not included, because the\nmacro's model carries no delays."], size=11.5)
    K.bottom_takeaway(fig, p2, "LVS sees the two blocks as closed boxes: it checks the wires\nbetween pads and blocks, not what is inside them.", h=0.085, size=12.5)
    K.footnote(fig, "Each block has its own LVS against its transistors or gates." if DONE else
               "The chip is being rebuilt with the synchronous-capture digital block; its results will be entered here.")
    ok.save(fig, 13, "chipchecks")


def s14():
    ok.pair("14", "supplies", "Supplies: three pairs, the analog one kept separate",
            dict(head="Who feeds what", fig=D + "08b_domains", notes=(
                "Pad-ring supply: the pad drivers and receivers.",
                "Core supply: the digital block, and the sequencer and latches\ninside the analog macro.",
                "Analog supply: cells, comparators, ramp, references, bias.")),
            dict(head="How the analog supply is isolated in the ring", fig=D + "08a_avdd_break", notes=(
                "The analog supply pad is a core-supply pad cell with a rail-break cell\non each side, so the ring's core rail does not short it to the digital supply.",
                "From the pad a 10 µm strap runs to the macro."),
                 take="All three are 3.3 V. Supply currents can be\nmeasured separately; the grounds are common.", th=0.085),
            "The grounds are one net on the provider's board, so ground currents cannot be separated.", split=0.5)


def s90():
    fig = K.slide("What is not finished on the digital side and the chip")
    p = K.panel(fig, 0.025, 0.975, "", "Open items")
    N = {"weight": "bold", "color": K.GD}
    lim = ("%d / %d / %d reports" % tuple(CH.get(k, 0) for k in ("design__max_cap_violation__count", "design__max_slew_violation__count", "design__max_fanout_violation__count"))) if DONE else "counts follow the chip rebuild"
    rows = [
        [("The controller has not been simulated with the\nanalog macro's own decision times", ok.OPEN),
         "Each side is verified alone against the same timing; the two\ntogether in one simulation is not done"],
        [("No simulation of the routed netlist with delays", ok.OPEN),
         "Timing rests on static analysis (9 corners, no violation)"],
        [("Chip: load, slew and fan-out limit reports", ok.OPEN),
         "%s; all at the pads: a limit meant for\ninner wires, and 1.18 ns slew against 1.0 at the slow corner" % lim],
        [("Chip LVS treats both blocks as closed boxes;\nmacro pins are not timed", ok.OPEN),
         "Each block passes its own check; no transistor-level check\nacross the boundary"],
        [("Test access: 7 macro pins and their pads have\nno circuit; input pad has no second protection stage", ok.OPEN),
         "External ramp, monitor and stand-alone comparator are not designed;\nthe digital test mode (pad replaces the decisions) exists"],
        [("Provider precheck with the real analog macro;\nboard and FPGA interface", ok.OPEN),
         "Not run / not designed"],
    ]
    if not DONE:
        rows.insert(0, [("Chip with this digital block: result pending", ok.OPEN), "Its checks are not claimed until the run has finished"])
    rows = [[("%d" % (i + 1), N)] + r for i, r in enumerate(rows)]
    K.table(fig, p.xl, p.xr, p.yc + 0.005, rows, cols=[(0.0, "left"), (0.03, "left"), (0.47, "left")], dy=0.0665 if len(rows) > 6 else 0.075,
            size=11.5, header=["", "Item", "What it means"])
    ok.strip(fig, p, "The analog side's open items are in the analog deck.", h=0.055, size=12.5)
    K.footnote(fig, "Amber: work not done.")
    ok.save(fig, 90, "open")


def s91():
    fig = K.slide("More material")
    p = K.panel(fig, 0.025, 0.975, "", "Where the details are")
    rows = [
        ("Analog macro, block by block", "analog_top/ (slide PDF in that folder)", None),
        ("Configuration register (proposal)", "config_register/config_register_slides.pdf", "../config_register/config_register_slides.pdf"),
        ("Where each number comes from", "digital_top/SOURCES.md", "SOURCES.md"),
        ("Digital block: simulation and synthesis results", "digital/asic_digital_top/RESULTS.md (repository root)", None),
        ("Digital block: layout results", "digital/asic_digital_top/physical/RESULTS.md (repository root)", None),
        ("Chip build, step by step with pictures", "chip_integration/ (repository root)", None),
    ]
    y = p.yc - 0.01
    links = []
    for a, b, u in rows:
        K.txt(fig, p.xl, y, a, size=13, weight="bold")
        K.txt(fig, p.xl + 0.36, y, b, size=13, color=K.PAIR if u else K.INK)
        if u:
            links.append((p.xl + 0.36, y - 0.03, p.xr, y + 0.005, u))
        K.rule(fig, p.xl, p.xr, y - 0.04)
        y -= 0.065
    K.footnote(fig, "Paths are relative to mixed_signal/block_report/ unless noted.")
    ok.save(fig, 91, "more", links=links)


ALL = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s90, s91]
if __name__ == "__main__":
    want = set(sys.argv[1:])
    for f in ALL:
        if not want or f.__name__[1:] in want:
            f()
