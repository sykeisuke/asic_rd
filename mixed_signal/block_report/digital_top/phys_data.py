"""phys_data.py -- data/phys.json from digital/asic_digital_top/physical/final_views/metrics.csv, and the chip numbers.

    python phys_data.py                               the digital block
    python phys_data.py <chip metrics.json> <text>    also data/chip.json: every chip number of the deck, in this one place
                                                      (<text>: where the run is recorded, e.g. runs/chip-integration/<stamp>)
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = "digital/asic_digital_top/physical/final_views/metrics.csv"
CORNERS = ["%s_%s" % (m, c) for c in ("ss_125C_3v00", "tt_025C_3v30", "ff_n40C_3v60") for m in ("min", "nom", "max")]
m = {r[0]: r[1] for r in csv.reader(open(os.path.join(ROOT, SRC))) if len(r) > 1}
f = lambda k: float(m[k])  # noqa: E731
cl = lambda k: int(m["design__instance__count__class:" + k])  # noqa: E731
b = [float(x) for x in m["design__die__bbox"].split()]
phys = {
    "source": SRC, "die_um": [b[2], b[3]], "util_pct": 100 * f("design__instance__utilization"),
    "stdcells": int(m["design__instance__count__stdcell"]), "instances": int(m["design__instance__count"]),
    "flops": cl("sequential_cell"), "tie": cl("tie_cell"), "logic": cl("multi_input_combinational_cell") + cl("inverter") + cl("buffer"),
    "clock": cl("clock_buffer") + cl("clock_inverter"), "timing_buf": cl("timing_repair_buffer"), "tap": cl("tap_cell"), "fill": cl("fill_cell"),
    "setup_ns": f("timing__setup__ws"), "hold_ns": f("timing__hold__ws"), "power_mw": 1e3 * f("power__total"),
    "wire_mm": f("route__wirelength") / 1e3, "vias": int(m["route__vias"]),
    "corners": CORNERS, "setup": [f("timing__setup__ws__corner:" + c) for c in CORNERS], "hold": [f("timing__hold__ws__corner:" + c) for c in CORNERS],
    "zero": {k: int(float(m[k])) for k in ["timing__setup_vio__count", "timing__hold_vio__count", "route__drc_errors", "klayout__drc_error__count",
             "magic__drc_error__count", "design__lvs_error__count", "antenna__violating__nets", "design__disconnected_pin__count",
             "design__max_slew_violation__count", "design__max_cap_violation__count", "design__max_fanout_violation__count", "design__xor_difference__count"]},
}
assert not any(phys["zero"].values()), phys["zero"]
assert phys["stdcells"] == phys["flops"] + phys["tie"] + phys["logic"] + phys["clock"] + phys["timing_buf"] + phys["tap"]
json.dump(phys, open(os.path.join(HERE, "data", "phys.json"), "w"), indent=1)
print("data/phys.json", {k: phys[k] for k in ("flops", "tie", "logic", "clock", "timing_buf", "tap", "fill")})
CHIP = os.path.join(HERE, "data", "chip.json")
if len(sys.argv) == 3:
    rec = json.load(open(sys.argv[1]))
    c = dict(rec)
    c = c.get("metrics", c) if "timing__setup__ws" not in c else c
    keys = ["timing__setup__ws", "timing__hold__ws", "timing__setup_vio__count", "timing__hold_vio__count", "route__drc_errors",
            "klayout__drc_error__count", "klayout__antenna_error__count", "klayout__density_error__count", "design__xor_difference__count",
            "design__lvs_error__count", "design__critical_disconnected_pin__count", "design__max_cap_violation__count",
            "design__max_slew_violation__count", "design__max_fanout_violation__count"]
    out = {"status": "done", "record": sys.argv[2], "missing": [k for k in keys if k not in c]}
    out.update({k: float(c[k]) for k in keys if k in c})
    out["setup"] = [float(c["timing__setup__ws__corner:" + x]) for x in CORNERS if "timing__setup__ws__corner:" + x in c]
    out["hold"] = [float(c["timing__hold__ws__corner:" + x]) for x in CORNERS if "timing__hold__ws__corner:" + x in c]
    out.update(setup_ws_ns=round(out["timing__setup__ws"], 4), hold_ws_ns=round(out["timing__hold__ws"], 4),
               max_cap=int(out["design__max_cap_violation__count"]), max_slew=int(out["design__max_slew_violation__count"]),
               max_fanout=int(out["design__max_fanout_violation__count"]), lvs_errors=int(out["design__lvs_error__count"]))
    if rec.get("checks"):                    # the PASS / FAIL lines of the record
        out.update(gates_pass=sum(x.startswith("PASS") for x in rec["checks"]), gates_total=len(rec["checks"]))
    json.dump(out, open(CHIP, "w"), indent=1)
    print("data/chip.json from", sys.argv[1], "missing:", out["missing"])
elif not os.path.exists(CHIP):
    json.dump({"status": "pending", "record": None}, open(CHIP, "w"), indent=1)
    print("data/chip.json: pending (no chip record yet)")
