#!/usr/bin/env python3
"""Second cut for every single-cut via the detailed router drew in atop_dig_grp.

    python3 atop_dig/redundant_vias.py            (after collect.py, before wrap.py)

OpenROAD's detailed router (26Q3) has no redundant-via option and LibreLane's
DetailedRouting step exposes none; the library's tech LEF does define
Via1_2CUT_H/V and Via2_2CUT_H/V but not as DEFAULT, so the router never picks
them. This pass adds the second cut afterwards, on the group cell, so the four
groups of the island get the same polygons.

For every Via1 / Via2 connection with one cut (cuts joining the same lower and
the same upper metal polygon are one connection), candidates are tried:

    second cut   0.26 x 0.26 at 0.52 um pitch (0.26 space, V*.2a), E / W / N / S
    metal        per layer one rectangle over both cuts in one of two forms,
                 the tech LEF's 2CUT enclosures:
                   along   0.06 beyond the cuts on the pair's axis, min across
                   across  0.06 on both sides of the pair, min at its ends
                 (min = 0 for Metal1 under Via1, 0.01 otherwise)

A candidate is accepted only if, on both metal layers, the rectangle touches
no polygon but the via's own, the local spacing / notch / width violation
count (Mn.2a, Mn.1) does not rise, the new cut keeps 0.26 to every other cut,
and everything stays inside the group's die. Of the accepted candidates the
one adding the least metal wins (that is the one lying along existing wire).
Nothing the router drew is moved or removed: the script only inserts boxes,
and proves it by a before / after boolean of every layer.

Reads   build/gds/atop_dig_grp.gds (the router's), the routed DEF (net names)
Writes  build/gds/atop_dig_grp_routed.gds   the router's cell, untouched copy
        build/gds/atop_dig_grp.gds          the cell with the second cuts
        build/redundant_vias.json           every via: net, class, result
Prints `name = value` lines and one `REPORT:` line per via left single.
"""

import contextlib
import glob
import heapq
import io
import json
import os
import re
import shutil
import sys

import klayout.db as kdb

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
RUN = os.path.join(HERE, "work", "pnr", "runs", "grp")
TOP = "atop_dig_grp"
FLOP_NET = "(inside dfxtp_2 / dfxtn_2)"   # the flops' own Via1: library cuts, doubled from above as well
LIB = "gf180mcu_as_sc_mcu7t3v3__"
LAY = dict(m1=(34, 0), v1=(35, 0), m2=(36, 0), v2=(38, 0), m3=(42, 0))
NAME = dict(m1="Metal1", m2="Metal2", m3="Metal3", v1="Via1", v2="Via2")
VIAS = {"v1": ("m1", "m2"), "v2": ("m2", "m3")}
SPACE = dict(m1=0.23, m2=0.28, m3=0.28)
WIDTH = dict(m1=0.23, m2=0.28, m3=0.28)
ENC_MIN = {("v1", "m1"): 0.0, ("v1", "m2"): 0.01, ("v2", "m2"): 0.01, ("v2", "m3"): 0.01}
ENC_END = 0.06
CUT_SP = 0.26
STEP = 0.52
REACH = 0.80
REACH_FAR = 1.60
MAX_ATTEMPTS = 4
DIRS = (("E", 1, 0), ("W", -1, 0), ("N", 0, 1), ("S", 0, -1))
CLASSES = ("clk", "switch_control", "shift_chain", "latch_dq", "delay_chain", "clkgen_internal",
           "flop_internal")


def net_class(net):
    if net == FLOP_NET:
        return "flop_internal"
    if net == "clk":
        return "clk"
    if net in ("s2", "s0", "s1"):
        return "switch_control"
    if net in ("t", "tin"):
        return "shift_chain"
    if net in ("d", "q"):
        return "latch_dq"
    if re.search(r"XL\d", net):
        return "delay_chain"
    return "clkgen_internal"


