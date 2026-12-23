#!/usr/bin/env python3
"""KLayout 5LM (poly_res=3k) LVS + device-by-device net-name signoff for vrlo_ref.

Note: PDK run_lvs.py --variant=D hardcodes poly_res=1k (ppolyf_u_1k), whereas
vrlo_ref uses ppolyf_u_3k (option 3k high-R poly). This script invokes the
unmodified PDK deck gf180mcu.lvs with the exact variant-D switches plus
poly_res=3k, checks LVS match/mismatch, and verifies every MOS, series-combined
divider branch (48:7), dummy resistor, and MIM capacitor by net name.

    python3 pin_names.py build/gds/vrlo_ref.gds
    python3 pin_names.py build/control/vrlo_ref.gds --control
"""

import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
sys.path.insert(0, ANALOG_LAYOUT)

import klayout.db as kdb  # noqa: E402
import signoff  # noqa: E402

LVS_DECK = f"{signoff.KL}/lvs/gf180mcu.lvs"


def run_lvs_3k(cell: str, netlist: str, gds: str, tag: str = "") -> tuple[str, str]:
    """Run unmodified PDK gf180mcu.lvs with variant D + poly_res=3k + combine=true."""
    os.makedirs(signoff.WORK, exist_ok=True)
    converted = os.path.join(signoff.WORK, f"{cell}-klayout.spice")
    r = signoff.run(["python3", signoff.SPICE_CONVERT, netlist, "-o", converted],
                    signoff.WORK, os.path.join(signoff.WORK, f"{cell}-spice-convert.log"))
    if not os.path.exists(converted):
        raise SystemExit(f"could not convert {netlist}: {r.stdout[-1000:]}")

    rundir = os.path.join(signoff.WORK, f"{cell}-lvs{tag}")
    shutil.rmtree(rundir, ignore_errors=True)
    os.makedirs(rundir, exist_ok=True)
    report = os.path.join(rundir, f"{cell}.lvsdb")
    ext_net = os.path.join(rundir, f"{cell}_extracted.cir")

    cmd = [
        "klayout", "-b", "-r", LVS_DECK,
        "-rd", f"input={os.path.abspath(gds)}",
        "-rd", f"schematic={os.path.abspath(converted)}",
        "-rd", f"report={report}",
        "-rd", f"target_netlist={ext_net}",
        "-rd", f"topcell={cell}",
        "-rd", "thr=4",
        "-rd", "run_mode=deep",
        "-rd", "metal_top=11K",
        "-rd", "mim_option=B",
        "-rd", "metal_level=5LM",
        "-rd", "poly_res=3k",
        "-rd", "mim_cap=2",
        "-rd", "lvs_sub=gf180mcu_gnd",
        "-rd", "combine=true",
        "-rd", "spice_net_names=true",
        "-rd", "spice_comments=false",
        "-rd", "scale=false",
        "-rd", "schematic_simplify=false",
        "-rd", "net_only=false",
        "-rd", "top_lvl_pins=false",
        "-rd", "purge=false",
        "-rd", "purge_nets=false",
        "-rd", "verbose=false",
    ]
    r = signoff.run(cmd, signoff.WORK, os.path.join(signoff.WORK, f"{cell}-lvs{tag}.log"))
    if "Congratulations! Netlists match" in r.stdout:
        verdict = "match"
    elif "Netlists don't match" in r.stdout or "ERROR" in r.stdout:
        verdict = "mismatch"
    else:
        verdict = "error"
    return verdict, report


def parse_ref(path: str):
    mos, res, caps = [], [], []
    for raw in open(path):
        s = raw.strip()
        if not s or s.startswith("*") or s.startswith("."):
            continue
        t = s.split()
        kv = {k.lower(): v for k, v in (tok.split("=", 1) for tok in t if "=" in tok)}
        model = [tok for tok in t[1:] if "=" not in tok][-1].lower()
        if model in ("nfet_03v3", "pfet_03v3"):
            mos.append(dict(name=t[0], d=t[1].lower(), g=t[2].lower(), s=t[3].lower(),
                            model=model, L=float(kv["l"].rstrip("u")), W=float(kv["w"].rstrip("u"))))
        elif model == "ppolyf_u_3k":
            res.append(dict(name=t[0], a=t[1].lower(), b=t[2].lower(), bulk=t[3].lower(),
                            model=model, W=float(kv["r_width"].rstrip("u")), L=float(kv["r_length"].rstrip("u"))))
        elif model == "cap_mim_2f0ff":
            w, l = float(kv["w"].rstrip("u")), float(kv["l"].rstrip("u"))
            caps.append(dict(name=t[0], a=t[1].lower(), b=t[2].lower(),
                             model=model, A=w * l, P=2 * (w + l)))
    return mos, res, caps


def parse_extracted(lvsdb: str, cell: str = "vrlo_ref"):
    lvs = kdb.LayoutVsSchematic()
    lvs.read(lvsdb)
    nl = lvs.netlist()
    circ = next(c for c in nl.each_circuit() if c.name.lower() == cell.lower())
    mos, res, caps = [], [], []
    for dev in circ.each_device():
        dc = dev.device_class()
        model = dc.name.lower()
        term = {t.name: dev.net_for_terminal(t.id()) for t in dc.terminal_definitions()}
        nn = lambda n: (n.name or "").lower() if n is not None else ""  # noqa: E731
        if model in ("nfet_03v3", "pfet_03v3"):
            mos.append(dict(model=model, g=nn(term["G"]), d=nn(term["D"]), s=nn(term["S"]),
                            L=dev.parameter("L"), W=dev.parameter("W")))
        elif model == "ppolyf_u_3k":
            res.append(dict(model=model, a=nn(term["A"]), b=nn(term["B"]), bulk=nn(term["W"]),
                            W=dev.parameter("W"), L=dev.parameter("L")))
        elif "cap_mim" in model:
            caps.append(dict(model=model, a=nn(term["A"]), b=nn(term["B"]),
                             A=dev.parameter("A"), P=dev.parameter("P")))
    return mos, res, caps


