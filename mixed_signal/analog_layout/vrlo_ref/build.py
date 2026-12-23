#!/usr/bin/env python3
"""Build vrlo_ref layout headlessly: GDS, KLayout renders, LVS reference,
finger/resistor/MIM verification, centroid check, and swapped-pin negative control.

    python3 build.py            # GDS, renders, LVS ref, checks
    python3 build.py --control  # copy GDS with vrlo <-> ib swapped
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
MS = os.path.dirname(ANALOG_LAYOUT)
VR_SPICE = os.path.join(MS, "vrlo_ref", "vrlo_ref.spice")
OUT = os.path.join(HERE, "build")
ASSETS = os.path.join(HERE, "assets")

sys.path.insert(0, HERE)

import gdsfactory as gf  # noqa: E402
import gf180mcu  # noqa: E402
import vrlo_ref_layout as vrl  # noqa: E402


def render(gds: str, png: str, hide: str = "", width: int = 2000, height: int = 1280) -> int:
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


def parse_vrlo_ref_spice(path: str):
    """Parse vrlo_ref.spice into ports, MOS, resistors, and MIM caps."""
    ports, mos, res, caps = None, [], [], []
    inside = False
    for raw in open(path):
        s = raw.strip()
        if not s or s.startswith("*"):
            continue
        t = s.split()
        if t[0].lower() == ".subckt" and t[1] == "vrlo_ref":
            ports, inside = t[2:], True
            continue
        if inside and t[0].lower() == ".ends":
            break
        if not inside:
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
        raise SystemExit(f"no .subckt vrlo_ref in {path}")
    return ports, mos, res, caps


def write_lvs_reference(path: str) -> int:
    """Generate KLayout LVS reference netlist from vrlo_ref.spice + layout dummies,
    and check every MOS finger, resistor strip, and MIM against vrlo_ref.spice."""
    ports, mos, res, caps = parse_vrlo_ref_spice(VR_SPICE)
    if tuple(ports) != tuple(vrl.PORTS):
        raise SystemExit(f"vrlo_ref ports {ports} != layout {vrl.PORTS}")

    by_name = {d["name"]: d for d in mos}
    drawn = {}
    bad = []
    for _row, dev, g, nl, nr, L, W in vrl.fingers():
        if dev == vrl.DUM:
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

    # Verify resistor chain matches schematic 1:1
    ref_r_by = {r["name"]: r for r in res}
    drawn_r_real = [r for r in vrl.RESISTORS if not r[0].startswith("XRDUM")]
    if len(drawn_r_real) != len(res):
        bad.append(f"res_count:{len(drawn_r_real)}!={len(res)}")
    for rname, _row, _col, nb, nt in drawn_r_real:
        if rname not in ref_r_by:
            bad.append(f"{rname}:not-in-netlist")
            continue
        rr = ref_r_by[rname]
        if {nb, nt} != {rr["a"], rr["b"]}:
            bad.append(f"{rname}:terms({nb},{nt})!=({rr['a']},{rr['b']})")

    dums = vrl.dummies()
    dum_res = [r for r in vrl.RESISTORS if r[0].startswith("XRDUM")]

    with open(path, "w") as fo:
        fo.write("* LVS reference for analog_layout/vrlo_ref/vrlo_ref_layout.py (vrlo_ref).\n"
                 "* GENERATED by build.py from mixed_signal/vrlo_ref/vrlo_ref.spice -- do not edit.\n"
                 "* Real devices verbatim; cap_mim_2f0_m4m5_noshield mapped to KLayout cap_mim_2f0fF;\n"
                 "* XDUM* / XRDUM*: layout dummy fingers and dummy resistor strips (hard off / tied).\n"
                 f".subckt vrlo_ref {' '.join(ports)}\n")
        for d in mos:
            fo.write(f"{d['name']} {d['d']} {d['g']} {d['s']} {d['b']} {d['model']} "
                     f"L={d['L']:g}u W={d['W']:g}u nf={d['nf']}\n")
        for i, (d, g, s, b, m, L, W) in enumerate(dums):
            fo.write(f"XDUM{i} {d} {g} {s} {b} {m} L={L:g}u W={W:g}u nf=1\n")
        for r in res:
            fo.write(f"{r['name']} {r['a']} {r['b']} {r['bulk']} {r['model']} "
                     f"r_width={r['W']:g}u r_length={r['L']:g}u\n")
        for rname, _row, _col, nb, nt in dum_res:
            fo.write(f"{rname} {nb} {nt} avss ppolyf_u_3k r_width={vrl.RES_W:g}u r_length={vrl.RES_L:g}u\n")
        for cap in caps:
            cname = "C" + cap["name"][1:] if cap["name"].startswith("X") else cap["name"]
            fo.write(f"{cname} {cap['a']} {cap['b']} cap_mim_2f0fF W={cap['W']:g}u L={cap['L']:g}u\n")
        fo.write(".ends vrlo_ref\n")

    print(f"vrlo_ref_ref_mos = {len(mos)}")
    print(f"vrlo_ref_ref_dummies_mos = {len(dums)}")
    print(f"vrlo_ref_ref_res = {len(res)}")
    print(f"vrlo_ref_ref_dummies_res = {len(dum_res)}")
    print(f"vrlo_ref_ref_mims = {len(caps)}")
    print(f"vrlo_ref_finger_mismatches = {len(bad)}")
    print(f"vrlo_ref_finger_detail = {','.join(bad) or 'none'}")
    return len(bad)


def swapped_pins_control(gds: str, out: str, a: str = "vrlo", b: str = "ib") -> int:
    """Swap pin labels (vrlo <-> ib) as a negative control.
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
        gds = os.path.join(OUT, "gds", "vrlo_ref.gds")
        out = os.path.join(OUT, "control", "vrlo_ref.gds")
        n = swapped_pins_control(gds, out, "vrlo", "ib")
        print(f"vrlo_ref_ctl_swapped_labels = {n}")
        return

    gf180mcu.PDK.activate()
    for d in (os.path.join(OUT, "gds"), os.path.join(OUT, "render"), ASSETS):
        os.makedirs(d, exist_ok=True)

    c = vrl.vrlo_ref()
    gds = os.path.join(OUT, "gds", "vrlo_ref.gds")
    c.write_gds(gds)

    labels = sorted(set(_labels(c)))
    print(f"# gdsfactory {gf.__version__}, gf180mcu {gf180mcu.__version__}")
    print(f"vrlo_ref_fingers_real = {c.info['fingers_real']}")
    print(f"vrlo_ref_fingers_dummy = {c.info['fingers_dummy']}")
    print(f"vrlo_ref_fingers_total = {c.info['fingers_total']}")
    print(f"vrlo_ref_resistors_real = {c.info['resistors_real']}")
    print(f"vrlo_ref_resistors_dummy = {c.info['resistors_dummy']}")
    print(f"vrlo_ref_tap_contacts = {c.info['tap_contacts']}")
    print(f"vrlo_ref_cuts = {c.info['cuts']}")
    print(f"vrlo_ref_gate_heads = {c.info['gate_heads']}")
    print(f"vrlo_ref_gate_contacts = {c.info['gate_contacts']}")
    print(f"vrlo_ref_centroid_err_um = {c.info['centroid_err_um']}")
    print(f"vrlo_ref_centroid_worst_um = {c.info['centroid_worst_um']:.4f}")
    print(f"vrlo_ref_pins = {sum(1 for p in vrl.PORTS if p in labels)}")
    print(f"vrlo_ref_pins_expected = {len(vrl.PORTS)}")
    print(f"vrlo_ref_pin_names = {','.join(p for p in vrl.PORTS if p in labels)}")
    print(f"vrlo_ref_net_labels = {','.join(n for n in labels if n not in vrl.PORTS) or 'none'}")
    print(f"vrlo_ref_width_um = {c.dxsize:.3f}")
    print(f"vrlo_ref_height_um = {c.dysize:.3f}")
    print(f"vrlo_ref_area_um2 = {c.dxsize * c.dysize:.1f}")
    print(f"vrlo_ref_gds_bytes = {os.path.getsize(gds)}")

    # Render 1: full layout with n-well (21/0) hidden so wiring & MIMs are clear
    png_full = os.path.join(ASSETS, "vrlo_ref.png")
    b1 = render(gds, png_full, hide="21/0")
    print(f"vrlo_ref_render_full_bytes = {b1}")

    # Render 2: MIM + Metal4/5 + Via4 hidden so resistor array, MOS & M1..M3 routing are visible
    png_nomim = os.path.join(ASSETS, "vrlo_ref_nomim.png")
    b2 = render(gds, png_nomim, hide="21/0,46/0,46/10,41/0,81/0,81/10,75/0,117/5,117/10")
    print(f"vrlo_ref_render_nomim_bytes = {b2}")

    bad = write_lvs_reference(os.path.join(OUT, "vrlo_ref_lvs.spice"))
    if bad:
        raise SystemExit(f"device verification failed with {bad} mismatches")

    # Cut census (connections with 1 / 2 / more cuts per layer; target 0 single-cut
    # connections on Via1..Via4 and on gate / resistor-head contacts)
    import cut_census
    cut_census.census(gds, "vrlo_ref", getattr(vrl, "CUT_EXCEPTIONS", ()))


if __name__ == "__main__":
    main()
