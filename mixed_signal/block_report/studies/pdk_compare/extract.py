"""extract.py -- old PDK (open_pdks f6eeac7d) vs new PDK (792ef670, ADR 0028), every block.

Reads only run records and small data files (never raw / log / work):
  * /root/pdk_diff_792ef670/compare.json   paired runs of 2026-11-05 (paired.sh): old side in the
    tree copy /root/asic_rd_pdk792 on the image's f6eeac7d, new side in the main tree on 792ef670
  * runs/<target>/<stamp>/metrics.json of both trees
  * the PDK model files (fox_sub lines only) and the blocks' netlists (poly-resistor instances)
  * per-PVT-cell data files of the blocks whose netlists hold poly resistors, in both trees
  * data/coxtest.txt (cox/run_cox.sh) and, once run, the old-PDK ic-source record
Writes data/*.csv / *.json for the figures. Run in WSL:
  source /root/github/asic_rd/asic/bin/activate && python extract.py
"""
import csv
import glob
import hashlib
import json
import math
import os
import re
import subprocess
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OLD = "/root/asic_rd_pdk792"
NEW = "/root/github/asic_rd"
DIFF = "/root/pdk_diff_792ef670"
OLD_PDK = "/root/pdks/gf180mcuD/libs.tech/ngspice"
NEW_PDK = os.path.join(NEW, ".eda-tools/pdk/gf180mcuD/libs.tech/ngspice")
os.makedirs(DATA, exist_ok=True)

# ----------------------------------------------------------------------------- metric classes
# simulator / flow run times (names end in _s / _sec / _seconds or carry wall / runtime);
# "_min" is a minimum (alpha_min, *_vds_min), not minutes
RUNTIME_RE = re.compile(r"(_s|_sec|_secs|_seconds)$|wall|runtime|elapsed")
ARTIFACT_RE = re.compile(r"_bytes$")


def mclass(name):
    if ARTIFACT_RE.search(name):
        return "artifact"
    if RUNTIME_RE.search(name):
        return "runtime"
    return "result"


