"""claims_f -- the numbers on the open-item slides of the digital part and the chip (f01..f05), read again from the RTL,
the chip wiring, the specification and the chip build's record.

    python3 claims_f.py [--list]

CHIP_RUN = chip build record that data/chip.json must equal (default below); RECORDS = tree with runs/;
SRC = tree with digital/, chip_integration/, mixed_signal/; docs/; the 0.8 draft of the specification (259, 60 us)
is read from RECORDS. The finished text must be on the slide; exit 1 on any mismatch."""
import glob
import json
import os
import re
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
os.chdir(HERE)
sys.path.insert(0, HERE)


def tree(probe, env, default):
    if os.environ.get(env):
        return os.environ[env]
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.exists(os.path.join(d, probe)):
            return d
        d = os.path.dirname(d)
    return default


CHIP_RUN = os.environ.get("CHIP_RUN", "chip-integration/20261223T024239Z")
REC = tree("runs/" + CHIP_RUN, "RECORDS", "/root/github/asic_rd")
SRC = tree("chip_integration/src/chip_core.sv", "SRC", "/root/github/asic_rd-final")


def rd(p):
    # SPEC08: the 0.8 draft, not yet on main; it lives in the records' tree only
    return open(os.path.join(REC, SPEC) if p == SPEC08 else os.path.join(SRC, p), encoding="utf-8").read()


def num(p, pat):
    return int(re.search(pat, rd(p)).group(1))


CTL = "digital/parallel_wilkinson_controller/parallel_wilkinson_controller.v"
CORE = "chip_integration/src/chip_core.sv"
INC, PINS, SPEC = "mixed_signal/Analog_top/tb_params.inc", "mixed_signal/Analog_top/PIN_LIST.md", "docs/PROTOTYPE_SPECIFICATION.md"
SPEC08 = SPEC + " (0.8 draft)"
AWK = "chip_integration/scripts/check-chip.awk"
R = json.load(open(os.path.join(REC, "runs", CHIP_RUN, "metrics.json")))
M, CHIP = R["metrics"], json.load(open("data/chip.json"))
cells, wait, width = (num(CTL, r"parameter %s = (\d+)" % k) for k in ("CELLS", "TR_CYCLES", "WIDTH"))
core, spec = rd(CORE), rd(SPEC)
npass, ntot = sum(c.startswith("PASS") for c in R["checks"]), len(R["checks"])

