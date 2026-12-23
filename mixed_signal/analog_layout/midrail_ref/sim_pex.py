#!/usr/bin/env python3
"""Pre-layout vs PEX verification suite for analog_layout/midrail_ref (cell midref).

Runs BOTH pre-layout (mixed_signal/midrail_ref/midref.spice, untouched) and
post-layout PEX (build/midref_pex.spice) through the exact same ngspice benches
(op, opdev + dummy-off, kick + waves, noise + PSD, cmp, mc x2, mchr, plus 6-stage
physical ablation including kpex 2.5D CC cross-check).

Outputs land exclusively in analog_layout/midrail_ref/data/{pre,pex,sens}/ and
build/sim_pex.txt without touching mixed_signal/midrail_ref/data/.

    ./run_pex.sh
    PHASES="op opdev kick noise cmp sens" ./run_pex.sh
"""

import csv
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
MS = os.path.dirname(ANALOG_LAYOUT)
MR_BLK = os.path.join(MS, "midrail_ref")
BUILD = os.path.join(HERE, "build")
DATA = os.path.join(HERE, "data")
WORK = os.path.join(HERE, "work_sim")

sys.path.insert(0, MR_BLK)
import bench as S  # noqa: E402

JOBS = int(os.environ.get("JOBS", "12"))
N_MC = int(os.environ.get("N_MC", "200"))
PHASES = os.environ.get("PHASES", "op opdev kick noise cmp mc mchr sens").split()
TARGETS = os.environ.get("TARGETS", "pre pex").split()

CELLS = [(c, t, v) for c in S.CORNERS for t in S.TEMPS for v in S.VDD_SET]
SEED_BASE = 20261007
OPDEV_FREQ = 1e6

PRE_SPICE = os.path.join(MR_BLK, "midref.spice")
PEX_SPICE = os.path.join(BUILD, "midref_pex.spice")
KPEX_SPICE = os.path.join(BUILD, "midref_pex_kpex.spice")
I_F = S.I_F

CMP_RUNS = [
    ("a", 0.15, 1, 0), ("b", 0.15, 0, 0), ("c1", 0.15, 1, 1), ("c2", 0.15, 1, 2),
    ("lo_a", 0.012, 1, 0), ("lo_c1", 0.012, 1, 1), ("lo_c2", 0.012, 1, 2),
]


def ngspice(d: str, deck: str, timeout: int = 900) -> str:
    log = os.path.join(d, deck.replace(".spice", ".log"))
    try:
        subprocess.run(["ngspice", "-b", deck], cwd=d, stdout=open(log, "w"),
                       stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired:
        return ""
    return open(log, errors="replace").read()


def rundir(tag: str, name: str, netlist_text: str) -> str:
    d = os.path.join(WORK, tag, name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, ".spiceinit"), "w").write("set num_threads=1\n")
    open(os.path.join(d, "dut.spice"), "w").write(netlist_text)
    return d


def adapt_op_deck(deck: str, flat: bool) -> str:
    if not flat:
        return deck
    deck = deck.replace("@m.xb.xb.", "@m.xb.")
    deck = deck.replace("v(xb.xb.p)", "v(xb.p)")
    deck = deck.replace("v(xb.xb.n)", "v(xb.n)")
    return deck


def adapt_noise_deck(deck: str, flat: bool) -> str:
    if not flat:
        return deck
    return deck.replace(
        "XD vin vdd 0 midref_div\nXB out vin ib vdd 0 midref_buf",
        "XB out vin ib vdd 0 midref_tap",
    )


def adapt_mchr_deck(deck: str, flat: bool) -> str:
    if not flat:
        return deck
    return deck.replace(
        "XD vin vdd 0 midref_div\nXB out vin ib vdd 0 midref_buf",
        "XB out ib vdd 0 midref",
    )


def kick_subs(i_f: float, cell, prefix: str = "k"):
    c, t, v = cell
    return dict(S.cell_subs(cell), IF="%.6g" % i_f, P=prefix,
                TOP1="%.4f" % (v / 2 + 1.34), TOP2="%.4f" % (v / 2 + 0.10))


def cmp_deck(i_f: float, vdrop: float, src: int, agg: int, v0: float) -> str:
    top = {0: S.VDD / 2 + 1.34, 1: S.VDD / 2 + 1.34, 2: S.VDD / 2 + 0.10}[agg]
    vfe = {0: 2.0, 1: 2.0, 2: 0.5}[agg]
    return S.fill("tb_cmp.spice", dict(
        IF="%.6g" % i_f, VDROP="%g" % vdrop, SRC_B=2 * src, SRC_I=2 * (1 - src),
        V0="%.9g" % v0, AGGON=1 if agg else 0, TOPA0="%.4f" % top, VFEA1="%g" % vfe,
    ))