def def_vias(path):
    """{(cut layer, x nm, y nm): net} from the routed DEF's NETS section."""
    text = open(path).read()
    units = float(re.search(r"UNITS DISTANCE MICRONS (\d+)", text).group(1))
    m = re.search(r"\nNETS \d+ ;(.*?)\nEND NETS", text, re.S)
    out = {}
    if not m:
        return out
    for rec in re.finditer(r"\n\s*-\s+(\S+)(.*?);", m.group(1), re.S):
        body = rec.group(2)
        if "+ ROUTED" not in body:
            continue
        net = rec.group(1).replace("\\", "")
        cur = None
        skip = 0
        for tok in re.findall(r"\([^)]*\)|\S+", body.split("+ ROUTED", 1)[1]):
            if tok == "RECT":
                skip = 1
                continue
            if tok.startswith("("):
                if skip:
                    skip = 0
                    continue
                p = tok.strip("() ").split()
                x = cur[0] if p[0] == "*" else int(p[0])
                y = cur[1] if p[1] == "*" else int(p[1])
                cur = (x, y)
            elif tok == "NEW":
                cur = None
            elif cur is not None and re.match(r"Via[12]_", tok):
                out[("v" + tok[3], int(round(cur[0] / units * 1000)),
                     int(round(cur[1] / units * 1000)))] = net
    return out


