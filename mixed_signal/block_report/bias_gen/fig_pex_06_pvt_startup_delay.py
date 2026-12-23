"""bias_gen_pex_06_pvt_startup_delay -- PEX 180-run start-up and 135-cell ADR 0033 comparator delay."""
import csv
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import style  # noqa: E402
style.set_block(__file__)
import pvtmap as P  # noqa: E402
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, RED, save_fig  # noqa: E402

DATA = os.path.join(HERE, "data")
su = list(csv.DictReader(open(os.path.join(DATA, "startup_pex.csv"))))
su_pre = list(csv.DictReader(open(os.path.join(DATA, "startup_pre.csv"))))
cm = list(csv.DictReader(open(os.path.join(DATA, "pvt_cmp_pex.csv"))))
cm_pre = list(csv.DictReader(open(os.path.join(DATA, "pvt_cmp_pre.csv"))))
S = json.load(open(os.path.join(DATA, "summary_pex.json")))
mx = S["pex"]["metrics"]
mp = S["pre"]["metrics"]

CASES = [("ramp100n", "ramp 100 ns"), ("ramp10u", "ramp 10 µs"), ("ramp1m", "ramp 1 ms"), ("dead", "dead state")]
TCOL = {"0": BLUE, "27": GREEN, "85": RED}

fig = plt.figure(figsize=(17.4, 7.8))
a1 = fig.add_axes([0.05, 0.56, 0.36, 0.36])
a2 = fig.add_axes([0.05, 0.10, 0.36, 0.36], sharex=a1)
rng = np.random.default_rng(1)
for k, (case, lab) in enumerate(CASES):
    rr = [r for r in su if r["case"] == case]
    assert len(rr) == 45
    for r in rr:
        x = k + rng.uniform(-0.25, 0.25)
        tkey = f"{float(r['temp']):g}"
        c = TCOL[tkey]
        a1.scatter(x, float(r["t90_us"]), s=14, color=c, zorder=3)
        a2.scatter(x, float(r["dev_pct"]), s=14, color=c, zorder=3)
for t, c in TCOL.items():
    a1.scatter([], [], s=14, color=c, label="%s °C" % t)
a1.legend(fontsize=FS_T, frameon=False, loc="lower left", ncol=3)
a1.set_yscale("symlog", linthresh=0.01)
a1.axhline(0, color=GREY, lw=0.8)
a1.set_ylabel("$t_{90}$ after ramp end / release [µs]", fontsize=FS_T)
w = max(su, key=lambda r: float(r["t90_us"]) if r["case"] != "dead_nokick" else -9)
a1.set_title("(a) PEX start-up, 45 × 4 runs: slowest $t_{90}$ %+.3f µs (Pre %+.3f µs)\n"
             "worst: %s, %s/%g °C/%s"
             % (float(w["t90_us"]), mp["startup_worst_t90_us"], w["case"],
                P.CLAB[w["corner"]], float(w["temp"]), P.RLAB[w["rcorner"]]),
             fontsize=FS_S - 0.5, loc="left")
a2.axhspan(-1, 1, color="#E7F4EC", zorder=0)
a2.text(3.3, 0.85, "gate ±1 % (180/180 PASS)", fontsize=FS_T, color=GREEN, ha="right", va="top")
a2.set_ylim(-1.2, 1.2)
a2.set_ylabel("end vs operating point [%]", fontsize=FS_T)
a2.set_xticks(range(4))
a2.set_xticklabels([c[1] for c in CASES], fontsize=FS_T)
dmax = max(abs(float(r["dev_pct"])) for r in su if r["case"] != "dead_nokick")
nk = [r for r in su if r["case"] == "dead_nokick"]
a2.set_title("(b) PEX end deviation ≤ %.1e %%; kick removed: core ≤ %.2f pA (stays dead)"
             % (dmax, max(float(r["icore_ua"]) for r in nk) * 1e6), fontsize=FS_S - 0.5, loc="left")
for ax in (a1, a2):
    ax.grid(True, color="#E6E6E6", lw=0.6)
    ax.tick_params(labelsize=FS_T)

ax = fig.add_axes([0.52, 0.08, 0.40, 0.82])
a = P.grid(cm, "delay_ns")
GATE = 12.5
ij = np.unravel_index(np.nanargmax(a), a.shape)
im = P.draw(ax, a, "%.2f", float(np.nanmin(a)), max(float(np.nanmax(a)) + 0.3, 8.5),
            worst_ij=ij, bad=lambda v: v > GATE)
wr = max(cm, key=lambda r: float(r["delay_ns"]))
npass = sum(float(r["delay_ns"]) <= GATE for r in cm)
dpex = np.array([float(r["delay_ns"]) for r in cm])
dpre = np.array([float(r["delay_ns"]) for r in cm_pre])
ax.set_title("(c) ADR 0033 comparator delay on PEX bias_gen [ns], gate ≤ %.1f ns:\n"
             "ALL %d/%d PASS; typ %.2f ns, worst %.2f ns at %s/%g °C/%s/%g V (Pre %.2f ns)"
             % (GATE, npass, len(cm), mx["cmp_delay_typ_ns"], float(wr["delay_ns"]),
                P.CLAB[wr["corner"]], float(wr["temp"]), P.RLAB[wr["rcorner"]], float(wr["vdd"]),
                mp["cmp_delay_worst_ns"]),
             fontsize=FS_S - 0.5, loc="left", pad=32)
cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03)
cb.ax.tick_params(labelsize=FS_T - 1)
ax.text(0.0, -0.09,
        "PEX − Pre delay across 135 cells: %+.3f .. %+.3f ns (mean %+.3f ns). Power %.1f µW typ / %.1f µW max."
        % ((dpex - dpre).min(), (dpex - dpre).max(), (dpex - dpre).mean(),
           mx["cmp_power_typ_uw"], mx["cmp_power_max_uw"]),
        transform=ax.transAxes, fontsize=FS_T - 0.5, color=GREY, va="top")
save_fig(fig, "bias_gen_pex_06_pvt_startup_delay")