# ------------------------------------------------------------------ 1. OP (45 PVT + 6 bias span)
def run_op(tag: str, net_text: str, flat: bool, out_dir: str, checks: list):
    jobs = [(c, t, 1.0) for c in S.CORNERS for t in S.TEMPS] + [
        ("typical", 27, S.BIAS_LO), ("typical", 27, S.BIAS_HI),
    ]

    def one(j):
        c, t, bs = j
        d = rundir(tag, f"op_{c}_{t}_{bs:g}", net_text)
        dk = S.fill("tb_op.spice", dict(
            CORNER=c, MIMCORNER=c if c in ("ff", "ss") else "typical",
            TEMP=t, IF="%.6g" % (I_F * bs), TAG=f"{c} {t} {bs:g}",
        ))
        dk = adapt_op_deck(dk, flat)
        open(os.path.join(d, "op.spice"), "w").write(dk)
        txt = ngspice(d, "op.spice")
        ops = [(m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4)),
                [float(x) for x in m.group(5).split()])
               for m in re.finditer(r"^OP (\S+) (\S+) (\S+) (\S+) (.*)$", txt, re.M)]
        opxs = [(m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4)),
                 [float(x) for x in m.group(5).split()])
                for m in re.finditer(r"^OPX (\S+) (\S+) (\S+) (\S+) (.*)$", txt, re.M)]
        return ops, opxs

    with ThreadPoolExecutor(JOBS) as ex:
        res = list(ex.map(one, jobs))
    rows = [r for ops, _ in res for r in ops]
    opx_map = {(r[0], r[1], r[2], r[3]): r[4] for _, opxs in res for r in opxs}
    nom = [r for r in rows if r[2] == 1.0]
    A = np.array([r[4] for r in rows])
    N = np.array([r[4] for r in nom])

    def chk(ok, msg):
        checks.append((ok, msg))
        print(f"  {'PASS' if ok else 'FAIL'}: [{tag}] {msg}")

    chk(len(nom) == 45, f"op: {len(nom)} of 45 PVT cells solved (+ {len(rows) - len(nom)} bias-span)")
    names = ("followers M1/M4", "IB sources XMIB/XMIT", "output diodes M2/M5")
    hr_summary = {}
    for (a, b), nm, key in zip(((0, 1), (2, 3), (4, 5)), names, ("followers", "ib_sources", "diodes")):
        k = int(np.argmin(np.minimum(A[:, a], A[:, b])))
        val = float(np.min(A[:, [a, b]]))
        cell_str = f"{rows[k][0]}/{rows[k][1]:g}C/{rows[k][3]:g}V/{rows[k][2]:g}x"
        hr_summary[key] = dict(min_v=round(val, 5), worst_cell=cell_str)
        chk(val >= 0.0, f"op headroom {nm}: worst {val:+.4f} V at {cell_str} (>= 0)")

    k_sh = int(np.argmin(np.minimum(A[:, 6], A[:, 7])))
    sh_min = float(np.min(A[:, [6, 7]]))
    sh_cell = f"{rows[k_sh][0]}/{rows[k_sh][1]:g}C/{rows[k_sh][3]:g}V/{rows[k_sh][2]:g}x"
    k_err = int(np.argmax(np.abs(N[:, 8])))
    err_worst = float(N[k_err, 8])
    err_cell = f"{nom[k_err][0]}/{nom[k_err][1]:g}C/{nom[k_err][3]:g}V"
    chk(abs(err_worst) <= S.VERR_MAX,
        f"op VDD/2 error: worst {err_worst * 1e3:+.3f} mV at {err_cell} (bound 50 mV)")

    typ = [r for r in rows if r[0] == "typical" and r[1] == 27 and r[2] == 1.0 and r[3] == 3.3][0]
    typ_opx = opx_map.get(("typical", 27.0, 1.0, 3.3), [0.0] * 6)

    # Write pvt_op.csv
    with open(os.path.join(out_dir, "pvt_op.csv"), "w", newline="") as h:
        w = csv.writer(h)
        w.writerow(["corner", "temp", "bias", "vdd", "hr_f_mv", "hr1_mv", "hr4_mv",
                    "hr_ib_mv", "hr_diode_mv", "hr_shunt_mv", "err_mv", "isup_ua", "tap_err_mv"])
        for c, t, bs, vdd, vals in rows:
            ox = opx_map.get((c, t, bs, vdd), [0.0] * 6)
            w.writerow([c, f"{t:g}", f"{bs:g}", f"{vdd:g}",
                        f"{1e3 * min(vals[0], vals[1]):.4f}",
                        f"{1e3 * vals[0]:.4f}", f"{1e3 * vals[1]:.4f}",
                        f"{1e3 * min(vals[2], vals[3]):.4f}",
                        f"{1e3 * min(vals[4], vals[5]):.4f}",
                        f"{1e3 * min(vals[6], vals[7]):.4f}",
                        f"{1e3 * vals[8]:.4f}", f"{1e6 * vals[9]:.4f}",
                        f"{1e3 * ox[5]:.4f}"])

    return dict(
        n_pvt=len(nom),
        n_total=len(rows),
        err_typ_mv=round(typ[4][8] * 1e3, 4),
        err_worst_mv=round(err_worst * 1e3, 4),
        err_worst_cell=err_cell,
        isup_typ_ua=round(typ[4][9] * 1e6, 4),
        power_typ_uw=round(typ[4][9] * 3.3e6, 3),
        isup_max_ua=round(float(np.max(N[:, 9])) * 1e6, 4),
        headroom=hr_summary,
        shunt_min_v=round(sh_min, 5),
        shunt_worst_cell=sh_cell,
        typ_vp_v=round(typ_opx[3], 5),
        typ_vn_v=round(typ_opx[4], 5),
        typ_tap_err_mv=round(typ_opx[5] * 1e3, 4),
    )


