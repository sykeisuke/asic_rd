"""Statements of the digital_top slides: (slide, statement, record, text that must be in the record).
extract.py looks each one up and writes SOURCES.md; one that is not found stops it.
Slides 7-9 take the block's numbers from data/phys.json, slide 13 and 90 the chip's from data/chip.json (phys_data.py)."""
CTRL = "digital/parallel_wilkinson_controller/parallel_wilkinson_controller.v"
CRES = "digital/parallel_wilkinson_controller/RESULTS.md"
TOP = "digital/asic_digital_top/asic_digital_top.v"
TRES = "digital/asic_digital_top/RESULTS.md"
SER = "digital/asic_digital_top/serial_readout.v"
PHYS = "digital/asic_digital_top/physical/final_views/metrics.csv"
PRES = "digital/asic_digital_top/physical/RESULTS.md"
CORE = "chip_integration/src/chip_core.sv"
CLAIMS = [
    ("2, 3", "six states", CTRL, ["localparam IDLE    = 3'd0;", "localparam RETRACK = 3'd5;"]),
    ("2", "the decision is latched in the macro on the falling edge and sampled on the rising edge", CTRL, ["q flags sampled every edge", "q[i] low (CAPTURE_LATENCY = 0)"]),
    ("3, 4", "wait after the last sample: 6 clocks", CTRL, ["parameter TR_CYCLES = 6,", "(300 ns = 6 clocks)"]),
    ("4", "cell k samples at the k-th clock edge", CTRL, "SAMPLE   edges E0..E3: cell k samples at E_k"),
    ("5", "word order cell3..cell0, lowest bit first", SER, "assign serial_data = shift_register[0];"),
    ("5", "one count is 6.70 mV", "docs/PROTOTYPE_SPECIFICATION.md", "LSB = 6.70 mV"),
    ("6", "counter full: DRAIN; a late crossing keeps 255, a missing one also gets its timeout flag", CTRL, ["A crossing in the last count shows up one edge later.", "timeout[i] <= 1'b1;"]),
    ("7", "controller cases 1 to 4", CRES, ["16.5 / 80.5 / 160.5 / 240.5 counts give codes 17 / 81 / 161 / 241", "decisions 10 ns before and after a falling clock edge", "one cell never crossing: 255 and `timeout = 0100`", "decisions in the last count (255) and the first (0)"]),
    ("4, 7", "the bench checks acq and the 6 clocks before the ramp", CRES, ["exactly one fall and one rise per conversion", "`ramp_rst` falling 6 clocks", "`acq` rising only after the ramp is reset"]),
    ("5, 7", "digital top: 16, 20, 27, 200 through the serial output", TRES, "parallel (comparators deciding in counts 16, 20, 27, 200), stores the codes"),
    ("7", "392 mapped cells, minimum period 2.87 ns", TRES, ["| 392 |", "| 2.87 ns |"]),
    ("8, 9", "block: 239.44 x 257.36 um, 108 flip-flops, 954 cells", PHYS, ["design__die__bbox,0.0 0.0 239.44 257.36", "design__instance__count__class:sequential_cell,108", "design__instance__count__stdcell,954"]),
    ("8, 9", "worst setup 43.25 ns, hold 0.364 ns, no violation", PHYS, ["timing__setup__ws,43.24550440153482", "timing__hold__ws,0.3643705440503757", "timing__setup_vio__count,0", "timing__hold_vio__count,0"]),
    ("9", "routing, KLayout DRC, LVS, antenna, unconnected pins 0", PHYS, ["route__drc_errors,0", "klayout__drc_error__count,0", "design__lvs_error__count,0", "antenna__violating__nets,0", "design__disconnected_pin__count,0"]),
    ("9", "37.0 %, 19.5 mm, 3347 vias, 1.46 mW, date", PRES, ["| 37.0 % |", "| 19517 um |", "| 3347 |", "| 1.46 mW |", "Date: 2026-11-03"]),
    ("1, 11", "cnt_clk goes from the digital block to the macro", CORE, "acq, ramp_rst, cnt_clk   digital top -> macro, by the same names"),
    ("1, 11", "test mode replaces the four decisions, through two flip-flops", CORE, ["assign q_capture = test_mode ? {4{ext_q}} : q;", "always_ff @(negedge clk or negedge rst_n)"]),
    ("10", "pads: bidir[9] and [15..22], [27..43] unused; [8] acq; [10] ramp_rst; [11..14] q", CORE, ["[8]  acq                       [27..43] unused", "[9]  unused (was ramp_connect): off", "[15..22] unused", "[10] ramp_rst", "[11..14] q[0..3], as the capture sees it"]),
    ("12", "analog test pads: driver and receiver off", CORE, "bi_a analog pads: digital driver off, receiver off, no pulls"),
    ("1, 10, 11, 90", "seven test-access pins of the macro are stubs", CORE, "are stubs with nothing behind them"),
]