CLAIMS_F = [
    ("f01", "Sample | low | high | {:d} periods", [cells], CTL),
    ("f01", "Wait | low | high | {:d} periods", [wait], CTL),
    ("f01", "all {:d} codes stored, or counter at {:d}", (cells, 2 ** width - 1), CTL),
    ("f01", "It drops once, {:d} periods after acquire falls", [cells + wait], CTL),
    ("f01", "or {:d} periods after it dropped", [2 ** width], CTL),
    ("f01", "Ramp select | pad IO{:d}", [num(CORE, r"ramp_sel\s*= bidir_in\[(\d+)\]")], CORE),
    ("f01", "pads IO{1:d}, IO{0:d}", [int(x) for x in re.search(r"amon_sel\s*= bidir_in\[(\d+):(\d+)\]", core).groups()], CORE),
    ("f01", "Comparator enable | pad IO{:d}", [num(CORE, r"cmp_sa_en\s*= bidir_in\[(\d+)\]")], CORE),
    ("f03", "the boxes' pins: {:d} errors", [M["design__lvs_error__count"]], CHIP_RUN),
    ("f03", "one of the {:d} conditions", [ntot], CHIP_RUN),
    ("f03", "{:+.2f} ns (setup) and {:+.3f} ns (hold)", (M["timing__setup__ws"], M["timing__hold__ws"]), CHIP_RUN),
    ("f03", "the {:d} load, {:d} slew and {:d} fan-out", [M["design__max_%s_violation__count" % k] for k in ("cap", "slew", "fanout")], CHIP_RUN),
    ("f03", "passes {:d} of its {:d} conditions", (npass, ntot), CHIP_RUN),
    ("f03", "steady about {} ns before the next", re.search(r"setup ~([\d.]+) ns", rd(PINS)).groups(), PINS),
    ("f03", "there are {:d} ns", [num(INC, r"(?m)^\.param TCOUNT=(\d+)n")], INC),
    ("f04", "resets the ramp {:d} periods after its release", [2 ** width], CTL),
    ("f04", "analog test bench uses {:d}, the design value", [2 ** width + num(INC, r"TOVR='(\d+)\*TCOUNT'")], INC),
    ("f04", "uses {:d}, the design value (specification 0.8 draft, not yet on main)", [num(SPEC08, r"ramp\s+shall\s+end\s+at\s+count\s+(\d+)")], SPEC08),
    ("f04", "deadline {} and", re.search(r"purchase\s+deadline\s+(\d{4}-\d\d-\d\d)", spec).groups(), SPEC),
    ("f04", "clean-layout date {} have", re.search(r"clean GDS by (\d{4}-\d\d-\d\d)", spec).groups(), SPEC),
    ("f05", "Wait {:d} µs after power-up", [num(SPEC08, r"no earlier than (\d+) us after power-up")], SPEC08),
    ("f05", "259 and {:d} µs: design values", [num(INC, r"settled: (\d+) us")], INC),
    ("f05", "ramp end {1:d} → {0:d}", (2 ** width, num(SPEC08, r"ramp\s+shall\s+end\s+at\s+count\s+(\d+)")), CTL + ", " + SPEC08),
]
DATA_F = [
    ("chip.json", "equals the chip build's record " + CHIP_RUN,
     CHIP["setup_ws_ns"] == round(M["timing__setup__ws"], 4) and CHIP["hold_ws_ns"] == round(M["timing__hold__ws"], 4)
     and [CHIP["max_cap"], CHIP["max_slew"], CHIP["max_fanout"], CHIP["lvs_errors"]] == [M["design__max_cap_violation__count"], M["design__max_slew_violation__count"], M["design__max_fanout_violation__count"], M["design__lvs_error__count"]]
     and [CHIP["gates_pass"], CHIP["gates_total"]] == [npass, ntot]),
    ("chip_core.sv", "no pull on the input pads (test mode, external compare, start, shift enable)", "assign input_pd = '0;" in core and "assign input_pu = '0;" in core),
    ("chip_core.sv", "no pull on the four select pads", "{N_IN{1'b0}}," in re.search(r"assign bidir_pd[^;]*;", core).group(0) and "assign bidir_pu  = '0;" in core),
    ("check-chip.awk", "the layout-against-circuit result and setup are reported, not judged", 'report("design__lvs_error__count"' in rd(AWK) and 'report("timing__setup_vio__count"' in rd(AWK)),
]


def slide_texts():
    import matplotlib
    matplotlib.use("Agg")
    import dk
    out = {}

    def grab_fig(fig, key, name, links=()):
        t = [x.get_text() for x in fig.texts]
        for ax in fig.axes:
            t += [x.get_text() for x in ax.texts]
        out[key] = " | ".join(re.sub(r"\s+", " ", x).strip() for x in t if x.strip())
        dk.K.plt.close(fig)
    dk.save = grab_fig
    for f in sorted(glob.glob("fig_f*.py")):
        runpy.run_path(f)
    return out


def main():
    txt, bad = slide_texts(), 0
    for slide, tpl, vals, rec in CLAIMS_F:
        want = tpl.format(*vals)
        ok = want in txt[slide]
        bad += not ok
        if not ok or "--list" in sys.argv:
            print("%s: %s: %s  [%s]" % ("PASS" if ok else "FAIL", slide, want, rec))
    for f, what, ok in DATA_F:
        bad += not ok
        if not ok or "--list" in sys.argv:
            print("%s: %s: %s" % ("PASS" if ok else "FAIL", f, what))
    n = len(CLAIMS_F) + len(DATA_F)
    print("%s: claims_f: %d of %d, record %s, sources in %s" % ("FAIL" if bad else "PASS", n - bad, n, CHIP_RUN, SRC))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
