"""Sizer of comparator: the PMOS 5T OTA + three skewed plain inverters, for the
swapped cell (floating plate on inp, VREF on inn; outa RISES at the decision,
dout FALLS once). Writes comparator.spice and comparator_d.spice.

    ./container.sh 'PHASE=OP python3 -u size.py'      balance point of the OTA (the trip targets)
    ./container.sh 'PHASE=A  python3 -u size.py'      DC trip of every inverter candidate at TRIP_CELLS
    ./container.sh 'PHASE=B  python3 -u size.py'      transient delay of the shortlisted combinations
    ./container.sh 'PHASE=SELECT python3 -u size.py'  netlists from the record (data/stage_b.csv)
    (PHASE=ALL runs OP A B SELECT.)

TOPOLOGY [U] (user, 2026-11-21): no current-starved stage. The OTA output outa
rises through its balance level at the decision, so
  INV1  outa -> outb   strong NMOS, weak PMOS   (outb FALLS: the NMOS makes the edge)
  INV2  outb -> outc   strong PMOS, weak NMOS   (outc RISES: the PMOS makes the edge)
  INV3  outc -> dout   strong NMOS, weak PMOS   (dout FALLS into 10 fF: the latch's edge)
Each inverter's DC trip is placed where its input starts from on the way to the
decision, matched to a device of the OTA at the same current density:
  INV1, INV3 trip target = V_GS of the OTA load NMOS at balance = v(left)
             (outa sits at that level when the OTA balances; an NMOS of the load's
             L carrying the load's current density switches there)
  INV2       trip target = VDD - V_SG of the bias / tail PMOS = v(pbias)
             (the PMOS counterpart: a PMOS at the tail's density switches there)
The weak device only restores the idle level after the conversion (ramp reset,
microseconds), so it can be minimum size.

OTA [M]: the pair, loads and tail of ../comparator_bkp/comparator_12dev's sized core (record f003,
../comparator_bkp/comparator_12dev/data/sizing.json: pair 12 x 1 um L 0.32, loads 1 x 0.5 um L 0.36,
tail 11 x 1 um L 0.28 from 1.931 uA into one diode finger). The starve device
XBST is gone with the starved inverter. The OTA is not re-sized here: its
delay / noise / offset trade was made there and is re-measured by bench.py.

CANDIDATES [A] (conventions of the block: L 0.36 um for every inverter device,
NMOS fingers 0.5 um, PMOS fingers 1 um; the weak device one finger of
W_WEAK; every L <= 0.36 um):
  n-type (INV1, INV3): strong NMOS nf 1..N_MAX x 0.5 um, weak PMOS W in W_WEAK_P
  p-type (INV2):       strong PMOS nf 1..P_MAX x 1 um,   weak NMOS W in W_WEAK_N

STAGE A: trip error = max over TRIP_CELLS of |trip - target(cell)|; a candidate is
kept when the error <= TRIP_TOL or it is among the KEEP closest.
STAGE B: every kept INV1 x INV2 x INV3 combination through bench.py's charge-path
bench (tb_dc + tb_tran, ideal bias, 10 fF on dout) at 4.5 and 40.5 LSB in
B_CELLS; objective = the worst delay from the static trip; ties within B_TIE
go to the smaller gate area. The single-fall polarity must hold.
"""
import csv
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

BLOCK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BLOCK)
import bench as B  # noqa: E402

WORK = os.path.join(BLOCK, "work", "size")
DATA = os.path.join(BLOCK, "data")
I_F = B.I_F
JOBS = int(os.environ.get("JOBS", "8"))

