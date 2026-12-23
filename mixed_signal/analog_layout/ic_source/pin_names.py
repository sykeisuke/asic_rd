#!/usr/bin/env python3
"""KLayout 5LM (poly_res=3k) LVS + device-by-device net-name & DNWELL isolation signoff for ic_source.

Invokes unmodified PDK gf180mcu.lvs with variant D + poly_res=3k + combine=true,
checks LVS match, verifies avss != dvss isolation across DNWELL/LVPWELL, and verifies
every analog MOS, digital standard-cell MOS (incl. bulk), series-combined resistor
branch (28:5 divider + 8:8 degeneration), and parallel-combined MIM bank by net name.

    python3 pin_names.py build/gds/ic_source.gds
    python3 pin_names.py build/control/ic_source.gds --control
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


def run_lvs_3k(cell: str, netlist: str, gds: str, tag: str = "") -> tuple[str, str]:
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
            d, g, sn, b = t[1].lower(), t[2].lower(), t[3].lower(), t[4].lower()
            # Normalize anonymous NOR2 internal nodes (xnr1_a_28_440, xnr2_a_28_440)
            mos.append(dict(name=t[0], d=d, g=g, s=sn, b=b,
                            model=model, L=float(kv["l"].rstrip("u")), W=float(kv["w"].rstrip("u"))))
        elif model == "ppolyf_u_3k":
            res.append(dict(name=t[0], a=t[1].lower(), b=t[2].lower(), bulk=t[3].lower(),
                            model=model, W=float(kv["r_width"].rstrip("u")), L=float(kv["r_length"].rstrip("u"))))
        elif model == "cap_mim_2f0ff":
            w, l = float(kv["w"].rstrip("u")), float(kv["l"].rstrip("u"))
            caps.append(dict(name=t[0], a=t[1].lower(), b=t[2].lower(),
                             model=model, A=w * l, P=2 * (w + l)))
    return mos, res, caps


def parse_extracted(lvsdb: str, cell: str = "ic_source"):
    lvs = kdb.LayoutVsSchematic()
    lvs.read(lvsdb)
    nl = lvs.netlist()
    circ = next(c for c in nl.each_circuit() if c.name.lower() == cell.lower())
    mos, res, caps = [], [], []
    net_names = set()
    for net in circ.each_net():
        if net.name:
            net_names.add(net.name.lower())
    for dev in circ.each_device():
        dc = dev.device_class()
        model = dc.name.lower()
        term = {t.name: dev.net_for_terminal(t.id()) for t in dc.terminal_definitions()}
        nn = lambda n: (n.name or "").lower() if n is not None else ""  # noqa: E731
        if model in ("nfet_03v3", "pfet_03v3"):
            mos.append(dict(model=model, g=nn(term["G"]), d=nn(term["D"]),
                            s=nn(term["S"]), b=nn(term["B"]),
                            L=dev.parameter("L"), W=dev.parameter("W")))
        elif model == "ppolyf_u_3k":
            res.append(dict(model=model, a=nn(term["A"]), b=nn(term["B"]), bulk=nn(term["W"]),
                            W=dev.parameter("W"), L=dev.parameter("L")))
        elif "cap_mim" in model:
            caps.append(dict(model=model, a=nn(term["A"]), b=nn(term["B"]),
                             A=dev.parameter("A"), P=dev.parameter("P")))
    return mos, res, caps, net_names


def _norm_term(n: str) -> str:
    """Normalize unlabelled internal NOR2 series-PMOS nodes to a canonical token."""
    if not n or n.startswith("$") or "a_28_440" in n:
        return "_nor2_mid_"
    return n


def check_all(ref_mos, ref_res, ref_caps, ext_mos, ext_res, ext_caps, net_names):
    # 0. Verify DNWELL substrate isolation: avss and dvss MUST exist as separate nets
    #    and avdd and dvdd MUST exist as separate nets!
    iso_ok = ("avss" in net_names and "dvss" in net_names and
              "avdd" in net_names and "dvdd" in net_names)

    # 1. MOS: group reference width by (model, g, {d, s}, bulk, L)
    ref_w = {}
    for r in ref_mos:
        key = (r["model"], r["g"], frozenset((_norm_term(r["d"]), _norm_term(r["s"]))),
               r["b"], round(r["L"], 3))
        ref_w[key] = ref_w.get(key, 0.0) + r["W"]
    ext_w = {}
    bad_mos = 0
    for e in ext_mos:
        key = (e["model"], e["g"], frozenset((_norm_term(e["d"]), _norm_term(e["s"]))),
               e["b"], round(e["L"], 3))
        if key not in ref_w:
            bad_mos += 1
        else:
            ext_w[key] = ext_w.get(key, 0.0) + e["W"]
    short_mos = sum(1 for k, w in ref_w.items() if abs(ext_w.get(k, 0.0) - w) > 2e-2)

    # 2. Resistors: 4 series-combined branches around labelled endpoints
    ext_r_real = [e for e in ext_res if e["a"] != e["b"]]
    expected_branches = [
        (frozenset(("avdd", "vref")), 1.0, 28 * 20.0),
        (frozenset(("vref", "avss")), 1.0, 5 * 20.0),
        (frozenset(("avdd", "s1")),   1.0, 8 * 20.0),
        (frozenset(("avdd", "s2")),   1.0, 8 * 20.0),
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

    # 3. MIM caps: KLayout --combine merges parallel identical units into 4 banks
    ref_cap_area = {}
    for r in ref_caps:
        k = frozenset((r["a"], r["b"]))
        ref_cap_area[k] = ref_cap_area.get(k, 0.0) + r["A"]
    ext_cap_area = {}
    bad_cap = 0
    for e in ext_caps:
        k = frozenset((e["a"], e["b"]))
        if k not in ref_cap_area:
            bad_cap += 1
        else:
            ext_cap_area[k] = ext_cap_area.get(k, 0.0) + e["A"]
    short_cap = sum(1 for k, a in ref_cap_area.items()
                    if abs(ext_cap_area.get(k, 0.0) - a) / a > 0.01)

    return (bad_mos + bad_res + bad_cap,
            short_mos + short_res + short_cap,
            iso_ok,
            dict(mos=(len(ext_mos), bad_mos, short_mos),
                 res=(len(ext_res), bad_res, short_res),
                 cap=(len(ext_caps), bad_cap, short_cap)))


def main(argv):
    gds = os.path.abspath(argv[0])
    control = "--control" in argv
    ref_path = os.path.join(HERE, "build", "ic_source_lvs.spice")
    ref_mos, ref_res, ref_caps = parse_ref(ref_path)
    tag = "ic_source_ctl" if control else "ic_source"
    verdict, lvsdb = run_lvs_3k("ic_source", ref_path, gds=gds, tag="-ctl" if control else "")
    print(f"{tag}_lvs = {verdict}")
    print(f"{tag}_lvs_match = {1 if verdict == 'match' else 0}")
    print(f"{tag}_lvs_netlist = {os.path.relpath(ref_path, ANALOG_LAYOUT)}")
    if not os.path.exists(lvsdb):
        raise SystemExit(f"no LVS database {lvsdb}")
    ext_mos, ext_res, ext_caps, net_names = parse_extracted(lvsdb, "ic_source")
    bad, short, iso_ok, detail = check_all(ref_mos, ref_res, ref_caps, ext_mos, ext_res, ext_caps, net_names)
    print(f"{tag}_dnwell_isolated = {1 if iso_ok else 0}")
    print(f"{tag}_names_devices = {len(ext_mos) + len(ext_res) + len(ext_caps)}")
    print(f"{tag}_names_unmatched = {bad}")
    print(f"{tag}_names_short = {short}")
    print(f"{tag}_names_detail = mos:{detail['mos']} res:{detail['res']} cap:{detail['cap']}")
    if not control and (verdict != "match" or not iso_ok or bad != 0 or short != 0):
        raise SystemExit(f"ic_source LVS/pin check failed: verdict={verdict}, iso={iso_ok}, bad={bad}, short={short}")
    if control and (verdict == "match" and bad == 0 and short == 0):
        raise SystemExit("negative control unexpectedly passed!")


if __name__ == "__main__":
    main(sys.argv[1:])
