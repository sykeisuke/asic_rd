"""bias_gen_06_pvt_startup_delay -- start-up at 45 cells x 4 cases and the comparator's delay
on this generator at 135 PVT cells.

data/startup.csv <- bias_gen/data/verify_startup.csv (5 corners x 0/27/85 C x res typ/ss/ff at
3.3 V final supply, cases ramp 100 ns / 10 us / 1 ms and the forced dead state; the three
'dead_nokick' controls are typical only). End deviation: core current at the end of the run vs
the operating point of the same cell (op phase). data/pvt_cmp.csv <- bias_gen/data/verify_cmp.csv:
the comparator (drawn S/D geometry) on icmp0, delay from its static trip, the larger of
4.5 and 40.5 LSB; the comparator is the macro's 11-device one (plate on inp, V_REF on inn).
Record: runs/bias-gen/20261222T015024Z (cmp gate PASS at 135 of 135 cells).
"""
import csv
import os

import matplotlib.pyplot as plt
import numpy as np

import style
style.set_block(__file__)
import pvtmap as P  # noqa: E402
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, ORANGE, PURPLE, RED, save_fig  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
su = list(csv.DictReader(open(os.path.join(HERE, "data", "startup.csv"))))
cm = list(csv.DictReader(open(os.path.join(HERE, "data", "pvt_cmp.csv"))))
CASES = [("ramp100n", "ramp 100 ns"), ("ramp10u", "ramp 10 µs"), ("ramp1m", "ramp 1 ms"), ("dead", "dead state")]
TCOL = {"0": BLUE, "27": GREEN, "85": RED}

fig = plt.figure(figsize=(17, 7.6))
a1 = fig.add_axes([0.05, 0.56, 0.36, 0.36])
a2 = fig.add_axes([0.05, 0.10, 0.36, 0.36], sharex=a1)
rng = np.random.default_rng(1)
for k, (case, lab) in enumerate(CASES):
    rr = [r for r in su if r["case"] == case]
    assert len(rr) == 45, (case, len(rr))
    for r in rr:
        x = k + rng.uniform(-0.25, 0.25)
        c = TCOL[r["temp"]]
        a1.scatter(x, float(r["t90_us"]), s=14, color=c, zorder=3)
        a2.scatter(x, float(r["dev_pct"]), s=14, color=c, zorder=3)
for t, c in TCOL.items():
    a1.scatter([], [], s=14, color=c, label="%s °C" % t)
a1.legend(fontsize=FS_T, frameon=False, loc="lower left", ncol=3)
a1.set_yscale("symlog", linthresh=0.01)
a1.axhline(0, color=GREY, lw=0.8)
a1.set_ylabel("$t_{90}$ after ramp end / release [µs]", fontsize=FS_T)
w = max(su, key=lambda r: float(r["t90_us"]) if r["case"] != "dead_nokick" else -9)
a1.set_title("(a) start-up, 45 cells × 4 cases: slowest $t_{90}$ %+.3f µs (%s, %s/%s °C/%s)"
             % (float(w["t90_us"]), w["case"], P.CLAB[w["corner"]], w["temp"], P.RLAB[w["rcorner"]]),
             fontsize=FS_S, loc="left")
a2.axhspan(-1, 1, color="#E7F4EC", zorder=0)
a2.text(3.3, 0.85, "gate ±1 %", fontsize=FS_T, color=GREEN, ha="right", va="top")
a2.set_ylim(-1.2, 1.2)
a2.set_ylabel("end vs operating point [%]", fontsize=FS_T)
a2.set_xticks(range(4))
a2.set_xticklabels([c[1] for c in CASES], fontsize=FS_T)
dmax = max(abs(float(r["dev_pct"])) for r in su if r["case"] != "dead_nokick")
nk = [r for r in su if r["case"] == "dead_nokick"]
a2.set_title("(b) every run ends within %.1e %%; kick device removed: core ≤ %.2f pA at 3 typical cells (stays dead)"
             % (dmax, max(float(r["icore_ua"]) for r in nk) * 1e6), fontsize=FS_S, loc="left")
for ax in (a1, a2):
    ax.grid(True, color="#E6E6E6", lw=0.6)
    ax.tick_params(labelsize=FS_T)

ax = fig.add_axes([0.52, 0.06, 0.40, 0.84])
a = P.grid(cm, "delay_ns")
GATE = 12.5
ij = np.unravel_index(np.nanargmax(a), a.shape)
im = P.draw(ax, a, "%.1f", float(np.nanmin(a)), max(GATE + 0.3, float(np.nanmax(a))), worst_ij=ij, bad=lambda v: v > GATE)
wr = max(cm, key=lambda r: float(r["delay_ns"]))
npass = sum(float(r["delay_ns"]) <= GATE for r in cm)
ax.set_title("(c) 11-device comparator, delay from its static trip on this generator [ns],\ngate ≤ %.1f ns: "
             "worst %.2f ns at %s/%s °C/%s/%s V (red box); %d / %d pass"
             % (GATE, float(wr["delay_ns"]), P.CLAB[wr["corner"]], wr["temp"], P.RLAB[wr["rcorner"]], wr["vdd"],
                npass, len(cm)),
             fontsize=FS_S, loc="left", pad=34)
cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03)
cb.ax.axhline(GATE, color=RED, lw=2)
cb.ax.tick_params(labelsize=FS_T - 1)
save_fig(fig, "bias_gen_06_pvt_startup_delay")