# ------------------------------------------------------------------ 2. OPDEV + Dummy-Off Check
def run_opdev(tag: str, net_text: str, flat: bool, out_dir: str, checks: list):
    mos_names = ["xmbn", "xmbn2", "xmbp", "xmit", "xmib", "xm3", "xm1", "xm2", "xm6", "xm4", "xm5"]
    pfx = "@m.xb." if flat else "@m.xb.xb."
    # Find dummy devices in PEX netlist
    dum_names = []
    if flat:
        in_sub = False
        for ln in net_text.splitlines():
            s = ln.strip()
            if s.lower().startswith(".subckt midref "):
                in_sub = True
                continue
            if in_sub and s.lower().startswith(".ends"):
                break
            if in_sub and s.upper().startswith("XDUM"):
                dum_names.append(s.split()[0].lower())

    # Passive replicas matching this netlist's exact drawn geometry
    if flat:
        rep = [
            "VRXRT rxrt 0 1.65",
            "XRT0R rxrt rt1r 0 ppolyf_u_3k r_width=1u r_length=16.245u",
            "XRT1R rt1r rt2r 0 ppolyf_u_3k r_width=1u r_length=16.245u",
            "XRT2R rt2r rt3r 0 ppolyf_u_3k r_width=1u r_length=16.245u",
            "XRT3R rt3r 0 0 ppolyf_u_3k r_width=1u r_length=16.245u",
            "VRXRB rxrb 0 1.65",
            "XRB0R rxrb rb1r 0 ppolyf_u_3k r_width=1u r_length=16.245u",
            "XRB1R rb1r rb2r 0 ppolyf_u_3k r_width=1u r_length=16.245u",
            "XRB2R rb2r rb3r 0 ppolyf_u_3k r_width=1u r_length=16.245u",
            "XRB3R rb3r 0 0 ppolyf_u_3k r_width=1u r_length=16.245u",
            "VCXCD cxcd 0 dc 0 ac 1",
            "XCDR cxcd 0 cap_mim_2f0_m4m5_noshield c_width=11.7u c_length=11.7u",
            "VCXCT cxct 0 dc 0 ac 1",
            "XCTR cxct 0 cap_mim_2f0_m4m5_noshield c_width=5u c_length=5u",
        ]
    else:
        rep = [
            "VRXRT rxrt 0 1.65",
            "XRTR rxrt 0 0 ppolyf_u_3k r_width=1u r_length=64.98u",
            "VRXRB rxrb 0 1.65",
            "XRBR rxrb 0 0 ppolyf_u_3k r_width=1u r_length=64.98u",
            "VCXCD cxcd 0 dc 0 ac 1",
            "XCDR cxcd 0 cap_mim_2f0_m4m5_noshield c_width=11.7u c_length=11.7u",
            "VCXCT cxct 0 dc 0 ac 1",
            "XCTR cxct 0 cap_mim_2f0_m4m5_noshield c_width=5u c_length=5u",
        ]

    lets, fields = [], []
    for name in mos_names:
        for q in ("id", "gm", "vgs", "vds", "vdsat", "vth"):
            lets.append(f"let {name}_{q} = {pfx}{name}.m0[{q}]")
            fields.append(f"$&{name}_{q}")
    dum_lets, dum_fields = [], []
    for dn in dum_names:
        dum_lets.append(f"let d_{dn} = abs({pfx}{dn}.m0[id])")
        dum_fields.append(f"$&d_{dn}")

    deck = (
        "* midref device operating point + dummy-off check\n"
        ".include /foss/pdks/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
        ".lib /foss/pdks/gf180mcuD/libs.tech/ngspice/sm141064.ngspice typical\n"
        ".lib /foss/pdks/gf180mcuD/libs.tech/ngspice/sm141064.ngspice res_typical\n"
        ".lib /foss/pdks/gf180mcuD/libs.tech/ngspice/sm141064.ngspice mimcap_typical\n"
        f".temp 27\n.include dut.spice\nVDD_SOURCE vdd 0 3.3\nIREF vdd ib {I_F:.6g}\n"
        "XB out ib vdd 0 midref\n"
        + "\n".join(rep) + "\n.control\nset num_threads=1\nop\n"
        + "\n".join(lets + dum_lets) + "\n"
        + "let r_xrt = 1.65 / abs(i(vrxrt))\nlet r_xrb = 1.65 / abs(i(vrxrb))\n"
        + "let vout = v(out)\nlet vtap = v(xb.vin)\nlet isup = -i(VDD_SOURCE)\n"
        + 'echo "OPDEV ' + " ".join(fields) + '"\n'
        + 'echo "OPRES $&r_xrt $&r_xrb $&vout $&vtap $&isup"\n'
        + (f'echo "OPDUM {" ".join(dum_fields)}"\n' if dum_names else "")
        + f"ac lin 1 {OPDEV_FREQ:g} {OPDEV_FREQ:g}\n"
        + f"let c_xcd = abs(imag(i(vcxcd))) / (2 * pi * {OPDEV_FREQ:g})\n"
        + f"let c_xct = abs(imag(i(vcxct))) / (2 * pi * {OPDEV_FREQ:g})\n"
        + 'echo "OPCAP $&c_xcd $&c_xct"\nquit\n.endc\n.end\n'
    )
    d = rundir(tag, "opdev", net_text)
    open(os.path.join(d, "opdev.spice"), "w").write(deck)
    txt = ngspice(d, "opdev.spice")
    m1 = re.search(r"^OPDEV (.*)$", txt, re.M)
    m2 = re.search(r"^OPRES (.*)$", txt, re.M)
    m3 = re.search(r"^OPCAP (.*)$", txt, re.M)
    m4 = re.search(r"^OPDUM (.*)$", txt, re.M)
    v = [float(x) for x in m1.group(1).split()]
    rv = [float(x) for x in m2.group(1).split()]
    cv = [float(x) for x in m3.group(1).split()]

    devs = {}
    with open(os.path.join(out_dir, "op_devices.csv"), "w", newline="") as h:
        w = csv.writer(h)
        w.writerow(["dev", "id_ua", "gm_us", "gmid", "vgs_v", "vds_v", "vdsat_v", "vth_v"])
        for k, name in enumerate(mos_names):
            idv, gm, vgs, vds, vdsat, vth = v[6 * k:6 * k + 6]
            gmid = abs(gm) / abs(idv) if idv else float("nan")
            devs[name] = dict(id_ua=round(abs(idv) * 1e6, 4), gmid=round(gmid, 3),
                              vds_v=round(abs(vds), 4), vdsat_v=round(abs(vdsat), 4))
            w.writerow([name, f"{abs(idv) * 1e6:.5f}", f"{abs(gm) * 1e6:.5f}", f"{gmid:.4f}",
                        f"{abs(vgs):.5f}", f"{abs(vds):.5f}", f"{abs(vdsat):.5f}", f"{abs(vth):.5f}"])

    ok_opdev = len(devs) == 11 and all(np.isfinite(x["gmid"]) for x in devs.values())
    checks.append((ok_opdev, f"opdev: 11 MOS, 2 res, 2 MIM read at bench bias"))
    print(f"  {'PASS' if ok_opdev else 'FAIL'}: [{tag}] opdev: R_XRT={rv[0]/1e3:.3f} k, R_XRB={rv[1]/1e3:.3f} k, "
          f"C_XCD={cv[0]*1e15:.2f} fF, C_XCT={cv[1]*1e15:.2f} fF")

    dum_max_pa = None
    if dum_names and m4:
        dvals = [float(x) * 1e12 for x in m4.group(1).split()]
        dum_max_pa = max(dvals)
        ok_dum = dum_max_pa < 1.0
        checks.append((ok_dum, f"dummy-off leakage ({len(dvals)} groups, 18 fingers): max {dum_max_pa:.4f} pA (< 1.0 pA)"))
        print(f"  {'PASS' if ok_dum else 'FAIL'}: [{tag}] dummy-off: max |Id| = {dum_max_pa:.4f} pA ({len(dvals)} groups)")

    return dict(
        devices=devs,
        r_xrt_kohm=round(rv[0] / 1e3, 4),
        r_xrb_kohm=round(rv[1] / 1e3, 4),
        c_xcd_ff=round(cv[0] * 1e15, 3),
        c_xct_ff=round(cv[1] * 1e15, 3),
        vout_v=round(rv[2], 6),
        vtap_v=round(rv[3], 6),
        isup_ua=round(rv[4] * 1e6, 4),
        dummy_groups=len(dum_names),
        dummy_max_pa=round(dum_max_pa, 5) if dum_max_pa is not None else None,
    )