def isnum(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def rel(a, b):
    if a == b:
        return 0.0
    if isnum(a) and isnum(b):
        d = max(abs(a), abs(b))
        return abs(a - b) / d if d > 0 else 0.0
    return 1.0   # non-numeric difference counts as 100 %


def load(p):
    with open(p) as h:
        return json.load(h)


def cmp_pair(target, label, po, pn, note=""):
    o, n = load(po), load(pn)
    mo, mn = o["metrics"], n["metrics"]
    common = sorted(set(mo) & set(mn))
    one_side = len(set(mo) ^ set(mn))
    res = {"result": [], "runtime": [], "artifact": []}
    for k in common:
        res[mclass(k)].append((k, mo[k], mn[k], rel(mo[k], mn[k])))
    r = res["result"]
    diff = [x for x in r if x[3] > 0]
    co, cn = o.get("checks", []), n.get("checks", [])
    chk_changed = sum(1 for a, b in zip(co, cn) if a != b) + abs(len(co) - len(cn))
    row = dict(target=target, pair=label, old_run=po.replace("/metrics.json", ""),
               new_run=pn.replace("/metrics.json", ""),
               old_pass=o["pass"], new_pass=n["pass"], old_checks=len(co), new_checks=len(cn),
               check_lines_changed=chk_changed, metrics_common=len(common), metrics_one_side=one_side,
               result_compared=len(r), result_identical=len(r) - len(diff), result_differing=len(diff),
               result_max_rel=max([x[3] for x in r], default=0.0),
               result_differing_names=";".join(f"{x[0]}:{x[1]}->{x[2]}" for x in diff),
               runtime_compared=len(res["runtime"]),
               runtime_names=";".join(x[0] for x in res["runtime"]),
               runtime_max_rel=max([x[3] for x in res["runtime"]], default=0.0),
               artifact=";".join(f"{x[0]}:{x[1]}->{x[2]}" for x in res["artifact"]),
               note=note)
    typ = [dict(target=target, pair=label, metric=k, cls=mclass(k), old=a, new=b, rel=d)
           for k, a, b, d in r + res["runtime"] + res["artifact"]]
    # changed check lines, for the record
    chk = [dict(target=target, pair=label, old=a, new=b) for a, b in zip(co, cn) if a != b]
    return row, typ, chk


# ----------------------------------------------------------------------------- 1. paired runs
pairs = load(os.path.join(DIFF, "compare.json"))
OVERRIDE = {
    # the first bias-gen pair differs only in the noise estimate, whose "old share" is read from
    # ramp_gen/data/noise_breakdown.csv (verify_bg.py) while the concurrent ramp-gen run of each
    # tree was rewriting it; the second pair of the same day ran with ramp-gen idle
    "bias-gen": [("pair 2 (ramp-gen idle)", f"{OLD}/runs/bias-gen/20261105T164455Z",
                  f"{NEW}/runs/bias-gen/20261105T164635Z", "")],
    # compare.json paired analog-top across different phases (old func vs new schematic+op);
    # the like-with-like pairs of that day:
    "analog-top": [("func", f"{OLD}/runs/analog-top/20261105T132449Z",
                    f"{NEW}/runs/analog-top/20261105T142409Z", "PHASES=func (func_pair.sh)"),
                   ("schematic func op", f"{OLD}/runs/analog-top/20261105T044310Z",
                    f"{NEW}/runs/analog-top/20261105T044349Z",
                    "PHASES=schematic func op (paired.sh, first pass)")],
}
rows, typ_rows, chk_rows = [], [], []
for p in pairs:
    t = p["target"]
    if t == "bias-gen":
        r, ty, ch = cmp_pair(t, "pair 1 (ramp-gen concurrent)", p["old"], p["new"],
                             "noise 'old share' read from ramp_gen/data while ramp-gen ran")
        rows.append(r); typ_rows += ty; chk_rows += ch
    if t in OVERRIDE:
        for lab, o, n, note in OVERRIDE[t]:
            r, ty, ch = cmp_pair(t, lab, o + "/metrics.json", n + "/metrics.json", note)
            rows.append(r); typ_rows += ty; chk_rows += ch
        continue
    if not (os.path.exists(p["old"]) and os.path.exists(p["new"])):
        print("missing", t)
        continue
    note = ""
    if t == "ic-source":
        note = ("PHASES=size schematic op loop noise plot check; new side 29 checks = 25 + 4 pvt/mc lines "
                "re-used from the previous run (phases.sh re-judges unselected phases)")
    r, ty, ch = cmp_pair(t, "paired.sh", p["old"], p["new"], note)
    rows.append(r); typ_rows += ty; chk_rows += ch

# old-PDK ic-source with full default phases (this session) vs the new tree's full rebuild
ic_old_txt = os.path.join(DATA, "old_ic_source_run.txt")
IC_NEW_FULL = f"{NEW}/runs/ic-source/20261106T052524Z"
ic_old_full = None
if os.path.exists(ic_old_txt):
    for line in open(ic_old_txt):
        if line.startswith("run "):
            ic_old_full = line.split()[1]
    if ic_old_full and os.path.exists(ic_old_full + "/metrics.json"):
        r, ty, ch = cmp_pair("ic-source", "full default phases (old run 2026-11-13)",
                             ic_old_full + "/metrics.json", IC_NEW_FULL + "/metrics.json",
                             "old: run_old_ic_source.sh, JOBS=4; new: rebuild of 2026-11-06")
        rows.append(r); typ_rows += ty; chk_rows += ch


def wcsv(name, rws, fields=None):
    if not rws:
        return
    fields = fields or list(rws[0].keys())
    with open(os.path.join(DATA, name), "w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=fields)
        w.writeheader()
        w.writerows(rws)
    print("wrote", name, len(rws))


wcsv("pairs.csv", rows)
wcsv("pair_metrics.csv", typ_rows)
wcsv("pair_check_changes.csv", chk_rows)

# ----------------------------------------------------------------------------- 2. model diff
def fox_lines(path):
    out, sub = [], None
    lines = open(path).read().splitlines()
    for i, s in enumerate(lines):
        if s.startswith(".subckt"):
            sub = s.split()[1]
        if "fox_sub" in s and s.startswith(".model"):
            nxt = lines[i + 1] if i + 1 < len(lines) and lines[i + 1].startswith("+") else ""
            out.append((sub, (s + " " + nxt).strip()))
    return out


model = []
for f in ("sm141064.ngspice", "sm141064.spice"):
    fo, fn = fox_lines(os.path.join(OLD_PDK, f)), fox_lines(os.path.join(NEW_PDK, f))
    for (so, lo), (sn, ln) in zip(fo, fn):
        model.append(dict(file=f, subckt=so, old=lo, new=ln))
wcsv("foxsub_models.csv", model)


def diffcount(f):
    a = open(os.path.join(OLD_PDK, f)).read().splitlines()
    b = open(os.path.join(NEW_PDK, f)).read().splitlines()
    return dict(file=f, old_lines=len(a), new_lines=len(b), identical=(a == b),
                sha_old=hashlib.sha256("\n".join(a).encode()).hexdigest()[:12],
                sha_new=hashlib.sha256("\n".join(b).encode()).hexdigest()[:12])


wcsv("model_files.csv", [diffcount(os.path.basename(f)) for f in sorted(glob.glob(NEW_PDK + "/*.*ngspice"))
                         + sorted(glob.glob(NEW_PDK + "/*.spice"))])
fox_subckts = sorted({m["subckt"] for m in model})

# ----------------------------------------------------------------------------- 3. who instantiates them
NETLISTS = {
    "comparator": ["mixed_signal/comparator/comparator.spice"],
    "latch": ["mixed_signal/latch/latch.spice"],
    "sample_seq": ["mixed_signal/sample_seq/sample_seq.spice"],
    "bias_gen": ["mixed_signal/bias_gen/bias_gen.spice"],
    "midrail_ref": ["mixed_signal/midrail_ref/midref.spice"],
    "vrlo_ref": ["mixed_signal/vrlo_ref/vrlo_ref.spice"],
    "ramp_simple": ["mixed_signal/ramp_simple/ramp_simple.spice"],
    "ic_source": ["mixed_signal/ic_source/ic_source.spice"],
    "analog_top": ["mixed_signal/Analog_top/analog_top.spice"],
}
inst_re = re.compile(r"^\s*[xX]\S*\s.*\s(" + "|".join(map(re.escape, fox_subckts)) + r")(\s|$)")
use = []
for blk, files in NETLISTS.items():
    for f in files:
        p = os.path.join(NEW, f)
        if not os.path.exists(p):
            use.append(dict(block=blk, netlist=f, exists=False, poly_instances=0, by_model="",
                            by_subckt=""))
            continue
        cnt, bysub, cur = {}, {}, None
        for s in open(p):
            if s.lower().startswith(".subckt"):
                cur = s.split()[1]
            m = inst_re.match(s)
            if m:
                cnt[m.group(1)] = cnt.get(m.group(1), 0) + 1
                bysub[cur] = bysub.get(cur, 0) + 1
        use.append(dict(block=blk, netlist=f, exists=True, poly_instances=sum(cnt.values()),
                        by_model=";".join(f"{k}:{v}" for k, v in sorted(cnt.items())),
                        by_subckt=";".join(f"{k}:{v}" for k, v in sorted(bysub.items()))))
wcsv("foxsub_use.csv", use)

# blocks whose own netlist has no poly resistor but whose benches load a block that has one
POLY_BLOCKS = {"bias_gen": "bias_gen", "midrail_ref": "midref", "vrlo_ref": "vrlo_ref",
               "ic_source": "ic_source", "Analog_top": "analog_top"}
dep = []
for blk in ("comparator", "latch", "sample_seq", "ramp_simple", "cell_trannoise"):
    root = os.path.join(NEW, "mixed_signal", blk)
    hits = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in ("work", "data", "ref", "pex", "assets", "__pycache__", "lut")]
        for f in fn:
            if not f.endswith((".py", ".sh", ".spice", ".inc")) and f != "xschemrc":
                continue
            try:
                s = open(os.path.join(dp, f), errors="ignore").read()
            except OSError:
                continue
            for pb, cell in POLY_BLOCKS.items():
                if re.search(rf"\.\./{pb}/|{pb}/{cell}\.(spice|sch)", s):
                    hits.setdefault(pb, set()).add(os.path.relpath(os.path.join(dp, f), root))
    dep.append(dict(block=blk, loads=";".join(sorted(hits)),
                    files=" | ".join(f"{k}: " + ",".join(sorted(v)[:4]) for k, v in sorted(hits.items()))))
wcsv("bench_dependencies.csv", dep)

# ----------------------------------------------------------------------------- 4. code identity
code = []
for b in ("comparator", "latch", "sample_seq", "bias_gen", "midrail_ref", "vrlo_ref", "ramp_simple",
          "ic_source", "Analog_top", "cell_trannoise"):
    out = subprocess.run(["diff", "-rq", "-x", "work", "-x", "data", "-x", "assets", "-x", "__pycache__",
                          "-x", "*.png", "-x", "*.svg", "-x", "lut", f"{OLD}/mixed_signal/{b}",
                          f"{NEW}/mixed_signal/{b}"], capture_output=True, text=True).stdout
    lines = [s for s in out.splitlines() if s.strip()]
    code.append(dict(block=b, files_differing=len(lines),
                     what=" | ".join(s.replace(OLD + "/mixed_signal/", "old:")
                                     .replace(NEW + "/mixed_signal/", "new:") for s in lines[:8])))
wcsv("code_identity.csv", code)

# ----------------------------------------------------------------------------- 5. per-PVT-cell data
def runs_of(tree, target):
    out = []
    for d in sorted(glob.glob(f"{tree}/runs/{target}/2*Z")):
        st = datetime.strptime(os.path.basename(d), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).timestamp()
        mj = os.path.join(d, "metrics.json")
        # a run without metrics.json (wrapper stopped, container still running): open-ended
        en = os.path.getmtime(mj) if os.path.exists(mj) else datetime.now(timezone.utc).timestamp()
        out.append((d, st, en))
    return out


def producer(tree, target, path):
    t = os.path.getmtime(path)
    for d, st, en in runs_of(tree, target):
        if st - 5 <= t <= en + 5:
            return d
    return "before the tree copy (" + datetime.fromtimestamp(t, timezone.utc).strftime("%Y%m%dT%H%MZ") + ")"


def numtab(path):
    if path.endswith(".json"):
        d = load(path)
        if isinstance(d, dict):
            d = [d]
        rows_ = [r for r in d if isinstance(r, dict)]
        return rows_
    with open(path) as h:
        return list(csv.DictReader(h))


def tofloat(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def cmp_tab(po, pn):
    a, b = numtab(po), numtab(pn)
    if len(a) != len(b):
        return len(a), None, None, None
    mabs, mrel, nval = 0.0, 0.0, 0
    for ra, rb in zip(a, b):
        for k in ra:
            x, y = tofloat(ra.get(k)), tofloat(rb.get(k))
            if x is None or y is None:
                continue
            nval += 1
            mabs = max(mabs, abs(x - y))
            mrel = max(mrel, rel(x, y))
    return len(a), nval, mabs, mrel


PERCELL = {
    "bias_gen": ("bias-gen", ["verify_op.csv", "verify_cmp.csv", "verify_startup.csv", "verify_mc.csv",
                              "verify_noise.csv", "op_passives.csv"]),
    "midrail_ref": ("midrail-ref", ["verify_kick.json", "mc_typ.csv", "op_passives.csv"]),
    "vrlo_ref": ("vrlo-ref", ["verify_tran.json", "verify_loop.json", "verify_ramp.json", "mc_typ.csv",
                              "macro.json"]),
    "ramp_simple": ("ramp-simple", ["pvt.csv", "adc4_levels.csv"]),
    "ic_source": ("ic-source", ["pvt.csv", "mc.csv", "op.csv"]),
}
pc = []
for blk, (tgt, files) in PERCELL.items():
    for f in files:
        po, pn = f"{OLD}/mixed_signal/{blk}/data/{f}", f"{NEW}/mixed_signal/{blk}/data/{f}"
        if not (os.path.exists(po) and os.path.exists(pn)):
            continue
        n, nval, mabs, mrel = cmp_tab(po, pn)
        pc.append(dict(block=blk, file=f, rows=n, values=nval, max_abs_diff=mabs, max_rel_diff=mrel,
                       byte_identical=open(po, "rb").read() == open(pn, "rb").read(),
                       old_producer=producer(OLD, tgt, po), new_producer=producer(NEW, tgt, pn)))
# the 2026-10-29 old-PDK ic_source record (copied into the old tree on 2026-11-04, before this run)
bk = os.path.join(DATA, "old_tree_ic_source_data_before")
for f in ("pvt.csv", "mc.csv"):
    po, pn = os.path.join(bk, f), f"{NEW}/mixed_signal/ic_source/data/{f}"
    if os.path.exists(po):
        n, nval, mabs, mrel = cmp_tab(po, pn)
        pc.append(dict(block="ic_source", file=f + " (2026-10-29 record)", rows=n, values=nval,
                       max_abs_diff=mabs, max_rel_diff=mrel,
                       byte_identical=open(po, "rb").read() == open(pn, "rb").read(),
                       old_producer="main tree under the image's f6eeac7d, before ADR 0028 "
                                    "(mtime " + datetime.fromtimestamp(os.path.getmtime(po), timezone.utc)
                                    .strftime("%Y%m%dT%H%MZ") + "; runs/ic-source/20261029T052948Z)",
                       new_producer=producer(NEW, "ic-source", pn)))
wcsv("percell_compare.csv", pc)

# per-cell series for the block figures (old, new side by side)
series = []


def add(blk, qty, unit, tree_rows, keyf, valf):
    o, n = tree_rows
    for ro, rn in zip(o, n):
        series.append(dict(block=blk, quantity=qty, unit=unit, cell=keyf(ro), old=valf(ro), new=valf(rn)))


def both(blk, f):
    return numtab(f"{OLD}/mixed_signal/{blk}/data/{f}"), numtab(f"{NEW}/mixed_signal/{blk}/data/{f}")


bk_ = lambda r: f"{r['corner']}/{r['temp']}C/{r['rcorner'].replace('res_', 'r')}/{r['vdd']}V"
add("bias_gen", "comparator current icmp0", "uA", both("bias_gen", "verify_op.csv"), bk_,
    lambda r: float(r["ic"]) * 1e6)
add("bias_gen", "comparator delay at 4.5 LSB on the generator", "ns", both("bias_gen", "verify_cmp.csv"), bk_,
    lambda r: float(r["delay_c4"]) * 1e9)
add("midrail_ref", "S2 kick: return to 1/2 LSB", "ns", both("midrail_ref", "verify_kick.json"),
    lambda r: f"{r['corner']}/{r['temp']}C/{r['vdd']}V/{r['bias']}x/case{r['case']}", lambda r: r["ts_ns"])
add("midrail_ref", "MC VDD/2 error (typical)", "mV", both("midrail_ref", "mc_typ.csv"),
    lambda r: f"draw {int(float(r['k']))}", lambda r: float(r["vout_err_v"]) * 1e3)
add("vrlo_ref", "vrlo - 7/55 AVDD", "mV", both("vrlo_ref", "verify_tran.json"), lambda r: r["cell"],
    lambda r: r["err"] * 1e3)
add("vrlo_ref", "loop phase margin", "deg", both("vrlo_ref", "verify_loop.json"),
    lambda r: r["cell"] + "/" + r["state"], lambda r: r["pm"])
add("ramp_simple", "slope deviation", "%", both("ramp_simple", "pvt.csv"), lambda r: r["cell"],
    lambda r: float(r["slope_dev_pct"]))
add("ramp_simple", "ramp INL (end point)", "LSB", both("ramp_simple", "pvt.csv"), lambda r: r["cell"],
    lambda r: float(r["inl_end_lsb"]))
ic_old_dir = f"{OLD}/mixed_signal/ic_source/data"
IC_OLD_START = datetime(2026, 11, 13, 16, 33, tzinfo=timezone.utc).timestamp()   # run_old_ic_source.sh
if os.path.getmtime(f"{ic_old_dir}/pvt.csv") > IC_OLD_START:
    add("ic_source", "current error vs C V f", "%", both("ic_source", "pvt.csv"), lambda r: r["case"],
        lambda r: float(r["i_err_pct"]))
    add("ic_source", "worst headroom", "mV", both("ic_source", "pvt.csv"), lambda r: r["case"],
        lambda r: float(r["hr_min_mv"]))
if os.path.getmtime(f"{ic_old_dir}/mc.csv") > IC_OLD_START:
    add("ic_source", "MC current error (typical)", "%", both("ic_source", "mc.csv"),
        lambda r: "draw", lambda r: float(r["i_err_pct"]))
wcsv("percell_series.csv", series)

# ----------------------------------------------------------------------------- 6. coxtest
cox = {}
sec = None
p = os.path.join(DATA, "coxtest.txt")
if os.path.exists(p):
    for s in open(p):
        s = s.strip()
        if s.startswith("== "):
            sec = s[3:].replace(" ", "_")
        elif s.startswith("RESULT"):
            _, k, v = s.split()
            cox[f"{sec}:{k}"] = float(v)
        elif s.startswith(("old fox_sub", "new fox_sub", "image PDK", "newpdk", "ngspice:")):
            k, v = s.split(":", 1)
            cox[k] = v.strip()
with open(os.path.join(DATA, "coxtest.json"), "w") as h:
    json.dump(cox, h, indent=1)
print("wrote coxtest.json", len(cox))

# console summary
for r in rows:
    print(f"{r['target']:22s} {r['pair'][:28]:28s} {str(r['old_pass']):5s}/{str(r['new_pass']):5s} "
          f"res {r['result_compared']:4d} diff {r['result_differing']:3d} maxrel {r['result_max_rel']:.3g} "
          f"rt {r['runtime_compared']} chk {r['old_checks']}/{r['new_checks']} chg {r['check_lines_changed']}")
for r in pc:
    print(r["block"], r["file"], r["rows"], r["values"], r["max_rel_diff"], r["byte_identical"],
          os.path.basename(str(r["old_producer"])), os.path.basename(str(r["new_producer"])))
