#!/usr/bin/env python3
"""check_equiv.py -- the current macro netlist is the previous one (v8, the
12-device comparator) with the comparator's output chain replaced by the
skewed-inverter chain of ../comparator (ADR 0033) in every cell, nothing else.

    python3 check_equiv.py <previous analog_top.spice> <current analog_top.spice>

Both netlists are flattened from subckt analog_top down to the PDK primitives,
the standard cells and the V / R elements. Every leaf device gets its
hierarchical path, model, parameters (keys case-folded, values normalised:
quotes / braces / spaces, engineering suffixes, m=1 default) and the net on
each terminal.

Declared previous -> current differences (nothing else may differ):
  * ports: none (analog_top's port list is the previous record's, in its order)
  * devices: per cell k, xc<k>.xcmp.xbst and xbuf1..xbuf6 are gone (the
    starved inverter, its current source and the two inverters) and
    xinv1n/p, xinv2n/p, xinv3n/p are new; every other device keeps its path,
    model and every parameter (the OTA, XREFP, everything outside the comparator),
    except the declared size changes of DECLARED_PARAMS: midref_div's tap MIM
    xdiv.xct, c_width / c_length 4.423u -> 5u (MIMTM.8a, 2026-12-16), checked
    to be exactly that
  * the new chain: xinv1 gate on outa (xinn's drain) -> outb -> xinv2 ->
    outc -> xinv3 -> the cell's dout; NMOS source / bulk on the OTA's vss,
    PMOS on its vdd; outb / outc carry nothing else; no bst node
  * comparator inputs: unchanged (plate on inp, vref on inn)
Connectivity is compared WITHOUT trusting names: every net is the set of
(device, terminal) pins on it. With the chain devices of both sides taken out
(nets left empty dropped), each previous net must have exactly one current net
with the same pins, and the same name.

One PASS:/FAIL: line per check, REPORT: lines with details; exit 1 on FAIL.
(the earlier versions of this script: the comparator swap in
../Analog_top_bkp/Analog_top_v8/check_equiv.py, the sequencer change in
../Analog_top_bkp/Analog_top_v7_adr0031/check_equiv.py.)
"""
import re
import sys


def nval(t):
    m = re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)(meg|[tgkmunpf])?", t)
    if not m:
        return t
    mul = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12,
           "f": 1e-15, None: 1}[m.group(2)]
    return "%.12g" % (float(m.group(1)) * mul)


def norm(v):
    v = re.sub(r"['\"\s]", "", v.lower()).replace("{", "").replace("}", "")
    return " ".join(nval(x) for x in re.split(r"([-+*/(),])", v) if x != "")


def squeeze(s):
    """Close up whitespace inside '...' and {...}, so a quoted expression is one token."""
    out, q, depth = [], False, 0
    for c in s:
        if c == "'":
            q = not q
        elif c == "{":
            depth += 1
        elif c == "}" and depth:
            depth -= 1
        if c in " \t" and (q or depth):
            continue
        out.append(c)
    return "".join(out)


def parse(path):
    lines = []
    for ln in open(path):
        ln = ln.rstrip("\n")
        if ln.startswith("+") and lines:
            lines[-1] += " " + ln[1:]
        else:
            lines.append(ln)
    subs, cur = {}, None
    for ln in lines:
        t = squeeze(ln).split()
        if not t or t[0].startswith("*"):
            continue
        h = t[0].lower()
        if h == ".subckt":
            cur = t[1].lower()
            subs[cur] = dict(ports=[x.lower() for x in t[2:] if "=" not in x], dev=[])
        elif h.startswith(".ends"):
            cur = None
        elif cur is not None and not h.startswith("."):
            subs[cur]["dev"].append(t)
    return subs


def flatten(subs, top="analog_top"):
    devs = {}

    def walk(name, prefix, netmap):
        for t in subs[name]["dev"]:
            inst = t[0].lower()
            kind = inst[0]
            pos = [x for x in t[1:] if "=" not in x]
            kv = {}
            for x in t[1:]:
                if "=" in x:
                    k, v = x.split("=", 1)
                    kv[k.lower()] = norm(v)
            path = prefix + inst
            if kind == "x":
                model = pos[-1].lower()
                nodes = pos[:-1]
            elif kind in "vrc":
                model = kind
                nodes = pos[:2]
                kv["value"] = norm(" ".join(pos[2:]))
            else:
                raise SystemExit("FAIL: equiv: unknown element " + t[0])
            nets = [netmap.get(n.lower(), prefix + n.lower()) if n != "0" else "0" for n in nodes]
            if kind == "x" and model in subs:
                sp = subs[model]["ports"]
                assert len(sp) == len(nets), (path, model)
                walk(model, path + ".", dict(zip(sp, nets)))
            else:
                kv.setdefault("m", "1")
                # par: the PDK MOS symbols (792ef670) write par=@m, the model's
                # mismatch-area multiplier; it is a difference only when it is not m
                if "par" in kv and norm(kv["par"]) == norm(kv["m"]):
                    del kv["par"]
                devs[path] = dict(model=model, params=kv, nets=nets)

    tp = subs[top]["ports"]
    walk(top, "", {p: "port:" + p for p in tp})
    return devs, tp