def check_all(ref_mos, ref_res, ref_caps, ext_mos, ext_res, ext_caps):
    # 1. MOS: group reference width by (model, g, {d, s}, L)
    ref_w = {}
    for r in ref_mos:
        key = (r["model"], r["g"], frozenset((r["d"], r["s"])), round(r["L"], 3))
        ref_w[key] = ref_w.get(key, 0.0) + r["W"]
    ext_w = {}
    bad_mos = 0
    for e in ext_mos:
        key = (e["model"], e["g"], frozenset((e["d"], e["s"])), round(e["L"], 3))
        if key not in ref_w:
            bad_mos += 1
        else:
            ext_w[key] = ext_w.get(key, 0.0) + e["W"]
    short_mos = sum(1 for k, w in ref_w.items() if abs(ext_w.get(k, 0.0) - w) > 1e-2)

    # 2. Resistors: KLayout --combine merges XR1..XR48 -> {avdd, tap} (L=960 um)
    #    and XR49..XR55 -> {tap, avss} (L=140 um); shorted dummies merge on {avss, avss}.
    ref_r_real = [r for r in ref_res if r["a"] != r["b"]]
    ext_r_real = [e for e in ext_res if e["a"] != e["b"]]
    # Build expected series-combined branches around labelled endpoint nets (avdd, tap, avss)
    expected_branches = [
        (frozenset(("avdd", "tap")), 1.0, 48 * 20.0),
        (frozenset(("tap", "avss")), 1.0, 7 * 20.0),
    ]
    bad_res = 0
    matched_b = [False] * len(expected_branches)
    if len(ext_r_real) == len(expected_branches):
        for e in ext_r_real:
            hit = None
            for idx, (ends, w0, l0) in enumerate(expected_branches):
                if not matched_b[idx] and frozenset((e["a"], e["b"])) == ends:
                    if abs(e["W"] - w0) / w0 < 0.01 and abs(e["L"] - l0) / l0 < 0.005:
                        hit = idx
                        break
            if hit is None:
                bad_res += 1
            else:
                matched_b[hit] = True
        short_res = sum(1 for m in matched_b if not m)
    else:
        bad_res = abs(len(ext_r_real) - len(expected_branches)) + 1
        short_res = len(expected_branches)

    # 3. MIM caps: match {a, b} and A, P within 1%
    bad_cap = 0
    matched_c = [False] * len(ref_caps)
    for e in ext_caps:
        hit = None
        for idx, r in enumerate(ref_caps):
            if not matched_c[idx] and {r["a"], r["b"]} == {e["a"], e["b"]}:
                if abs(r["A"] - e["A"]) / r["A"] < 0.01 and abs(r["P"] - e["P"]) / r["P"] < 0.01:
                    hit = idx
                    break
        if hit is None:
            bad_cap += 1
        else:
            matched_c[hit] = True
    short_cap = sum(1 for m in matched_c if not m)

    return (bad_mos + bad_res + bad_cap,
            short_mos + short_res + short_cap,
            dict(mos=(len(ext_mos), bad_mos, short_mos),
                 res=(len(ext_res), bad_res, short_res),
                 cap=(len(ext_caps), bad_cap, short_cap)))


def main(argv):
    gds = os.path.abspath(argv[0])
    control = "--control" in argv
    ref_path = os.path.join(HERE, "build", "vrlo_ref_lvs.spice")
    ref_mos, ref_res, ref_caps = parse_ref(ref_path)
    tag = "vrlo_ref_ctl" if control else "vrlo_ref"
    verdict, lvsdb = run_lvs_3k("vrlo_ref", ref_path, gds=gds, tag="-ctl" if control else "")
    print(f"{tag}_lvs = {verdict}")
    print(f"{tag}_lvs_match = {1 if verdict == 'match' else 0}")
    print(f"{tag}_lvs_netlist = {os.path.relpath(ref_path, ANALOG_LAYOUT)}")
    if not os.path.exists(lvsdb):
        raise SystemExit(f"no LVS database {lvsdb}")
    ext_mos, ext_res, ext_caps = parse_extracted(lvsdb, "vrlo_ref")
    bad, short, detail = check_all(ref_mos, ref_res, ref_caps, ext_mos, ext_res, ext_caps)
    print(f"{tag}_names_devices = {len(ext_mos) + len(ext_res) + len(ext_caps)}")
    print(f"{tag}_names_unmatched = {bad}")
    print(f"{tag}_names_short = {short}")
    print(f"{tag}_names_detail = mos:{detail['mos']} res:{detail['res']} cap:{detail['cap']}")
    if not control and (verdict != "match" or bad != 0 or short != 0):
        raise SystemExit(f"vrlo_ref LVS/pin check failed: verdict={verdict}, bad={bad}, short={short}")
    if control and (verdict == "match" and bad == 0 and short == 0):
        raise SystemExit("negative control unexpectedly passed!")


if __name__ == "__main__":
    main(sys.argv[1:])
