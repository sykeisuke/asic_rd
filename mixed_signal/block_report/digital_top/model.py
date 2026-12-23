"""model.py -- the controller's clock-by-clock behaviour, used only to draw the timing figures.

A plain copy in Python of the state machine in digital/parallel_wilkinson_controller/
parallel_wilkinson_controller.v (WIDTH 8, CELLS 4, TR_CYCLES 6). It is a drawing aid, not a
simulation record: the checks of the RTL are in digital/*/RESULTS.md.

Time 0 = the rising clock edge that sees start. Clock period 50 ns.
decide[i] = time of the comparator decision of cell i in counts after the ramp release (None = never).
"""
TCK, CELLS, TR_CYCLES = 50.0, 4, 6
TR = TCK * (1 + (CELLS - 1) + TR_CYCLES)          # ramp release after start: 500 ns


def run(decide):
    ev = {k: [] for k in ["acq", "ramp_rst", "busy", "done", "state", "count", "timeout"] + ["q%d" % i for i in range(4)]}
    s = dict(state="IDLE", acq=1, ramp_rst=1, busy=0, done=0, count=0, timeout=0)
    cap, code, tmo, idx, wait = [0] * 4, [0] * 4, [0] * 4, 0, 0
    q = [1] * 4

    def put(t):
        for k in ("acq", "ramp_rst", "busy", "done", "state", "count", "timeout"):
            if not ev[k] or ev[k][-1][1] != s[k]:
                ev[k].append((t, s[k]))
    put(-1000.0)
    for i in range(4):
        ev["q%d" % i].append((-1000.0, 1))
    n = 0
    while True:
        t = n * TCK                               # rising edge n; q changed half a period before
        crossed = [1 - v for v in q]
        st = s["state"]
        s["done"] = 0
        if st == "IDLE":
            if n > 0:
                put(t)
                return ev, code, tmo
            s.update(acq=0, busy=1, state="SAMPLE")
        elif st == "SAMPLE":
            if idx == CELLS - 1:
                wait, s["state"] = TR_CYCLES - 1, "WAIT"
            else:
                idx += 1
        elif st == "WAIT":
            if wait == 0:
                s.update(ramp_rst=0, count=0, state="CONVERT")
            else:
                wait -= 1
        elif st == "CONVERT":
            full = all(cap)
            for i in range(4):
                if crossed[i] and not cap[i]:
                    code[i], cap[i] = s["count"], 1
            if full:
                s.update(ramp_rst=1, state="RETRACK")
            elif s["count"] == 255:
                s.update(ramp_rst=1, state="DRAIN")
            else:
                s["count"] += 1
        elif st == "DRAIN":
            for i in range(4):
                if not cap[i]:
                    code[i] = 255
                    tmo[i] = 0 if crossed[i] else 1
            s["timeout"] = sum(b << i for i, b in enumerate(tmo))
            s["state"] = "RETRACK"
        elif st == "RETRACK":
            s.update(acq=1, busy=0, done=1, state="IDLE")
        put(t)
        tf = t + TCK / 2                          # falling edge: the macro's latches
        for i in range(4):
            hit = decide[i] is not None and tf >= TR + decide[i] * TCK
            new = 0 if s["acq"] == 0 and (q[i] == 0 or hit) else 1
            if new != q[i]:
                q[i] = new
                ev["q%d" % i].append((tf, new))
        n += 1


if __name__ == "__main__":
    e, c, t = run([16.2, 20.2, 27.2, 200.2])
    assert TR == 500 and [x[0] for x in e["ramp_rst"]][1] == 500.0 and c == [16, 20, 27, 200] and t == [0] * 4, (c, t)
    e, c, t = run([40.2, 100.2, None, 255.2])
    assert c == [40, 100, 255, 255] and t == [0, 0, 1, 0], (c, t)
    print("model agrees with the expected codes 16 20 27 200 and with 255 + timeout")
