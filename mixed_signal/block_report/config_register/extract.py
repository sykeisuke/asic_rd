"""Extract the configuration-register record into compact files under data/.

Read by script only (the run of 2026-12-21 local, made with the EARLIER digital block: ports
compare_high / acquire / ramp_connect / ramp_reset, Gray capture):

  runs/config-register/<RUN>/metrics.json                     verdict lines, synthesis counts
  mixed_signal/config_register/work/tb_adc_cfg.vcd            bench waveform of <RUN>
  mixed_signal/config_register/work/windows.txt               time window of each test
The run and the block's work folder are local; without them keep data/ as it is.
Writes data/record.json (verdict lines, numbers, chip facts) and data/wave.json (waveforms per test).

Run (host venv):  python extract.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLOCK = os.path.join(ROOT, "mixed_signal", "config_register")
DATA = os.path.join(HERE, "data")
RUN = "20261222T010749Z"
os.makedirs(DATA, exist_ok=True)

sys.path.insert(0, BLOCK)
import plot_waves as P  # noqa: E402  (the block's own VCD reader)

m = json.load(open(os.path.join(ROOT, "runs", "config-register", RUN, "metrics.json")))
checks = m["checks"]
joined = "\n".join(checks)


def num(pattern):
    return int(re.search(pattern, joined).group(1))


# chip facts, each with the file it is read from (not parsed: copied, see SLIDES.md sources)
chip = {
    "glue": "chip_integration/src/chip_core.sv",
    "macro_pins": 19,
    "macro_stub_pins": 7,
    "macro_size_um": [260, 198],
    "pads_in_used": 4,           # input[0..3]: start, shift_en, test_mode, ext_compare
    "pads_out": 14,              # bidir[0..8], [10..14]
    "pads_select_stub": 4,       # bidir[23..26]
    "pads_idle": 26,             # bidir[9], [15..22], [27..43]
    "connect_cycles_today": 10,  # acq fall to ramp release: 1 + 3 + TR_CYCLES 6
    "connect_cycles_needed": 10,  # spec 5.4, ADR 0027
    "flops_today": 108,          # digital/asic_digital_top/physical/final_views/metrics.csv
    "util_today_pct": 37.0,      # same file
    "flops_bench": 152,          # the earlier digital block, the one the register was built on
}

record = {
    "run": "runs/config-register/" + RUN,
    "pass": m["pass"],
    "n_checks": len(checks),
    "n_pass": sum(c.startswith("PASS:") for c in checks),
    "checks": checks,
    "synth_cells": m["metrics"]["synth_cells"],
    "synth_flops": m["metrics"]["synth_flops"],
    "equal_clocks": num(r"over (\d+) clocks"),
    "chain_patterns": num(r"(\d+) patterns"),
    "dmon_samples": num(r"\((\d+) samples"),
    "status_example": re.search(r"status word (0x[0-9a-f]+)", joined).group(1),
    "default_word": "0x0000_0000_00FF_CA00",
    "chip": chip,
}
json.dump(record, open(os.path.join(DATA, "record.json"), "w"), indent=1)

sig, _ = P.read_vcd(P.VCD)
win = P.read_windows(P.WINDOWS)

PLAIN = ["cfg_en", "cfg_sck", "cfg_sdi", "cfg_load", "cfg_cap", "cfg_sdo", "cfg_active",
         "f_connect", "f_cmp_src", "f_cnt_stop", "f_ser_pat", "start", "acquire",
         "ramp_connect", "ramp_reset", "ext_compare", "count", "code0", "code1", "code2",
         "code3", "conversion_done", "conversion_busy", "conversion_timeout", "data_ready",
         "shift_en", "serial_data", "frame"]
BITS = ["q[%d]" % i for i in range(4)] + ["compare_high[%d]" % i for i in range(4)]
KEEP = ["cfg_write", "default", "connect_2", "connect_20", "cmp_src_all", "cmp_src_walk",
        "cnt_stop", "ser_pat", "cfg_en_off", "no_ramp", "no_ramp_pad", "dead_cell", "dead_cell_pad"]

out = {}
for w in KEEP:
    t0, t1 = win[w]
    d = {"len": t1 - t0, "sig": {}}
    for name in PLAIN + BITS:
        width, ev = P.events(sig, name)
        seg = P.clip(ev, t0, t1)
        d["sig"][name] = {"w": width, "ev": [[round(a - t0, 3), v] for a, _, v in seg]}
    out[w] = d
json.dump(out, open(os.path.join(DATA, "wave.json"), "w"))
print("wrote data/record.json, data/wave.json (%d windows)" % len(out))
for w in KEEP:
    s = out[w]["sig"]
    print(w, "len_us=%.1f" % (out[w]["len"] / 1e3),
          " ".join("%s:%s" % (k, [(round(t / 1e3, 2), v) for t, v in s[k]["ev"]][:6])
                   for k in ("start", "acquire", "ramp_reset", "ext_compare", "data_ready", "f_connect",
                             "f_cmp_src", "f_cnt_stop", "cfg_en")))