OTA = [
    "XINP left inp tail vdd pfet_03v3 L=0.32u W=12u nf=12 m=1",
    "XINN outa inn tail vdd pfet_03v3 L=0.32u W=12u nf=12 m=1",
    "XLOADD left left vss vss nfet_03v3 L=0.36u W=0.5u nf=1 m=1",
    "XLOADM outa left vss vss nfet_03v3 L=0.36u W=0.5u nf=1 m=1",
    "XTAIL tail pbias vdd vdd pfet_03v3 L=0.28u W=11u nf=11 m=1",
]
REFP = "XREFP pbias pbias vdd vdd pfet_03v3 L=0.28u W=1u nf=1 m=1"
L_INV = 0.36
WF_N, WF_P = 0.5, 1.0
N_MAX = int(os.environ.get("N_MAX", "8"))
P_NF = [int(x) for x in os.environ.get("P_NF", "1 2 3 4 6 8 12 16 24").split()]
W_WEAK_P = [float(x) for x in os.environ.get("W_WEAK_P", "0.22 0.3 0.4 0.5 0.7 1.0").split()]
W_WEAK_N = [float(x) for x in os.environ.get("W_WEAK_N", "0.22 0.3 0.4 0.5").split()]
TRIP_CELLS = [tuple([c.split(":")[0]] + [float(x) for x in c.split(":")[1:]]) for c in os.environ.get(
    "TRIP_CELLS", "typical:27:3.3 ss:85:3.0 ff:0:3.6 sf:27:3.3 fs:27:3.3").split()]
TRIP_TOL = float(os.environ.get("TRIP_TOL", "0.06"))
KEEP = int(os.environ.get("KEEP", "4"))
B_CELLS = [tuple([c.split(":")[0]] + [float(x) for x in c.split(":")[1:]]) for c in os.environ.get(
    "B_CELLS", "typical:27:3.3 ss:85:3.0").split()]
B_TIE = float(os.environ.get("B_TIE", "0.1e-9"))


# ------------------------------------------------------------ candidates
def cands(kind):
    out = []
    if kind == "n":
        for nf in range(1, N_MAX + 1):
            for wp in W_WEAK_P:
                out.append(dict(kind="n", nf=nf, w=wp, name=f"n{nf}_p{wp:g}"))
    else:
        for nf in P_NF:
            for wn in W_WEAK_N:
                out.append(dict(kind="p", nf=nf, w=wn, name=f"p{nf}_n{wn:g}"))
    return out


def inv_lines(tag, c, inp, out):
    """One inverter: strong device nf fingers, weak device one finger of W c['w']."""
    if c["kind"] == "n":
        n = f"X{tag}N {out} {inp} vss vss nfet_03v3 L={L_INV:g}u W={c['nf'] * WF_N:g}u nf={c['nf']} m=1"
        p = f"X{tag}P {out} {inp} vdd vdd pfet_03v3 L={L_INV:g}u W={c['w']:g}u nf=1 m=1"
    else:
        n = f"X{tag}N {out} {inp} vss vss nfet_03v3 L={L_INV:g}u W={c['w']:g}u nf=1 m=1"
        p = f"X{tag}P {out} {inp} vdd vdd pfet_03v3 L={L_INV:g}u W={c['nf'] * WF_P:g}u nf={c['nf']} m=1"
    return [n, p]


def gate_area(c):
    if c["kind"] == "n":
        return (c["nf"] * WF_N + c["w"]) * L_INV
    return (c["nf"] * WF_P + c["w"]) * L_INV


# ------------------------------------------------------------ ngspice
def run(d, name, text, timeout=600):
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, name), "w").write(text)
    open(os.path.join(d, ".spiceinit"), "w").write("set num_threads=1\n")
    out = name.replace(".spice", ".out")
    try:
        subprocess.run(["ngspice", "-b", "-o", out, name], cwd=d, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout,
                       env=dict(os.environ, OMP_NUM_THREADS="1"))
        return open(os.path.join(d, out), errors="replace").read()
    except (subprocess.TimeoutExpired, OSError):
        return ""


def vals(text):
    r = {}
    for m in re.finditer(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)",
                         text, re.M):
        r[m.group(1).lower()] = float(m.group(2))
    return r