# ------------------------------------------------------------------ 3. KICK (47 cells x 2 cases + typ waveforms)
def run_kick(tag: str, net_text: str, flat: bool, out_dir: str, checks: list):
    jobs = [(cell, 1.0) for cell in CELLS] + [
        (("typical", 27, 3.3), S.BIAS_LO), (("typical", 27, 3.3), S.BIAS_HI),
    ]

    def one(j):
        cell, bs = j
        d = rundir(tag, "kick_%s_%g_%g_%g" % (cell + (bs,)), net_text)
        open(os.path.join(d, "kick.spice"), "w").write(S.fill("tb_kick.spice", kick_subs(I_F * bs, cell)))
        return cell, bs, S.grab(ngspice(d, "kick.spice"))

    with ThreadPoolExecutor(JOBS) as ex:
        res = list(ex.map(one, jobs))

    worst_ts, worst_rr, nok, rows = 0.0, 0.0, 0, []
    worst_ts_cell = ""
    for cell, bs, r in res:
        ok = True
        for c in (1, 2):
            pk = r.get(f"k_c{c}_pkr_mv", np.nan)
            ts = r.get(f"k_c{c}_tsr_ns", 0.0 if pk == pk and pk < S.EPS * 1e3 else np.nan)
            rr = max(r.get(f"k_c{c}_rr250_mv", np.nan), r.get(f"k_c{c}_rr300_mv", np.nan))
            q = abs(r.get(f"k_c{c}_qk_fc", 0.0))
            ok &= ts <= S.TS_MAX * 1e9 and rr <= S.EPS * 1e3 and q >= 50
            if np.nan_to_num(ts, nan=1e9) > worst_ts:
                worst_ts = float(np.nan_to_num(ts, nan=1e9))
                worst_ts_cell = f"{cell[0]}/{cell[1]:g}C/{cell[2]:g}V/{bs:g}x/c{c}"
            worst_rr = max(worst_rr, float(np.nan_to_num(rr, nan=1e9)))
            rows.append(dict(corner=cell[0], temp=cell[1], vdd=cell[2], bias=bs, case=c,
                             pk_mv=float(pk), ts_ns=float(ts), rr_mv=float(rr),
                             q_fc=float(r.get(f"k_c{c}_qk_fc", np.nan))))
        nok += int(ok)

    ok_k = nok == len(jobs)
    checks.append((ok_k, f"kick: {nok}/{len(jobs)} cells pass both S2 cases; worst t_s={worst_ts:.2f} ns ({worst_ts_cell}, <=250), rr={worst_rr:.4f} mV (<=2.93)"))
    print(f"  {'PASS' if ok_k else 'FAIL'}: [{tag}] kick: {nok}/{len(jobs)} pass, worst t_s={worst_ts:.2f} ns ({worst_ts_cell}), worst rr={worst_rr:.4f} mV")

    with open(os.path.join(out_dir, "pvt_kick.csv"), "w", newline="") as h:
        w = csv.writer(h)
        w.writerow(["corner", "temp", "vdd", "bias", "case", "pk_mv", "ts_ns", "rr_mv", "q_fc"])
        for x in rows:
            w.writerow([x["corner"], f"{x['temp']:g}", f"{x['vdd']:g}", f"{x['bias']:g}", x["case"],
                        f"{x['pk_mv']:.4f}", f"{x['ts_ns']:.3f}", f"{x['rr_mv']:.6f}", f"{x['q_fc']:.3f}"])

    # Capture typical S2 kick waveforms (including internal tap v(xr.vin)) for plotting
    d_w = rundir(tag, "kick_wave_typ", net_text)
    dk = S.fill("tb_kick.spice", kick_subs(I_F, ("typical", 27, 3.3)))
    dk = dk.replace("set num_threads=1\n", "set num_threads=1\nset wr_singlescale\n")
    dk = dk.replace("meas tran v0r avg v(vref) from=0.8u to=0.99u",
                    "wrdata wave_c1.txt v(vref) v(top) v(bot) i(vsns) v(xr.vin)\nmeas tran v0r avg v(vref) from=0.8u to=0.99u", 1)
    idx2 = dk.rfind("meas tran v0r avg v(vref) from=0.8u to=0.99u")
    dk = dk[:idx2] + "wrdata wave_c2.txt v(vref) v(top) v(bot) i(vsns) v(xr.vin)\n" + dk[idx2:]
    open(os.path.join(d_w, "wave.spice"), "w").write(dk)
    ngspice(d_w, "wave.spice")
    tap_kick_mv = {}
    for case in (1, 2):
        arr = np.loadtxt(os.path.join(d_w, f"wave_c{case}.txt"))
        t_ns = (arr[:, 0] - 1e-6) * 1e9
        v0 = float(np.mean(arr[(arr[:, 0] >= 0.8e-6) & (arr[:, 0] <= 0.99e-6), 1]))
        vt0 = float(np.mean(arr[(arr[:, 0] >= 0.8e-6) & (arr[:, 0] <= 0.99e-6), 5]))
        tap_kick_mv[f"c{case}"] = round(float(np.max(np.abs(arr[arr[:, 0] >= 1e-6, 5] - vt0)) * 1e3), 3)
        mask = (t_ns >= -10.0) & (t_ns <= 120.0)
        sel = arr[mask]
        # Downsample tail nicely while keeping full dense resolution on [-5, +35 ns]
        t_sel = (sel[:, 0] - 1e-6) * 1e9
        keep = ((t_sel >= -5.0) & (t_sel <= 35.0)) | (np.arange(len(t_sel)) % 4 == 0)
        with open(os.path.join(out_dir, f"wave_kick_c{case}.csv"), "w", newline="") as h:
            w = csv.writer(h)
            w.writerow(["t_ns", "dvref_mv", "dvin_mv", "i_ua"])
            for row in sel[keep]:
                w.writerow([f"{(row[0] - 1e-6) * 1e9:.4f}", f"{(row[1] - v0) * 1e3:.4f}",
                            f"{(row[5] - vt0) * 1e3:.4f}", f"{row[4] * 1e6:.4f}"])

    typ = {x["case"]: x for x in rows if x["corner"] == "typical" and x["temp"] == 27 and x["vdd"] == 3.3 and x["bias"] == 1.0}
    return dict(
        nok=nok, n_total=len(jobs),
        ts_worst_ns=round(worst_ts, 3),
        ts_worst_cell=worst_ts_cell,
        rr_worst_mv=round(worst_rr, 5),
        pk_worst_mv=round(max(x["pk_mv"] for x in rows), 3),
        typ_c1=dict(pk_mv=round(typ[1]["pk_mv"], 3), ts_ns=round(typ[1]["ts_ns"], 3),
                    rr_mv=round(typ[1]["rr_mv"], 5), q_fc=round(typ[1]["q_fc"], 2),
                    tap_pk_mv=tap_kick_mv["c1"]),
        typ_c2=dict(pk_mv=round(typ[2]["pk_mv"], 3), ts_ns=round(typ[2]["ts_ns"], 3),
                    rr_mv=round(typ[2]["rr_mv"], 5), q_fc=round(typ[2]["q_fc"], 2),
                    tap_pk_mv=tap_kick_mv["c2"]),
    )


