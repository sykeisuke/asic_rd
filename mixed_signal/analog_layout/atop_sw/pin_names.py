#!/usr/bin/env python3
"""KLayout 5LM LVS + device-by-device net-name signoff for atop_sw.

    python3 pin_names.py build/gds/atop_sw.gds
    python3 pin_names.py build/control/atop_sw.gds --control
"""

import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
sys.path.insert(0, ANALOG_LAYOUT)

import klayout.db as kdb  # noqa: E402
import signoff  # noqa: E402

LVS_DECK = f"{signoff.KL}/lvs/gf180mcu.lvs"


def run_lvs(cell: str, netlist: str, gds: str, tag: str = "") -> tuple[str, str]:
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
    mos, caps = [], []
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
        elif model == "cap_mim_2f0ff":
            w, l = float(kv["w"].rstrip("u")), float(kv["l"].rstrip("u"))
            caps.append(dict(name=t[0], a=t[1].lower(), b=t[2].lower(),
                             model=model, A=w * l, P=2 * (w + l)))
    return mos, caps


def parse_extracted(lvsdb: str, cell: str = "atop_sw"):
    lvs = kdb.LayoutVsSchematic()
    lvs.read(lvsdb)
    nl = lvs.netlist()
    circ = next(c for c in nl.each_circuit() if c.name.lower() == cell.lower())
    mos, caps = [], []
    for dev in circ.each_device():
        dc = dev.device_class()
        model = dc.name.lower()
        term = {t.name: dev.net_for_terminal(t.id()) for t in dc.terminal_definitions()}
        nn = lambda n: (n.name or "").lower() if n is not None else ""  # noqa: E731
        if model in ("nfet_03v3", "pfet_03v3"):
            mos.append(dict(model=model, g=nn(term["G"]), d=nn(term["D"]), s=nn(term["S"]),
                            L=dev.parameter("L"), W=dev.parameter("W")))
        elif "cap_mim" in model:
            caps.append(dict(model=model, a=nn(term["A"]), b=nn(term["B"]),
                             A=dev.parameter("A"), P=dev.parameter("P")))
    return mos, caps


def check_all(ref_mos, ref_caps, ext_mos, ext_caps):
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

    # Parallel MIMs combine by summing A and P on the same {a, b} net pair
    ref_c = {}
    for r in ref_caps:
        key = frozenset((r["a"], r["b"]))
        a0, p0 = ref_c.get(key, (0.0, 0.0))
        ref_c[key] = (a0 + r["A"], p0 + r["P"])
    ext_c = {}
    bad_cap = 0
    for e in ext_caps:
        key = frozenset((e["a"], e["b"]))
        if key not in ref_c:
            bad_cap += 1
        else:
            a0, p0 = ext_c.get(key, (0.0, 0.0))
            ext_c[key] = (a0 + e["A"], p0 + e["P"])
    short_cap = sum(
        1 for k, (ra, rp) in ref_c.items()
        if k not in ext_c or abs(ext_c[k][0] - ra) / ra > 0.01 or abs(ext_c[k][1] - rp) / rp > 0.01
    )

    return (bad_mos + bad_cap,
            short_mos + short_cap,
            dict(mos=(len(ext_mos), bad_mos, short_mos),
                 cap=(len(ext_caps), bad_cap, short_cap)))


def main(argv):
    gds = os.path.abspath(argv[0])
    control = "--control" in argv
    #- --control NAME: NAME tags the run (which pair of labels was swapped)
    ctl = argv[argv.index("--control") + 1] if control else ""
    ref_path = os.path.join(HERE, "build", "atop_sw_lvs.spice")
    ref_mos, ref_caps = parse_ref(ref_path)
    tag = f"atop_sw_ctl_{ctl}" if control else "atop_sw"
    verdict, lvsdb = run_lvs("atop_sw", ref_path, gds=gds, tag=f"-ctl-{ctl}" if control else "")
    print(f"{tag}_lvs = {verdict}")
    print(f"{tag}_lvs_match = {1 if verdict == 'match' else 0}")
    print(f"{tag}_lvs_netlist = atop_sw/build/atop_sw_lvs.spice")
    ext_mos, ext_caps = parse_extracted(lvsdb, "atop_sw")
    bad, short, detail = check_all(ref_mos, ref_caps, ext_mos, ext_caps)
    tot = len(ext_mos) + len(ext_caps)
    print(f"{tag}_names_devices = {tot}")
    print(f"{tag}_names_unmatched = {bad}")
    print(f"{tag}_names_short = {short}")
    print(f"{tag}_names_detail = mos:{detail['mos']} cap:{detail['cap']}")
    if not control and (verdict != "match" or bad != 0 or short != 0):
        sys.exit(1)
    if control and verdict == "match" and bad == 0 and short == 0:
        sys.exit(2)


if __name__ == "__main__":
    main(sys.argv[1:])
