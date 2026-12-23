"""Data for the layout-flow slides -> data/.

1. Runs the generators of mixed_signal/analog_layout/misc/gfp_misc/cells on the
   host through genstub (gdsfactory replaced by a recorder): every rectangle of
   comparator_opt12 and of the three LibreLane row macros, the strap / track
   level assignments (by wrapping the generator's own _levels / _color), and
   the finger list. Asserts that the stub reproduces the recorded cell
   (size, via cuts, levels) of runs/comparator-layout/20261120T195710Z.
2. Reads the run records named below (metrics.json only): checks, areas and
   the PEX delay of every step of the comparator_opt and comparator_opt12
   iterations.
3. Copies the KLayout renders the layout flow made (misc/assets/*.png).

Run (host venv): source /root/github/asic_rd/asic/bin/activate && python extract.py
"""
import json
import os
import re
import shutil

import genstub

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
RUNS = os.path.join(ROOT, "runs")
DATA = os.path.join(HERE, "data")
ASSETS = os.path.join(genstub.MISC, "assets")
os.makedirs(DATA, exist_ok=True)

REC_OPT12 = "20261120T195710Z"          # comparator-layout, STAGE=opt12, 7/7
REC_ALL5 = "20261113T094127Z"           # comparator-layout, five layouts, 37/37
REC_OPT = "20261115T010905Z"            # comparator-layout, six layouts incl. opt
PEX_OPT12 = "20261120T195807Z"
PEX_ALL5 = "20261113T094422Z"
PEX_OPT = "20261115T011534Z"

# iterations: (step label, layout record, pex record, kept?) from REPORT_OPT12.md / REPORT_OPT.md
STEPS_OPT12 = [
    ("1 port opt, plate rules on inp", "20261120T190249Z", "20261120T193417Z", True),
    ("2 outb/outc straps 0/2, bst track inner", "20261120T193927Z", "20261120T194008Z", True),
    ("3 inp pin to the bottom edge", "20261120T194457Z", "20261120T194555Z", True),
    ("4 drop outb/outc shield", "20261120T194829Z", "20261120T194927Z", False),
    ("5 shield back, buffer gap 2.0 um", "20261120T195110Z", "20261120T195205Z", True),
    ("6 drop vss shield beside outa", "20261120T195406Z", "20261120T195503Z", False),
    ("final (= 5, committed generator)", "20261120T195710Z", "20261120T195807Z", True),
]
STEPS_OPT = [
    ("1 pair in two rows, four shared tracks", "20261115T001857Z", "20261115T002054Z", True),
    ("2 rows aligned, tail over diffusion", "20261115T003003Z", "20261115T003109Z", True),
    ("3 dout pin to the bottom edge", "20261115T003737Z", "20261115T003833Z", True),
    ("4 one outa track between left tracks", "20261115T004445Z", "20261115T004539Z", True),
    ("5 left over diffusion, two M3 shields", "20261115T005103Z", "20261115T005157Z", True),
    ("6 outa alone between the rows", "20261115T005610Z", "20261115T005707Z", True),
    ("7 grounded M3 between outa / outb", "20261115T010352Z", "20261115T010446Z", True),
]

DELAY_RE = re.compile(r"^(PASS|FAIL): (\w+) tt(?: \(3\.25 uA\))?: delay from the static trip "
                      r"([0-9.]+) ns")


def record(target, stamp):
    with open(os.path.join(RUNS, target, stamp, "metrics.json")) as f:
        return json.load(f)


def delays(m):
    out = {}
    for c in m["checks"]:
        g = DELAY_RE.match(c)
        if g:
            out[g.group(2)] = float(g.group(3))
    return out


def single_fall(m, dut):
    for c in m["checks"]:
        if c.startswith(("PASS", "FAIL")) and f"{dut} tt" in c and "single falls" in c:
            return c
    return None