# ------------------------------------------------------------------ 4. NOISE (3 corners + typ PSD)
def run_noise(tag: str, net_text: str, flat: bool, out_dir: str, checks: list):
    cells = [("typical", 27, 3.3), ("ss", 85, 3.0), ("ff", 0, 3.6)]
    out = {}
    for c, t, v in cells:
        d = rundir(tag, f"noise_{c}_{t}_{v:g}", net_text)
        txt = S.fill("tb_noise.spice", dict(IF="%.6g" % I_F))
        txt = txt.replace("sm141064.ngspice typical", f"sm141064.ngspice {c}") \
                 .replace("mimcap_typical", "mimcap_" + (c if c in ("ff", "ss") else "typical")) \
                 .replace("VDD_SOURCE vdd 0 3.3", f".temp {t}\nVDD_SOURCE vdd 0 {v:g}")
        txt = adapt_noise_deck(txt, flat)
        open(os.path.join(d, "noise.spice"), "w").write(txt)
        ngspice(d, "noise.spice")
        r = S.noise_from_files(d)
        key = f"{c}_{t}_{v:g}".replace(".", "p")
        ok = bool(r) and r["nz_lsb"] <= S.NOISE_MAX_LSB
        checks.append((ok, f"noise {c}/{t}C/{v:g}V: {r['nz_lsb']:.5f} LSB (<= 0.080), out={r['nz_out_uv']:.2f} uV, div={r['nz_tap_out_uv']:.2f} uV"))
        print(f"  {'PASS' if ok else 'FAIL'}: [{tag}] noise {c}/{t}C/{v:g}V: {r['nz_lsb']:.5f} LSB (v2={r['nz_two_lsb']:.5f}), "
              f"out={r['nz_out_uv']:.2f} uV, div={r['nz_tap_out_uv']:.2f} uV")
        out[key] = {k: round(val, 5) for k, val in r.items()}
        if c == "typical":
            a_out = S.read_xy(os.path.join(d, "nz_out.txt"))
            a_tap = S.read_xy(os.path.join(d, "nz_tap.txt"))
            a_ac = S.read_xy(os.path.join(d, "ac.txt"))
            f = a_out[:, 0]
            s_out = a_out[:, 1]
            s_tap = np.interp(f, a_tap[:, 0], a_tap[:, 1])
            ratio = np.interp(f, a_ac[:, 0], a_ac[:, 1] / np.maximum(a_ac[:, 2], 1e-30))
            with open(os.path.join(out_dir, "noise_psd.csv"), "w", newline="") as h:
                w = csv.writer(h)
                w.writerow(["freq_hz", "out_nv_rthz", "tap_out_nv_rthz"])
                for fi, so, st, rt in zip(f, s_out, s_tap, ratio):
                    w.writerow([f"{fi:.6g}", f"{so * 1e9:.5f}", f"{min(st * rt, so) * 1e9:.5f}"])
    return out


# ------------------------------------------------------------------ 5. CMP (ADR 0033 11-dev comparator, 7 runs)
def run_cmp(tag: str, net_text: str, out_dir: str, checks: list):
    def one(name, vdrop, src, agg, v0):
        d = rundir(tag, "cmp_" + name, net_text)
        open(os.path.join(d, "cmp.spice"), "w").write(cmp_deck(I_F, vdrop, src, agg, v0))
        return name, S.grab(ngspice(d, "cmp.spice"))

    a = one("a", 0.15, 1, 0, S.VDD / 2)[1]
    v0 = a["cmp_v0_v"]
    with ThreadPoolExecutor(JOBS) as ex:
        r = dict(ex.map(lambda x: one(*x, v0), [x for x in CMP_RUNS if x[0] != "a"]))
    r["a"] = a
    td = {n: r[n]["cmp_td_ns"] for n in r}
    dt = (td["a"] - td["b"]) / 50.0
    ok1 = abs(dt) <= S.CMP_DT_MAX
    ok2 = r["a"]["cmp_pkpre_uv"] <= S.LSB / 4 * 1e6
    checks.append((ok1, f"cmp trip shift: {dt:+.5f} LSB (td={td['a']:.2f} vs {td['b']:.2f} ns, <= 0.05)"))
    checks.append((ok2, f"cmp node pre-trip 200 ns: {r['a']['cmp_pkpre_uv']:.2f} uV (<= 1465 uV; conv {r['a']['cmp_pkall_uv']:.1f} uV)"))
    print(f"  {'PASS' if ok1 else 'FAIL'}: [{tag}] cmp dt={dt:+.5f} LSB, pkpre={r['a']['cmp_pkpre_uv']:.2f} uV, pkall={r['a']['cmp_pkall_uv']:.1f} uV")

    holds = {}
    for lvl, base_k in (("mid_33p6", "a"), ("low_2", "lo_a")):
        pre = "" if base_k == "a" else "lo_"
        sh = [(td[pre + c] - td[base_k]) / 50.0 for c in ("c1", "c2")]
        ok_h = max(abs(x) for x in sh) <= S.XT_MAX_LSB
        checks.append((ok_h, f"cmp hold {lvl}: shift {sh[0]:+.5f} / {sh[1]:+.5f} LSB (<= 0.25)"))
        print(f"  {'PASS' if ok_h else 'FAIL'}: [{tag}] cmp hold {lvl}: shift={sh[0]:+.5f}/{sh[1]:+.5f} LSB, "
              f"doutmin={r[pre+'c1']['cmp_doutmin_v']:.3f}/{r[pre+'c2']['cmp_doutmin_v']:.3f} V")
        for c in ("c1", "c2"):
            x = r[pre + c]
            holds[pre + c] = dict(
                shift_lsb=round((td[pre + c] - td[base_k]) / 50.0, 6),
                pk_mv=round(x["cmp_pkhold_mv"], 3),
                doutmin_v=round(x["cmp_doutmin_v"], 4),
            )

    return dict(
        v0_v=round(v0, 6),
        td_buf_ns=round(td["a"], 4),
        td_ideal_ns=round(td["b"], 4),
        dt_lsb=round(dt, 6),
        pkpre_uv=round(r["a"]["cmp_pkpre_uv"], 3),
        pkall_uv=round(r["a"]["cmp_pkall_uv"], 2),
        holds=holds,
    )