def pinsets(devs, skip):
    ps = {}
    for k, d in devs.items():
        if k in skip:
            continue
        for i, n in enumerate(d["nets"]):
            ps.setdefault(n, set()).add((k, i))
    for n in list(ps):
        if n.startswith("port:"):
            ps[n].add(("port", n[5:]))
    return ps


CELLS = ["xc%d" % k for k in range(4)]
# MOS terminal order of the PDK subcircuits: d g s b
D, G, S, B = 0, 1, 2, 3


OLD_CHAIN = ("xbst", "xbuf1", "xbuf2", "xbuf3", "xbuf4", "xbuf5", "xbuf6")
NEW_CHAIN = ("xinv1n", "xinv1p", "xinv2n", "xinv2p", "xinv3n", "xinv3p")
#- the new chain: device -> (gate net, drain net), cell-local; N on vss, P on vdd
CHAIN_WIRING = {"xinv1n": ("outa", "outb"), "xinv1p": ("outa", "outb"),
                "xinv2n": ("outb", "outc"), "xinv2p": ("outb", "outc"),
                "xinv3n": ("outc", "dout"), "xinv3p": ("outc", "dout")}


#- declared size changes of a common device: path -> {parameter: (previous, current)}.
#- xdiv.xct: midref_div's tap MIM at the MIM minimum area (MIMTM.8a, 5 um square), as its layout draws it
DECLARED_PARAMS = {"xdiv.xct": {"c_width": ("4.423u", "5u"), "c_length": ("4.423u", "5u")}}


