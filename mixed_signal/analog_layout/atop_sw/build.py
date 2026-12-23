#!/usr/bin/env python3
"""Build atop_sw headlessly: GDS, renders, LVS reference, device check, negative controls.

    python3 build.py                       # GDS, renders, LVS reference, device check
    python3 build.py --control vfe vramp   # copy of the GDS with two labels swapped
    python3 build.py --markers             # first DRC markers per rule (debug)
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANALOG_LAYOUT = os.path.dirname(HERE)
MS = os.path.dirname(ANALOG_LAYOUT)
TOP_SPICE = os.path.join(MS, "Analog_top", "analog_top.spice")
OUT = os.path.join(HERE, "build")
ASSETS = os.path.join(HERE, "assets")
CELL = "atop_sw"
#- instances of atop_cell that are not part of this layout
SKIP = ("XCMP", "XFF")

sys.path.insert(0, HERE)


def render(gds: str, png: str, hide: str = "", width: int = 1500, height: int = 2100) -> int:
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    cmd = ["klayout", "-z", "-rd", f"input={gds}", "-rd", f"out={png}",
           "-rd", f"width={width}", "-rd", f"height={height}"]
    if hide:
        cmd += ["-rd", f"hide={hide}"]
    cmd += ["-r", os.path.join(ANALOG_LAYOUT, "klayout", "render.rb")]
    r = subprocess.run(cmd, cwd=HERE, env=env, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    name = os.path.splitext(os.path.basename(png))[0]
    with open(os.path.join(OUT, f"render-{name}.txt"), "w") as fo:
        fo.write(r.stdout)
    return os.path.getsize(png) if os.path.exists(png) else 0


def read_subckts(path: str) -> dict:
    """{name: (ports, [token lists])}, continuation lines joined."""
    lines = []
    for raw in open(path):
        s = raw.rstrip("\n")
        if s.startswith("+") and lines:
            lines[-1] += " " + s[1:]
        else:
            lines.append(s)
    subs, cur = {}, None
    for s in lines:
        t = s.split()
        if not t or t[0].startswith("*"):
            continue
        if t[0].lower() == ".subckt":
            cur = t[1]
            subs[cur] = (t[2:], [])
        elif t[0].lower() == ".ends":
            cur = None
        elif cur is not None:
            subs[cur][1].append(t)
    return subs


def flatten_cell(path: str):
    """atop_cell without XCMP / XFF, switches flattened: (mos, caps)."""
    subs = read_subckts(path)
    if "atop_cell" not in subs:
        raise SystemExit(f"no .subckt atop_cell in {path}")
    mos, caps = [], []

    def emit(prefix, t, netmap):
        kv = {k.lower(): v for k, v in (tok.split("=", 1) for tok in t if "=" in tok)}
        pos = [tok for tok in t[1:] if "=" not in tok]
        model, nets = pos[-1], [netmap.get(n, n) for n in pos[:-1]]
        name = prefix + t[0]
        if model in ("nfet_03v3", "pfet_03v3"):
            mos.append(dict(name=name, d=nets[0], g=nets[1], s=nets[2], b=nets[3], model=model,
                            L=float(kv["l"].rstrip("u")), W=float(kv["w"].rstrip("u")),
                            nf=int(kv.get("nf", "1")), m=int(kv.get("m", "1"))))
        elif model == "cap_mim_2f0_m4m5_noshield":
            caps.append(dict(name=name, a=nets[0], b=nets[1],
                             W=float(kv["c_width"].rstrip("u")),
                             L=float(kv["c_length"].rstrip("u"))))
        elif model in subs:
            ports, body = subs[model]
            sub_map = dict(zip(ports, nets))
            for bt in body:
                emit(name + ".", bt, sub_map)
        else:
            raise SystemExit(f"unexpected device in atop_cell: {' '.join(t)}")

    for t in subs["atop_cell"][1]:
        if t[0] in SKIP:
            continue
        emit("", t, {})
    return mos, caps


def write_lvs_reference(path: str, lay) -> int:
    mos, caps = flatten_cell(TOP_SPICE)
    bad = []
    drawn = {d[0]: d for d in lay.DEVICES}
    for r in mos:
        d = drawn.get(r["name"])
        if d is None:
            bad.append(f"{r['name']}:not-drawn")
            continue
        _n, model, dd, g, s, L, W = d
        if (model != r["model"] or g != r["g"] or {dd, s} != {r["d"], r["s"]}
                or abs(L - r["L"]) > 1e-9 or abs(W - r["W"] * r["m"]) > 1e-9
                or r["nf"] * r["m"] != 1):
            bad.append(f"{r['name']}:({dd},{g},{s},{L},{W})")
        want_b = "vdd" if model == "pfet_03v3" else "vss"
        if r["b"] != want_b:
            bad.append(f"{r['name']}:bulk={r['b']}")
    for name in drawn:
        if name not in {r["name"] for r in mos}:
            bad.append(f"{name}:not-in-schematic")
    if len(caps) != len(lay.MIMS):
        bad.append(f"mims:{len(lay.MIMS)}!={len(caps)}")
    for cap, m in zip(caps, lay.MIMS):
        if (cap["a"], cap["b"]) != (m[1], m[2]) or abs(cap["W"] - m[3]) > 1e-9 \
                or abs(cap["L"] - m[4]) > 1e-9:
            bad.append(f"{cap['name']}:({cap['a']},{cap['b']},{cap['W']},{cap['L']})")

    with open(path, "w") as fo:
        fo.write("* LVS reference for analog_layout/atop_sw (atop_sw).\n"
                 "* GENERATED by build.py from mixed_signal/Analog_top/analog_top.spice:\n"
                 "* atop_cell without XCMP and XFF, sw_s0 / sw_s1 / sw_s2 flattened. Do not edit.\n"
                 f".subckt {CELL} {' '.join(lay.PORTS)}\n")
        for r in mos:
            fo.write(f"{r['name'].replace('.', '_')} {r['d']} {r['g']} {r['s']} {r['b']} "
                     f"{r['model']} L={r['L']:g}u W={r['W']:g}u nf={r['nf']}\n")
        for cap in caps:
            fo.write(f"C{cap['name'][1:]} {cap['a']} {cap['b']} cap_mim_2f0fF "
                     f"W={cap['W']:g}u L={cap['L']:g}u\n")
        fo.write(f".ends {CELL}\n")

    print(f"atop_sw_ref_mos = {len(mos)}")
    print("atop_sw_ref_dummies_mos = 0")
    print(f"atop_sw_ref_mims = {len(caps)}")
    print(f"atop_sw_device_mismatches = {len(bad)}")
    print(f"atop_sw_device_detail = {','.join(bad) or 'none'}")
    return len(bad)


def swapped_pins_control(gds: str, out: str, a: str, b: str) -> int:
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


def markers(n_first: int = 4):
    """First markers of every violated rule, from the DRC report database."""
    import klayout.rdb as rdb
    path = os.path.join(ANALOG_LAYOUT, "work", f"{CELL}-drc.lyrdb")
    if not os.path.exists(path):
        print("atop_sw_drc_markers = no-report")
        return
    db = rdb.ReportDatabase("drc")
    db.load(path)
    for cat in db.each_category():
        items = [it for it in db.each_item_per_category(cat.rdb_id())]
        if not items:
            continue
        where = []
        for it in items[:n_first]:
            for v in it.each_value():
                s = str(v)
                where.append(s[:90])
                break
        print(f"REPORT: {cat.name()} n={len(items)} " + " | ".join(where))


PREV = os.path.join(HERE, "data", "prev_single_cut", "atop_sw_layout.py")
VIA_CLASSES = ("via1", "via2", "via3", "via4", "via4_mim")


def measure(c, lay, hints=()):
    """Cut census, bot metal area, pins and size of a built component (plain data)."""
    rows, singles = lay.cut_census(c.kdb_cell, c.kcl.layout, hints)
    return dict(rows=rows, singles=singles,
                bot=lay.bot_metal_area(c.kdb_cell, c.kcl.layout),
                pins={k: list(v) for k, v in c.info["pins"].items()},
                size=[round(c.dxsize, 3), round(c.dysize, 3)])


def prev_json():
    """The same measurement on the single-cut generator kept in data/prev_single_cut.
    Run in its own process: both generators name their cell atop_sw."""
    import importlib.util
    import json
    import gf180mcu
    import atop_sw_layout as lay
    gf180mcu.PDK.activate()
    spec = importlib.util.spec_from_file_location("atop_sw_layout_prev", PREV)
    prev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prev)
    print("PREV_JSON " + json.dumps(measure(prev.atop_sw(), lay)))


def print_census(c, lay) -> None:
    import json
    now = measure(c, lay, lay.atop_sw.hints)
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--prev-json"], cwd=HERE,
                       text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    old = None
    for line in r.stdout.splitlines():
        if line.startswith("PREV_JSON "):
            old = json.loads(line[len("PREV_JSON "):])
    for tag, d in (("prev_", old), ("", now)):
        if d is None:
            print("atop_sw_prev_census = not-available")
            continue
        for name, n1, n2, nm in d["rows"]:
            print(f"atop_sw_{tag}conn_{name}_1cut_2cut_more = [{n1}, {n2}, {nm}]")
        print(f"atop_sw_{tag}single_cut_connections = {len(d['singles'])}")
        bot = {f"M{k}": d["bot"][k] for k in sorted(d["bot"], key=int)}
        print(f"atop_sw_{tag}bot_metal_area_um2 = {json.dumps(bot)}")
    sg = now["singles"]
    print(f"atop_sw_single_cut_via_connections = {sum(1 for s in sg if s[0] in VIA_CLASSES)}")
    print(f"atop_sw_single_cut_gate_connections = {sum(1 for s in sg if s[0] == 'contact_gate')}")
    print(f"atop_sw_single_cut_tap_connections = {sum(1 for s in sg if s[0] == 'contact_tap')}")
    print(f"atop_sw_single_cut_sd_connections = {sum(1 for s in sg if s[0] == 'contact_sd')}")
    print(f"atop_sw_single_cut_unlisted = {sum(1 for s in sg if s[4] == 'UNLISTED')}")
    for name, x, y, net, why in sg:
        print(f"REPORT: atop_sw single cut: {name} x={x:.3f} y={y:.3f} net={net}: {why}")
    if old is not None:
        diff = [p for p in lay.PORTS if now["pins"].get(p) != old["pins"].get(p)]
        print(f"atop_sw_pin_diff_vs_prev = {len(diff)}")
        print(f"atop_sw_pin_diff_detail = {','.join(diff) or 'none'}")
        print(f"atop_sw_size_diff_vs_prev = {0 if now['size'] == old['size'] else 1}")


def main():
    if sys.argv[1:2] == ["--markers"]:
        markers()
        return
    if sys.argv[1:2] == ["--prev-json"]:
        prev_json()
        return
    if sys.argv[1:2] == ["--control"]:
        a, b = sys.argv[2], sys.argv[3]
        gds = os.path.join(OUT, "gds", f"{CELL}.gds")
        out = os.path.join(OUT, f"control_{a}_{b}", f"{CELL}.gds")
        n = swapped_pins_control(gds, out, a, b)
        print(f"atop_sw_ctl_{a}_{b}_swapped_labels = {n}")
        return

    import gdsfactory as gf
    import gf180mcu
    import atop_sw_layout as lay
    gf180mcu.PDK.activate()
    for d in (os.path.join(OUT, "gds"), ASSETS):
        os.makedirs(d, exist_ok=True)

    c = lay.atop_sw()
    gds = os.path.join(OUT, "gds", f"{CELL}.gds")
    c.write_gds(gds)

    labels = set()
    for li in c.kcl.layout.layer_indexes():
        for sh in c.kdb_cell.shapes(li).each():
            if sh.is_text():
                labels.add(sh.text_string)
    print(f"# gdsfactory {gf.__version__}, gf180mcu {gf180mcu.__version__}")
    print(f"atop_sw_mos = {c.info['mos']}")
    print(f"atop_sw_mims = {c.info['mims']}")
    print(f"atop_sw_tap_contacts = {c.info['tap_contacts']}")
    print(f"atop_sw_cuts_co_v1_v2_v3_v4 = {c.info['cuts']}")
    print(f"atop_sw_pins = {sum(1 for p in lay.PORTS if p in labels)}")
    print(f"atop_sw_pins_expected = {len(lay.PORTS)}")
    print(f"atop_sw_net_labels = {','.join(n for n in lay.INTERNAL_NETS if n in labels)}")
    for name in lay.PORTS:
        lyr, x, y = c.info["pins"][name]
        print(f"atop_sw_pin_{name} = {lyr} x={x:.3f} y={y:.3f}")
    print(f"atop_sw_fusetop_box = {c.info['fusetop_box']}")
    print(f"atop_sw_mim_m4_box = {c.info['mim_m4_box']}")
    print(f"atop_sw_nwell_box = {c.info['nwell_box']}")
    print(f"atop_sw_width_um = {c.dxsize:.3f}")
    print(f"atop_sw_height_um = {c.dysize:.3f}")
    print(f"atop_sw_area_um2 = {c.dxsize * c.dysize:.1f}")
    print(f"atop_sw_gds_bytes = {os.path.getsize(gds)}")
    print_census(c, lay)

    b1 = render(gds, os.path.join(ASSETS, "atop_sw.png"), hide="21/0")
    print(f"atop_sw_render_full_bytes = {b1}")
    b2 = render(gds, os.path.join(ASSETS, "atop_sw_nomim.png"),
                hide="21/0,46/0,46/10,81/0,81/10,75/0,117/5,117/10")
    print(f"atop_sw_render_nomim_bytes = {b2}")

    bad = write_lvs_reference(os.path.join(OUT, f"{CELL}_lvs.spice"), lay)
    if bad:
        raise SystemExit(f"device verification failed with {bad} mismatches")


if __name__ == "__main__":
    main()