def head(cell):
    corner, temp, vdd = cell
    return (".include /foss/pdks/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
            f".lib /foss/pdks/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {corner}\n"
            f".param VDD={vdd:g}\n.temp {temp:g}\n"
            "VDD_SOURCE vdd 0 {VDD}\nVSS_SOURCE vss 0 0\n"
            f"IREFP pbias 0 {I_F:.6g}\n{REFP}\n")


def ctag(cell):
    return ("%s_%g_%g" % cell).replace(".", "p")


# ------------------------------------------------------------ OP: the targets
def op_cell(cell):
    vdd = cell[2]
    t = head(cell) + f"VINP inp 0 {vdd / 2:g}\nVINN inn 0 {vdd / 2:g}\n" + "\n".join(OTA) + "\n"
    t += (".control\nop\nlet vleft = v(left)\nlet voutaop = v(outa)\nlet vpbias = v(pbias)\n"
          "let vtail = v(tail)\nlet idload = @m.xloadm.m0[id]\nlet vdsatload = @m.xloadm.m0[vdsat]\n"
          "let vthload = @m.xloadm.m0[vth]\nlet itail = @m.xtail.m0[id]\n"
          "print vleft voutaop vpbias vtail idload vdsatload vthload itail\nquit\n.endc\n.end\n")
    v = vals(run(os.path.join(WORK, "op", ctag(cell)), "op.spice", t))
    return dict(cell=cell, t_n=v.get("vleft", np.nan), outa=v.get("voutaop", np.nan),
                t_p=v.get("vpbias", np.nan), tail=v.get("vtail", np.nan), id_load=v.get("idload", np.nan),
                vdsat_load=v.get("vdsatload", np.nan), vth_load=v.get("vthload", np.nan),
                i_tail=v.get("itail", np.nan))


def phase_op():
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        ops = list(ex.map(op_cell, TRIP_CELLS))
    for o in ops:
        print("OP %-18s VGS(load)=%.4f V  outa=%.4f  v(pbias)=%.4f (VSG %.4f)  I_load=%.3f uA  "
              "VDSAT(load)=%.4f  VTH(load)=%.4f  I_tail=%.3f uA" % (
                  ctag(o["cell"]), o["t_n"], o["outa"], o["t_p"], o["cell"][2] - o["t_p"],
                  o["id_load"] * 1e6, o["vdsat_load"], o["vth_load"], -o["i_tail"] * 1e6 if o["i_tail"] < 0 else o["i_tail"] * 1e6))
    return ops


# ------------------------------------------------------------ A: DC trips
def trips_cell(cell):
    vdd = cell[2]
    cs = cands("n") + cands("p")
    lines = [head(cell), "VX x 0 0"]
    for i, c in enumerate(cs):
        lines += inv_lines(f"C{i}", c, "x", f"o{i}")
    lines += [".control", f"dc VX 0 {vdd:g} 0.5m"]
    lines += [f"meas dc tr{i} when v(o{i})={vdd / 2:g} fall=1" for i in range(len(cs))]
    lines += ["quit", ".endc", ".end"]
    v = vals(run(os.path.join(WORK, "trip", ctag(cell)), "trip.spice", "\n".join(lines) + "\n"))
    return cell, {c["name"]: v.get(f"tr{i}", np.nan) for i, c in enumerate(cs)}


