"""intent.py -- the design currents of comparator: the ONE source for every
current written on its drawings (comparator.sch, tb_*.sch).

comparator = the PMOS 5T OTA of ../comparator_bkp/comparator_12dev's sized core (record f003) + three
plain skewed inverters (size.py). The OTA's currents are that record's [M]
(../comparator_bkp/comparator_12dev/data/sizing.json: I_B 1.93077 uA into one tail finger -> tail
19.73 uA, each pair / load branch 9.86 uA), copied here as numbers:

- at I_B = 1.93 uA: tail 20 uA, each branch 9.9 uA;
- in Analog_top bias_gen feeds 3.25 uA (1.683 x I_B, ADR 0017): tail 33,
  each branch 16.5 uA.

The inverters were not sized for a current; their crowbar while the cell
tracks (plate = VREF: inp = inn, outa parked at the OTA's balance level, which
is INV1's trip by design) is drawn as ngspice gives it on the drawing
(intent_op.py, typical, 27 C, data/intent_op.json), marked * (only while
tracking; ~0 once dout has settled). TOL is only a sanity bound that catches a
marker no longer describing the circuit.
"""

I_B_UA = 1.93077                 # [M] ../comparator_bkp/comparator_12dev/data/sizing.json i_f: the benches' ideal bias
MACRO_I_B_UA = 3.25              # [C] bias_gen's comparator output (spec s.4, ADR 0017)
K_MACRO = MACRO_I_B_UA / I_B_UA  # 1.683
TOL = 0.20                       # sanity bound |ngspice / design - 1| (intent_op.py)

I_TAIL_UA = 19.7298              # [M] f003 i_tail
I_BRANCH_UA = I_TAIL_UA / 2.0


def _r2(x):
    """two significant figures, as drawn"""
    return float("%.2g" % x)


SIZED = ("xtail", "xinp", "xinn", "xloadd", "xloadm")
INTENT_UA = {"xtail": _r2(I_TAIL_UA), **{d: _r2(I_BRANCH_UA) for d in SIZED[1:]}}
MACRO_UA = {"xtail": _r2(I_TAIL_UA * K_MACRO), **{d: _r2(I_TAIL_UA * K_MACRO) / 2 for d in SIZED[1:]}}

# ngspice on the drawing at inp = inn = VDD/2 (intent_op.py, data/intent_op.json),
# two significant figures: the inverters' crowbar while tracking
# (runs/comp-swap-schematic/20261121T193247Z: at I_B INV1 23.09, INV2 30.50, INV3 0.002 uA;
# at 3.25 uA INV1 23.17, INV2 0.000, INV3 0.000 uA -- at exact balance the chain parks near
# INV1's trip, so which later stage also conducts depends on the bias)
INV_IB_UA = {"xinv1n": 23.0, "xinv2p": 31.0, "xinv3n": 0.0}    # at I_B 1.93 uA
INV_MACRO_UA = {"xinv1n": 23.0, "xinv2p": 0.0, "xinv3n": 0.0}  # at 3.25 uA
INTENT_UA.update(INV_IB_UA)
MACRO_UA.update(INV_MACRO_UA)
TRACKING_ONLY = ("xinv1n", "xinv2p", "xinv3n")
CONVERTING_UA = MACRO_I_B_UA + MACRO_UA["xtail"]   # diode + tail: the static current while converting

# where comparator_sch.py writes each device's marker; a device with no marker is drawn without one
MARKER_XY = {"xtail": (235, -850), "xinp": (130, -630), "xinn": (625, -722),
             "xloadd": (150, -452), "xloadm": (600, -452),
             "xinv1n": (880, -470), "xinv2p": (1100, -760), "xinv3n": (1320, -470)}
HEADINGS = ("PMOS 5T OTA", "INV1 strong N", "INV2 strong P", "INV3 strong N")
NOTES = ("(plate VBOT)", "(VREF, VDD/2)")
NC_PORTS = ("clk", "nbias")
TITLE_XY = (160, -1000)
LAYOUT_XY = (160, -950)


def ua(v):
    """33 -> '33 uA', 16.5 -> '16.5 uA'."""
    return "%g uA" % v


def marker(dev):
    """The text next to a device (the macro allocation; * = during tracking)."""
    return ua(MACRO_UA[dev]) + ("*" if dev in TRACKING_ONLY else "")


def drawn(dev):
    """A marker is drawn for every device with a design current above 0.1 uA."""
    return dev in MARKER_XY and MACRO_UA[dev] > 0.1