def main():
    prevp, curp = sys.argv[1], sys.argv[2]
    for k in DECLARED_PARAMS:
        if k not in flatten(parse(prevp))[0] or k not in flatten(parse(curp))[0]:
            print("FAIL: equiv: declared size change on %s, which is not a device of both netlists" % k)
            return 1
    d7, p7 = flatten(parse(prevp))
    d8, p8 = flatten(parse(curp))
    st = 0

    def fail(msg):
        nonlocal st
        st = 1
        print("FAIL: equiv: " + msg)

    # ---- ports
    if p8 != p7:
        fail("analog_top ports: current %s, previous %s" % (" ".join(p8), " ".join(p7)))
    else:
        print("PASS: equiv: analog_top ports = the previous record's (%d, same order)" % len(p8))
    # ---- devices: the comparator's chain replaced in each cell, nothing else
    gone = {"%s.xcmp.%s" % (c, x) for c in CELLS for x in OLD_CHAIN}
    new = {"%s.xcmp.%s" % (c, x) for c in CELLS for x in NEW_CHAIN}
    miss = sorted(set(d7) - set(d8))
    extra = sorted(set(d8) - set(d7))
    if miss == sorted(gone) and extra == sorted(new):
        print("PASS: equiv: %d leaf devices in the current netlist = the previous record's %d - 28 declared removed (xbst, "
              "xbuf1..6 in each of the four comparators) + 24 declared new (xinv1n/p, xinv2n/p, xinv3n/p in each); every "
              "other previous device path kept" % (len(d8), len(d7)))
    else:
        fail("devices: previous devices missing in current [%s] (declared [%s]); current devices not in previous [%s] "
             "(declared [%s])" % (" ".join(miss[:10]), " ".join(sorted(gone)[:7]), " ".join(extra[:10]),
                                  " ".join(sorted(new)[:6])))
    # ---- models and parameters of the common devices
    bad = []
    for k in sorted(set(d7) & set(d8)):
        a, b = d7[k], d8[k]
        if k in DECLARED_PARAMS:
            # a declared size change: exactly these parameters, exactly these values, nothing else
            want = {q: (norm(o), norm(n)) for q, (o, n) in DECLARED_PARAMS[k].items()}
            got = {q: (a["params"].get(q), b["params"].get(q)) for q in set(a["params"]) | set(b["params"])
                   if a["params"].get(q) != b["params"].get(q)}
            if a["model"] == b["model"] and len(a["nets"]) == len(b["nets"]) and got == want:
                print("PASS: equiv: %s carries the declared size change and no other (%s)" % (
                    k, ", ".join("%s %s -> %s" % (q, DECLARED_PARAMS[k][q][0], DECLARED_PARAMS[k][q][1])
                                 for q in sorted(DECLARED_PARAMS[k]))))
            else:
                fail("%s: declared size change %s, found %s (model %s / %s)" % (k, want, got, a["model"], b["model"]))
            continue
        if a["model"] != b["model"] or a["params"] != b["params"] or len(a["nets"]) != len(b["nets"]):
            bad.append(k)
            if len(bad) <= 6:
                diff = {q: (a["params"].get(q), b["params"].get(q)) for q in set(a["params"]) | set(b["params"])
                        if a["params"].get(q) != b["params"].get(q)}
                print("REPORT: equiv: %s previous %s / current %s %s" % (k, a["model"], b["model"], diff))
    nmos = sum(1 for k in d8 if d8[k]["model"].startswith(("nfet", "pfet")))
    if bad:
        fail("%d devices differ in model or parameters [%s]" % (len(bad), " ".join(bad[:6])))
    else:
        print("PASS: equiv: every other common device has its model and every parameter of the previous record (%d MOS outside "
              "the standard cells: L W nf m and S/D geometry; R, C, V values)" % nmos)
    # ---- the new chain: wired outa -> outb -> outc -> dout, N on the OTA's vss, P on its vdd
    nb = []
    for c in CELLS:
        x = "%s.xcmp." % c
        vss = d8.get(x + "xloadd", {}).get("nets", [None] * 4)[S]
        vdd = d8.get(x + "xtail", {}).get("nets", [None] * 4)[S]
        outa = d8.get(x + "xinn", {}).get("nets", [None])[D]
        dout = "%s.dout" % c
        local = {"outa": outa, "outb": x + "outb", "outc": x + "outc", "dout": dout}
        for dev, (g, dr) in CHAIN_WIRING.items():
            n = d8.get(x + dev)
            if not n:
                nb.append(x + dev + " missing")
                continue
            sup = vss if dev.endswith("n") else vdd
            want = [local[dr], local[g], sup, sup]
            if n["nets"] != want:
                nb.append("%s%s nets %s, expected %s" % (x, dev, n["nets"], want))
            if n["model"] != ("nfet_03v3" if dev.endswith("n") else "pfet_03v3"):
                nb.append("%s%s model %s" % (x, dev, n["model"]))
        if outa != d7.get(x + "xinn", {}).get("nets", [None])[D]:
            nb.append("%s: outa previous %s, current %s" % (c, d7.get(x + "xinn", {}).get("nets"), outa))
        for nn in ("outb", "outc"):
            on = sorted(k for k, dd in d8.items() for nt in dd["nets"] if nt == x + nn)
            if any(not k.startswith(x + "xinv") for k in on):
                nb.append("%s%s also on %s" % (x, nn, [k for k in on if not k.startswith(x + "xinv")]))
        if any(x + "bst" in dd["nets"] for dd in d8.values()):
            nb.append(x + "bst still present")
    if nb:
        fail("new inverter chain: " + "; ".join(nb[:6]))
    else:
        print("PASS: equiv: in each cell the chain is xinv1 (gate outa = xinn's drain) -> outb -> xinv2 -> outc -> xinv3 "
              "-> the cell's dout, NMOS source / bulk on the OTA's vss, PMOS on its vdd; outb / outc carry only the chain; "
              "no bst node left")
    # ---- the comparator's inputs: unchanged against the previous record (plate on inp)
    sw = [c for c in CELLS for dv in ("xinp", "xinn")
          if d8["%s.xcmp.%s" % (c, dv)]["nets"][G] != d7["%s.xcmp.%s" % (c, dv)]["nets"][G]]
    if sw:
        fail("comparator inputs changed in %s" % " ".join(sw))
    else:
        print("PASS: equiv: in each cell xinp's gate is on the plate xc<k>.bot and xinn's on vref, as in the previous record")
    # ---- connectivity by pin sets, the chain devices of both sides taken out
    s7, s8 = pinsets(d7, gone), pinsets(d8, new)
    s7 = {n: s for n, s in s7.items() if s}
    s8 = {n: s for n, s in s8.items() if s}
    inv8 = {}
    for n, s in s8.items():
        inv8.setdefault(frozenset(s), []).append(n)
    unmatched, pairs = [], {}
    for n, s in s7.items():
        cnd = inv8.get(frozenset(s), [])
        if len(cnd) != 1:
            unmatched.append(n)
        else:
            pairs[n] = cnd[0]
    left = [n for n in s8 if n not in pairs.values()]
    if unmatched or left:
        fail("connectivity: %d previous nets have no current net with their pins [%s]; %d current nets not in previous [%s]"
             % (len(unmatched), " ".join(sorted(unmatched)[:8]), len(left), " ".join(left[:6])))
    else:
        print("PASS: equiv: connectivity: all %d previous nets with a pin outside the chain match the current netlist's "
              "one-to-one by their (device, terminal) pins, the chain devices of both sides taken out" % len(pairs))
    ren = {a: b for a, b in pairs.items() if a != b}
    if ren:
        fail("net names: undeclared renames %s" % dict(list(ren.items())[:6]))
    else:
        print("PASS: equiv: net names equal to the previous record's (0 renames); per cell xcmp.bst is gone and "
              "xcmp.outb / xcmp.outc are the chain's own nodes")
    print("equiv_n_devices = %d" % len(d8))
    print("equiv_n_new_devices = %d" % len(set(d8) - set(d7)))
    print("equiv_n_removed_devices = %d" % len(set(d7) - set(d8)))
    print("equiv_n_nets = %d" % len(pinsets(d8, set())))
    return st


if __name__ == "__main__":
    sys.exit(main())