def phase_a(ops):
    tg = {o["cell"]: o for o in ops}
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        tr = dict(ex.map(trips_cell, TRIP_CELLS))
    rows = []
    for c in cands("n") + cands("p"):
        errs = []
        for cell in TRIP_CELLS:
            target = tg[cell]["t_n"] if c["kind"] == "n" else tg[cell]["t_p"]
            errs.append(tr[cell][c["name"]] - target)
        errs = np.array(errs)
        rows.append(dict(name=c["name"], kind=c["kind"], nf=c["nf"], w=c["w"], area=gate_area(c),
                         trip_typ=tr[TRIP_CELLS[0]][c["name"]], err_typ=errs[0],
                         err_max=float(np.max(np.abs(errs))) if np.all(np.isfinite(errs)) else np.nan,
                         **{"err_" + ctag(cell): e for cell, e in zip(TRIP_CELLS, errs)}))
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "stage_a.csv"), "w") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (("%.6g" % x) if isinstance(x, float) else x) for k, x in r.items()})
    short = {}
    for kind in ("n", "p"):
        rs = sorted([r for r in rows if r["kind"] == kind and np.isfinite(r["err_max"])],
                    key=lambda r: (r["err_max"], r["area"]))
        keep = [r for r in rs if r["err_max"] <= TRIP_TOL]
        keep = keep if len(keep) >= KEEP else rs[:KEEP]
        why = f"the {KEEP} closest to the target over {len(TRIP_CELLS)} cells (or all within {TRIP_TOL * 1e3:.0f} mV)"
        if kind == "p" and not any(r["err_max"] <= TRIP_TOL for r in rs):
            # The PMOS counterpart of the load-V_GS target (VDD - V_SG of the tail, a PMOS at the
            # tail's low current density) is out of reach of a plain inverter of a practical size:
            # keep the whole skew ladder at the weakest NMOS and let stage B's delay decide.
            wmin = min(W_WEAK_N)
            keep = sorted([r for r in rs if r["w"] == wmin and r["nf"] >= 2], key=lambda r: r["nf"])
            why = (f"target out of reach (closest {rs[0]['name']} misses by {rs[0]['err_max'] * 1e3:.0f} mV): "
                   f"the skew ladder at the weakest NMOS ({wmin:g} um), delay decides")
        short[kind] = keep
        print(f"STAGE A {kind}-type: {len(rs)} candidates, {sum(1 for r in rs if r['err_max'] <= TRIP_TOL)} "
              f"within {TRIP_TOL * 1e3:.0f} mV at every cell; kept {len(keep)}, {why}:")
        for r in keep:
            print("   %-10s area %.3f um2  trip(typ) %.4f V  err typ %+.1f mV  max |err| %.1f mV" % (
                r["name"], r["area"], r["trip_typ"], r["err_typ"] * 1e3, r["err_max"] * 1e3))
    return rows, short


# ------------------------------------------------------------ the cell netlist
def cell_devices(i1, i2, i3):
    return OTA + inv_lines("INV1", i1, "outa", "outb") + inv_lines("INV2", i2, "outb", "outc") \
        + inv_lines("INV3", i3, "outc", "dout")


PORTS = "inp inn dout clk vdd vss nbias pbias"


def cell_text(i1, i2, i3, header=None, name="comparator"):
    h = "\n".join("* " + x for x in (header or []))
    return (h + "\n" if h else "") + f".subckt {name} {PORTS}\n" + "\n".join(cell_devices(i1, i2, i3)) \
        + f"\n.ends {name}\n"


def by_name(name):
    for c in cands("n") + cands("p"):
        if c["name"] == name:
            return c
    raise SystemExit(f"FAIL: size: unknown candidate {name}")


