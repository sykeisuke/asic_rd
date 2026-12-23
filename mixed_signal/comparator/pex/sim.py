#!/usr/bin/env python3
"""Pre-layout vs extracted comparator_d (the skewed-inverter comparator:
PMOS 5T OTA + three skewed inverters, + XREFP), same benches, same stimuli.
Adapted from the 12-device record's PEX flow (comparator_opt12), itself from
the 10-device record's (comparator_bkp/comparator_10dev/pex); plate on inp.

    JOBS=8 python3 pex/sim.py          # from mixed_signal/comparator, in the container

DUTs (all subcircuit `comparator_d`, ports inp inn ibias dout vdd vss):

    pre    Analog_top/analog_top.spice's comparator_d, copied at run time
    sk     pex/build/sk/comparator_d_pex.spice  (pex/extract.py; layout
           analog_layout/misc comparator_sk)

Corners (I_B into XREFP; inn = VREF = VDD/2, the plate on inp; dout into 10 fF):

    tt   typical / mimcap_typical / 27 C / 3.3 V, I_B 3.25 uA [D] (the macro's
         bias_gen_s comparator current, ADR 0017)
    ss   ss      / mimcap_ss      / 85 C / 3.0 V, 3.25 uA
    ff   ff      / mimcap_ff      /  0 C / 3.6 V, 3.25 uA
    tti  typical, I_B 1.931 uA [D]: the comparator block's own gate bias
         (ideal, one tail finger; comparator/CLAUDE.md), reported

Benches: tb_dc (trip, peak gain, supply current at the trip +-50 mV),
tb_tran at 4.5 / 40.5 / 128.5 / 250.5 LSB (the comparator's verify levels)
on the ADR 0025 grid (delay from the static trip, code offset, dout fall,
alpha, plate kick, dout falls counted), tb_ac (gain to outa, -3 dB, noise
at outa referred to inp through the DC gain to outa: the own-band noise
at the pins).

Prints `name = value` lines; writes data/pex_compare.csv and the waveforms
pex/plots.py draws (work/plot/).
"""

import csv
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = os.path.dirname(HERE)
MS = os.path.dirname(BLOCK)
WORK = os.path.join(HERE, "work")
DATA = os.path.join(HERE, "data")
ATOP = os.path.join(MS, "Analog_top", "analog_top.spice")
JOBS = int(os.environ.get("JOBS", "8"))

DUTS = {"pre": os.path.join(WORK, "pre", "comparator_d.spice"),
        "sk": os.path.join(HERE, "build", "sk", "comparator_d_pex.spice")}
CORNERS = {"tt": ("typical", "typical", 27, 3.3),
           "ss": ("ss", "ss", 85, 3.0),
           "ff": ("ff", "ff", 0, 3.6),
           "tti": ("typical", "typical", 27, 3.3)}
LEVELS = (4.5, 40.5, 128.5, 250.5)
IB = 3.25e-6                 # [D] bias_gen_s comparator sink, design value (ADR 0017)
LSB = 6.701613e-3            # [C] ADR 0025
TCOUNT = 50e-9               # [C]
SLOPE = LSB / TCOUNT
TCONN, TR = 310e-9, 400e-9
DELAY_MAX = 12.5e-9          # [U] 1/4 count, from the static trip (ADR 0015)


def pre_dut():
    """comparator_d as analog_top.spice has it, lines verbatim."""
    os.makedirs(os.path.dirname(DUTS["pre"]), exist_ok=True)
    out, inside = [], False
    for line in open(ATOP):
        if line.lower().startswith(".subckt comparator_d "):
            inside = True
        if inside:
            out.append(line)
            if line.lower().startswith(".ends"):
                break
    with open(DUTS["pre"], "w") as fo:
        fo.write("* comparator_d copied from Analog_top/analog_top.spice by pex/sim.py\n")
        fo.writelines(out)


