"""Extract the comparator layout records into data/ for the layout_compare slides.

Three ways the comparator was laid out (all code written by Claude):
  A  cicpy (schematic-driven placer/router; gf180 provider written here)  ADR 0006
  B  gdsfactory alone (B1 plugin transistors CMP_LP, B2 own finger rows)   ADR 0008, 0010, 0030
  C  gdsfactory row macros, placed and routed by LibreLane / OpenROAD     ADR 0030

Every figure reads only data/. Read by script, never by eye:
  runs/<target>/<stamp>/metrics.json   (RUNS below)
  layout renders (PNG of each GDS, made by the flows' own render step)  (RENDERS below)
Values that exist in no surviving metrics.json are in DOC with their source.

Writes data/records.json and data/render_*.png.
Run (host python, no packages needed):  python3 extract.py
"""
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DATA = os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)

RUNS = {
    # A: cicpy CMP (the retired 6-bit comparator, 9 devices)
    "a_drc": "runs/drc/20261106T133158Z",
    "a_lvs": "runs/lvs/20261106T133311Z",
    # B2 + C on the same circuit (comparator_d, 11 devices incl. XREFP), one layout run, one PEX run
    "bc_layout": "runs/comparator-layout/20261113T094127Z",
    "bc_pex": "runs/comparator-pex/20261113T094422Z",
    # B2 iterations
    "opt_layout": "runs/comparator-layout/20261115T010905Z",
    "opt_pex": "runs/comparator-pex/20261115T011534Z",
    "opt12_layout": "runs/comparator-layout/20261120T195710Z",
    "opt12_pex": "runs/comparator-pex/20261120T195807Z",
    "sk_layout": "runs/comparator-layout/20261217T050124Z",
    "sk_pex": "runs/comparator-pex/20261217T050211Z",
}

L = os.path.join(ROOT, "mixed_signal", "analog_layout")
RENDERS = {
    "cmp": os.path.join(L, "physical", "final_views", "render", "CMP.png"),
    "cmp_lp": os.path.join(L, "misc", "build", "render", "CMP_LP.png"),
    "comparator_d": os.path.join(L, "misc", "assets", "comparator_d.png"),
    "comparator_pnr": os.path.join(L, "misc", "assets", "comparator_pnr.png"),
    "comparator_pnrc": os.path.join(L, "misc", "assets", "comparator_pnrc.png"),
    "comparator_pnr2": os.path.join(L, "misc", "assets", "comparator_pnr2.png"),
    "comparator_pnr1": os.path.join(L, "misc", "assets", "comparator_pnr1.png"),
    "comparator_opt": os.path.join(L, "misc", "assets", "comparator_opt.png"),
    "comparator_sk": os.path.join(L, "misc", "assets", "comparator_sk.png"),
    "cmp_row_p1": os.path.join(L, "misc", "assets", "cmp_row_p1.png"),
}

# Numbers with no surviving metrics.json (run history before 2026-11-05 03:49 UTC was
# deleted, analog_layout/VERIFICATION.md). Source named for each.
DOC = {
    "cmp_size_um": [97.2, 6.1],          # analog_layout/README.md State table, ADR 0006
    "cmp_devices": 9,                    # analog_layout/spice/CMP.spice
    "cmp_lp_size_um": [60.51, 20.91],    # misc/README.md State table, ADR 0010
    "cmp_lp_area_um2": 1265,             # ADR 0010
    "cmp_lp_devices": 13,                # ADR 0010
    "cmp_lp_run": "runs/gf-comparator/20260925T041246Z (deleted with runs/ on 2026-11-05)",
    "cmp_lp_plugin_pad_violations": 54,  # ADR 0008: M1.2a x40, M1.3 x6, M1.1 x8 on the first INV_GF
    "cmp_opt_first_try": "runs/comparator-layout/20261115T001702Z",  # 8 DRC violations, layout_flow SLIDES
}


def load(rel):
    m = json.load(open(os.path.join(ROOT, rel, "metrics.json")))
    return {"run": rel, "pass": m["pass"], "checks": m["checks"],
            "reports": m.get("reports", []), "metrics": m["metrics"]}


out = {"runs": {k: load(v) for k, v in RUNS.items()}, "doc": DOC}
json.dump(out, open(os.path.join(DATA, "records.json"), "w"), indent=1)
for k, src in RENDERS.items():
    shutil.copyfile(src, os.path.join(DATA, "render_%s.png" % k))

# Short summary on stdout (also a check that every key the figures read exists)
r = out["runs"]
need = [
    ("a_drc", "cmp_drc_violations"), ("a_lvs", "cmp_lvs_match"),
    ("bc_layout", "comparator_d_area_um2"), ("bc_layout", "pnr_die_area_um2"),
    ("bc_layout", "pnrc_die_area_um2"), ("bc_layout", "pnr2_die_area_um2"),
    ("bc_layout", "pnr1_die_area_um2"), ("bc_pex", "pex_hand_tt_delay_max_ns"),
    ("bc_pex", "pex_pnr_tt_delay_max_ns"), ("bc_pex", "pex_pre_tt_delay_max_ns"),
    ("opt_layout", "comparator_opt_area_um2"), ("opt_pex", "pex_opt_tt_delay_max_ns"),
    ("opt12_layout", "comparator_opt12_area_um2"), ("opt12_pex", "pex_opt12_tt_delay_max_ns"),
    ("sk_layout", "comparator_sk_area_um2"), ("sk_pex", "pex_sk_tt_delay_max_ns"),
]
for run, key in need:
    print("%-13s %-32s %s" % (run, key, r[run]["metrics"][key]))
for k, v in r.items():
    print("%-13s pass=%s  %d checks  %s" % (k, v["pass"], len(v["checks"]), v["run"]))