# ------------------------------------------------------------ B: transient
def phase_b(short):
    combos = [(a, b, c) for a in short["n"] for b in short["p"] for c in short["n"]]
    print(f"STAGE B: {len(combos)} combinations x {len(B_CELLS)} cells x 2 levels")
    jobs = []
    for k, (a, b, c) in enumerate(combos):
        var = f"cb{k:03d}"
        d = os.path.join(WORK, "cand")
        os.makedirs(d, exist_ok=True)
        src = os.path.join(d, f"{var}.spice")
        open(src, "w").write(cell_text(by_name(a["name"]), by_name(b["name"]), by_name(c["name"])))
        B.VARIANTS[var] = dict(sub="comparator", src=src, plate_pin="inp", edge="fall")
        for cell in B_CELLS:
            for lt, lv in B.LEVELS[:2]:
                jobs.append(dict(var=var, cell=cell, lt=lt, k=lv, scale=1.0, geom=0, grid="new", phase="size_b",
                                 wr=True, window=None, combo=k))
    with ThreadPoolExecutor(max_workers=JOBS) as ex:
        res = list(ex.map(B.level, jobs))
    rows = []
    for k, (a, b, c) in enumerate(combos):
        rr = [(j, r) for j, r in res if j["combo"] == k]
        d = {(ctag(j["cell"]), j["lt"]): r for j, r in rr}
        dd = np.array([r["delay_dyn"] for _, r in rr])
        pol = all(r.get("ncross", 0) == 1 and r.get("dir", 0) == -1 for _, r in rr)
        row = dict(combo=k, inv1=a["name"], inv2=b["name"], inv3=c["name"],
                   area=a["area"] + b["area"] + c["area"],
                   delay_worst=float(np.max(dd)) if np.all(np.isfinite(dd)) else np.nan,
                   polarity=int(pol),
                   **{f"delay_{t}_{lt}": d[(t, lt)]["delay_dyn"] for t, lt in d},
                   **{f"p_avg_{t}_{lt}": d[(t, lt)]["p_avg"] for t, lt in d},
                   **{f"edge_{t}_{lt}": d[(t, lt)]["edge"] for t, lt in d})
        rows.append(row)
    with open(os.path.join(DATA, "stage_b.csv"), "w") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (("%.6g" % x) if isinstance(x, float) else x) for k, x in r.items()})
    ok = sorted([r for r in rows if r["polarity"] and np.isfinite(r["delay_worst"])],
                key=lambda r: r["delay_worst"])
    for r in ok[:8]:
        print("   %s %s %s  area %.3f um2  worst delay %.2f ns  (%s)" % (
            r["inv1"], r["inv2"], r["inv3"], r["area"], r["delay_worst"] * 1e9,
            ", ".join("%s %.2f" % (k[6:], v * 1e9) for k, v in r.items() if k.startswith("delay_") and k != "delay_worst")))
    print(f"STAGE B: {len(ok)} of {len(rows)} combinations keep the single fall")
    return rows


def select(rows):
    ok = [r for r in rows if int(float(r["polarity"])) == 1 and np.isfinite(float(r["delay_worst"]))]
    if not ok:
        raise SystemExit("FAIL: size: no combination keeps the single fall")
    best = min(float(r["delay_worst"]) for r in ok)
    tie = [r for r in ok if float(r["delay_worst"]) <= best + B_TIE]
    return min(tie, key=lambda r: (float(r["area"]), float(r["delay_worst"])))


def emit(sel, ops):
    i1, i2, i3 = by_name(sel["inv1"]), by_name(sel["inv2"]), by_name(sel["inv3"])
    t = ops[0]
    sa = {r["name"]: r for r in csv.DictReader(open(os.path.join(DATA, "stage_a.csv")))}
    tr = {k: float(sa[sel[k]]["trip_typ"]) for k in ("inv1", "inv2", "inv3")}
    hdr = [
        "comparator -- comparator for the swapped cell (plate on inp, VREF on inn): PMOS 5T OTA",
        "-> three plain skewed inverters (11 devices, no starved stage). outa RISES at the",
        "decision; INV1 (strong N) makes outb fall, INV2 (strong P) makes outc rise, INV3",
        "(strong N) makes dout FALL once into the latch.",
        "Trip targets at typical / 27 C / 3.3 V, ideal 1.931 uA bias [M] size.py PHASE=OP:",
        "  INV1, INV3: V_GS of the OTA load NMOS at balance = %.4f V" % t["t_n"],
        "  INV2:       VDD - V_SG of the tail / bias PMOS     = %.4f V" % t["t_p"],
        "Chosen [M] size.py stages A / B (data/stage_a.csv, data/stage_b.csv):",
        "  INV1 %s, INV2 %s, INV3 %s; worst delay from the static trip over %s" % (
            sel["inv1"], sel["inv2"], sel["inv3"], " ".join(ctag(c) for c in B_CELLS)),
        "  at 4.5 / 40.5 LSB %.2f ns" % (float(sel["delay_worst"]) * 1e9),
        "  DC trips at typical: INV1 %.3f V, INV2 %.3f V, INV3 %.3f V" % (tr["inv1"], tr["inv2"], tr["inv3"]),
        "OTA: the pair, loads and tail of ../comparator_bkp/comparator_12dev's core (record f003), unchanged.",
        "clk and nbias are NO-CONNECTS (the cell's port list).",
        "GENERATED by size.py PHASE=SELECT. Do not hand-edit.",
    ]
    body = cell_text(i1, i2, i3, hdr)
    dd = []
    for l in cell_devices(i1, i2, i3):
        x = l.split()
        x[1:5] = ["ibias" if y == "pbias" else y for y in x[1:5]]
        dd.append(" ".join(x))
    dd.append(REFP.replace("pbias", "ibias"))
    body_d = ("\n".join("* " + x for x in hdr[:4] + [
        "Macro form: the cell + its bias diode XREFP (one tail finger); ports inp inn ibias dout vdd vss.",
        "GENERATED by size.py PHASE=SELECT. Do not hand-edit."]) + "\n"
              + ".subckt comparator_d inp inn ibias dout vdd vss\n" + "\n".join(dd) + "\n.ends comparator_d\n")
    return body, body_d