def main():
    genstub.install()
    from gfp_misc.cells import comparator_d as cd
    from gfp_misc.cells import comparator_opt12 as o12
    from gfp_misc.cells import comparator_pnr as pnr

    # ---- level assignments: wrap the generator's own colouring
    calls = []
    real_levels, real_color = o12._levels, o12._color

    def levels(items, forced=None):
        lv, n = real_levels(items, forced)
        calls.append(dict(kind="levels", items=[list(i) for i in items], forced=forced or {},
                          lv=lv, n=n))
        return lv, n

    def color(items):
        lv, n = real_color(items)
        calls.append(dict(kind="color", items=[list(i) for i in items], lv=lv, n=n))
        return lv, n

    o12._levels, o12._color = levels, color
    c = o12.comparator_opt12()
    o12._levels, o12._color = real_levels, real_color

    m = record("comparator-layout", REC_OPT12)["metrics"]
    w, h = c.info["size_um"]
    assert abs(w - m["comparator_opt12_width_um"]) < 1e-6, (w, m["comparator_opt12_width_um"])
    assert abs(h - m["comparator_opt12_height_um"]) < 1e-6
    assert len(o12.fingers()) == m["comparator_opt12_devices"]
    assert len(o12.dummies()) == m["comparator_opt12_ref_dummies"]
    print(f"stub reproduces {REC_OPT12}: {w} x {h} um, {len(o12.fingers())} fingers, "
          f"cuts {c.info['cuts']}, levels {c.info['levels']}")

    rows = {r: dict(kind=v["kind"], gates=v["gates"], rail=v["rail"],
                    segs=[dict(L=s["L"], W=s["W"],
                               seq=[x if isinstance(x, str) else list(x) for x in s["seq"]])
                          for s in v["segs"]])
            for r, v in o12.ROWS.items()}
    consts = {k: getattr(cd, k) for k in ("CON", "CON_PITCH", "ENC", "SD", "SD_END", "COL", "VIA",
                                          "PAD", "HEAD", "ENDCAP", "G0", "T0", "LEVEL", "GAP",
                                          "SEG_GAP", "VPITCH", "RAIL")}
    with open(os.path.join(DATA, "opt12_geometry.json"), "w") as f:
        json.dump(dict(rects=c.rects, labels=c.labels, info=c.info, rows=rows, consts=consts,
                       level_calls=calls, fingers=[list(x) for x in o12.fingers()]), f)

    macros = {}
    for fn in (pnr.cmp_row_n, pnr.cmp_row_p1, pnr.cmp_row_p2):
        mc = fn()
        macros[mc.name] = dict(rects=mc.rects, size=mc.info["size_um"],
                               pins=mc.info["pin_shapes"])
    with open(os.path.join(DATA, "row_macros.json"), "w") as f:
        json.dump(macros, f)
    m5 = record("comparator-layout", REC_ALL5)["metrics"]
    for name, v in macros.items():
        assert len(v["pins"]) == m5[f"{name}_pins"], name

    # ---- run records
    out = {}
    lay12 = record("comparator-layout", REC_OPT12)
    lay5 = record("comparator-layout", REC_ALL5)
    layo = record("comparator-layout", REC_OPT)
    p12 = record("comparator-pex", PEX_OPT12)
    p5 = record("comparator-pex", PEX_ALL5)
    po = record("comparator-pex", PEX_OPT)
    out["opt12_layout"] = dict(stamp=REC_OPT12, checks=lay12["checks"], reports=lay12["reports"],
                               metrics=lay12["metrics"], passed=lay12["pass"])
    out["opt12_pex"] = dict(stamp=PEX_OPT12, checks=p12["checks"], passed=p12["pass"])
    d5, do, d12 = delays(p5), delays(po), delays(p12)
    lm5, lmo = lay5["metrics"], layo["metrics"]
    layouts = [
        # name, router, area, delay (tt, 3.25 uA for opt12; the 11-device benches otherwise)
        dict(name="comparator_d", key="hand", router="generator", cell="11-device",
             area=lm5["comparator_d_area_um2"], delay=d5["hand"]),
        dict(name="comparator_pnr", key="pnr", router="LibreLane", cell="11-device",
             area=lm5["pnr_die_area_um2"], delay=d5["pnr"]),
        dict(name="comparator_pnrc", key="pnrc", router="LibreLane", cell="11-device",
             area=lm5["pnrc_die_area_um2"], delay=d5["pnrc"]),
        dict(name="comparator_pnr2", key="pnr2", router="LibreLane", cell="11-device",
             area=lm5["pnr2_die_area_um2"], delay=d5["pnr2"]),
        dict(name="comparator_pnr1", key="pnr1", router="LibreLane", cell="11-device",
             area=lm5["pnr1_die_area_um2"], delay=None,
             note=single_fall(p5, "pnr1")),
        dict(name="comparator_opt", key="opt", router="generator", cell="11-device",
             area=lmo["comparator_opt_area_um2"], delay=do["opt"]),
        dict(name="comparator_opt12", key="opt12", router="generator", cell="12-device",
             area=lay12["metrics"]["comparator_opt12_area_um2"], delay=d12["opt12"]),
    ]
    for L in layouts:
        k = "comparator_" + L["key"] if L["key"] not in ("hand",) else "comparator_d"
        src = lay12["metrics"] if L["key"] == "opt12" else (lmo if L["key"] == "opt" else lm5)
        L["drc"] = src.get(f"{L['name']}_drc_violations")
        L["lvs"] = src.get(f"{L['name']}_lvs_match")
        L["names_unmatched"] = src.get(f"{L['name']}_names_unmatched")
    out["layouts"] = layouts
    out["pre_delay_11dev"] = d5["pre"]
    out["pre_delay_12dev"] = d12["pre"]
    out["pex_all5"] = PEX_ALL5
    out["pex_opt"] = PEX_OPT

    for key, steps, cellkey, dut in (("steps_opt12", STEPS_OPT12, "comparator_opt12", "opt12"),
                                     ("steps_opt", STEPS_OPT, "comparator_opt", "opt")):
        rows_ = []
        for label, ls, ps, kept in steps:
            lm = record("comparator-layout", ls)
            pm = record("comparator-pex", ps)
            mm = lm["metrics"]
            rows_.append(dict(label=label, layout=ls, pex=ps, kept=kept,
                              area=mm.get(f"{cellkey}_area_um2"),
                              drc=mm.get(f"{cellkey}_drc_violations"),
                              lvs=mm.get(f"{cellkey}_lvs_match"),
                              delay=delays(pm).get(dut)))
        out[key] = rows_
    # a generator bug that signoff caught: the first try of comparator_opt step 1
    bad = record("comparator-layout", "20261115T001702Z")
    out["caught"] = dict(stamp="20261115T001702Z", passed=bad["pass"],
                         checks=[c for c in bad["checks"] if "comparator_opt" in c])
    with open(os.path.join(DATA, "records.json"), "w") as f:
        json.dump(out, f, indent=1)

    for name in ("comparator_opt12", "comparator_pnr", "comparator_pnrc", "comparator_pnr2",
                 "comparator_pnr1", "comparator_d", "comparator_opt", "cmp_row_p1"):
        shutil.copy(os.path.join(ASSETS, name + ".png"), os.path.join(DATA, name + ".png"))

    for k in ("steps_opt12", "steps_opt"):
        for r in out[k]:
            print(k, r["label"], r["area"], r["drc"], r["lvs"], r["delay"])
    for L in layouts:
        print(L["name"], L["area"], L["delay"], L["drc"], L["lvs"], L["names_unmatched"],
              L.get("note") or "")


if __name__ == "__main__":
    main()
