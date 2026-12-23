#!/usr/bin/env python3
"""Net-name check of bias_gen_s against its LVS reference, device by device
(MOS + ppolyf_u resistors + cap_mim_2f0fF MIM capacitors).

    python3 pin_names.py build/gds/bias_gen_s.gds
    python3 pin_names.py build/control/bias_gen_s.gds --control
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
sys.path.insert(0, ANALOG_LAYOUT)

import klayout.db as kdb  # noqa: E402
import signoff  # noqa: E402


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
        elif model == "ppolyf_u":
            res.append(dict(name=t[0], a=t[1].lower(), b=t[2].lower(), bulk=t[3].lower(),
                            model=model, W=float(kv["r_width"].rstrip("u")), L=float(kv["r_length"].rstrip("u"))))
        elif model == "cap_mim_2f0ff":
            w, l = float(kv["w"].rstrip("u")), float(kv["l"].rstrip("u"))
            caps.append(dict(name=t[0], a=t[1].lower(), b=t[2].lower(),
                             model=model, A=w * l, P=2 * (w + l)))
    return mos, res, caps


def parse_extracted(lvsdb: str, cell: str = "bias_gen_s"):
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
        elif model == "ppolyf_u":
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

    # 2. Resistors: KLayout --combine merges series XR1..XR5 (ns..vss) into one
    #    device of L = sum(L_i) and parallel shorted dummies (vss..vss) into one.
    ref_r_real = [r for r in ref_res if r["a"] != r["b"]]
    ext_r_real = [e for e in ext_res if e["a"] != e["b"]]
    bad_res, short_res = 0, 0
    if len(ext_r_real) == 1 and len(ref_r_real) > 1:
        # Series-combined chain: check endpoints {ns, vss}, W, and total L within 0.1%
        e = ext_r_real[0]
        tot_l = sum(r["L"] for r in ref_r_real)
        w0 = ref_r_real[0]["W"]
        # Chain endpoints are the two nodes appearing with odd degree in ref_r_real
        deg = {}
        for r in ref_r_real:
            deg[r["a"]] = deg.get(r["a"], 0) + 1
            deg[r["b"]] = deg.get(r["b"], 0) + 1
        ends = {n for n, d in deg.items() if d % 2 == 1}
        ok_r = ({e["a"], e["b"]} == ends and abs(e["W"] - w0) / w0 < 0.01
                and abs(e["L"] - tot_l) / tot_l < 0.005)
        if not ok_r:
            bad_res, short_res = 1, 1
    else:
        matched_r = [False] * len(ref_r_real)
        for e in ext_r_real:
            hit = None
            for idx, r in enumerate(ref_r_real):
                if not matched_r[idx] and {r["a"], r["b"]} == {e["a"], e["b"]}:
                    if abs(r["W"] - e["W"]) / r["W"] < 0.01 and abs(r["L"] - e["L"]) / r["L"] < 0.01:
                        hit = idx
                        break
            if hit is None:
                bad_res += 1
            else:
                matched_r[hit] = True
        short_res = sum(1 for m in matched_r if not m)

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
    ref_path = os.path.join(HERE, "build", "bias_gen_s_lvs.spice")
    ref_mos, ref_res, ref_caps = parse_ref(ref_path)
    if control:
        verdict, _ = signoff.lvs("bias_gen_s", ref_path, gds=gds, tag="-ctl")
        lvsdb = os.path.join(signoff.WORK, "bias_gen_s-lvs-ctl", "bias_gen_s.lvsdb")
        tag = "bias_gen_s_ctl"
        print(f"{tag}_lvs = {verdict}")
    else:
        lvsdb = os.path.join(signoff.WORK, "bias_gen_s-lvs", "bias_gen_s.lvsdb")
        tag = "bias_gen_s"
    if not os.path.exists(lvsdb):
        raise SystemExit(f"no LVS database {lvsdb}; run signoff.py lvs first")
    ext_mos, ext_res, ext_caps = parse_extracted(lvsdb, "bias_gen_s")
    bad, short, detail = check_all(ref_mos, ref_res, ref_caps, ext_mos, ext_res, ext_caps)
    print(f"{tag}_names_devices = {len(ext_mos) + len(ext_res) + len(ext_caps)}")
    print(f"{tag}_names_unmatched = {bad}")
    print(f"{tag}_names_short = {short}")
    print(f"{tag}_names_detail = mos:{detail['mos']} res:{detail['res']} cap:{detail['cap']}")


if __name__ == "__main__":
    main(sys.argv[1:])