def phase_select(ops):
    rows = list(csv.DictReader(open(os.path.join(DATA, "stage_b.csv"))))
    sel = select(rows)
    body, body_d = emit(sel, ops)
    out = os.environ.get("SIZING_OUT", BLOCK)
    out_json = os.environ.get("SIZING_OUT", DATA)
    open(os.path.join(out, "comparator.spice"), "w").write(body)
    open(os.path.join(out, "comparator_d.spice"), "w").write(body_d)
    t = ops[0]
    sa = {r["name"]: r for r in csv.DictReader(open(os.path.join(DATA, "stage_a.csv")))}
    rec = dict(inv1=sel["inv1"], inv2=sel["inv2"], inv3=sel["inv3"], area_inv_um2=float(sel["area"]),
               **{f"trip_typ_{k}_v": float(sa[sel[k]]["trip_typ"]) for k in ("inv1", "inv2", "inv3")},
               **{f"trip_err_max_{k}_v": float(sa[sel[k]]["err_max"]) for k in ("inv1", "inv2", "inv3")},
               delay_worst_s=float(sel["delay_worst"]), b_cells=[ctag(c) for c in B_CELLS],
               target_inv1_inv3_v=t["t_n"], target_inv2_v=t["t_p"], vdsat_load_v=t["vdsat_load"],
               vth_load_v=t["vth_load"], i_load_a=t["id_load"], i_f=I_F,
               trip_tol_v=TRIP_TOL, keep=KEEP, b_tie_s=B_TIE, l_inv_um=L_INV, wf_n_um=WF_N, wf_p_um=WF_P,
               ota="../comparator_bkp/comparator_12dev core f003 (pair 12x1 L0.32, loads 1x0.5 L0.36, tail 11x1 L0.28)")
    json.dump(rec, open(os.path.join(out_json, "sizing.json"), "w"), indent=1, sort_keys=True)
    print(f"SELECT: INV1 {sel['inv1']} INV2 {sel['inv2']} INV3 {sel['inv3']}, worst delay "
          f"{float(sel['delay_worst']) * 1e9:.2f} ns; wrote {out}/comparator.spice, comparator_d.spice, sizing.json")


def main():
    ph = os.environ.get("PHASE", "OP").upper()
    os.makedirs(WORK, exist_ok=True)
    ops = phase_op()
    if ph in ("A", "B", "ALL"):
        rows, short = phase_a(ops)
        if ph in ("B", "ALL"):
            phase_b(short)
    if ph in ("SELECT", "ALL"):
        phase_select(ops)
    return 0


if __name__ == "__main__":
    sys.exit(main())