def main():
    src = os.path.join(BUILD, "gds", TOP + ".gds")
    keep = os.path.join(BUILD, "gds", TOP + "_routed.gds")
    attempt = int(os.environ.get("RV_ATTEMPT", "0"))
    prio_path = os.path.join(BUILD, "redundant_vias_order.json")
    if attempt == 0:
        shutil.copy(src, keep)
        if os.path.exists(prio_path):
            os.remove(prio_path)
    prio = [tuple(k) for k in json.load(open(prio_path))] if os.path.exists(prio_path) else []
    defs = sorted(glob.glob(os.path.join(RUN, "*/" + TOP + ".def")))
    nets = def_vias(defs[-1]) if defs else {}
    plan = json.load(open(os.path.join(BUILD, "plan.json")))

    ly = kdb.Layout()
    ly.read(keep)          # every attempt starts from the router's cell
    top = ly.cell(TOP)
    dbu = ly.dbu

    def U(v):
        return int(round(v / dbu))

    die = kdb.Box(0, 0, U(plan["die"][0]), U(plan["die"][1]))
    li = {k: ly.layer(*v) for k, v in LAY.items()}
    M = {k: kdb.Region(top.begin_shapes_rec(li[k])).merged() for k in ("m1", "m2", "m3")}
    C = {k: kdb.Region(top.begin_shapes_rec(li[k])).merged() for k in ("v1", "v2")}
    before = {k: kdb.Region(top.begin_shapes_rec(li[k])).merged() for k in LAY}
    libm = {k: kdb.Region() for k in ("m1", "m2", "m3")}
    for inst in top.each_inst():
        if inst.cell.name.startswith(LIB):
            for k in libm:
                libm[k] += kdb.Region(inst.cell.begin_shapes_rec(li[k])).transformed(inst.trans)
    libc = {k: kdb.Region() for k in VIAS}
    for inst in top.each_inst():
        if inst.cell.name.startswith(LIB):
            for k in libc:
                libc[k] += kdb.Region(inst.cell.begin_shapes_rec(li[k])).transformed(inst.trans)
    added_m = {k: kdb.Region() for k in ("m1", "m2", "m3")}

    def pid(reg):
        p = [(q.bbox().left, q.bbox().bottom, q.bbox().right, q.bbox().top, q.area()) for q in reg.each()]
        return tuple(sorted(p))

    def connections(v):
        lo, up = VIAS[v]
        con = {}
        for c in C[v].each():
            r = kdb.Region(c)
            con.setdefault((pid(M[lo].interacting(r)), pid(M[up].interacting(r))), []).append(c.bbox())
        return con

    def census(tag):
        tot = {}
        for v in VIAS:
            n = {1: 0, 2: 0, 3: 0}
            for cuts in connections(v).values():
                n[min(len(cuts), 3)] += 1
            tot[v] = n
            print(f"grp_{NAME[v].lower()}_connections_{tag} = 1 cut {n[1]}, 2 cuts {n[2]}, more {n[3]}")
        return tot

    def env(pair, horizontal, style, v, layer):
        ax, cr = (ENC_END, ENC_MIN[(v, layer)]) if style == "along" else (ENC_MIN[(v, layer)], ENC_END)
        ex, ey = (ax, cr) if horizontal else (cr, ax)
        return pair.enlarged(U(ex), U(ey))

    def region(boxes):
        r = kdb.Region()
        for b in (boxes if isinstance(boxes, tuple) else (boxes,)):
            r.insert(b)
        return r.merged()

    def check(v, c1, c2, rects):
        """(ok, reason). reason names the first rule that stops the candidate."""
        rects = {k: (b if isinstance(b, tuple) else (b,)) for k, b in rects.items()}
        for layer, boxes in rects.items():
            if not all(b.inside(die) for b in boxes):
                return False, "group boundary"
        c2r = kdb.Region(c2)
        if not (C[v] & c2r).is_empty():
            return False, f"{NAME[v]} cut already there"
        near = C[v].interacting(kdb.Region(c2.enlarged(U(1.0), U(1.0))))
        if (near + c2r).space_check(U(CUT_SP)).count() > near.space_check(U(CUT_SP)).count():
            return False, f"{NAME[v]} cut of another connection closer than 0.26"
        for layer, boxes in rects.items():
            r = region(boxes)
            rect = r.bbox()
            own = M[layer].interacting(kdb.Region(c1))
            foreign = M[layer].interacting(r) - own
            src_ = None
            if foreign.is_empty():
                near = M[layer].interacting(kdb.Region(rect.enlarged(U(1.0), U(1.0))))
                after = (near + r).merged()
                s = U(SPACE[layer])
                if after.space_check(s).count() > near.space_check(s).count():
                    foreign = (near - own).interacting(r.sized(s))
                    if foreign.is_empty():
                        return False, f"{NAME[layer]} notch in the via's own net"
                elif after.width_check(U(WIDTH[layer])).count() > near.width_check(U(WIDTH[layer])).count():
                    return False, f"{NAME[layer]} width of the via's own net"
                else:
                    continue
            if not (foreign & libm[layer]).is_empty():
                src_ = "cell-internal " + NAME[layer] + " of another net (pin access inside a cell)"
            elif not (foreign & added_m[layer]).is_empty():
                src_ = NAME[layer] + " of a second cut added before (neighbouring track)"
            else:
                src_ = "routed " + NAME[layer] + " of another net (neighbouring track)"
            return False, src_
        return True, ""

    def clear(box, others, s):
        """True if `box` keeps the euclidian distance s to every box of `others`."""
        for o in others:
            gx = max(o.left - box.right, box.left - o.right)
            gy = max(o.bottom - box.top, box.bottom - o.top)
            if gx < s and gy < s:
                gx, gy = max(gx, 0), max(gy, 0)
                if (gx == 0 and gy == 0) or gx * gx + gy * gy < s * s:
                    return False
        return True

    def joined(k, own, patch, c1, c2):
        """The new cut reaches the first one through metal at least a wire wide."""
        w = U(WIDTH[k]) // 2 - 1
        for p in (own + patch).merged().sized(-w).each():
            g = kdb.Region(p).sized(w)
            if not (g & kdb.Region(c1)).is_empty() and not (g & kdb.Region(c2)).is_empty():
                return True
        return False

    def search(v, c1, reach_um, grid_um, cap):
        """Second cut anywhere within REACH of the first (not only at 0.52 on the
        axes): the cut where the cell pin and the wire leave room. Metal per
        layer: the 2CUT enclosure rectangle around the new cut alone (it has to
        overlap the via's own metal by a full wire width) or around both cuts."""
        lo, up = VIAS[v]
        reach = U(reach_um)
        win = kdb.Region(c1.enlarged(reach + U(0.8), reach + U(0.8)))
        own = {k: M[k].interacting(kdb.Region(c1)) for k in (lo, up)}
        fbox = {k: [p.bbox() for p in ((M[k] - own[k]) & win).decompose_trapezoids_to_region().each()]
                for k in (lo, up)}
        mloc = {k: M[k] & win for k in (lo, up)}
        cuts = [p.bbox() for p in (C[v] & win).each()]
        g = U(grid_um)
        steps = sorted(set(range(-reach, reach + 1, g)))
        fine = sorted(set(range(-reach, reach + 1, U(0.005))))
        pos = [(dx, dy) for dx in steps for dy in steps] + [(dx, 0) for dx in fine] + [(0, dy) for dy in fine]
        surv = []
        tried = 0
        room = {lo: 0, up: 0, "both": 0}
        fails = {}
        for dx, dy in sorted(set(pos), key=lambda p: (abs(p[0]) + abs(p[1]), p)):
            c2 = c1.moved(dx, dy)
            if not c2.inside(die) or not clear(c2, cuts, U(CUT_SP)):
                continue
            tried += 1
            opts = {}
            for k in (lo, up):
                e, end = U(ENC_MIN[(v, k)]), U(ENC_END)
                u = c1 + c2
                loc = [c2.enlarged(end, e), c2.enlarged(e, end)]
                via_h = (kdb.Box(u.left, c2.bottom, u.right, c2.top).enlarged(e, e),
                         kdb.Box(c1.left, u.bottom, c1.right, u.top).enlarged(e, e))
                via_v = (kdb.Box(c2.left, u.bottom, c2.right, u.top).enlarged(e, e),
                         kdb.Box(u.left, c1.bottom, u.right, c1.top).enlarged(e, e))
                pats = [(b,) for b in loc] + [(u.enlarged(end, e),), (u.enlarged(e, end),)]
                if dx != 0 and dy != 0:
                    pats += [(b,) + via_h for b in loc] + [(b,) + via_v for b in loc]
                seen = []
                for pat in pats:
                    if pat not in seen and all(b.inside(die) and clear(b, fbox[k], U(SPACE[k])) for b in pat):
                        seen.append(pat)
                opts[k] = seen
                room[k] += 1 if seen else 0
            room["both"] += 1 if (opts[lo] and opts[up]) else 0
            for rl in opts[lo]:
                for ru in opts[up]:
                    surv.append((abs(dx) + abs(dy), 0 if (dx == 0 or dy == 0) else 1, c2, {lo: rl, up: ru}))
            if len(surv) > cap:
                break
        scored = []
        for dist, skew, c2, rects in surv:
            add = {k: (region(r) - mloc[k]).area() for k, r in rects.items()}
            scored.append((sum(add.values()), skew, dist, len(scored), c2, rects, add))
        scored.sort(key=lambda t: t[:4])
        for area, skew, dist, _i, c2, rects, add in scored[:6000]:
            ok, reason = check(v, c1, c2, rects)
            if ok and not all(joined(k, own[k], region(r), c1, c2) for k, r in rects.items()):
                ok, reason = False, "new cut not joined to the first by a full-width metal"
            if not ok:
                fails[reason] = fails.get(reason, 0) + 1
                continue
            ctr1, ctr2 = c1.center(), c2.center()
            return [(area, 0, f"{(ctr2.x - ctr1.x) * dbu:+.3f},{(ctr2.y - ctr1.y) * dbu:+.3f}",
                     "fit", "fit", c2, rects, add)], tried
        note = (f"{tried} cut positions clear of other cuts; {NAME[lo]} has room at {room[lo]}, {NAME[up]} at "
                f"{room[up]}, both at {room['both']}")
        if fails:
            note += "; of those: " + ", ".join(f"{n} x {r}" for r, n in sorted(fails.items(), key=lambda t: -t[1]))
        return [], note

    def route_search(v, c1):
        """Last resort: the second cut anywhere on the lower metal within
        REACH_FAR, and the upper metal drawn to it as a wire of minimum width
        from the first cut, by a shortest path with few bends (Dijkstra on a
        0.02 um grid) through what the other nets leave free."""
        lo, up = VIAS[v]
        g = U(0.02)
        reach = U(REACH_FAR)
        span = reach + U(0.6)
        win = kdb.Region(c1.enlarged(span + U(0.8), span + U(0.8)))
        own = {k: M[k].interacting(kdb.Region(c1)) for k in (lo, up)}
        fbox = {k: [p.bbox() for p in ((M[k] - own[k]) & win).decompose_trapezoids_to_region().each()]
                for k in (lo, up)}
        cuts = [p.bbox() for p in (C[v] & win).each()]
        h, sp = U(WIDTH[up]) // 2, U(SPACE[up])
        o = c1.center()
        n = span // g
        free = {}

        def is_free(i, j):
            if (i, j) not in free:
                b = kdb.Box(o.x + i * g - h, o.y + j * g - h, o.x + i * g + h, o.y + j * g + h)
                free[(i, j)] = b.inside(die) and clear(b, fbox[up], sp)
            return free[(i, j)]

        bend = 40
        dist = {(0, 0, -1): 0}
        prev = {}
        best = {}
        heap = [(0, 0, 0, -1)]
        while heap:
            c, i, j, d = heapq.heappop(heap)
            if dist.get((i, j, d), 1 << 60) < c:
                continue
            best.setdefault((i, j), (c, (i, j, d)))
            for nd, (di, dj) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
                ni, nj = i + di, j + dj
                if abs(ni) > n or abs(nj) > n or not is_free(ni, nj):
                    continue
                nc = c + 1 + (0 if d in (-1, nd) else bend)
                if nc < dist.get((ni, nj, nd), 1 << 60):
                    dist[(ni, nj, nd)] = nc
                    prev[(ni, nj, nd)] = (i, j, d)
                    heapq.heappush(heap, (nc, ni, nj, nd))
        cand = []
        for (i, j), (c, st) in best.items():
            if abs(i * g) > reach or abs(j * g) > reach:
                continue
            c2 = c1.moved(i * g, j * g)
            if not c2.inside(die) or not clear(c2, cuts, U(CUT_SP)):
                continue
            cand.append((c, abs(i) + abs(j), i, j, st, c2))
        cand.sort(key=lambda t: t[:4])
        fails = {}
        nlo = 0
        for c, _d, i, j, st, c2 in cand:
            e, end = U(ENC_MIN[(v, lo)]), U(ENC_END)
            u = c1 + c2
            loc = [c2.enlarged(end, e), c2.enlarged(e, end)]
            pats = [(b,) for b in loc] + [(u.enlarged(end, e),), (u.enlarged(e, end),)]
            pats = [q for q in pats if all(b.inside(die) and clear(b, fbox[lo], U(SPACE[lo])) for b in q)]
            if not pats:
                continue
            nlo += 1
            if nlo > 150:
                break
            pts = []
            while st in prev or st == (0, 0, -1):
                pts.append((st[0], st[1]))
                if st == (0, 0, -1):
                    break
                st = prev[st]
            runs = []
            a = 0
            for b in range(1, len(pts) + 1):
                if b == len(pts) or (pts[b][0] != pts[a][0] and pts[b][1] != pts[a][1]):
                    xs = [o.x + q[0] * g for q in pts[a:b]]
                    ys = [o.y + q[1] * g for q in pts[a:b]]
                    runs.append(kdb.Box(min(xs) - h, min(ys) - h, max(xs) + h, max(ys) + h))
                    a = b - 1
            eu = U(ENC_MIN[(v, up)])
            for encl in (c2.enlarged(end, eu), c2.enlarged(eu, end)):
                if not (encl.inside(die) and clear(encl, fbox[up], sp)):
                    continue
                for pl in pats:
                    rects = {lo: pl, up: tuple(runs) + (encl,)}
                    ok, reason = check(v, c1, c2, rects)
                    if ok and not all(joined(k, own[k], region(r), c1, c2) for k, r in rects.items()):
                        ok, reason = False, "new cut not joined to the first by a full-width metal"
                    if not ok:
                        fails[reason] = fails.get(reason, 0) + 1
                        continue
                    add = {k: (region(r) - M[k]).area() for k, r in rects.items()}
                    return [(sum(add.values()), 0, f"{i * g * dbu:+.3f},{j * g * dbu:+.3f}",
                             "fit", "wire", c2, rects, add)], ""
        note = (f"{len(cand)} cut positions a {NAME[up]} wire can reach, {nlo} of them with room in {NAME[lo]}")
        if fails:
            note += "; of those: " + ", ".join(f"{m} x {r}" for r, m in sorted(fails.items(), key=lambda t: -t[1]))
        top_fail = max(fails.items(), key=lambda t: t[1])[0] if fails else ""
        if nlo == 0:
            why = (f"pin access inside a cell: no {NAME[lo]} room for a second cut on or beside the pin "
                   f"anywhere a {NAME[up]} wire can reach")
        elif "not joined" in top_fail:
            why = f"pin access inside a cell: the free {NAME[lo]} within reach does not join the pin"
        else:
            why = f"neighbouring track: the {NAME[up]} wire to the second cut breaks spacing ({top_fail})"
        return [], why + " [" + note + "]"

    print("grp_rv_method = post-route second cut (KLayout), 0.52 um cut pitch, LEF 2CUT enclosures")
    cen0 = census("routed")
    todo = []
    for v in VIAS:
        for cuts in connections(v).values():
            if len(cuts) == 1:
                todo.append((v, cuts[0]))
    def key(v, c1):
        return (v, c1.center().x, c1.center().y)

    #- vias an earlier attempt could not double go first, before the second
    #- cuts of their neighbours take the room (see the retry at the end)
    todo.sort(key=lambda t: (prio.index(key(*t)) if key(*t) in prio else len(prio),
                             t[0], t[1].bottom, t[1].left))
    pnet = {}
    for v in VIAS:
        for c in C[v].each():
            n = nets.get((v, int(round(c.bbox().center().x * dbu * 1000)),
                          int(round(c.bbox().center().y * dbu * 1000))))
            if n:
                for k in VIAS[v]:
                    pnet[(k, pid(M[k].interacting(kdb.Region(c))))] = n
    named = {}
    for v, c1 in todo:
        n = nets.get((v, int(round(c1.center().x * dbu * 1000)), int(round(c1.center().y * dbu * 1000))))
        for k in VIAS[v]:
            n = n or pnet.get((k, pid(M[k].interacting(kdb.Region(c1)))))
        if (libc[v] & kdb.Region(c1)).is_empty():
            named[key(v, c1)] = n or "?"
        else:
            named[key(v, c1)] = FLOP_NET

    rec = []
    stat = {c: dict(before=0, doubled=0, tier2=0, m1=0.0, m2=0.0, m3=0.0) for c in CLASSES}
    for v, c1 in todo:
        lo, up = VIAS[v]
        ctr = c1.center()
        net = named[key(v, c1)]
        cls = net_class(net)
        stat[cls]["before"] += 1
        cands = []
        why = {}
        for dname, dx, dy in DIRS:
            c2 = c1.moved(dx * U(STEP), dy * U(STEP))
            pair = c1 + c2
            for slo in ("along", "across"):
                for sup in ("along", "across"):
                    rects = {lo: env(pair, dx != 0, slo, v, lo), up: env(pair, dx != 0, sup, v, up)}
                    ok, reason = check(v, c1, c2, rects)
                    if ok:
                        add = {k: (region(r) - M[k]).area() for k, r in rects.items()}
                        cands.append((sum(add.values()), len(cands), dname, slo, sup, c2, rects, add))
                    else:
                        why.setdefault(dname, [])
                        if reason not in why[dname]:
                            why[dname].append(reason)
        item = dict(layer=NAME[v], x=round(ctr.x * dbu, 3), y=round(ctr.y * dbu, 3), net=net, net_class=cls)
        tier = 1
        if not cands:
            cands, tried = search(v, c1, REACH, 0.01, 8000)
            tier = 2
            if not cands:
                cands, far = search(v, c1, REACH_FAR, 0.02, 20000)
                tier = 3
                tried = f"{tried}; within {REACH_FAR} um: {far}"
            if not cands:
                cands, wire = route_search(v, c1)
                tier = 4
                item["why"] = wire
            item["positions_tried"] = tried
        item["tier"] = tier
        stat[cls]["tier2"] += 1 if (cands and tier >= 2) else 0
        if cands:
            _a, _i, dname, slo, sup, c2, rects, add = min(cands, key=lambda t: (t[0], t[1]))
            top.shapes(li[v]).insert(c2)
            C[v] += kdb.Region(c2)
            for k, r in rects.items():
                if add[k] > 0:
                    for p in region(r).each():
                        top.shapes(li[k]).insert(p)
                    added_m[k] = (added_m[k] + (region(r) - M[k])).merged()
                    M[k] = (M[k] + region(r)).merged()
                stat[cls][k] += add[k] * dbu * dbu
            stat[cls]["doubled"] += 1
            item.update(result="doubled", second_cut=dname, lower=slo, upper=sup,
                        added_um2={NAME[k]: round(a * dbu * dbu, 4) for k, a in add.items()})
        else:
            item.update(result="single", reason=item.pop("why", ""),
                        detail="; ".join(f"{d}: {' / '.join(why.get(d, ['?']))}" for d, _x, _y in DIRS)
                        + f"; within {REACH} um: {item['positions_tried']}")
        rec.append(item)

    ly.write(src)

    # ---- proof: nothing the router drew was moved or removed; what was added
    chk = kdb.Layout()
    chk.read(src)
    ctop = chk.cell(TOP)
    removed = 0
    for k, (ln, dt) in LAY.items():
        after = kdb.Region(ctop.begin_shapes_rec(chk.layer(ln, dt))).merged()
        removed += (before[k] - after).area()
        print(f"grp_rv_added_{NAME[k].lower()}_um2 = {(after - before[k]).area() * dbu * dbu:.4f}")
    print(f"grp_rv_router_shapes_removed_um2 = {removed * dbu * dbu:.4f}")
    print(f"atop_dig_grp_router_shapes_removed_um2 = {removed * dbu * dbu:.4f}")
    inst0 = sorted((i.cell.name, str(i.trans)) for i in top.each_inst())
    inst1 = sorted((i.cell.name, str(i.trans)) for i in ctop.each_inst())
    print(f"grp_rv_instances_changed = {0 if inst0 == inst1 else 1}")

    cen1 = census("final")
    for v in VIAS:
        print(f"grp_rv_{NAME[v].lower()}_single_before = {cen0[v][1]}")
        print(f"grp_rv_{NAME[v].lower()}_single_after = {cen1[v][1]}")
    left = [r for r in rec if r["result"] == "single"]
    print(f"grp_rv_attempts = {attempt + 1}")
    router = [r for r in rec if r["net"] != FLOP_NET]
    print(f"grp_rv_router_single_before = {len(router)}")
    print(f"grp_rv_router_doubled = {sum(1 for r in router if r['result'] == 'doubled')}")
    print(f"grp_rv_router_single_after = {sum(1 for r in router if r['result'] == 'single')}")
    print(f"grp_rv_library_via1_single_before = {len(rec) - len(router)}")
    print(f"grp_rv_library_via1_doubled = {sum(1 for r in rec if r['net'] == FLOP_NET and r['result'] == 'doubled')}")
    print(f"grp_rv_nets_unnamed = {sum(1 for r in rec if r['net'] == '?')}")
    for r in rec:
        if r["net"] == "?":
            print(f"REPORT: grp via without a net name in the DEF: {r['layer']} x {r['x']:.3f} y {r['y']:.3f} {r['result']}")
    for c in CLASSES:
        s = stat[c]
        print(f"grp_rv_{c} = before {s['before']}, doubled {s['doubled']} ({s['tier2']} off the 0.52 um axes), "
              f"single {s['before'] - s['doubled']}; "
              f"added Metal1 {s['m1']:.3f} Metal2 {s['m2']:.3f} Metal3 {s['m3']:.3f} um2")
    for r in left:
        print(f"REPORT: grp single {r['layer']} x {r['x']:.3f} y {r['y']:.3f} net {r['net']} "
              f"({r['net_class']}): {r['reason']}"[:500])
    json.dump(dict(vias=rec, stat=stat), open(os.path.join(BUILD, "redundant_vias.json"), "w"), indent=1)
    #- retry with the vias left single moved to the front, while that list grows
    new = [k for k in (("v" + r["layer"][-1], int(round(r["x"] / dbu)), int(round(r["y"] / dbu))) for r in left)
           if k not in prio]
    if new and attempt < MAX_ATTEMPTS - 1:
        json.dump(new + prio, open(prio_path, "w"))
        return None
    return 1 if removed else 0


if __name__ == "__main__":
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main()
    if rc is None:
        os.environ["RV_ATTEMPT"] = str(int(os.environ.get("RV_ATTEMPT", "0")) + 1)
        os.execv(sys.executable, [sys.executable] + sys.argv)
    sys.stdout.write(buf.getvalue())
    sys.exit(rc)