# ------------------------------------------------------------------ 6 & 7. MC (200 draws x2) & MCHR (ff85, ss0)
def mc_draws(tag: str, net_text: str, tpl: str, subtag: str, subs: dict, pat: str, flat: bool):
    def one(k):
        d = rundir(tag, f"{subtag}_{k}", net_text)
        dk = S.fill(tpl, dict(subs, MM=0 if k == 0 else 1, SEED=SEED_BASE + k, K=k))
        if tpl == "tb_mchr.spice":
            dk = adapt_mchr_deck(dk, flat)
        open(os.path.join(d, "mc.spice"), "w").write(dk)
        m = re.search(pat, ngspice(d, "mc.spice"), re.M)
        return [float(x) for x in m.groups()] if m else None

    with ThreadPoolExecutor(JOBS) as ex:
        rows = list(ex.map(one, range(N_MC + 1)))
    return np.array([r for r in rows if r is not None])


def run_mc(tag: str, net_text: str, flat: bool, out_dir: str, checks: list):
    a = mc_draws(tag, net_text, "tb_mc.spice", "mc1", dict(
        CORNER="typical", MIMCORNER="typical", TEMP=27, VDD="3.3", IF="%.6g" % I_F), r"^MC (\S+) (\S+)$", flat)
    b = mc_draws(tag, net_text, "tb_mc.spice", "mc2", dict(
        CORNER="typical", MIMCORNER="typical", TEMP=27, VDD="3.3", IF="%.6g" % I_F), r"^MC (\S+) (\S+)$", flat)
    ok_n = a.shape[0] == N_MC + 1
    ok_rep = a.shape == b.shape and np.allclose(a, b, atol=1e-9)
    e = a[1:, 1]
    sig, mu = float(np.std(e, ddof=1)), float(np.mean(e))
    ok_var = sig > 0
    ok_bnd = abs(mu) + 3 * sig <= S.VERR_MAX
    checks.append((ok_n, f"mc: {a.shape[0] - 1}/{N_MC} draws solved"))
    checks.append((ok_rep, "mc: reproducible across 2 runs with identical seeds"))
    checks.append((ok_var, "mc: mismatch variation active (sigma > 0)"))
    checks.append((ok_bnd, f"mc typ: sigma={sig*1e3:.3f} mV, mean={mu*1e3:+.3f} mV, |mean|+3sig={(abs(mu)+3*sig)*1e3:.2f} mV (<=50)"))
    print(f"  {'PASS' if (ok_n and ok_rep and ok_var and ok_bnd) else 'FAIL'}: [{tag}] mc typ ({N_MC}): "
          f"mu={mu*1e3:+.3f} mV, sig={sig*1e3:.3f} mV, |mu|+3sig={(abs(mu)+3*sig)*1e3:.2f} mV, repro={ok_rep}")
    np.savetxt(os.path.join(out_dir, "mc_typ.csv"), a, delimiter=",", header="k,vout_err_v", comments="")
    return dict(
        n_draws=int(a.shape[0] - 1),
        repro=bool(ok_rep),
        nom_err_mv=round(float(a[0, 1]) * 1e3, 4),
        mean_mv=round(mu * 1e3, 4),
        sigma_mv=round(sig * 1e3, 4),
        abs_mean_3sig_mv=round((abs(mu) + 3 * sig) * 1e3, 3),
        sigma_v2pair_lsb=round(float(np.sqrt(2) * sig / S.ALPHA / S.LSB), 4),
        worst_abs_mv=round(float(np.max(np.abs(e))) * 1e3, 3),
    )


def run_mchr(tag: str, net_text: str, flat: bool, out_dir: str, checks: list):
    out = {}
    for c, t, v in (("ff", 85, 3.6), ("ss", 0, 3.0)):
        a = mc_draws(tag, net_text, "tb_mchr.spice", f"mchr_{c}_{t}", dict(
            CORNER=c, MIMCORNER=c, TEMP=t, VDD="%g" % v, IF="%.6g" % I_F), r"^HR (\S+) (\S+) (\S+) (\S+)$", flat)
        h = np.minimum(a[1:, 1], a[1:, 2])
        nbad = int(np.sum(h < 0))
        e = a[1:, 3]
        se, mu = float(np.std(e, ddof=1)), float(np.mean(e))
        ok_bnd = abs(mu) + 3 * se <= S.VERR_MAX
        checks.append((ok_bnd, f"mchr {c}/{t}C/{v:g}V: |mean|+3sig={(abs(mu)+3*se)*1e3:.2f} mV (<=50); triode={nbad}/{h.size}, hr_min={h.min():+.4f} V"))
        print(f"  {'PASS' if ok_bnd else 'FAIL'}: [{tag}] mchr {c}/{t}C/{v:g}V: mu={mu*1e3:+.3f}, sig={se*1e3:.3f}, "
              f"|mu|+3sig={(abs(mu)+3*se)*1e3:.2f} mV, triode={nbad}/{h.size}, hr_min={h.min():+.4f} V")
        np.savetxt(os.path.join(out_dir, f"mchr_{c}.csv"), a, delimiter=",",
                   header="k,hr1_v,hr4_v,vout_err_v", comments="")
        out[c] = dict(
            n_draws=int(h.size),
            nom_hr_mv=round(float(min(a[0, 1], a[0, 2])) * 1e3, 3),
            nom_err_mv=round(float(a[0, 3]) * 1e3, 4),
            hr_min_mv=round(float(h.min()) * 1e3, 3),
            hr_sigma_mv=round(float(np.std(h, ddof=1)) * 1e3, 3),
            triode_draws=nbad,
            mean_mv=round(mu * 1e3, 4),
            sigma_mv=round(se * 1e3, 4),
            abs_mean_3sig_mv=round((abs(mu) + 3 * se) * 1e3, 3),
            worst_abs_mv=round(float(np.max(np.abs(e))) * 1e3, 3),
        )
    return out


