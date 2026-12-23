#!/usr/bin/env python3
"""Physical-robustness audit of wsa_analog_top: what DRC and LVS do not judge.

Reads (never writes) build/gds/wsa_analog_top_labelled.gds and the LVS
database of the last macro LVS (device names and reference net names).
Connectivity here is METAL ONLY (COMP, Poly2, Contact, Metal1..5, Via1..4,
FuseTop): no well, no substrate, no label joins. A reference net that lands
on two of these nets is therefore connected by something else than metal.

Writes data/audit_*.csv and build/audit.txt. Run through run_audit.sh.
"""
import collections
import csv
import os
import sys
import time

import klayout.db as kdb

HERE = os.path.dirname(os.path.abspath(__file__))
AL = os.path.dirname(HERE)
NAME = "wsa_analog_top"
GDS = os.path.join(HERE, "build", "gds", NAME + "_labelled.gds")
LVSDB = os.path.join(AL, "work", "analog_top", "lvs-macro", NAME + ".lvsdb")
DATA = os.path.join(HERE, "data")
TXT = os.path.join(HERE, "build", "audit.txt")

LAYERS = dict(COMP=(22, 0), Poly2=(30, 0), Contact=(33, 0), Metal1=(34, 0), Via1=(35, 0),
              Metal2=(36, 0), Via2=(38, 0), Metal3=(42, 0), Via3=(40, 0), Metal4=(46, 0),
              Via4=(41, 0), Metal5=(81, 0), Nwell=(21, 0), LVPWELL=(204, 0), DNWELL=(12, 0),
              Nplus=(32, 0), Pplus=(31, 0), FuseTop=(75, 0), CAP_MK=(117, 5), SAB=(49, 0),
              RES_MK=(110, 5), Resistor=(62, 0))
TEXT_ON = {34: "m1", 36: "m2", 42: "m3", 46: "m4", 81: "m5"}
BLOCK_TAG = {"atop_dig": "dig", "midref": "midref", "ramp_simple": "ramp",
             "bias_gen_s": "bias", "ic_source": "ic", "vrlo_ref": "vrlo"}
#- second-cut heuristics (um): two cuts + one space + enclosure at both ends
CO, CO_S, CO_E = 0.22, 0.25, 0.07
VI, VI_S, VI_E = 0.26, 0.26, 0.06
PITCH = 41000

_out = []


def say(s):
    print(s, flush=True)
    _out.append(s)


def um(v):
    return round(v * 0.001, 3)


