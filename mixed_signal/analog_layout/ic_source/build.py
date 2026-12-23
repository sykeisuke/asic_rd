#!/usr/bin/env python3
"""Build ic_source layout headlessly: GDS, KLayout renders, LVS reference,
finger/resistor/MIM/stdcell verification, centroid check, and swapped-pin negative control.

    python3 build.py            # GDS, renders, LVS ref, checks
    python3 build.py --control  # copy GDS with iout <-> ibias swapped
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
MS = os.path.dirname(ANALOG_LAYOUT)
IC_SPICE = os.path.join(MS, "ic_source", "ic_source.spice")
STD_SPICE = "/foss/pdk_libs/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/spice/gf180mcu_as_sc_mcu7t3v3.spice"
OUT = os.path.join(HERE, "build")
ASSETS = os.path.join(HERE, "assets")

sys.path.insert(0, HERE)

import gdsfactory as gf  # noqa: E402
import gf180mcu  # noqa: E402
import ic_source_layout as icl  # noqa: E402


def render(gds: str, png: str, hide: str = "", width: int = 2200, height: int = 1440) -> int:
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


def parse_stdcell_subckts(path: str) -> dict:
    """Parse inv_2 and nor2_2 MOS lists from gf180mcu_as_sc_mcu7t3v3.spice."""
    cells = {}
    cur = None
    for raw in open(path):
        s = raw.strip()
        if not s or s.startswith("*"):
            continue
        t = s.split()
        if t[0].lower() == ".subckt" and t[1] in ("gf180mcu_as_sc_mcu7t3v3__inv_2",
                                                   "gf180mcu_as_sc_mcu7t3v3__nor2_2"):
            cur = t[1]
            cells[cur] = dict(ports=t[2:], mos=[])
            continue
        if cur and t[0].lower() == ".ends":
            cur = None
            continue
        if cur:
            kv = {k.lower(): v for k, v in (tok.split("=", 1) for tok in t if "=" in tok)}
            model = [tok for tok in t[1:] if "=" not in tok][-1]
            cells[cur]["mos"].append(dict(
                name=t[0], d=t[1], g=t[2], s=t[3], b=t[4], model=model,
                L=float(kv["l"].rstrip("u")), W=float(kv["w"].rstrip("u")),
            ))
    return cells


def parse_ic_source_spice(path: str):
    """Parse ic_source.spice into ports, analog MOS, resistors, MIM caps, and digital stdcells."""
    ports, mos, res, caps, stds = None, [], [], [], []
    inside = False
    for raw in open(path):
        s = raw.strip()
        if not s or s.startswith("*"):
            continue
        t = s.split()
        if t[0].lower() == ".subckt" and t[1] == "ic_source":
            ports, inside = t[2:], True
            continue
        if inside and t[0].lower() == ".ends":
            break
        if not inside:
            continue
        kv = {k.lower(): v for k, v in (tok.split("=", 1) for tok in t if "=" in tok)}
        non_kv = [tok for tok in t[1:] if "=" not in tok]
        model = non_kv[-1]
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
                m=int(kv.get("m", "1")),
            ))
        elif model.startswith("gf180mcu_as_sc_mcu7t3v3__"):
            stds.append(dict(name=t[0], conns=non_kv[:-1], model=model))
        else:
            raise SystemExit(f"unexpected device in {path}: {s}")
    if ports is None:
        raise SystemExit(f"no .subckt ic_source in {path}")
    return ports, mos, res, caps, stds


def write_lvs_reference(path: str) -> int:
    """Generate flat KLayout LVS reference netlist from ic_source.spice + stdcells + layout dummies,
    and verify every analog MOS finger, resistor strip, MIM unit, and stdcell."""
    ports, mos, res, caps, stds = parse_ic_source_spice(IC_SPICE)
    if tuple(ports) != tuple(icl.PORTS):
        raise SystemExit(f"ic_source ports {ports} != layout {icl.PORTS}")

    std_defs = parse_stdcell_subckts(STD_SPICE)

    by_name = {d["name"]: d for d in mos}
    drawn = {}
    bad = []
    for _row, dev, g, nl, nr, L, W in icl.fingers():
        if dev == icl.DUM:
            continue
        if dev not in by_name:
            bad.append(f"{dev}:not-in-netlist")
            continue
        ref = by_name[dev]
        if g != ref["g"] or {nl, nr} != {ref["d"], ref["s"]} or abs(L - ref["L"]) > 1e-9:
            bad.append(f"{dev}:terminals({nl},{g},{nr})!=({ref['d']},{ref['g']},{ref['s']})")
        drawn.setdefault(dev, []).append(W)

    for name, ref in by_name.items():
        tot_w_ref = round(ref["W"] * ref["m"], 6)
        tot_nf_ref = ref["nf"] * ref["m"]
        wsum = round(sum(drawn.get(name, [])), 6)
        if abs(wsum - tot_w_ref) > 1e-9:
            bad.append(f"{name}:W{wsum}!={tot_w_ref}")
        if len(drawn.get(name, [])) != tot_nf_ref:
            bad.append(f"{name}:fingers{len(drawn.get(name, []))}!={tot_nf_ref}")

    # Verify all 49 resistors 1:1
    ref_r_by = {r["name"]: r for r in res}
    drawn_r_real = [r for r in icl.RESISTORS if not r[0].startswith("XRDUM")]
    if len(drawn_r_real) != len(res):
        bad.append(f"res_count:{len(drawn_r_real)}!={len(res)}")
    for rname, _row, _col, nb, nt in drawn_r_real:
        if rname not in ref_r_by:
            bad.append(f"{rname}:not-in-netlist")
            continue
        rr = ref_r_by[rname]
        if {nb, nt} != {rr["a"], rr["b"]}:
            bad.append(f"{rname}:terms({nb},{nt})!=({rr['a']},{rr['b']})")

    # Verify all 92 MIM units
    tot_mims_ref = sum(c["m"] for c in caps)
    tot_mims_lay = sum(m[5] for m in icl.MIMS)
    if tot_mims_ref != tot_mims_lay:
        bad.append(f"mim_count:{tot_mims_lay}!={tot_mims_ref}")

    dums = icl.dummies()
    dum_res = [r for r in icl.RESISTORS if r[0].startswith("XRDUM")]

    std_mos_count = 0
    with open(path, "w") as fo:
        fo.write("* Flat LVS reference for analog_layout/ic_source/ic_source_layout.py (ic_source).\n"
                 "* GENERATED by build.py from mixed_signal/ic_source/ic_source.spice -- do not edit.\n"
                 "* Analog devices verbatim; 7 frozen stdcells flattened to 36 MOS with dvdd/dvss bulks;\n"
                 "* 92 unit MIMs mapped to cap_mim_2f0fF; XDUM* / XRDUM* are layout dummies.\n"
                 f".subckt ic_source {' '.join(ports)}\n")
        for d in mos:
            fo.write(f"{d['name']} {d['d']} {d['g']} {d['s']} {d['b']} {d['model']} "
                     f"L={d['L']:g}u W={d['W']:g}u nf={d['nf']}\n")
        for i, (d, g, s, b, m, L, W) in enumerate(dums):
            fo.write(f"XDUM{i} {d} {g} {s} {b} {m} L={L:g}u W={W:g}u nf=1\n")
        # Flatten the 7 standard cells (36 digital MOS)
        for st in stds:
            sc = std_defs[st["model"]]
            pmap = dict(zip(sc["ports"], st["conns"]))
            for dm in sc["mos"]:
                def mnet(n):
                    return pmap[n] if n in pmap else f"{st['name']}_{n.replace('#', '')}"
                fo.write(f"{st['name']}_{dm['name']} {mnet(dm['d'])} {mnet(dm['g'])} "
                         f"{mnet(dm['s'])} {mnet(dm['b'])} {dm['model']} "
                         f"L={dm['L']:g}u W={dm['W']:g}u nf=1\n")
                std_mos_count += 1
        for r in res:
            rname_clean = r["name"].replace("[", "_").replace("]", "")
            a_clean = r["a"].replace("[", "_").replace("]", "")
            b_clean = r["b"].replace("[", "_").replace("]", "")
            fo.write(f"{rname_clean} {a_clean} {b_clean} {r['bulk']} {r['model']} "
                     f"r_width={r['W']:g}u r_length={r['L']:g}u\n")
        for rname, _row, _col, nb, nt in dum_res:
            fo.write(f"{rname} {nb} {nt} avss ppolyf_u_3k r_width={icl.RES_W:g}u r_length={icl.RES_L:g}u\n")
        for cap in caps:
            cname = "C" + cap["name"][1:] if cap["name"].startswith("X") else cap["name"]
            for idx in range(cap["m"]):
                fo.write(f"{cname}_{idx} {cap['a']} {cap['b']} cap_mim_2f0fF "
                         f"W={cap['W']:g}u L={cap['L']:g}u\n")
        fo.write(".ends ic_source\n")

    print(f"ic_source_ref_mos_analog = {len(mos)}")
    print(f"ic_source_ref_mos_digital = {std_mos_count}")
    print(f"ic_source_ref_dummies_mos = {len(dums)}")
    print(f"ic_source_ref_res = {len(res)}")
    print(f"ic_source_ref_dummies_res = {len(dum_res)}")
    print(f"ic_source_ref_mims = {tot_mims_ref}")
    print(f"ic_source_finger_mismatches = {len(bad)}")
    print(f"ic_source_finger_detail = {','.join(bad) or 'none'}")
    return len(bad)


def swapped_pins_control(gds: str, out: str, a: str = "iout", b: str = "ibias") -> int:
    """Swap pin labels (iout <-> ibias) as a negative control."""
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
        gds = os.path.join(OUT, "gds", "ic_source.gds")
        out = os.path.join(OUT, "control", "ic_source.gds")
        n = swapped_pins_control(gds, out, "iout", "ibias")
        print(f"ic_source_ctl_swapped_labels = {n}")
        return

    gf180mcu.PDK.activate()
    for d in (os.path.join(OUT, "gds"), os.path.join(OUT, "render"), ASSETS):
        os.makedirs(d, exist_ok=True)

    c = icl.ic_source()
    gds = os.path.join(OUT, "gds", "ic_source.gds")
    c.write_gds(gds)
    import json
    with open(os.path.join(OUT, "cut_tags.json"), "w") as fo:
        json.dump(icl.CUT_TAGS, fo)

    labels = sorted(set(_labels(c)))
    print(f"# gdsfactory {gf.__version__}, gf180mcu {gf180mcu.__version__}")
    print(f"ic_source_fingers_real = {c.info['fingers_real']}")
    print(f"ic_source_fingers_dummy = {c.info['fingers_dummy']}")
    print(f"ic_source_fingers_total = {c.info['fingers_total']}")
    print(f"ic_source_stdcells = {c.info['stdcells']}")
    print(f"ic_source_stdcell_mos = {c.info['stdcell_mos']}")
    print(f"ic_source_resistors_real = {c.info['resistors_real']}")
    print(f"ic_source_resistors_dummy = {c.info['resistors_dummy']}")
    print(f"ic_source_mim_units = {c.info['mims_units']}")
    print(f"ic_source_tap_contacts = {c.info['tap_contacts']}")
    print(f"ic_source_cuts = {c.info['cuts']}")
    print(f"ic_source_centroid_err_um = {c.info['centroid_err_um']}")
    print(f"ic_source_centroid_worst_um = {c.info['centroid_worst_um']:.4f}")
    print(f"ic_source_pins = {sum(1 for p in icl.PORTS if p in labels)}")
    print(f"ic_source_pins_expected = {len(icl.PORTS)}")
    print(f"ic_source_pin_names = {','.join(p for p in icl.PORTS if p in labels)}")
    print(f"ic_source_net_labels = {','.join(n for n in labels if n not in icl.PORTS) or 'none'}")
    print(f"ic_source_width_um = {c.dxsize:.3f}")
    print(f"ic_source_height_um = {c.dysize:.3f}")
    print(f"ic_source_area_um2 = {c.dxsize * c.dysize:.1f}")
    print(f"ic_source_gds_bytes = {os.path.getsize(gds)}")

    # Render 1: full 5LM layout (hide n-well 21/0 so devices & MIMs are clear)
    png_full = os.path.join(ASSETS, "ic_source.png")
    b1 = render(gds, png_full, hide="21/0")
    print(f"ic_source_render_full_bytes = {b1}")

    # Render 2: MIM + Metal4/5 + Via4 hidden so resistors, MOS, DNWELL digital & M1..M3 routing shine
    png_nomim = os.path.join(ASSETS, "ic_source_nomim.png")
    b2 = render(gds, png_nomim, hide="21/0,46/0,46/10,41/0,81/0,81/10,75/0,117/5,117/10")
    print(f"ic_source_render_nomim_bytes = {b2}")

    bad = write_lvs_reference(os.path.join(OUT, "ic_source_lvs.spice"))
    if bad:
        raise SystemExit(f"device verification failed with {bad} mismatches")


if __name__ == "__main__":
    main()
