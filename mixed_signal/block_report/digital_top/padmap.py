"""Pad map of the 1x0p5 chip: signal and category per pad instance.

Transcribed from chip_integration/src/chip_core.sv (synchronous-capture digital top, acq interface).
Positions come from data/padring.json (the ring of the template slot), never from here.
"""
from style import BLUE, GREEN, GREY, INK, ORANGE, PURPLE, RED

CAT = {
    # key: (legend text, edge colour, fill)
    "core": ("core supply, 3.3 V", PURPLE, "#F1EAF7"),
    "io": ("pad-ring supply, 3.3 V", GREY, "#E6E6E6"),
    "avdd": ("analog supply, 3.3 V", RED, "#FBE5E5"),
    "clkin": ("clock, reset, control inputs", GREEN, "#E7F4EC"),
    "out": ("digital outputs", BLUE, "#EAF2FB"),
    "in": ("test-select inputs", "#00838F", "#E0F4F5"),
    "unused": ("unused", "#B0B0B0", "white"),
    "analog": ("analog pads", ORANGE, "#FDF0E6"),
    "brk": ("brk5 rail break", RED, RED),
    "cor": ("corner", GREY, "#F2F2F2"),
}

# inst -> (short label, category, destination: D digital macro, A analog macro, G glue)
PADS = {
    "vss_pads[0].pad": ("VSS", "core", None),
    "vdd_pads[0].pad": ("VDD", "core", None),
    "avdd_pad": ("AVDD", "avdd", "A"),
    "avss_pad": ("AVSS", "avdd", "A"),
    "clk_pad": ("CLK", "clkin", "D"),
    "rst_n_pad": ("RST_N", "clkin", "D"),
    "inputs[0].pad": ("start", "clkin", "D"),
    "inputs[1].pad": ("shift_en", "clkin", "D"),
    "inputs[2].pad": ("test_mode", "clkin", "G"),
    "inputs[3].pad": ("ext_compare", "clkin", "G"),
    "analog3_pad": ("VIN", "analog", "A"),
    "analog[2].pad": ("EXT_RAMP", "analog", "A"),
    "analog[1].pad": ("AMON", "analog", "A"),
    "analog[0].pad": ("CMP_OUT", "analog", "A"),
}
OUTS = ["serial_data", "data_ready", "conv_busy", "conv_done", "timeout[0]", "timeout[1]",
        "timeout[2]", "timeout[3]", "acq", None, "ramp_rst", "q[0]", "q[1]", "q[2]", "q[3]"]
INS = ["ramp_sel", "amon_sel[0]", "amon_sel[1]", "cmp_sa_en"]
for i, n in enumerate(OUTS):
    if n is None:                       # bidir[9]: off
        continue
    PADS["bidir[%d].pad" % i] = (n, "out", "D")
for i, n in enumerate(INS):
    PADS["bidir[%d].pad" % (23 + i)] = (n, "in", "A")
for i in [9] + list(range(15, 23)) + list(range(27, 44)):
    PADS["bidir[%d].pad" % i] = ("IO%d" % i, "unused", None)
for i in range(7):
    PADS["dvdd_pads[%d].pad" % i] = ("DVDD", "io", None)
    PADS["dvss_pads[%d].pad" % i] = ("DVSS", "io", None)


def classify(inst, cell):
    if inst in PADS:
        return PADS[inst]
    if cell.endswith("__brk5"):
        return ("", "brk", None)
    if cell.endswith("__cor"):
        return ("", "cor", None)
    return None
