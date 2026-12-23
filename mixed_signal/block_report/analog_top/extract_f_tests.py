#!/usr/bin/env python3
"""extract_f_tests.py -- data of the slides f05..f08 (the input tests of the reference, runs of 2026-12-18..21).

    python extract_f_tests.py        (host venv; reads other folders, writes ./data/f_tests.json, f_tests_wave.npz)

Sources:
  - runs/analog-top-pex-stim/<RUN>/metrics.json: the record of the input-variant runs
    (mixed_signal/Analog_top/pex/run_stim.sh, stim_summary.py): every number on the slides.
  - mixed_signal/Analog_top/pex/data/<tag>/ss_85_3.0/func_measures.txt and
    .../pex/work/<tag>/ss_85_3.0/fetched/wave_dec.csv.gz: the reference and input waveforms of five of
    those runs around the four samples (drawn only; checked against the row count of the run's manifest).
  - data/f_pvt45.json (extract_f.py): the schematic's plate-error spread at the nine slow cases.
"""
import gzip
import json
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get("RECORDS", os.path.join(HERE, "..", "..", "..")))      # the tree that holds runs/ and work/
PEX = os.path.join(ROOT, "mixed_signal", "Analog_top", "pex")
DATA = os.path.join(HERE, "data")
RUN = "analog-top-pex-stim/20261221T070058Z"

m = json.load(open(os.path.join(ROOT, "runs", RUN, "metrics.json")))
num = {}
for k, v in m["metrics"].items():
    try:
        num[k] = float(v)
    except (TypeError, ValueError):
        pass
out = {"run": RUN, "pass": m.get("pass"), "m": num, "checks": m.get("checks", []), "reports": m.get("reports", [])}
out["counts"] = [sum(c.startswith("PASS") for c in out["checks"]), sum(c.startswith("FAIL") for c in out["checks"])]

pv = json.load(open(os.path.join(DATA, "f_pvt45.json")))["cells"]
out["sch_ss"] = {"%d_%.1f" % (r["temp"], r["vdd"]): r["spread"] for r in pv if r["corner"] == "ss"}
assert len(out["sch_ss"]) == 9


def kv(path):
    d = {}
    for line in open(path):
        p = line.split()
        if len(p) == 3 and p[1] == "=":
            try:
                d[p[0]] = float(p[2])
            except ValueError:
                pass
    return d


WAVES = {"base": "analog_top_pex_corners", "eq": "analog_top_pex__equal_160.5", "up": "analog_top_pex__step_16.5_240.5",
         "s0": "analog_top_pex__sine_0", "s90": "analog_top_pex__sine_90"}
waves = {}
for key, tag in WAVES.items():
    d = os.path.join(PEX, "data", tag, "ss_85_3.0")
    F = kv(os.path.join(d, "func_measures.txt"))
    rows = [ln.split("=")[1].strip() for ln in open(os.path.join(d, "mars_manifest.txt")) if ln.startswith("rows_kept")][-1]
    with gzip.open(os.path.join(PEX, "work", tag, "ss_85_3.0", "fetched", "wave_dec.csv.gz"), "rt") as g:
        head = g.readline().split()
        arr = np.loadtxt(g)
    assert arr.shape[0] == int(rows), (key, arr.shape, rows)
    col = {re.sub(r"^v\((xdut\.)?|\)$", "", h.lower()): i for i, h in enumerate(head)}
    t, ts0 = arr[:, 0], F["p_ts0"]
    w = (t >= ts0 - 70e-9) & (t <= ts0 + 380e-9)
    waves[key + "_t"] = ((t[w] - ts0) * 1e9).astype(np.float32)
    waves[key + "_vref"] = ((arr[w, col["vref"]] - F["vref_bot0"]) * 1e3).astype(np.float32)
    waves[key + "_vin"] = arr[w, col["vin"]].astype(np.float32)
    out.setdefault("wave", {})[key] = {"tag": tag, "rows": int(arr.shape[0]), "lsb_mv": F["p_lsb"] * 1e3,
                                       "swing_max_mv": float(waves[key + "_vref"][waves[key + "_t"] > 5].max()),
                                       "swing_min_mv": float(waves[key + "_vref"][waves[key + "_t"] > -60].min())}
json.dump(out, open(os.path.join(DATA, "f_tests.json"), "w"), indent=1)
np.savez_compressed(os.path.join(DATA, "f_tests_wave.npz"), **waves)
print("wrote f_tests.json (%d numbers, %d PASS / %d FAIL lines), f_tests_wave.npz" % (len(num), out["counts"][0], out["counts"][1]))
