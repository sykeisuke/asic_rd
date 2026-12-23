#!/usr/bin/env python3
"""Build midref layout headlessly: GDS, KLayout renders, LVS reference,
finger/resistor/MIM verification, centroid check, and swapped-pin negative control.

    python3 build.py            # GDS, renders, LVS ref, checks
    python3 build.py --control  # copy GDS with out <-> ib swapped
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
MS = os.path.dirname(ANALOG_LAYOUT)
MIDREF_SPICE = os.path.join(MS, "midrail_ref", "midref.spice")
OUT = os.path.join(HERE, "build")
ASSETS = os.path.join(HERE, "assets")

sys.path.insert(0, HERE)

import gdsfactory as gf  # noqa: E402
import gf180mcu  # noqa: E402
import midref_layout as mrl  # noqa: E402


def render(gds: str, png: str, hide: str = "", width: int = 2000, height: int = 1100) -> int:
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    cmd = ["klayout", "-z", "-rd", f"input={gds}", "-rd", f"out={png}",
           "-rd", f"width={width}", "-rd", f"height={height}"]
    if hide:
        cmd += ["-rd", f"hide={hide}"]
    cmd += ["-r", os.path.join(ANALOG_LAYOUT, "klayout", "render.rb")]
    r = subprocess.run(cmd, cwd=HERE, env=env, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log_name = os.path.splitext(os.path.basename(png))[0]
    with open(os.path.join(OUT, f"render-{log_name}.log"), "w") as fo:
        fo.write(r.stdout)
    return os.path.getsize(png) if os.path.exists(png) else 0


def parse_midref_spice(path: str):
    """Parse midref.spice (flattening midref_div + midref_buf into midref) into ports, MOS, resistors, MIMs."""
    ports, mos, res, caps = None, [], [], []
    cur = None
    for raw in open(path):
        s = raw.strip()
        if not s or s.startswith("*"):
            continue
        t = s.split()
        if t[0].lower() == ".subckt":
            cur = t[1]
            if cur == "midref":
                ports = t[2:]
            continue
        if t[0].lower() == ".ends":
            cur = None
            continue
        if cur not in ("midref_div", "midref_buf"):
            continue
        kv = {k.lower(): v for k, v in (tok.split("=", 1) for tok in t if "=" in tok)}
        model = [tok for tok in t[1:] if "=" not in tok][-1]
        if model in ("nfet_03v3", "pfet_03v3"):
            mos.append(dict(
                name=t[0], d=t[1], g=t[2], s=t[3], b=t[4], model=model,
                L=float(kv["l"].rstrip("u")),
                W=float(kv["w"].rstrip("u")),
                nf=int(kv["nf"]),
                m=int(kv.get("m", "1")),
            ))
        elif model == "ppolyf_u_3k":
            res.append(dict(
                name=t[0], a=t[1], b=t[2], bulk=t[3], model=model,
                W=float(kv["r_width"].rstrip("u")),
                L=float(kv["r_length"].rstrip("u")),
            ))
        elif model == "cap_mim_2f0_m4m5_noshield":
            caps.append(dict(
                name=t[0], a=t[1], b=t[2], model=model,
                W=float(kv["c_width"].rstrip("u")),
                L=float(kv["c_length"].rstrip("u")),
            ))
        else:
            raise SystemExit(f"unexpected device in {path}: {s}")
    if ports is None:
        raise SystemExit(f"no .subckt midref in {path}")
    return ports, mos, res, caps


def write_lvs_reference(path: str) -> int:
    """Generate KLayout LVS reference netlist from midref.spice + layout dummies,
    verifying every MOS finger, folded divider branch, and MIM against midref.spice."""
    ports, mos, res, caps = parse_midref_spice(MIDREF_SPICE)
    if tuple(ports) != tuple(mrl.PORTS):
        raise SystemExit(f"midref ports {ports} != layout {mrl.PORTS}")

    by_name = {d["name"]: d for d in mos}
    drawn = {}
    bad = []
    for _row, dev, g, nl, nr, L, W in mrl.fingers():
        if dev == mrl.DUM:
            continue
        if dev not in by_name:
            bad.append(f"{dev}:not-in-netlist")
            continue
        ref = by_name[dev]
        if g != ref["g"] or {nl, nr} != {ref["d"], ref["s"]} or abs(L - ref["L"]) > 1e-9:
            bad.append(f"{dev}:terminals({nl},{g},{nr})")
        drawn.setdefault(dev, []).append(W)

    for name, ref in by_name.items():
        tot_w_ref = round(ref["W"] * ref["m"], 6)
        tot_nf_ref = ref["nf"] * ref["m"]
        wsum = round(sum(drawn.get(name, [])), 6)
        if abs(wsum - tot_w_ref) > 1e-9:
            bad.append(f"{name}:W{wsum}!={tot_w_ref}")
        if len(drawn.get(name, [])) != tot_nf_ref:
            bad.append(f"{name}:fingers{len(drawn.get(name, []))}!={tot_nf_ref}")

    # Verify folded Order-2 Thue-Morse resistor branches sum to exact schematic XRT / XRB lengths
    xrt_strips = [r for r in mrl.RESISTORS if r[0].startswith("XRT")]
    xrb_strips = [r for r in mrl.RESISTORS if r[0].startswith("XRB")]
    ref_r_by = {r["name"]: r for r in res}
    for bname, strips in (("XRT", xrt_strips), ("XRB", xrb_strips)):
        tot_l = round(len(strips) * mrl.RES_L, 6)
        if abs(tot_l - ref_r_by[bname]["L"]) > 1e-6 or abs(mrl.RES_W - ref_r_by[bname]["W"]) > 1e-6:
            bad.append(f"{bname}:L={tot_l}!=ref{ref_r_by[bname]['L']}")

    # Verify MIM caps: both exact against midref.spice (XCT is 5.000 um there since 2026-12-16)
    ref_c_by = {c["name"]: c for c in caps}
    for cname, na, nb, w, l in mrl.MIMS:
        if cname not in ref_c_by:
            bad.append(f"{cname}:not-in-netlist")
            continue
        rc = ref_c_by[cname]
        if {na, nb} != {rc["a"], rc["b"]}:
            bad.append(f"{cname}:terms({na},{nb})!=({rc['a']},{rc['b']})")
        if abs(w - rc["W"]) > 1e-6 or abs(l - rc["L"]) > 1e-6:
            bad.append(f"{cname}:size({w},{l})!=({rc['W']},{rc['L']})")

    dums = mrl.dummies()
    dum_res = [r for r in mrl.RESISTORS if r[0].startswith("XRDUM")]

    with open(path, "w") as fo:
        fo.write("* LVS reference for analog_layout/midrail_ref/midref_layout.py (midref).\n"
                 "* GENERATED by build.py from mixed_signal/midrail_ref/midref.spice -- do not edit.\n"
                 "* All 11 MOS, XRT/XRB (4 x 16.245 = 64.980 um exact), XCD (11.70 um) and\n"
                 "* XCT (5.00 um, the MIMTM.8a floor) verbatim.\n"
                 "* XDUM* / XRDUM*: layout dummy fingers and dummy resistor strips (hard off / tied).\n"
                 f".subckt midref {' '.join(ports)}\n")
        for d in mos:
            fo.write(f"{d['name']} {d['d']} {d['g']} {d['s']} {d['b']} {d['model']} "
                     f"L={d['L']:g}u W={d['W']:g}u nf={d['nf']}\n")
        for i, (d, g, s, b, m, L, W) in enumerate(dums):
            fo.write(f"XDUM{i} {d} {g} {s} {b} {m} L={L:g}u W={W:g}u nf=1\n")
        for r in res:
            fo.write(f"{r['name']} {r['a']} {r['b']} {r['bulk']} {r['model']} "
                     f"r_width={r['W']:g}u r_length={r['L']:g}u\n")
        for rname, _col, nb, nt in dum_res:
            fo.write(f"{rname} {nb} {nt} vss ppolyf_u_3k r_width={mrl.RES_W:g}u r_length={mrl.RES_L:g}u\n")
        for cname, na, nb, w, l in mrl.MIMS:
            cdev = "C" + cname[1:] if cname.startswith("X") else cname
            fo.write(f"{cdev} {na} {nb} cap_mim_2f0fF W={w:g}u L={l:g}u\n")
        fo.write(".ends midref\n")

    print(f"midref_ref_mos = {len(mos)}")
    print(f"midref_ref_dummies_mos = {len(dums)}")
    print(f"midref_ref_res_branches = {len(res)}")
    print(f"midref_ref_res_strips = {len(xrt_strips) + len(xrb_strips)}")
    print(f"midref_ref_dummies_res = {len(dum_res)}")
    print(f"midref_ref_mims = {len(caps)}")
    print(f"midref_xct_side_um = {mrl.XCT_SIDE:.3f} (schematic {ref_c_by['XCT']['W']:.3f})")
    print(f"midref_finger_mismatches = {len(bad)}")
    print(f"midref_finger_detail = {','.join(bad) or 'none'}")
    return len(bad)


def swapped_pins_control(gds: str, out: str, a: str = "out", b: str = "ib") -> int:
    """Swap pin labels (out <-> ib) as a negative control.
    Geometry is identical (same DRC), but LVS and pin_names must reject it."""
    import klayout.db as kdb
    layout = kdb.Layout()
    layout.read(gds)
    top = layout.top_cell()
    swapped = 0
    for li in layout.layer_indexes():
        for sh in top.shapes(li).each():
            if sh.is_text() and sh.text_string in (a, b):
                t = sh.text
                t.string = b if sh.text_string == a else a
                sh.text = t
                swapped += 1
    os.makedirs(os.path.dirname(out), exist_ok=True)
    layout.write(out)
    return swapped


def _labels(c):
    layout = c.kcl.layout
    for li in layout.layer_indexes():
        for sh in c.kdb_cell.shapes(li).each():
            if sh.is_text():
                yield sh.text_string


def main():
    if sys.argv[1:2] == ["--control"]:
        gds = os.path.join(OUT, "gds", "midref.gds")
        out = os.path.join(OUT, "control", "midref.gds")
        n = swapped_pins_control(gds, out, "out", "ib")
        print(f"midref_ctl_swapped_labels = {n}")
        return

    gf180mcu.PDK.activate()
    for d in (os.path.join(OUT, "gds"), os.path.join(OUT, "render"), ASSETS):
        os.makedirs(d, exist_ok=True)

    c = mrl.midref()
    gds = os.path.join(OUT, "gds", "midref.gds")
    c.write_gds(gds)

    labels = sorted(set(_labels(c)))
    print(f"# gdsfactory {gf.__version__}, gf180mcu {gf180mcu.__version__}")
    print(f"midref_fingers_real = {c.info['fingers_real']}")
    print(f"midref_fingers_dummy = {c.info['fingers_dummy']}")
    print(f"midref_fingers_total = {c.info['fingers_total']}")
    print(f"midref_resistors_real = {c.info['resistors_real']}")
    print(f"midref_resistors_dummy = {c.info['resistors_dummy']}")
    print(f"midref_tap_contacts = {c.info['tap_contacts']}")
    print(f"midref_cuts = {c.info['cuts']}")
    print(f"midref_gate_contacts_min_per_head = {min(v[0] for v in c.info['gate_contacts'].values())}")
    print(f"midref_centroid_err_um = {c.info['centroid_err_um']}")
    print(f"midref_centroid_worst_um = {c.info['centroid_worst_um']:.4f}")
    print(f"midref_pins = {sum(1 for p in mrl.PORTS if p in labels)}")
    print(f"midref_pins_expected = {len(mrl.PORTS)}")
    print(f"midref_pin_names = {','.join(p for p in mrl.PORTS if p in labels)}")
    print(f"midref_net_labels = {','.join(n for n in labels if n not in mrl.PORTS) or 'none'}")
    print(f"midref_width_um = {c.dxsize:.3f}")
    print(f"midref_height_um = {c.dysize:.3f}")
    print(f"midref_area_um2 = {c.dxsize * c.dysize:.1f}")
    print(f"midref_gds_bytes = {os.path.getsize(gds)}")

    # Render 1: full layout with n-well (21/0) hidden so wiring & MIMs are clear
    png_full = os.path.join(ASSETS, "midref.png")
    b1 = render(gds, png_full, hide="21/0")
    print(f"midref_render_full_bytes = {b1}")

    # Render 2: MIM + Metal4/5 + Via4 hidden so resistor array, MOS & M1..M3 routing are visible
    png_nomim = os.path.join(ASSETS, "midref_nomim.png")
    b2 = render(gds, png_nomim, hide="21/0,46/0,46/10,41/0,81/0,81/10,75/0,117/5,117/10")
    print(f"midref_render_nomim_bytes = {b2}")

    bad = write_lvs_reference(os.path.join(OUT, "midref_lvs.spice"))
    if bad:
        raise SystemExit(f"device verification failed with {bad} mismatches")


if __name__ == "__main__":
    main()