# ------------------------------------------------------------------ 8. 6-Stage Physical Ablation + Real Bias
def make_ablation_netlists() -> list[tuple[str, str, str, bool]]:
    """Build 6 progressive netlists:
      1. pre           (midref.spice untouched)
      2. +passives     (4x16.245 um folded R strips, no S/D; XCT is 5.00 um in both)
      3. +drawn_sd     (exact KLayout/Magic AS/AD/PS/PD, no dummies, CPEX=0)
      4. +dummies      (exact S/D + 18 hard-off dummies, CPEX=0)
      5. pex_magic     (primary Magic CC PEX)
      6. pex_kpex      (secondary kpex 2.5D CC cross-check)
    """
    pre_txt = open(PRE_SPICE).read()
    pex_txt = open(PEX_SPICE).read()
    kpex_txt = open(KPEX_SPICE).read()

    # Strip CPEX lines -> +dummies
    no_cpex = "\n".join(ln for ln in pex_txt.splitlines() if not ln.strip().upper().startswith("CPEX")) + "\n"
    # Strip CPEX + XDUM -> +drawn_sd
    no_dum = "\n".join(ln for ln in no_cpex.splitlines() if not ln.strip().upper().startswith("XDUM")) + "\n"
    # Strip ad/pd/as/ps/nrd/nrs from +drawn_sd -> +passives (4x16.245u R strips only)
    only_passives = re.sub(r"\s+(?:ad|pd|as|ps|nrd|nrs)=\S+", "", no_dum)

    return [
        ("pre",        "1. Pre-layout (schematic)",            pre_txt,       False),
        ("passives",   "2. +4-strip folded R",                 only_passives, True),
        ("drawn_sd",   "3. +Drawn MOS S/D (CPEX=0)",           no_dum,        True),
        ("dummies",    "4. +18 Hard-Off Dummies (CPEX=0)",     no_cpex,       True),
        ("pex_magic",  "5. PEX Magic CC (primary)",            pex_txt,       True),
        ("pex_kpex",   "6. PEX kpex 2.5D CC (cross-check)",    kpex_txt,      True),
    ]


def run_ablation(out_dir: str):
    stages = make_ablation_netlists()
    rows = []
    for key, label, net_txt, flat in stages:
        # OP typ & ff/85/3.6
        d_op = rundir("sens", f"{key}_op", net_txt)
        dk = adapt_op_deck(S.fill("tb_op.spice", dict(CORNER="typical", MIMCORNER="typical", TEMP=27, IF="%.6g" % I_F, TAG="typ 27 1")), flat)
        open(os.path.join(d_op, "op.spice"), "w").write(dk)
        txt = ngspice(d_op, "op.spice")
        ops = {float(m.group(4)): [float(x) for x in m.group(5).split()]
               for m in re.finditer(r"^OP (\S+) (\S+) (\S+) (\S+) (.*)$", txt, re.M)}
        v33 = ops[3.3]

        d_ff = rundir("sens", f"{key}_ff", net_txt)
        dk_ff = adapt_op_deck(S.fill("tb_op.spice", dict(CORNER="ff", MIMCORNER="ff", TEMP=85, IF="%.6g" % I_F, TAG="ff 85 1")), flat)
        open(os.path.join(d_ff, "op.spice"), "w").write(dk_ff)
        txt_ff = ngspice(d_ff, "op.spice")
        ops_ff = {float(m.group(4)): [float(x) for x in m.group(5).split()]
                  for m in re.finditer(r"^OP (\S+) (\S+) (\S+) (\S+) (.*)$", txt_ff, re.M)}
        hr_ff = min(ops_ff[3.6][0], ops_ff[3.6][1]) * 1e3

        # Kick typ + worst ss/85/3.0
        d_kt = rundir("sens", f"{key}_kt", net_txt)
        open(os.path.join(d_kt, "kick.spice"), "w").write(S.fill("tb_kick.spice", kick_subs(I_F, ("typical", 27, 3.3))))
        r_kt = S.grab(ngspice(d_kt, "kick.spice"))

        d_ks = rundir("sens", f"{key}_ks", net_txt)
        open(os.path.join(d_ks, "kick.spice"), "w").write(S.fill("tb_kick.spice", kick_subs(I_F, ("ss", 85, 3.0))))
        r_ks = S.grab(ngspice(d_ks, "kick.spice"))

        # Noise typ
        d_nz = rundir("sens", f"{key}_nz", net_txt)
        dk_nz = adapt_noise_deck(S.fill("tb_noise.spice", dict(IF="%.6g" % I_F)), flat)
        open(os.path.join(d_nz, "noise.spice"), "w").write(dk_nz)
        ngspice(d_nz, "noise.spice")
        r_nz = S.noise_from_files(d_nz)

        # CMP run A vs B
        d_ca = rundir("sens", f"{key}_ca", net_txt)
        open(os.path.join(d_ca, "cmp.spice"), "w").write(cmp_deck(I_F, 0.15, 1, 0, S.VDD / 2))
        ra = S.grab(ngspice(d_ca, "cmp.spice"))
        d_cb = rundir("sens", f"{key}_cb", net_txt)
        open(os.path.join(d_cb, "cmp.spice"), "w").write(cmp_deck(I_F, 0.15, 0, 0, ra["cmp_v0_v"]))
        rb = S.grab(ngspice(d_cb, "cmp.spice"))
        dt_lsb = (ra["cmp_td_ns"] - rb["cmp_td_ns"]) / 50.0

        row = dict(
            stage=key, label=label,
            err_typ_mv=round(v33[8] * 1e3, 4),
            power_uw=round(v33[9] * 3.3e6, 3),
            hr_ff85_mv=round(hr_ff, 3),
            kick_typ_pk_mv=round(max(r_kt["k_c1_pkr_mv"], r_kt["k_c2_pkr_mv"]), 3),
            kick_typ_ts_ns=round(max(r_kt["k_c1_tsr_ns"], r_kt["k_c2_tsr_ns"]), 3),
            kick_ss85_ts_ns=round(max(r_ks["k_c1_tsr_ns"], r_ks["k_c2_tsr_ns"]), 3),
            noise_typ_lsb=round(r_nz["nz_lsb"], 5),
            noise_out_uv=round(r_nz["nz_out_uv"], 2),
            noise_div_uv=round(r_nz["nz_tap_out_uv"], 2),
            cmp_dt_lsb=round(dt_lsb, 6),
            cmp_pkpre_uv=round(ra["cmp_pkpre_uv"], 2),
        )
        rows.append(row)
        print(f"  [sens] {label:36s}: err={row['err_typ_mv']:+.3f} mV, P={row['power_uw']:.2f} uW, "
              f"hr_ff={row['hr_ff85_mv']:.1f} mV, pk={row['kick_typ_pk_mv']:.1f} mV, "
              f"ts_typ={row['kick_typ_ts_ns']:.2f} ns, ts_ss={row['kick_ss85_ts_ns']:.2f} ns, "
              f"nz={row['noise_typ_lsb']:.5f} LSB, cmp_dt={row['cmp_dt_lsb']:+.5f} LSB")

    # Also test real bias_gen PEX typical output (11.1677 uA = 0.904x) on PEX midref!
    i_bg = 11.1677e-6
    d_bg = rundir("sens", "pex_real_bias_op", open(PEX_SPICE).read())
    dk_bg = adapt_op_deck(S.fill("tb_op.spice", dict(CORNER="typical", MIMCORNER="typical", TEMP=27, IF="%.6g" % i_bg, TAG="typ 27 bg")), True)
    open(os.path.join(d_bg, "op.spice"), "w").write(dk_bg)
    txt_bg = ngspice(d_bg, "op.spice")
    ops_bg = {float(m.group(4)): [float(x) for x in m.group(5).split()]
              for m in re.finditer(r"^OP (\S+) (\S+) (\S+) (\S+) (.*)$", txt_bg, re.M)}
    d_bgk = rundir("sens", "pex_real_bias_kick", open(PEX_SPICE).read())
    open(os.path.join(d_bgk, "kick.spice"), "w").write(S.fill("tb_kick.spice", kick_subs(i_bg, ("typical", 27, 3.3))))
    r_bgk = S.grab(ngspice(d_bgk, "kick.spice"))
    real_bias = dict(
        i_bias_ua=11.1677,
        err_typ_mv=round(ops_bg[3.3][8] * 1e3, 4),
        power_uw=round(ops_bg[3.3][9] * 3.3e6, 3),
        hr_typ_mv=round(min(ops_bg[3.3][0], ops_bg[3.3][1]) * 1e3, 3),
        kick_c1_pk_mv=round(r_bgk["k_c1_pkr_mv"], 3),
        kick_c1_ts_ns=round(r_bgk["k_c1_tsr_ns"], 3),
        kick_c2_pk_mv=round(r_bgk["k_c2_pkr_mv"], 3),
        kick_c2_ts_ns=round(r_bgk["k_c2_tsr_ns"], 3),
    )
    print(f"  [real_bias 11.17 uA on PEX]: err={real_bias['err_typ_mv']:+.3f} mV, P={real_bias['power_uw']:.2f} uW, "
          f"hr={real_bias['hr_typ_mv']:.1f} mV, kick_ts={max(real_bias['kick_c1_ts_ns'], real_bias['kick_c2_ts_ns']):.2f} ns")

    with open(os.path.join(out_dir, "ablation.json"), "w") as fo:
        json.dump(dict(stages=rows, real_bias_pex=real_bias), fo, indent=2)
    return rows, real_bias