class Grid:
    def __init__(self, cs=4000):
        self.cs, self.d = cs, collections.defaultdict(list)

    def add(self, box, obj):
        cs = self.cs
        for i in range(box.left // cs, box.right // cs + 1):
            for j in range(box.bottom // cs, box.top // cs + 1):
                self.d[(i, j)].append((box, obj))

    def at(self, x, y):
        return [o for b, o in self.d.get((x // self.cs, y // self.cs), ())
                if b.left <= x <= b.right and b.bottom <= y <= b.top]

    def near(self, box):
        cs, seen, out = self.cs, set(), []
        for i in range(box.left // cs, box.right // cs + 1):
            for j in range(box.bottom // cs, box.top // cs + 1):
                for b, o in self.d.get((i, j), ()):
                    if o not in seen and b.touches(box):
                        seen.add(o)
                        out.append(o)
        return out


def polys(region):
    return [p for p in region.each()]


def grid_of(plist, cs=4000):
    g = Grid(cs)
    for i, p in enumerate(plist):
        g.add(p.bbox(), i)
    return g


def find_poly(plist, grid, x, y):
    pt = kdb.Point(x, y)
    for i in grid.at(x, y):
        if plist[i].inside(pt):
            return i
    return -1


def inner_point(p):
    b = p.bbox()
    c = b.center()
    if p.is_box() or p.inside(c):
        return c.x, c.y
    for t in kdb.Region(p).decompose_trapezoids_to_region().each():
        c = t.bbox().center()
        return c.x, c.y
    return c.x, c.y


def wcsv(name, header, rows):
    path = os.path.join(DATA, "audit_" + name + ".csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    say(f"REPORT: wrote data/audit_{name}.csv ({len(rows)} rows)")


def rdist(a, b):
    dx = max(a.left - b.right, b.left - a.right, 0)
    dy = max(a.bottom - b.top, b.bottom - a.top, 0)
    return (dx * dx + dy * dy) ** 0.5


# ---------------------------------------------------------------- load
t0 = time.time()
ly = kdb.Layout()
ly.read(GDS)
top = ly.cell(NAME)
say(f"audit_gds = {os.path.relpath(GDS, AL)}")
say(f"audit_gds_mtime = {int(os.path.getmtime(GDS))}")
say(f"audit_lvsdb_mtime = {int(os.path.getmtime(LVSDB))}")
PLAIN = os.path.join(HERE, "build", "gds", NAME + ".gds")
say(f"audit_lvsdb = {os.path.relpath(LVSDB, AL)}")
say(f"audit_lvsdb_older_than_gds = {int(os.path.getmtime(LVSDB) < os.path.getmtime(PLAIN))}")
say(f"audit_labelled_gds_older_than_gds = {int(os.path.getmtime(GDS) < os.path.getmtime(PLAIN))}")
say("REPORT: the audit read the LVS database written at "
    + time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(os.path.getmtime(LVSDB)))
    + ", the GDS written at " + time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(os.path.getmtime(PLAIN))))

insts = []          # (tag, cellname, bbox, inst)
for cname in ("atop_sw", "comparator_sk"):
    k = 0
    for inst in sorted([i for i in top.each_inst() if i.cell.name == cname],
                       key=lambda i: i.bbox().left):
        insts.append((("sw" if cname == "atop_sw" else "cmp") + str(k), cname, inst.bbox(), inst))
        k += 1
for inst in top.each_inst():
    cn = inst.cell.name
    if cn in BLOCK_TAG:
        insts.append((BLOCK_TAG[cn], cn, inst.bbox(), inst))
    elif cn == NAME + "_wires":
        insts.append(("top", cn, inst.bbox(), inst))
BLOCKS = [(t, b) for t, c, b, i in insts if t != "top"]


def block_of(x, y, grow=0):
    for t, b in BLOCKS:
        if b.left - grow <= x <= b.right + grow and b.bottom - grow <= y <= b.top + grow:
            return t
    return "top"


R = {n: kdb.Region(top.begin_shapes_rec(ly.layer(*ld))).merged() for n, ld in LAYERS.items()}
origin = {}
for tag, cn, bb, inst in insts:
    for vn in ("Contact", "Via1", "Via2", "Via3", "Via4"):
        for sh in inst.cell.shapes(ly.layer(*LAYERS[vn])).each():
            b = sh.bbox().transformed(inst.cplx_trans)
            origin[(vn, b.left, b.bottom, b.right, b.top)] = tag
#- cuts drawn in the top cell itself (none expected)
for vn in ("Contact", "Via1", "Via2", "Via3", "Via4"):
    for sh in top.shapes(ly.layer(*LAYERS[vn])).each():
        b = sh.bbox()
        origin[(vn, b.left, b.bottom, b.right, b.top)] = "top"

poly, comp = R["Poly2"], R["COMP"]
resbody = (poly & R["RES_MK"]).merged()
polyc = (poly - R["RES_MK"]).merged()
gates = (comp & poly).merged()
diff = (comp - poly).merged()
nwall = (R["Nwell"] + R["DNWELL"]).merged()
nreg = nwall - R["LVPWELL"]
ntap = ((diff & R["Nplus"]) & nreg).merged()
ptap = ((diff & R["Pplus"]) - nreg).merged()
nsd = ((diff & R["Nplus"]) - nreg).merged()
psd = ((diff & R["Pplus"]) & nreg).merged()
via4t = R["Via4"] & R["FuseTop"]
via4m = R["Via4"] - R["FuseTop"]

# ---------------------------------------------------------------- metal-only nets
fl = kdb.Layout()
fl.dbu = ly.dbu
ft = fl.create_cell("FLAT")
COND = dict(diff=diff, polyc=polyc, cont=R["Contact"], m1=R["Metal1"], v1=R["Via1"],
            m2=R["Metal2"], v2=R["Via2"], m3=R["Metal3"], v3=R["Via3"], m4=R["Metal4"],
            v4m=via4m, v4t=via4t, fuse=R["FuseTop"], m5=R["Metal5"])
l2n = kdb.LayoutToNetlist(kdb.RecursiveShapeIterator(fl, ft, []))
NL = {}
for i, (n, reg) in enumerate(COND.items()):
    li = fl.layer(1000 + i, 0)
    ft.shapes(li).insert(reg)
    NL[n] = l2n.make_polygon_layer(li, n)
for n in NL:
    l2n.connect(NL[n])
for a, b in (("diff", "cont"), ("polyc", "cont"), ("cont", "m1"), ("m1", "v1"), ("v1", "m2"),
             ("m2", "v2"), ("v2", "m3"), ("m3", "v3"), ("v3", "m4"), ("m4", "v4m"),
             ("v4m", "m5"), ("m5", "v4t"), ("v4t", "fuse")):
    l2n.connect(NL[a], NL[b])
l2n.extract_netlist()
say(f"REPORT: metal-only extraction {time.time() - t0:.0f} s")


def probe(lname, x, y):
    n = l2n.probe_net(NL[lname], kdb.DPoint(x * 0.001, y * 0.001))
    return -1 if n is None else n.cluster_id


#- labels: top level (top cell + wiring cell) and block level
top_label, blk_label = collections.defaultdict(set), collections.defaultdict(set)
label_nets = collections.defaultdict(set)
for tag, cn, bb, inst in insts + [("TOPCELL", NAME, top.bbox(), None)]:
    cell = top if inst is None else inst.cell
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        if info.datatype != 10 or info.layer not in TEXT_ON:
            continue
        for sh in cell.shapes(li).each():
            if not sh.is_text():
                continue
            p = sh.text.trans.disp
            pt = kdb.Point(p.x, p.y)
            if inst is not None:
                pt = inst.cplx_trans * pt
            nid = probe(TEXT_ON[info.layer], pt.x, pt.y)
            s = sh.text.string
            if tag in ("top", "TOPCELL"):
                if nid >= 0:
                    top_label[nid].add(s)
                label_nets[s].add(nid)
            elif nid >= 0:
                blk_label[nid].add(tag + "." + s)

# ---------------------------------------------------------------- geometry of devices
gate_l = polys(gates)
gate_g = grid_of(gate_l)
sd_l = polys(diff)
sd_g = grid_of(sd_l)
polyc_l = polys(polyc)
polyc_g = grid_of(polyc_l)
res_l = polys(resbody)
res_g = grid_of(res_l)
fuse_l = polys(R["FuseTop"])
fuse_g = grid_of(fuse_l)
comp_l = polys(comp)
comp_g = grid_of(comp_l)
nwall_l = polys(nwall)
nwall_g = grid_of(nwall_l)
lvp_l = polys(R["LVPWELL"])
lvp_g = grid_of(lvp_l)
cont_l = [p.bbox() for p in R["Contact"].each()]
cont_g = Grid(2000)
for i, b in enumerate(cont_l):
    cont_g.add(b, i)
nplus_l = polys(R["Nplus"])
nplus_g = grid_of(nplus_l)

#- contacts per poly polygon
poly_cuts = collections.defaultdict(list)
for i, b in enumerate(cont_l):
    c = b.center()
    j = find_poly(polyc_l, polyc_g, c.x, c.y)
    if j >= 0:
        poly_cuts[j].append((c.x, c.y))
poly_gates = collections.defaultdict(list)

# ---------------------------------------------------------------- LVS names
lvs = kdb.LayoutVsSchematic()
lvs.read(LVSDB)
xr = lvs.xref()
dev_at_gate, dev_at_res, dev_at_fuse = {}, {}, {}
devinfo = {}
combined = {}
unplaced = collections.Counter()
for cp in xr.each_circuit_pair():
    for p in xr.each_device_pair(cp):
        a, b = p.first(), p.second()
        if a is None or b is None:
            continue
        cls = a.device_class().name
        rn = {}
        for t in b.device_class().terminal_definitions():
            n = b.net_for_terminal(t.id())
            rn[t.name] = (n.expanded_name() if n is not None else "-").lower()
        nm = b.expanded_name()
        par = {pd.name: a.parameter(pd.id()) for pd in a.device_class().parameter_definitions()}
        devinfo[nm] = (cls, rn, par)
        combined[nm] = a.is_combined_device()
        pts = [a.trans * kdb.DPoint(0, 0)]
        for ab in a.each_combined_abstract():
            pts.append((a.trans * ab.trans) * kdb.DPoint(0, 0))
        seen = set()
        for q in pts:
            x, y = int(round(q.x * 1000)), int(round(q.y * 1000))
            if (x, y) in seen:
                continue
            seen.add((x, y))
            if "fet" in cls:
                j = find_poly(gate_l, gate_g, x, y)
                tgt = dev_at_gate
            elif "mim" in cls:
                j = find_poly(fuse_l, fuse_g, x, y)
                tgt = dev_at_fuse
            else:
                j = find_poly(res_l, res_g, x, y)
                tgt = dev_at_res
            if j < 0:
                unplaced[cls] += 1
            else:
                tgt[j] = nm
say(f"audit_lvs_devices_named = {len(devinfo)}")
say(f"audit_gate_fingers = {len(gate_l)}")
say(f"audit_gate_fingers_named = {len(dev_at_gate)}")
say(f"audit_resistor_bodies = {len(res_l)}")
say(f"audit_resistor_bodies_named = {len(dev_at_res)}")
say(f"audit_mim_plates = {len(fuse_l)}")
say(f"audit_mim_plates_named = {len(dev_at_fuse)}")
say(f"REPORT: LVS device points that hit no shape: {dict(unplaced) or 'none'}")


def split_name(nm):
    """SW0_CS -> (sw0, cs)"""
    s = nm.lower()
    for pre in ("sw0", "sw1", "sw2", "sw3", "cmp0", "cmp1", "cmp2", "cmp3", "dig", "bias",
                "midref", "vrlo", "ic", "ramp"):
        if s.startswith(pre + "_") or s.startswith(pre + "."):
            return pre, s[len(pre) + 1:]
    return "?", s


def is_dummy(nm):
    cls, rn, par = devinfo[nm]
    if "dum" in nm.lower():
        return True
    if "fet" in cls:
        return rn.get("S") == rn.get("D")
    if "mim" in cls:
        return False
    vals = [v for k, v in rn.items() if k in ("A", "B", "P", "N", "1", "2")]
    return len(vals) >= 2 and len(set(vals)) == 1


# ---------------------------------------------------------------- fingers
fingers = []
cand = {}


def vote(nid, names):
    if nid < 0:
        return
    cand[nid] = set(names) if nid not in cand else cand[nid] & set(names)


pairs_sd = []
for gi, g in enumerate(gate_l):
    gb = g.bbox()
    c = gb.center()
    big = gb.enlarged(2, 2)
    nb = [j for j in sd_g.near(big) if sd_l[j].touches(big)]
    horiz = [j for j in nb if sd_l[j].bbox().right <= gb.left + 2 or sd_l[j].bbox().left >= gb.right - 2]
    vert = [j for j in nb if sd_l[j].bbox().top <= gb.bottom + 2 or sd_l[j].bbox().bottom >= gb.top - 2]
    if len(horiz) >= len(vert):
        flow, W, Lg = "x", gb.height(), gb.width()
        lo = [j for j in horiz if sd_l[j].bbox().center().x < c.x]
        hi = [j for j in horiz if sd_l[j].bbox().center().x > c.x]
        w0, w1 = gb.bottom, gb.top
    else:
        flow, W, Lg = "y", gb.width(), gb.height()
        lo = [j for j in vert if sd_l[j].bbox().center().y < c.y]
        hi = [j for j in vert if sd_l[j].bbox().center().y > c.y]
        w0, w1 = gb.left, gb.right
    side = []
    for lst in (lo, hi):
        if not lst:
            side.append((-1, 0, 0, -1))
            continue
        j = lst[0]
        sp = sd_l[j]
        sb = sp.bbox()
        pos = set()
        cols = set()
        for ci in cont_g.near(sb):
            cc = cont_l[ci].center()
            if not sp.inside(cc):
                continue
            wv, fv = (cc.y, cc.x) if flow == "x" else (cc.x, cc.y)
            if w0 <= wv <= w1:
                pos.add(wv)
                cols.add(fv)
        ix, iy = inner_point(sp)
        side.append((j, len(pos), len(cols), probe("diff", ix, iy)))
    pj = find_poly(polyc_l, polyc_g, c.x, c.y)
    poly_gates[pj].append(gi)
    gnet = probe("polyc", c.x, c.y)
    cuts = poly_cuts.get(pj, [])
    if flow == "x":
        e_lo = sum(1 for x, y in cuts if y < gb.bottom)
        e_hi = sum(1 for x, y in cuts if y > gb.top)
    else:
        e_lo = sum(1 for x, y in cuts if x < gb.left)
        e_hi = sum(1 for x, y in cuts if x > gb.right)
    typ = "n" if find_poly(nplus_l, nplus_g, c.x, c.y) >= 0 else "p"
    nm = dev_at_gate.get(gi, "")
    ci_ = find_poly(comp_l, comp_g, c.x, c.y)
    f = dict(gi=gi, name=nm, typ=typ, flow=flow, W=W, L=Lg, x=c.x, y=c.y, box=gb,
             lo=side[0], hi=side[1], gnet=gnet, poly=pj, pcuts=len(cuts),
             pends=(1 if e_lo else 0) + (1 if e_hi else 0), comp=ci_,
             block=block_of(c.x, c.y))
    fingers.append(f)
    if nm:
        cls, rn, par = devinfo[nm]
        vote(gnet, [rn.get("G")])
        vote(side[0][3], [rn.get("S"), rn.get("D")])
        vote(side[1][3], [rn.get("S"), rn.get("D")])
        pairs_sd.append((side[0][3], side[1][3], rn.get("S"), rn.get("D")))

#- resistors: heads = poly pieces touching the body
resistors = []
for ri, rp in enumerate(res_l):
    rb = rp.bbox()
    big = rb.enlarged(2, 2)
    heads = [j for j in polyc_g.near(big) if polyc_l[j].touches(big)]
    hs = []
    for j in heads:
        ix, iy = inner_point(polyc_l[j])
        hs.append((j, len(poly_cuts.get(j, [])), probe("polyc", ix, iy)))
    nm = dev_at_res.get(ri, "")
    resistors.append(dict(ri=ri, name=nm, box=rb, heads=hs))
    #- a combined resistor may be a series string: its inner nodes carry no reference name
    if nm and len(hs) == 2 and not combined[nm]:
        cls, rn, par = devinfo[nm]
        tn = [v for k, v in rn.items() if k in ("A", "B", "P", "N", "1", "2")]
        if len(tn) >= 2:
            vote(hs[0][2], tn[:2])
            vote(hs[1][2], tn[:2])
            pairs_sd.append((hs[0][2], hs[1][2], tn[0], tn[1]))

#- MIMs
mims = []
v4t_l = [p.bbox() for p in via4t.each()]
v4t_g = Grid(4000)
for i, b in enumerate(v4t_l):
    v4t_g.add(b, i)
for fi, fp in enumerate(fuse_l):
    fb = fp.bbox()
    c = fb.center()
    vs = [v4t_l[i] for i in v4t_g.near(fb) if fb.contains(v4t_l[i].center())]
    tnet = probe("fuse", c.x, c.y)
    bnet = probe("m4", c.x, c.y)
    nm = dev_at_fuse.get(fi, "")
    mims.append(dict(fi=fi, name=nm, box=fb, vias=vs, tnet=tnet, bnet=bnet))
    if nm:
        cls, rn, par = devinfo[nm]
        tn = list(rn.values())[:2]
        vote(tnet, tn)
        vote(bnet, tn)
        pairs_sd.append((tnet, bnet, tn[0], tn[1]))

#- resolve the two-terminal ambiguity
for _ in range(6):
    for a, b, s, d in pairs_sd:
        if s == d or a < 0 or b < 0:
            continue
        for x, y in ((a, b), (b, a)):
            if len(cand.get(x, ())) == 1:
                o = (set([s, d]) - cand[x])
                if len(o) == 1:
                    cand[y] = cand[y] & o if cand[y] & o else cand[y]
netname = {}
ref_to_nets = collections.defaultdict(set)
conflicts = 0
for nid, c in cand.items():
    if len(c) == 1:
        n = next(iter(c))
        netname[nid] = n
        ref_to_nets[n].add(nid)
    elif not c:
        conflicts += 1
say(f"audit_nets_named_from_lvs = {len(netname)}")
say(f"audit_nets_ambiguous = {sum(1 for c in cand.values() if len(c) > 1)}")
say(f"audit_nets_conflicting = {conflicts}")


def nname(nid):
    if nid < 0:
        return "(none)"
    if nid in top_label:
        return "/".join(sorted(top_label[nid]))
    if nid in netname:
        return netname[nid]
    if nid in blk_label:
        return "/".join(sorted(blk_label[nid]))
    return "$" + str(nid)


sections = set(sys.argv[1:]) or {"cuts", "devices", "wells", "matching", "misc"}

# ---------------------------------------------------------------- classes of a cut
# a top wiring | b block generator | w island wrapper (atop_dig/wrap.py) |
# r router (LibreLane, inside atop_dig_grp) | c library cell.
# atop_dig is flat in the macro: its vias are told apart with the routed group
# atop_dig_grp.gds (hierarchical: standard cells against the rest), found four
# times in atop_dig by its Via1 pattern; what is in no group is the wrapper's.
NARROW = 830            # um x 1000: COMP narrower than this takes one contact only
ic_dn = [p.bbox() for p in R["DNWELL"].each()]
G = collections.Counter()
noncrit = collections.Counter()
CRIT, CRIT_ROWS = [], 0
import re
with open(os.path.join(HERE, "audit_critical_nets.csv")) as f_:
    for row in csv.DictReader(f_):
        CRIT.append(re.compile(row["net_regex"]))
dig_class = {}
GRP = os.path.join(AL, "atop_dig", "build", "gds", "atop_dig_grp.gds")
dig_inst = next((i for t, c, b, i in insts if t == "dig"), None)
dig_groups = 0
if dig_inst is not None and os.path.exists(GRP):
    gl_ = kdb.Layout()
    gl_.read(GRP)
    gt_ = gl_.top_cell()
    grp = {}
    for vn in ("Via1", "Via2", "Via3"):
        it = gt_.begin_shapes_rec(gl_.layer(*LAYERS[vn]))
        lst = []
        while not it.at_end():
            c_ = (it.shape().bbox().transformed(it.trans())).center()
            lib = gl_.cell(it.cell_index()).name.startswith("gf180mcu_")
            lst.append((c_.x, c_.y, "c" if lib else "r"))
            it.next()
        grp[vn] = lst
    here = {vn: set() for vn in grp}
    for vn in grp:
        for sh in dig_inst.cell.shapes(ly.layer(*LAYERS[vn])).each():
            c_ = sh.bbox().center()
            here[vn].add((c_.x, c_.y))
    offs = []
    if grp["Via1"]:
        gx, gy, _ = grp["Via1"][0]
        for (dx, dy) in sorted(here["Via1"]):
            ox, oy = dx - gx, dy - gy
            if all((x + ox, y + oy) in here["Via1"] for x, y, _ in grp["Via1"]):
                offs.append((ox, oy))
    dig_groups = len(offs)
    for vn in grp:
        for ox, oy in offs:
            for x, y, k in grp[vn]:
                q = dig_inst.cplx_trans * kdb.Point(x + ox, y + oy)
                dig_class[(vn, q.x, q.y)] = k
        for (x, y) in here[vn]:
            q = dig_inst.cplx_trans * kdb.Point(x, y)
            dig_class.setdefault((vn, q.x, q.y), "w")
say(f"audit_dig_groups_found = {dig_groups}")
say(f"REPORT: atop_dig vias classed with {os.path.relpath(GRP, AL)}: "
    + ", ".join(f"{k} {v}" for k, v in sorted(collections.Counter(dig_class.values()).items())))
KNAME = {"a": "a top wiring", "b": "b block generator", "w": "w island wrapper", "r": "r router",
         "c": "c library cell"}


def klass_of(org, vname, x, y):
    if org == "top":
        return KNAME["a"]
    if org == "dig":
        if vname == "Contact":
            #- the wrapper draws the guard ring's contacts; the rest is library
            return KNAME["c"] if any(b.contains(kdb.Point(x, y)) for b in ic_dn) else KNAME["w"]
        return KNAME[dig_class.get((vname, x, y), "r")]
    if org == "ic" and vname == "Contact" and any(b.contains(kdb.Point(x, y)) for b in ic_dn):
        return KNAME["c"]
    return KNAME["b"]


diff_w = {}
for f in fingers:
    for s_ in (f["lo"], f["hi"]):
        if s_[0] >= 0:
            diff_w[s_[0]] = max(diff_w.get(s_[0], 0), f["W"])

# ---------------------------------------------------------------- 1. cuts
conns = []
if "cuts" in sections or "misc" in sections:
    polyc_kind = {}

    def poly_kind(j):
        if j not in polyc_kind:
            if poly_gates.get(j):
                polyc_kind[j] = "gate poly"
            else:
                big = polyc_l[j].bbox().enlarged(2, 2)
                polyc_kind[j] = ("resistor head" if any(res_l[r].touches(big) for r in res_g.near(big))
                                 else "poly wire")
        return polyc_kind[j]

    PAIRS = [
        ("Contact", R["Contact"], "cont", [("ntap", ntap), ("ptap", ptap), ("n S/D", nsd),
                                           ("p S/D", psd), ("poly", polyc)], R["Metal1"], CO, CO_S, CO_E),
        ("Via1", R["Via1"], "v1", [("Metal1", R["Metal1"])], R["Metal2"], VI, VI_S, VI_E),
        ("Via2", R["Via2"], "v2", [("Metal2", R["Metal2"])], R["Metal3"], VI, VI_S, VI_E),
        ("Via3", R["Via3"], "v3", [("Metal3", R["Metal3"])], R["Metal4"], VI, VI_S, VI_E),
        ("Via4", via4m, "v4m", [("Metal4", R["Metal4"])], R["Metal5"], VI, VI_S, VI_E),
        ("Via4(MIM top)", via4t, "v4t", [("FuseTop", R["FuseTop"])], R["Metal5"], VI, VI_S, VI_E),
    ]
    orphan = collections.Counter()
    for vname, cuts, ln, lowers, upper, sz, sp, en in PAIRS:
        cl = [p.bbox() for p in cuts.each()]
        taken = [False] * len(cl)
        need_long = int(round((2 * sz + sp + 2 * en) * 1000))
        need_short = int(round((sz + 2 * en) * 1000))
        for kind, lower in lowers:
            ov = polys((lower & upper).merged())
            og = grid_of(ov, 2000)
            members = collections.defaultdict(list)
            for i, b in enumerate(cl):
                if taken[i]:
                    continue
                c = b.center()
                j = find_poly(ov, og, c.x, c.y)
                if j >= 0:
                    members[j].append(i)
                    taken[i] = True
            for j, idx in members.items():
                ob = ov[j].bbox()
                c0 = cl[idx[0]].center()
                orgs = collections.Counter(
                    origin.get((vname.split("(")[0], cl[i].left, cl[i].bottom, cl[i].right, cl[i].top), "?")
                    for i in idx)
                org = orgs.most_common(1)[0][0]
                k2 = kind
                if kind == "poly":
                    k2 = poly_kind(find_poly(polyc_l, polyc_g, c0.x, c0.y))
                w, h = ob.width(), ob.height()
                fits = max(w, h) >= need_long and min(w, h) >= need_short
                xs = [cl[i].center().x for i in idx]
                ys = [cl[i].center().y for i in idx]
                conns.append(dict(layer=vname, lower=k2, n=len(idx), org=org,
                                  mixed=len(orgs) > 1, net=probe(ln, c0.x, c0.y),
                                  x=sum(xs) // len(xs), y=sum(ys) // len(ys), rx=c0.x, ry=c0.y,
                                  w=w, h=h, fits=fits))
        orphan[vname] = taken.count(False)
    say("REPORT: cuts that sit in no lower/upper overlap (connect nothing): "
        + (", ".join(f"{k} {v}" for k, v in orphan.items() if v) or "none"))
    say(f"audit_orphan_cuts = {sum(orphan.values())}")

    per_net = collections.Counter()
    per_net_cuts = collections.Counter()
    for c in conns:
        c["klass"] = klass_of(c["org"], c["layer"].split("(")[0], c["rx"], c["ry"])
        per_net[(c["net"], c["layer"])] += 1
        per_net_cuts[(c["net"], c["layer"])] += c["n"]

if "cuts" in sections:
    rows = [[c["layer"], c["lower"], c["n"], c["klass"], c["org"], nname(c["net"]), um(c["x"]), um(c["y"]),
             um(c["w"]), um(c["h"]), int(c["fits"]), per_net[(c["net"], c["layer"])],
             per_net_cuts[(c["net"], c["layer"])]] for c in conns]
    hdr = ["layer", "lower", "cuts", "class", "block", "net", "x_um", "y_um", "overlap_w_um",
           "overlap_h_um", "second_cut_fits_in_overlap", "connections_of_net_on_layer",
           "cuts_of_net_on_layer"]
    wcsv("connections", hdr, rows)
    wcsv("weak_connections", hdr, [r for r in rows if r[2] <= 2])
    hist = collections.defaultdict(lambda: [0] * 7)
    for c in conns:
        for key in ((c["layer"], c["klass"], c["org"]), (c["layer"], c["klass"], "ALL"),
                    (c["layer"], "ALL", "ALL")):
            h = hist[key]
            n = c["n"]
            h[0 if n == 1 else 1 if n == 2 else 2 if n == 3 else 3 if n < 8 else 4] += 1
            h[5] += 1
            h[6] += n
    wcsv("cut_hist", ["layer", "class", "block", "conn_1cut", "conn_2cut", "conn_3cut", "conn_4to7",
                      "conn_8plus", "connections", "cuts"],
         [list(k) + v for k, v in sorted(hist.items())])
    for (layer, kl, blk), h in sorted(hist.items()):
        if blk == "ALL":
            key = (layer + "_" + kl).replace(" ", "_").replace("(", "").replace(")", "").replace("/", "")
            say(f"audit_single_cut_{key} = {h[0]}")
            say(f"audit_two_cut_{key} = {h[1]}")
            say(f"audit_connections_{key} = {h[5]}")
    agg = collections.Counter()
    for c in conns:
        if c["n"] <= 2:
            agg[(c["layer"], c["klass"], c["org"], c["lower"], nname(c["net"]), c["n"], int(c["fits"]),
                 per_net[(c["net"], c["layer"])] == 1)] += 1
    wcsv("weak_by_net", ["layer", "class", "block", "lower", "net", "cuts", "second_cut_fits_in_overlap",
                         "only_connection_of_net_on_layer", "count"],
         [list(k) + [v] for k, v in sorted(agg.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2], kv[0][4]))])

    agg = collections.Counter()
    for c in conns:
        if c["n"] <= 2:
            agg[(c["layer"], c["klass"], c["org"], c["lower"], c["n"], int(c["fits"]),
                 int(per_net[(c["net"], c["layer"])] == 1))] += 1
    wcsv("weak_summary", ["layer", "class", "block", "lower", "cuts", "second_cut_fits_in_overlap",
                          "only_connection_of_net_on_layer", "count"],
         [list(k) + [v] for k, v in sorted(agg.items())])
    sp = collections.Counter()
    for c in conns:
        if c["n"] == 1 and per_net[(c["net"], c["layer"])] == 1:
            sp[(c["layer"].split("(")[0], c["klass"][0])] += 1
    for (layer, kl), v in sorted(sp.items()):
        say(f"audit_single_cut_sole_link_of_net_{layer}_class_{kl} = {v}")

    #- 3. per net: the top wiring as drawn
    wires = next(i for t, c, b, i in insts if t == "top").cell
    wm = collections.defaultdict(lambda: [10 ** 9, 0, 0])
    for lname, key in (("Metal1", "m1"), ("Metal2", "m2"), ("Metal3", "m3"), ("Metal4", "m4"), ("Metal5", "m5")):
        for sh in wires.shapes(ly.layer(*LAYERS[lname])).each():
            if sh.is_text():
                continue
            b = sh.bbox()
            pg = sh.polygon
            x, y = inner_point(pg) if pg is not None else (b.center().x, b.center().y)
            nid = probe(key, x, y)
            e = wm[(nid, lname)]
            wd = min(b.width(), b.height()) if (pg is None or pg.is_box()) else -1
            if wd > 0:
                e[0] = min(e[0], wd)
            e[1] += max(b.width(), b.height())
            e[2] += 1
    tw = collections.defaultdict(lambda: [0, 10 ** 9, 0, 0])
    for c in conns:
        if c["klass"] == "a top wiring":
            e = tw[(c["net"], c["layer"])]
            e[0] += 1
            e[1] = min(e[1], c["n"])
            e[2] += c["n"]
    rows = []
    for (nid, lname), e in sorted(wm.items(), key=lambda kv: (nname(kv[0][0]), kv[0][1])):
        rows.append([nname(nid), lname, e[2], um(e[1]), um(e[0]) if e[0] < 10 ** 9 else ""])
    wcsv("top_wire_widths", ["net", "layer", "shapes", "sum_long_side_um", "min_width_um"], rows)
    rows = []
    for (nid, lname), e in sorted(tw.items(), key=lambda kv: (nname(kv[0][0]), kv[0][1])):
        rows.append([nname(nid), lname, e[0], e[1], e[2]])
    wcsv("top_via_arrays", ["net", "layer", "arrays", "min_cuts_per_array", "cuts"], rows)
    st = collections.defaultdict(lambda: [0, 10 ** 9, 0])
    for c in conns:
        if c["klass"] == "a top wiring" and nname(c["net"]) in ("avdd", "avss", "dvdd", "dvss"):
            e = st[(nname(c["net"]), block_of(c["x"], c["y"], 1500), c["layer"])]
            e[0] += 1
            e[1] = min(e[1], c["n"])
            e[2] += c["n"]
    wcsv("supply_ties", ["net", "at_block", "layer", "arrays", "min_cuts_per_array", "cuts"],
         [list(k) + v for k, v in sorted(st.items())])

# ---------------------------------------------------------------- 2. devices
if "devices" in sections or "matching" in sections or "wells" in sections:
    #- tap distance
    ntap_l, ptap_l = polys(ntap), polys(ptap)
    dom_boxes = collections.defaultdict(list)
    tap_rows = []
    for kind, lst in (("ntap", ntap_l), ("ptap", ptap_l)):
        for tp in lst:
            x, y = inner_point(tp)
            if kind == "ntap":
                dom = ("n", find_poly(nwall_l, nwall_g, x, y))
            else:
                dom = ("p", find_poly(lvp_l, lvp_g, x, y))
            for t in kdb.Region(tp).decompose_trapezoids_to_region().each():
                dom_boxes[dom].append(t.bbox())
    for f in fingers:
        if f["typ"] == "p":
            dom = ("n", find_poly(nwall_l, nwall_g, f["x"], f["y"]))
        else:
            dom = ("p", find_poly(lvp_l, lvp_g, f["x"], f["y"]))
        f["dom"] = dom
        bl = dom_boxes.get(dom, [])
        f["tapd"] = min((rdist(f["box"], b) for b in bl), default=-1)

if "devices" in sections:
    rows = []
    for f in fingers:
        nm = f["name"]
        blk, short = split_name(nm) if nm else (f["block"], "")
        cls, rn, par = devinfo[nm] if nm else ("", {}, {})
        W = f["W"]
        n_lo, n_hi = f["lo"][1], f["hi"][1]
        nets = (nname(f["lo"][3]), nname(f["hi"][3]))
        d_side = ""
        if nm and rn.get("S") != rn.get("D"):
            d_side = "lo" if nets[0] == rn.get("D") else "hi" if nets[1] == rn.get("D") else "?"
        rows.append([f["block"], short, f["typ"], int(is_dummy(nm)) if nm else "", um(W), um(f["L"]),
                     f["flow"], um(f["x"]), um(f["y"]), n_lo, n_hi,
                     round(n_lo * CO * 1000 / W, 2), round(n_hi * CO * 1000 / W, 2),
                     round(1000 * n_lo / W, 2), round(1000 * n_hi / W, 2),
                     nname(f["gnet"]), nets[0], nets[1], d_side, f["pcuts"], f["pends"],
                     len(poly_gates[f["poly"]]), um(f["tapd"]) if f["tapd"] >= 0 else "", f["comp"]])
    wcsv("fingers", ["block", "device", "type", "dummy", "w_um", "l_um", "current_axis", "x_um", "y_um",
                     "contacts_lo", "contacts_hi", "edge_cover_lo", "edge_cover_hi",
                     "contacts_per_um_lo", "contacts_per_um_hi", "gate_net", "net_lo", "net_hi",
                     "drain_side", "poly_cuts", "poly_ends_contacted", "gates_on_poly",
                     "tap_distance_um", "comp_island"], rows)
    one = [r for r in rows if (r[9] <= 1 or r[10] <= 1)]
    say(f"audit_fingers_with_0_or_1_contact_on_a_side = {len(one)}")
    say(f"audit_fingers_with_no_contact_on_a_side = {sum(1 for r in rows if r[9] == 0 or r[10] == 0)}")
    say(f"audit_fingers_gate_poly_one_cut = {sum(1 for r in rows if r[19] == 1)}")
    say(f"audit_fingers_gate_poly_no_cut = {sum(1 for r in rows if r[19] == 0)}")
    say(f"audit_fingers_w_ge_4um_gate_one_end = {sum(1 for r in rows if r[4] >= 4.0 and r[20] < 2)}")
    #- per block summary
    agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 10 ** 9, 0.0, 0])
    for r in rows:
        e = agg[r[0]]
        e[0] += 1
        e[1] += 1 if (r[9] == 1 or r[10] == 1) else 0
        e[2] += 1 if (r[9] == 0 or r[10] == 0) else 0
        e[3] += 1 if r[19] == 1 else 0
        e[4] += 1 if (r[4] >= 4.0 and r[20] < 2) else 0
        e[5] = min(e[5], r[11] if r[9] else 9, r[12] if r[10] else 9)
        if r[22] != "":
            e[6] = max(e[6], r[22])
        e[7] += 1 if r[19] == 0 else 0
    wcsv("fingers_by_block", ["block", "fingers", "one_contact_on_a_side", "no_contact_on_a_side",
                              "gate_poly_one_cut", "w_ge_4um_gate_one_end", "min_edge_cover",
                              "max_tap_distance_um", "gate_poly_no_cut"],
         [[k] + v for k, v in sorted(agg.items())])
    #- resistors
    rows = []
    for r in resistors:
        nm = r["name"]
        blk, short = split_name(nm) if nm else (block_of(r["box"].center().x, r["box"].center().y), "")
        b = r["box"]
        hs = r["heads"]
        rows.append([block_of(b.center().x, b.center().y), short, int(is_dummy(nm)) if nm else "",
                     um(b.center().x), um(b.center().y), um(b.width()), um(b.height()), len(hs),
                     hs[0][1] if hs else "", hs[1][1] if len(hs) > 1 else "",
                     nname(hs[0][2]) if hs else "", nname(hs[1][2]) if len(hs) > 1 else ""])
    wcsv("resistors", ["block", "device", "dummy", "x_um", "y_um", "body_dx_um", "body_dy_um", "heads",
                       "cuts_head_a", "cuts_head_b", "net_a", "net_b"], rows)
    say(f"audit_resistor_heads_min_cuts = {min([min(r[8], r[9]) for r in rows if r[7] == 2] or [0])}")
    say(f"audit_resistor_bodies_without_two_heads = {sum(1 for r in rows if r[7] != 2)}")
    #- MIMs
    ref = None
    env_layers = ("FuseTop", "Metal5", "Metal4", "Via4", "Metal3", "Via3", "Metal2")
    fb_all = [m["box"] for m in mims]

    def env(m, lname, halo=1500):
        b = m["box"].enlarged(halo, halo)
        return (R[lname] & kdb.Region(b)).transformed(kdb.Trans(-m["box"].left, -m["box"].bottom))

    rows = []
    unit = [m for m in mims if m["box"].width() == 5000 and m["box"].height() == 5000]
    for m in mims:
        b = m["box"]
        nb = 0
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            probe_box = kdb.Box(b.left + dx * (b.width() + 500), b.bottom + dy * (b.height() + 500),
                                b.right + dx * (b.width() + 500), b.top + dy * (b.height() + 500))
            if any(probe_box.overlaps(o) for o in fb_all if o is not b):
                nb += 1
        m["nb"] = nb
    refs = [m for m in unit if m["nb"] == 4 and block_of(m["box"].center().x, m["box"].center().y) == "ramp"]
    ref = refs[0] if refs else None
    ref_env = {ln: env(ref, ln) for ln in env_layers} if ref else {}
    for m in mims:
        b = m["box"]
        c = b.center()
        pat = tuple(sorted((v.center().x - b.left, v.center().y - b.bottom) for v in m["vias"]))
        xo = []
        if ref and b.width() == 5000 and b.height() == 5000:
            for ln in env_layers:
                xo.append(round((env(m, ln) ^ ref_env[ln]).area() * 1e-6, 3))
        else:
            xo = [""] * len(env_layers)
        nm = m["name"]
        blk, short = split_name(nm) if nm else ("", "")
        rows.append([block_of(c.x, c.y), short, um(c.x), um(c.y), um(b.width()), um(b.height()),
                     len(m["vias"]), round(len(m["vias"]) / (b.width() * b.height() * 1e-6), 2),
                     hash(pat) % 100000, m["nb"], nname(m["tnet"]), nname(m["bnet"])] + xo)
    wcsv("mims", ["block", "device", "x_um", "y_um", "w_um", "h_um", "via4_on_top_plate",
                  "via4_per_um2", "via_pattern_id", "neighbours_nsew", "top_net", "bottom_net"]
         + ["env_xor_um2_" + ln for ln in env_layers], rows)

# ---------------------------------------------------------------- 4. wells, taps
if "wells" in sections:
    ntap_g, ptap_g = grid_of(ntap_l), grid_of(ptap_l)

    def tap_stats(tp):
        b = tp.bbox()
        n = sum(1 for ci in cont_g.near(b) if tp.inside(cont_l[ci].center()))
        x, y = inner_point(tp)
        return n, probe("diff", x, y)

    rows = []
    for wi, wp in enumerate(nwall_l):
        wb = wp.bbox()
        taps = [j for j in ntap_g.near(wb) if wp.inside(kdb.Point(*inner_point(ntap_l[j])))]
        stats = [tap_stats(ntap_l[j]) for j in taps]
        nets = collections.Counter()
        for n, nid in stats:
            nets[nname(nid)] += n
        metal_nets = set(nid for n, nid in stats)
        fl_ = [f for f in fingers if f["typ"] == "p" and f.get("dom") == ("n", wi)]
        dn = any(wp.inside(kdb.Point(*inner_point(d))) or d.bbox().overlaps(wb) for d in R["DNWELL"].each())
        rows.append([wi, block_of(wb.center().x, wb.center().y), um(wb.left), um(wb.bottom), um(wb.right),
                     um(wb.top), round(wp.area() * 1e-6, 1), int(dn), len(taps), sum(n for n, _ in stats),
                     " ".join(f"{k}:{v}" for k, v in nets.items()), len(metal_nets), len(fl_),
                     um(max((f["tapd"] for f in fl_), default=0))])
    wcsv("nwells", ["well", "block", "x1", "y1", "x2", "y2", "area_um2", "has_dnwell", "ntap_regions",
                    "ntap_contacts", "tap_nets:contacts", "metal_nets_on_taps", "pmos_fingers",
                    "max_pmos_to_tap_um"], rows)
    say(f"audit_nwells = {len(rows)}")
    say(f"audit_nwells_without_tap = {sum(1 for r in rows if r[8] == 0)}")
    say(f"audit_nwells_with_one_tap_contact = {sum(1 for r in rows if r[9] == 1)}")
    say(f"audit_nwells_tied_by_two_metal_nets = {sum(1 for r in rows if r[11] > 1)}")
    #- p side: substrate (-1) and each LVPWELL
    rows = []
    doms = collections.defaultdict(list)
    for j, tp in enumerate(ptap_l):
        x, y = inner_point(tp)
        doms[find_poly(lvp_l, lvp_g, x, y)].append(j)
    for d, taps in sorted(doms.items()):
        byblk = collections.defaultdict(list)
        for j in taps:
            x, y = inner_point(ptap_l[j])
            byblk[block_of(x, y)].append(j)
        for blk, tj in sorted(byblk.items()):
            stats = [tap_stats(ptap_l[j]) for j in tj]
            nets = collections.Counter()
            for n, nid in stats:
                nets[nname(nid)] += n
            fl_ = [f for f in fingers if f["typ"] == "n" and f.get("dom") == ("p", d) and f["block"] == blk]
            rows.append(["substrate" if d < 0 else f"LVPWELL {d}", blk, len(tj), sum(n for n, _ in stats),
                         " ".join(f"{k}:{v}" for k, v in nets.items()), len(set(i for _, i in stats)),
                         len(fl_), um(max((f["tapd"] for f in fl_), default=0))])
    wcsv("ptaps", ["p_region", "block", "ptap_regions", "ptap_contacts", "tap_nets:contacts",
                   "metal_nets_on_taps", "nmos_fingers", "max_nmos_to_tap_um"], rows)
    say(f"audit_max_pmos_to_ntap_um = {um(max((f['tapd'] for f in fingers if f['typ'] == 'p'), default=0))}")
    say(f"audit_max_nmos_to_ptap_um = {um(max((f['tapd'] for f in fingers if f['typ'] == 'n'), default=0))}")
    say(f"audit_fingers_without_tap_in_their_well = {sum(1 for f in fingers if f['tapd'] < 0)}")
    #- rings and big tap regions
    rows = []
    m1 = R["Metal1"]
    for kind, lst in (("ntap", ntap_l), ("ptap", ptap_l)):
        for tp in lst:
            b = tp.bbox()
            if tp.holes() == 0 and max(b.width(), b.height()) < 8000:
                continue
            n, nid = tap_stats(tp)
            cov = (kdb.Region(tp) & m1).merged()
            m1closed = any(q.holes() > 0 for q in cov.each())
            rows.append([kind, block_of(b.center().x, b.center().y), um(b.left), um(b.bottom), um(b.right),
                         um(b.top), "closed ring" if tp.holes() else "open (bar / L / C)", n,
                         round(tp.perimeter() * 0.0005 / max(n, 1), 2),
                         round(cov.area() / max(tp.area(), 1), 2), int(m1closed), nname(nid)])
    wcsv("guard_rings", ["type", "block", "x1", "y1", "x2", "y2", "shape", "contacts",
                         "um_of_ring_per_contact", "metal1_cover", "metal1_closed", "net"], rows)
    say(f"audit_closed_rings = {sum(1 for r in rows if r[6] == 'closed ring')}")
    say(f"audit_closed_rings_metal1_not_closed = {sum(1 for r in rows if r[6] == 'closed ring' and not r[10])}")
    #- DNWELL islands
    nw_only = polys(R["Nwell"])
    for dp in R["DNWELL"].each():
        db_ = dp.bbox()
        out = [w.bbox() for w in nwall_l if not w.bbox().overlaps(db_)]
        dmin = min((rdist(db_, o) for o in out), default=-1)
        nm_out = [f for f in fingers if not db_.contains(kdb.Point(f["x"], f["y"]))]
        dm2 = min((rdist(db_, f["box"]) for f in nm_out), default=-1)
        say(f"REPORT: DNWELL {um(db_.left)},{um(db_.bottom)} .. {um(db_.right)},{um(db_.top)} in "
            f"{block_of(db_.center().x, db_.center().y)}: nearest other n-well {um(dmin)} um, "
            f"nearest outside MOS gate {um(dm2)} um")

# ---------------------------------------------------------------- 5. matching
if "matching" in sections:
    #- metal cover of each gate
    cov_l = ("Metal2", "Metal3", "Metal4", "Metal5", "FuseTop")
    dev = collections.defaultdict(list)
    for f in fingers:
        if f["name"]:
            dev[f["name"]].append(f)
    rows = []
    for nm, fl_ in sorted(dev.items()):
        blk, short = split_name(nm)
        cls, rn, par = devinfo[nm]
        reg = kdb.Region()
        for f in fl_:
            reg.insert(f["box"])
        a = reg.area()
        cov = [round((reg & R[ln]).area() / a, 3) for ln in cov_l]
        ws = sorted(set(f["W"] for f in fl_))
        ls = sorted(set(f["L"] for f in fl_))
        dl = dh = 0
        for f in fl_:
            if rn.get("S") != rn.get("D"):
                if nname(f["lo"][3]) == rn.get("D"):
                    dl += 1
                elif nname(f["hi"][3]) == rn.get("D"):
                    dh += 1
        rows.append([blk, short, cls, int(is_dummy(nm)), len(fl_), "/".join(str(um(w)) for w in ws),
                     "/".join(str(um(l)) for l in ls), "".join(sorted(set(f["flow"] for f in fl_))),
                     round(sum(f["x"] for f in fl_) / len(fl_) * 0.001, 3),
                     round(sum(f["y"] for f in fl_) / len(fl_) * 0.001, 3), dl, dh,
                     rn.get("G"), rn.get("S"), rn.get("D"), rn.get("B")] + cov)
    wcsv("devices", ["block", "device", "class", "dummy", "fingers", "finger_w_um", "l_um", "current_axis",
                     "centroid_x_um", "centroid_y_um", "drain_on_lo_side", "drain_on_hi_side",
                     "g", "s", "d", "b"] + ["cover_" + ln for ln in cov_l], rows)
    #- rows = diffusion islands
    isl = collections.defaultdict(list)
    for f in fingers:
        isl[f["comp"]].append(f)
    rows = []
    for ci, fl_ in isl.items():
        ax = fl_[0]["flow"]
        fl_.sort(key=lambda f: f["x"] if ax == "x" else f["y"])
        seq = []
        for f in fl_:
            nm = f["name"]
            s = split_name(nm)[1] if nm else "?"
            if nm and is_dummy(nm):
                s = "(" + s + ")"
            if seq and seq[-1][0] == s:
                seq[-1][1] += 1
            else:
                seq.append([s, 1])
        pat = " ".join(s if n == 1 else f"{s}*{n}" for s, n in seq)
        first, last = fl_[0]["name"], fl_[-1]["name"]
        real = [f for f in fl_ if f["name"] and not is_dummy(f["name"])]
        b = comp_l[ci].bbox()
        rows.append([fl_[0]["block"], fl_[0]["typ"], ax, um(b.left), um(b.bottom), um(b.right), um(b.top),
                     len(fl_), len(real), len(set(f["name"] for f in real)),
                     int(bool(first) and is_dummy(first)), int(bool(last) and is_dummy(last)),
                     "/".join(str(um(w)) for w in sorted(set(f["W"] for f in fl_))),
                     "/".join(str(um(l)) for l in sorted(set(f["L"] for f in fl_))), pat])
    rows.sort(key=lambda r: (r[0], r[1], r[4], r[3]))
    wcsv("rows", ["block", "type", "current_axis", "x1", "y1", "x2", "y2", "fingers", "real_fingers",
                  "real_devices", "dummy_at_lo_end", "dummy_at_hi_end", "finger_w_um", "l_um", "pattern"],
         rows)
    multi = [r for r in rows if r[8] > 0]
    say(f"audit_diffusion_rows_with_devices = {len(multi)}")
    say(f"audit_diffusion_rows_without_dummy_at_both_ends = {sum(1 for r in multi if not (r[10] and r[11]))}")
    #- the four cells against cell 0
    sw0 = next(b for t, b in BLOCKS if t == "sw0")
    cm0 = next(b for t, b in BLOCKS if t == "cmp0")
    dg = next(b for t, b in BLOCKS if t == "dig")
    wins = {"cell (atop_sw + comparator_sk outline)": sw0 + cm0,
            "cell + 0.6 um, island top to cell top (cell wiring, s tracks)": kdb.Box(sw0.left - 600, dg.top, cm0.right + 600, cm0.top),
            "pitch column, cell top to +12 um (bus channel)": kdb.Box(sw0.left - 2000, cm0.top, sw0.left - 2000 + PITCH, cm0.top + 12000)}
    rows = []
    for wn, wb in wins.items():
        for ln in ("COMP", "Poly2", "Contact", "Metal1", "Via1", "Metal2", "Via2", "Metal3", "Via3",
                   "Metal4", "Via4", "Metal5", "FuseTop", "Nwell"):
            base = R[ln] & kdb.Region(wb)
            for k in (1, 2, 3):
                oth = (R[ln] & kdb.Region(wb.moved(k * PITCH, 0))).transformed(kdb.Trans(-k * PITCH, 0))
                x = (base ^ oth).merged()
                if x.is_empty():
                    rows.append([wn, ln, k, 0, "", "", "", "", round(base.area() * 1e-6, 2)])
                else:
                    b = x.bbox()
                    rows.append([wn, ln, k, round(x.area() * 1e-6, 3), um(b.left), um(b.bottom), um(b.right),
                                 um(b.top), round(base.area() * 1e-6, 2)])
    wcsv("cell_xor", ["window", "layer", "cell_k_vs_0", "xor_area_um2", "diff_x1", "diff_y1", "diff_x2",
                      "diff_y2", "layer_area_in_window_um2"], rows)
    for wn in wins:
        tot = sum(r[3] for r in rows if r[0] == wn)
        say(f"REPORT: cell XOR, window '{wn}': {tot:.3f} um2 differing over all layers and cells 1..3")

# ---------------------------------------------------------------- 1b. single points of failure
# Graph: one node per conductor shape (diffusion piece, poly shape, metal
# shape, MIM top plate), one edge per pair of shapes joined by cuts, weight =
# number of cuts between the two shapes (over all their overlaps). A bridge
# of weight 1 with device terminals on both sides is ONE cut whose loss
# disconnects those terminals: nothing in DRC, LVS or simulation sees it.
if "cuts" in sections:
    NODE_L = {"diff": sd_l, "polyc": polyc_l, "fuse": fuse_l}
    NODE_G = {"diff": sd_g, "polyc": polyc_g, "fuse": fuse_g}
    for k, ln in (("m1", "Metal1"), ("m2", "Metal2"), ("m3", "Metal3"), ("m4", "Metal4"), ("m5", "Metal5")):
        NODE_L[k] = polys(R[ln])
        NODE_G[k] = grid_of(NODE_L[k])

    def node(keys, x, y):
        for k in keys:
            j = find_poly(NODE_L[k], NODE_G[k], x, y)
            if j >= 0:
                return (k, j)
        return None

    EDGE_DEF = [("Contact", R["Contact"], ("diff", "polyc"), ("m1",)),
                ("Via1", R["Via1"], ("m1",), ("m2",)), ("Via2", R["Via2"], ("m2",), ("m3",)),
                ("Via3", R["Via3"], ("m3",), ("m4",)), ("Via4", via4m, ("m4",), ("m5",)),
                ("Via4", via4t, ("fuse",), ("m5",))]
    edges = {}
    for vname, cuts, lo_k, hi_k in EDGE_DEF:
        for p in cuts.each():
            b = p.bbox()
            c = b.center()
            a, z = node(lo_k, c.x, c.y), node(hi_k, c.x, c.y)
            if a is None or z is None:
                continue
            e = edges.setdefault((a, z), [0, vname, c.x, c.y,
                                          origin.get((vname, b.left, b.bottom, b.right, b.top), "?")])
            e[0] += 1
    adj = collections.defaultdict(list)
    for (a, z), e in edges.items():
        adj[a].append(z)
        adj[z].append(a)
    #- terminals on the nodes
    term = collections.defaultdict(list)
    for f in fingers:
        nm = split_name(f["name"])[1] if f["name"] else "?"
        dm = bool(f["name"]) and is_dummy(f["name"])
        tag = ("dummy " if dm else "") + f["block"] + "." + nm
        term[("polyc", f["poly"])].append(("gate", tag))
        for s in (f["lo"], f["hi"]):
            if s[0] >= 0:
                term[("diff", s[0])].append(("S/D", tag))
    for kind, reg in (("ntap", ntap), ("ptap", ptap)):
        for tp in reg.each():
            x, y = inner_point(tp)
            n_ = node(("diff",), x, y)
            if n_:
                term[n_].append(("tap", kind))
    for r in resistors:
        nm = split_name(r["name"])[1] if r["name"] else "?"
        for h in r["heads"]:
            term[("polyc", h[0])].append(("res", block_of(r["box"].center().x, r["box"].center().y) + "." + nm))
    for m in mims:
        nm = split_name(m["name"])[1] if m["name"] else "?"
        c = m["box"].center()
        blk = block_of(c.x, c.y)
        term[("fuse", m["fi"])].append(("mim top", blk + "." + nm))
        n_ = node(("m4",), c.x, c.y)
        if n_:
            term[n_].append(("mim bottom", blk + "." + nm))
    #- iterative bridge search
    sys.setrecursionlimit(10000)
    disc, low, parent, order = {}, {}, {}, []
    comp_of, ncomp = {}, 0
    t_ = 0
    for root in list(adj):
        if root in disc:
            continue
        ncomp += 1
        stack = [(root, iter(adj[root]))]
        disc[root] = low[root] = t_
        t_ += 1
        parent[root] = None
        comp_of[root] = ncomp
        while stack:
            v, it = stack[-1]
            adv = False
            for w in it:
                if w not in disc:
                    parent[w] = v
                    disc[w] = low[w] = t_
                    t_ += 1
                    comp_of[w] = ncomp
                    stack.append((w, iter(adj[w])))
                    adv = True
                    break
                elif w != parent[v]:
                    low[v] = min(low[v], disc[w])
            if not adv:
                stack.pop()
                order.append(v)
                if parent[v] is not None:
                    low[parent[v]] = min(low[parent[v]], low[v])
    sub = {}
    tot = collections.Counter()
    for v in order:                       # post-order: children first
        sub[v] = len(term.get(v, ()))
    for v in order:
        p = parent[v]
        if p is not None:
            sub[p] += sub[v]
        else:
            tot[comp_of[v]] = sub[v]

    def side_terms(start, banned, limit=400):
        seen, out, q = {start}, [], [start]
        while q and len(seen) < limit:
            v = q.pop()
            out.extend(term.get(v, ()))
            for w in adj[v]:
                if w not in seen and not (v == start and w == banned):
                    seen.add(w)
                    q.append(w)
        return out

    rows = []
    bdev = collections.Counter()
    for v in order:
        p = parent[v]
        if p is None or low[v] <= disc[p]:
            continue
        e = edges.get((p, v)) or edges.get((v, p))
        if e[0] != 1:
            continue
        below, above = sub[v], tot[comp_of[v]] - sub[v]
        if below == 0 or above == 0:
            continue
        small, start, banned = (below, v, p) if below <= above else (above, p, v)
        st = side_terms(start, banned)
        kinds = collections.Counter(k for k, n in st)
        names = collections.Counter(n for k, n in st)
        vname, x, y, org = e[1], e[2], e[3], e[4]
        nid = probe({"Contact": "cont", "Via1": "v1", "Via2": "v2", "Via3": "v3"}.get(vname, "m5"), x, y)
        cl = klass_of(org, vname, x, y)
        only_dummy = all(n.startswith("dummy ") or k == "tap" for k, n in st)
        net_ = nname(nid)
        rows.append([vname, cl, org, net_, um(x), um(y), small, max(below, above),
                     " ".join(f"{k}:{c}" for k, c in sorted(kinds.items())), int(only_dummy),
                     " ".join(f"{n}x{c}" for n, c in names.most_common(6))])
        #- the gate classes of check-analog-top-audit.awk
        lowern = p if p[0] in ("diff", "polyc") else v
        if only_dummy:
            G["exception_dummy_or_tap_only"] += 1
        elif cl[0] == "c":
            G["exception_library_cell_internal"] += 1
        elif vname == "Contact":
            if lowern[0] == "polyc":
                G["bridges_contact_gate_or_resistor_head"] += 1
            elif diff_w.get(lowern[1], 10 ** 9) < NARROW:
                G["exception_narrow_sd_contact"] += 1
            else:
                G["bridges_contact_sd_wide"] += 1
        elif cl[0] == "r":
            if any(rx.search(net_) for rx in CRIT):
                G["bridges_via_router_critical"] += 1
            else:
                G["exception_router_noncritical"] += 1
                noncrit[net_] += 1
        else:
            G["bridges_via_" + {"a": "top", "b": "block", "w": "wrapper"}[cl[0]]] += 1
        for (k, n), c in collections.Counter(st).items():
            bdev[(org, n, k, vname)] += c
    rows.sort(key=lambda r: (r[1], r[2], r[0], r[3]))
    wcsv("bridges", ["layer", "class", "block", "net", "x_um", "y_um", "terminals_cut_off", "terminals_other_side",
                     "cut_off_by_kind", "only_dummies_or_taps_cut_off", "cut_off_devices"], rows)
    agg = collections.Counter()
    for r in rows:
        agg[(r[0], r[1], r[2], r[9])] += 1
    wcsv("bridges_summary", ["layer", "class", "block", "only_dummies_or_taps_cut_off", "single_cut_bridges"],
         [list(k) + [v] for k, v in sorted(agg.items())])
    wcsv("bridges_by_device", ["block", "device", "terminal", "layer", "terminals_behind_one_cut"],
         [list(k) + [v] for k, v in sorted(bdev.items())])
    for kl in ("a", "b", "w", "r", "c"):
        say(f"audit_single_cut_bridges_class_{kl} = {sum(1 for r in rows if r[1][0] == kl)}")
        say(f"audit_single_cut_bridges_real_devices_class_{kl} = {sum(1 for r in rows if r[1][0] == kl and not r[9])}")
    for k in ("bridges_via_top", "bridges_via_block", "bridges_via_wrapper", "bridges_via_router_critical",
              "bridges_contact_sd_wide", "bridges_contact_gate_or_resistor_head", "exception_narrow_sd_contact",
              "exception_library_cell_internal", "exception_router_noncritical", "exception_dummy_or_tap_only"):
        say(f"audit_{k} = {G[k]}")
    say("REPORT: router single vias on nets outside audit_critical_nets.csv: "
        + (", ".join(f"{n} {c}" for n, c in sorted(noncrit.items())[:40]) or "none"))
    say(f"audit_top_wiring_single_cut_connections = {sum(1 for c in conns if c['klass'][0] == 'a' and c['n'] == 1)}")
    #- gate heads: poly shapes that carry gates of our own devices, one contact
    lib_gate = 0
    one = 0
    for j, gl in poly_gates.items():
        if j < 0 or len(poly_cuts.get(j, [])) != 1:
            continue
        f0 = fingers[gl[0]]
        if f0["block"] == "dig" or (f0["block"] == "ic" and any(b.contains(kdb.Point(f0["x"], f0["y"])) for b in ic_dn)):
            lib_gate += 1
        else:
            one += 1
    say(f"audit_analog_gate_heads_one_contact = {one}")
    say(f"audit_library_gate_heads_one_contact = {lib_gate}")

# ---------------------------------------------------------------- 6. misc
if "misc" in sections:
    #- floating poly
    rows = []
    for j, pp in enumerate(polyc_l):
        n = len(poly_cuts.get(j, []))
        b = pp.bbox()
        ng = len(poly_gates.get(j, []))
        longest = max(b.width(), b.height())
        if n == 0 or longest >= 10000 or (n == 1 and ng > 0):
            names = sorted(set(split_name(fingers[g]["name"])[1] for g in poly_gates.get(j, []) if fingers[g]["name"]))
            rows.append([block_of(b.center().x, b.center().y), um(b.left), um(b.bottom), um(b.right), um(b.top),
                         um(longest), ng, n, "floating" if n == 0 else "one cut" if n == 1 else "long",
                         " ".join(names)[:80]])
    wcsv("poly", ["block", "x1", "y1", "x2", "y2", "longest_um", "gates", "contacts", "why_listed", "devices"], rows)
    say(f"audit_poly_shapes_without_contact = {sum(1 for r in rows if r[8] == 'floating')}")
    say(f"audit_poly_shapes_without_contact_with_gates = {sum(1 for r in rows if r[8] == 'floating' and r[6] > 0)}")
    say(f"audit_gate_poly_with_one_contact = {sum(1 for r in rows if r[8] == 'one cut')}")
    #- nets with no device terminal and no top label: floating metal
    used = set()
    for f in fingers:
        used.update((f["gnet"], f["lo"][3], f["hi"][3]))
    for r in resistors:
        used.update(h[2] for h in r["heads"])
    for m in mims:
        used.update((m["tnet"], m["bnet"]))
    tapnets = set()
    for tp in polys(ntap) + polys(ptap):
        x, y = inner_point(tp)
        tapnets.add(probe("diff", x, y))
    rows = []
    seen = set()
    for lname, key in (("Metal1", "m1"), ("Metal2", "m2"), ("Metal3", "m3"), ("Metal4", "m4"), ("Metal5", "m5")):
        for pg in R[lname].each():
            x, y = inner_point(pg)
            nid = probe(key, x, y)
            if nid in used or nid in tapnets or nid in seen:
                continue
            seen.add(nid)
            b = pg.bbox()
            rows.append([block_of(b.center().x, b.center().y), lname, um(b.left), um(b.bottom), um(b.right),
                         um(b.top), round(pg.area() * 1e-6, 2), nname(nid)])
    wcsv("floating_metal", ["block", "first_layer", "x1", "y1", "x2", "y2", "area_um2", "label"], rows)
    say(f"audit_metal_nets_on_no_device_and_no_tap = {len(rows)}")
    say(f"audit_floating_metal_without_pin_label = {sum(1 for r in rows if r[7].startswith(chr(36)))}")
    say("REPORT: metal on no device (planned pin stubs): " + (" ".join(r[7] for r in rows) or "none"))
    #- name-only / non-metal connections
    rows = []
    for n, s in sorted(ref_to_nets.items()):
        if len(s) > 1:
            parts = []
            for nid in s:
                nt = sum(1 for f in fingers if nid in (f["gnet"], f["lo"][3], f["hi"][3]))
                parts.append(f"${nid}:{nt} fingers")
            rows.append(["reference net on several metal nets", n, len(s), " | ".join(parts)[:200]])
    for s, nets in sorted(label_nets.items()):
        if len(nets) > 1:
            rows.append(["top label on several metal nets", s, len(nets), " ".join(nname(n) for n in nets)[:200]])
    for nid, names in top_label.items():
        if len(names) > 1:
            rows.append(["metal net with several top labels", "/".join(sorted(names)), 1, ""])
    wcsv("name_only", ["what", "net", "metal_nets", "detail"], rows)
    say(f"audit_reference_nets_split_in_metal = {sum(1 for r in rows if r[0].startswith('reference'))}")
    say(f"audit_top_labels_split_in_metal = {sum(1 for r in rows if r[0].startswith('top label'))}")
    #- non-manhattan edges
    for ln in ("Metal1", "Metal2", "Metal3", "Metal4", "Metal5", "Poly2", "COMP"):
        e = R[ln].edges()
        nm_ = e.with_angle(0, False).with_angle(90, False)
        if not nm_.is_empty():
            say(f"REPORT: {ln} has {nm_.count()} non-Manhattan edges")
    say("audit_non_manhattan_checked = 1")

say(f"REPORT: audit sections {' '.join(sorted(sections))} in {time.time() - t0:.0f} s")
mode = "w" if len(sys.argv) == 1 else "a"
with open(TXT, mode) as f:
    f.write("\n".join(_out) + "\n")