def spice(template, run_dir, subs):
    os.makedirs(run_dir, exist_ok=True)
    text = open(os.path.join(HERE, template)).read()
    for k, v in subs.items():
        text = text.replace(f"@{k}@", str(v))
    with open(os.path.join(run_dir, "tb.spice"), "w") as fo:
        fo.write(text)
    with open(os.path.join(run_dir, ".spiceinit"), "w") as fo:
        fo.write("set num_threads=1\n")
    r = subprocess.run(["ngspice", "-b", "-o", "tb.out", "tb.spice"], cwd=run_dir,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
    return r.returncode


def load(path):
    return np.loadtxt(path, skiprows=1, ndmin=2)


def cross(t, y, level, direction, after=0.0):
    """Times y crosses level (direction +1 rising, -1 falling) after `after`."""
    s = np.sign(y - level)
    idx = np.where((s[:-1] * direction < 0) & (s[1:] * direction >= 0) & (t[1:] > after))[0]
    out = []
    for i in idx:
        t0, t1, y0, y1 = t[i], t[i + 1], y[i], y[i + 1]
        out.append(t0 + (level - y0) * (t1 - t0) / (y1 - y0) if y1 != y0 else t1)
    return out


IB_IDEAL = 1.931e-6          # [D] the comparator block's gate bias, one tail finger
CORNER_IB = {"tti": IB_IDEAL}   # per-corner bias override


def subs_for(dut, corner):
    lib, mim, temp, vdd = CORNERS[corner]
    return dict(DUT=DUTS[dut], CORNER=lib, MIMCORNER=mim, VDD=vdd, TEMP=temp, IB=CORNER_IB.get(corner, IB))


# ---------------------------------------------------------------- DC
def dc(dut, corner):
    vdd = CORNERS[corner][3]
    base = os.path.join(WORK, f"{dut}_{corner}")
    s = subs_for(dut, corner)
    rc = spice("tb_dc.spice", os.path.join(base, "dc0"),
               dict(s, V0=vdd / 2 - 0.06, V1=vdd / 2 + 0.06, STEP=50e-6))
    a = load(os.path.join(base, "dc0", "dc.csv"))
    #- the swept input is inp (the plate's pin); dout falls as it rises
    inn, dout, idd = a[:, 1], a[:, 2], a[:, 4]
    tr = cross(inn, dout, vdd / 2, -1)
    if rc or not tr:
        return dict(ok=0)
    v0 = tr[0]
    spice("tb_dc.spice", os.path.join(base, "dc1"),
          dict(s, V0=v0 - 1e-3, V1=v0 + 1e-3, STEP=0.5e-6))
    b = load(os.path.join(base, "dc1", "dc.csv"))
    tr1 = cross(b[:, 1], b[:, 2], vdd / 2, -1)
    vtrip = tr1[0] if tr1 else v0
    gain = np.max(np.abs(np.gradient(b[:, 2], b[:, 1])))
    p_lo = vdd * abs(np.interp(vtrip - 0.05, inn, idd))
    p_hi = vdd * abs(np.interp(vtrip + 0.05, inn, idd))
    p_tr = vdd * abs(np.interp(vtrip, inn, idd))
    if dut and corner == "tt":
        os.makedirs(os.path.join(WORK, "plot"), exist_ok=True)
        shutil.copy(os.path.join(base, "dc1", "dc.csv"), os.path.join(WORK, "plot", f"dc_{dut}.csv"))
    return dict(ok=1, vtrip=vtrip, offset_mv=(vtrip - vdd / 2) * 1e3, gain_db=20 * np.log10(gain),
                p_conv_uw=max(p_lo, p_hi) * 1e6, p_trip_uw=p_tr * 1e6)


# ---------------------------------------------------------------- transient
def tran(dut, corner, level, vtrip):
    vdd = CORNERS[corner][3]
    tstop = TR + level * TCOUNT + 1.0e-6
    run_dir = os.path.join(WORK, f"{dut}_{corner}", f"tran_{level}")
    spice("tb_tran.spice", run_dir,
          dict(subs_for(dut, corner), LEVEL=level, TRAMP=f"{tstop - TR:.4e}", TSTOP=f"{tstop:.4e}"))
    f = os.path.join(run_dir, "tran.csv")
    if not os.path.exists(f):
        return dict(ok=0)
    a = load(f)
    t, plate, dout, idd = a[:, 0], a[:, 1], a[:, 3], a[:, 5]
    after = TCONN + 50e-9
    tc = cross(t, plate, vtrip, +1, after)
    falls = cross(t, dout, vdd / 2, -1, after)
    rises = cross(t, dout, vdd / 2, +1, after)
    if not tc or not falls:
        return dict(ok=0, falls=len(falls))
    t_c, t_d = tc[0], falls[0]
    vr_lo = 7 / 55 * vdd
    t_ideal = TR + (level * LSB) / SLOPE
    t90 = cross(t, dout, 0.9 * vdd, -1, after)
    t10 = cross(t, dout, 0.1 * vdd, -1, after)
    fall = (t10[0] - t90[0]) if t90 and t10 else float("nan")
    w = (t > t_c - 150e-9) & (t < t_c - 30e-9) & (t > TR + 20e-9)
    alpha = np.polyfit(t[w], plate[w], 1)[0] / SLOPE if w.sum() > 5 else float("nan")
    v_at = lambda x: float(np.interp(x, t, plate))  # noqa: E731
    kick = (v_at(t_d + 100e-9) - v_at(t_d) - alpha * SLOPE * 100e-9) * 1e3
    wp = (t > max(TR, t_c - 200e-9)) & (t < t_c - 30e-9)
    p_conv = vdd * abs(np.mean(idd[wp])) * 1e6 if wp.sum() else float("nan")
    if corner == "tt" and level == 128.5:
        win = (t > t_d - 300e-9) & (t < t_d + 300e-9)
        np.savetxt(os.path.join(WORK, "plot", f"tran_{dut}.csv"),
                   np.column_stack([t[win] - t_ideal, plate[win], dout[win], a[win, 4]]),
                   header="t_minus_tideal plate dout outa", comments="")
    _ = vr_lo
    return dict(ok=1, delay_ns=(t_d - t_c) * 1e9, code_off_lsb=(t_d - t_ideal) / TCOUNT,
                fall_ns=fall * 1e9, alpha=alpha, kick_mv=kick, p_ramp_uw=p_conv,
                falls=len(falls), rises=len(rises))


# ---------------------------------------------------------------- AC + noise
def ac(dut, corner, vtrip):
    run_dir = os.path.join(WORK, f"{dut}_{corner}", "ac")
    spice("tb_ac.spice", run_dir, dict(subs_for(dut, corner), VTRIP=f"{vtrip:.9f}"))
    fa, fn = os.path.join(run_dir, "ac.csv"), os.path.join(run_dir, "noise_spec.csv")
    if not (os.path.exists(fa) and os.path.exists(fn)):
        return dict(ok=0)
    a, n = load(fa), load(fn)
    f, mag = a[:, 0], a[:, 1]
    a0 = mag[0]
    i3 = np.where(mag < a0 / np.sqrt(2))[0]
    f3 = f[i3[0]] if len(i3) else float("nan")
    iu = np.where(mag < 1.0)[0]
    fu = f[iu[0]] if len(iu) else float("nan")
    fnz, on, inz = n[:, 0], n[:, 1], n[:, 2]
    trap = getattr(np, "trapezoid", None) or np.trapz
    v_out = np.sqrt(trap(on ** 2, fnz))
    if corner == "tt":
        np.savetxt(os.path.join(WORK, "plot", f"ac_{dut}.csv"), a, header="f vm_outa vp_outa vm_dout",
                   comments="")
        np.savetxt(os.path.join(WORK, "plot", f"noise_{dut}.csv"), n, header="f onoise inoise",
                   comments="")
    return dict(ok=1, a_outa_db=20 * np.log10(a0), f3db_khz=f3 / 1e3, fu_mhz=fu / 1e6,
                noise_in_uv=v_out / a0 * 1e6,
                en_1mhz_nv=float(np.interp(1e6, fnz, inz)) * 1e9)


def main():
    pre_dut()
    for dut, p in DUTS.items():
        if not os.path.exists(p):
            raise SystemExit(f"no DUT {p}: run pex/extract.py first")
    os.makedirs(os.path.join(WORK, "plot"), exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    keys = [(d, c) for d in DUTS for c in CORNERS]
    with ThreadPoolExecutor(JOBS) as ex:
        dcr = dict(zip(keys, ex.map(lambda k: dc(*k), keys)))
    jobs = []
    for (d, c), r in dcr.items():
        if r["ok"]:
            jobs += [("tran", d, c, lv) for lv in LEVELS] + [("ac", d, c, None)]
    with ThreadPoolExecutor(JOBS) as ex:
        res = list(ex.map(lambda j: (j, tran(j[1], j[2], j[3], dcr[(j[1], j[2])]["vtrip"])
                                     if j[0] == "tran" else ac(j[1], j[2], dcr[(j[1], j[2])]["vtrip"])),
                          jobs))

    table = {}
    for (d, c), r in dcr.items():
        table[(d, c)] = {k: v for k, v in r.items() if k not in ("ok", "vtrip")}
        print(f"pex_{d}_{c}_dc_ok = {r['ok']}")
    for (kind, d, c, lv), r in res:
        row = table[(d, c)]
        if kind == "ac":
            print(f"pex_{d}_{c}_ac_ok = {r['ok']}")
            row.update({k: v for k, v in r.items() if k != "ok"})
            continue
        row.setdefault("tran", {})[lv] = r
    for (d, c), row in table.items():
        tr = row.pop("tran", {})
        ok = [tr[lv] for lv in LEVELS if lv in tr and tr[lv]["ok"]]
        print(f"pex_{d}_{c}_tran_ok = {len(ok)}")
        print(f"pex_{d}_{c}_single_fall = {sum(1 for x in ok if x['falls'] == 1 and x['rises'] == 0)}")
        if not ok:
            continue
        for lv in LEVELS:
            if lv in tr and tr[lv]["ok"]:
                tag = f"{lv:g}".replace(".", "p")
                row[f"delay_ns_{tag}"] = tr[lv]["delay_ns"]
                row[f"code_off_lsb_{tag}"] = tr[lv]["code_off_lsb"]
        row["delay_max_ns"] = max(x["delay_ns"] for x in ok)
        offs = [x["code_off_lsb"] for x in ok]
        row["code_off_mean_lsb"] = float(np.mean(offs))
        row["code_off_spread_lsb"] = max(offs) - min(offs)
        row["fall_max_ns"] = max(x["fall_ns"] for x in ok)
        row["alpha"] = float(np.mean([x["alpha"] for x in ok]))
        row["kick_mv"] = float(np.mean([x["kick_mv"] for x in ok]))
        row["p_ramp_uw"] = float(np.mean([x["p_ramp_uw"] for x in ok]))

    metrics = sorted({k for r in table.values() for k in r})
    with open(os.path.join(DATA, "pex_compare.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["corner", "metric"] + list(DUTS) + [f"{d}_minus_pre" for d in list(DUTS)[1:]])
        for c in CORNERS:
            for m in metrics:
                vals = [table[(d, c)].get(m) for d in DUTS]
                dl = [(v - vals[0]) if (v is not None and vals[0] is not None) else None for v in vals[1:]]
                w.writerow([c, m] + [f"{v:.6g}" if v is not None else "" for v in vals]
                           + [f"{v:.6g}" if v is not None else "" for v in dl])
    for (d, c), row in table.items():
        for m, v in sorted(row.items()):
            print(f"pex_{d}_{c}_{m} = {v:.6g}")
    for d in os.environ.get("PEX_SENS", "sk").split():
        if d in DUTS and dcr[(d, "tt")]["ok"]:
            sensitivity(d, dcr[(d, "tt")]["vtrip"])


# ---------------------------------------------------------------- what the delay is made of
SENS_NETS = ("outa", "left", "tail", "inn", "inp", "outb", "outc", "dout", "ibias")
SENS_LEVEL = 128.5
#- single capacitor pairs: the plate's, across a stage, each moving node to
#- the supplies (vss / vdd: that net's capacitance to that rail)
SENS_PAIRS = (("inp", "left"), ("inp", "tail"), ("inp", "inn"), ("inp", "ibias"), ("inp", "vss"),
              ("inp", "vdd"), ("inp", "outa"), ("inp", "outb"), ("inp", "outc"), ("inp", "dout"),
              ("outa", "outb"), ("outb", "outc"), ("outc", "dout"), ("outa", "left"),
              ("outa", "tail"), ("outa", "vss"), ("outa", "vdd"), ("outa", "inn"),
              ("outb", "vss"), ("outb", "vdd"), ("outc", "vss"), ("outc", "vdd"),
              ("dout", "vss"), ("dout", "vdd"), ("outb", "dout"), ("outa", "outc"))


def sensitivity(dut, vtrip):
    """Typical-corner delay of an extracted DUT with one thing taken out at a
    time: the wiring capacitors of one net, all of them, the dummy fingers,
    the drawn junction geometry (replaced by the pre-layout netlist's
    0.18 um expressions). REPORTED, never a verdict: it says where the
    delay added by the layout comes from. Prints pex_sens_<dut>_* lines."""
    src = open(DUTS[dut]).read().splitlines()

    def is_c(line, net=None):
        t = line.split()
        return bool(t) and t[0][0] in "Cc" and (net is None or net in t[1:3])

    def prejunc(line):
        t = line.split()
        if not t or t[0][0] not in "Xx" or t[0].upper().startswith("XDUM"):
            return line
        p = {k.lower(): v for k, v in (s.split("=", 1) for s in t[6:] if "=" in s)}
        w, nf = float(p["w"].rstrip("u")) * 1e-6, int(p["nf"])
        nd, ns = (nf + 1) // 2, (nf + 2) // 2
        p.update({"ad": f"{nd * w / nf * 0.18e-6:.6g}", "as": f"{ns * w / nf * 0.18e-6:.6g}",
                  "pd": f"{2 * nd * (w / nf + 0.18e-6):.6g}", "ps": f"{2 * ns * (w / nf + 0.18e-6):.6g}"})
        return " ".join(t[:6] + [f"{k}={v}" for k, v in p.items()])

    variants = {"base": src,
                "nowire": [s for s in src if not is_c(s)],
                "nodummies": [s for s in src if not s.upper().startswith("XDUM")],
                "prejunction": [prejunc(s) for s in src]}
    for n in SENS_NETS:
        variants["no_" + n] = [s for s in src if not is_c(s, n)]
    #- one capacitor pair at a time (vss / vdd: that net's capacitance to ground)
    for a, b in SENS_PAIRS:
        variants[f"pair_{a}_{b}"] = [s for s in src if not (is_c(s, a) and is_c(s, b))]
    os.makedirs(os.path.join(WORK, "sens", dut), exist_ok=True)
    labels = {}
    for tag, lines in variants.items():
        path = os.path.join(WORK, "sens", dut, tag + ".spice")
        with open(path, "w") as fo:
            fo.write("\n".join(lines) + "\n")
        labels[tag] = f"sens_{dut}_{tag}"
        DUTS[labels[tag]] = path
    with ThreadPoolExecutor(JOBS) as ex:
        res = dict(zip(variants, ex.map(lambda t: tran(labels[t], "tt", SENS_LEVEL, vtrip), variants)))
    for lab in labels.values():
        del DUTS[lab]
    if not res["base"]["ok"]:
        print(f"pex_sens_{dut}_ok = 0")
        return
    base = res["base"]["delay_ns"]
    print(f"pex_sens_{dut}_ok = 1")
    print(f"pex_sens_{dut}_base_delay_ns = {base:.4f}")
    for tag, r in res.items():
        if tag != "base" and r["ok"]:
            print(f"pex_sens_{dut}_{tag}_delta_ns = {r['delay_ns'] - base:+.4f}")


if __name__ == "__main__":
    main()