def main():
    os.makedirs(WORK, exist_ok=True)
    for t in ("pre", "pex", "sens"):
        os.makedirs(os.path.join(DATA, t), exist_ok=True)

    summaries = {}
    for target in TARGETS:
        flat = (target == "pex")
        net_path = PEX_SPICE if flat else PRE_SPICE
        net_text = open(net_path).read()
        out_dir = os.path.join(DATA, target)
        checks = []
        print(f"\n================ [{target.upper()}] ({os.path.relpath(net_path, MS)}) ================")
        res = dict(target=target, netlist=os.path.relpath(net_path, MS))
        if "op" in PHASES:
            res["op"] = run_op(target, net_text, flat, out_dir, checks)
        if "opdev" in PHASES:
            res["opdev"] = run_opdev(target, net_text, flat, out_dir, checks)
        if "kick" in PHASES:
            res["kick"] = run_kick(target, net_text, flat, out_dir, checks)
        if "noise" in PHASES:
            res["noise"] = run_noise(target, net_text, flat, out_dir, checks)
        if "cmp" in PHASES:
            res["cmp"] = run_cmp(target, net_text, out_dir, checks)
        if "mc" in PHASES:
            res["mc"] = run_mc(target, net_text, flat, out_dir, checks)
        if "mchr" in PHASES:
            res["mchr"] = run_mchr(target, net_text, flat, out_dir, checks)

        n_pass = sum(1 for ok, _ in checks if ok)
        n_fail = sum(1 for ok, _ in checks if not ok)
        res["checks_pass"] = n_pass
        res["checks_fail"] = n_fail
        res["checks"] = [dict(verdict="PASS" if ok else "FAIL", text=msg) for ok, msg in checks]
        with open(os.path.join(out_dir, "summary.json"), "w") as fo:
            json.dump(res, fo, indent=2)
        summaries[target] = res
        print(f"\n=== [{target.upper()}] TOTAL: {n_pass} PASS / {n_fail} FAIL ===")

    if "sens" in PHASES:
        print("\n================ [SENSITIVITY ABLATION & REAL BIAS] ================")
        run_ablation(os.path.join(DATA, "sens"))

    # Compute 1:1 MC seed correlation between Pre and PEX if both ran
    if "pre" in summaries and "pex" in summaries and "mc" in PHASES:
        a_pre = np.loadtxt(os.path.join(DATA, "pre", "mc_typ.csv"), delimiter=",", skiprows=1)[1:, 1] * 1e3
        a_pex = np.loadtxt(os.path.join(DATA, "pex", "mc_typ.csv"), delimiter=",", skiprows=1)[1:, 1] * 1e3
        r_typ = float(np.corrcoef(a_pre, a_pex)[0, 1])
        diff = a_pex - a_pre
        print(f"\n=== [MC 1:1 CORRELATION] typ r = {r_typ:.6f}, delta = {np.mean(diff):+.4f} +/- {np.std(diff, ddof=1):.4f} mV ===")
        corr = dict(typ_r=round(r_typ, 6), typ_delta_mean_mv=round(float(np.mean(diff)), 5),
                    typ_delta_std_mv=round(float(np.std(diff, ddof=1)), 5))
        if "mchr" in PHASES:
            for c in ("ff", "ss"):
                mp = np.loadtxt(os.path.join(DATA, "pre", f"mchr_{c}.csv"), delimiter=",", skiprows=1)[1:]
                mx = np.loadtxt(os.path.join(DATA, "pex", f"mchr_{c}.csv"), delimiter=",", skiprows=1)[1:]
                corr[f"mchr_{c}_err_r"] = round(float(np.corrcoef(mp[:, 3], mx[:, 3])[0, 1]), 6)
                hp = np.minimum(mp[:, 1], mp[:, 2])
                hx = np.minimum(mx[:, 1], mx[:, 2])
                corr[f"mchr_{c}_hr_r"] = round(float(np.corrcoef(hp, hx)[0, 1]), 6)
                print(f"=== [MCHR {c.upper()} 1:1 CORRELATION] err r = {corr[f'mchr_{c}_err_r']:.6f}, hr r = {corr[f'mchr_{c}_hr_r']:.6f} ===")
        with open(os.path.join(DATA, "sens", "mc_corr.json"), "w") as fo:
            json.dump(corr, fo, indent=2)

    # Clean up temporary work_sim directory to keep repo tidy
    shutil.rmtree(WORK, ignore_errors=True)
    if any(s["checks_fail"] > 0 for s in summaries.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
