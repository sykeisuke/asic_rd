"""fig05_pvt -- 45 PVT cells (5 corners x 0/27/85 C x 3.0/3.3/3.6 V) of the 11-device
comparator, constant bias, dout 10 fF, ADR 0025 grid. Heat maps: value in each cell, colour =
against the 12.5 ns budget or the gate (green within, red over; orange over a waived gate;
grey: reported, no gate), worst cell boxed. Data: data/pvt.csv, data/pvt_meta.json
(runs/comparator-pvt/20261130T191715Z)."""
import csv
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from style import FILL_GREEN, FILL_GREY, FILL_ORANGE, FS, FS_S, FS_T, INK, RED, save_fig  # noqa: E402

rows = list(csv.DictReader(open(os.path.join("data", "pvt.csv"))))
meta = json.load(open(os.path.join("data", "pvt_meta.json")))
CORNERS = ["typical", "ss", "ff", "sf", "fs"]
TEMPS = ["0", "27", "85"]
VDDS = ["3", "3.3", "3.6"]
COLS = [(t, v) for t in TEMPS for v in VDDS]
FILL_RED = "#F8DADA"
cell = {(r["corner"], r["temp"], r["vdd"]): r for r in rows}
assert len(cell) == 45

# (title, value, limit, kind, format, worst = max or |max|)
PANELS = [
    ("delay from the static trip at the ideal 1.931 µA (ns), budget 12.5 ns",
     lambda r: float(r["delay_max"]) * 1e9, 12.5, "gate", "%.2f", max),
    ("delay from the static trip at the macro's 3.25 µA (ns), budget 12.5 ns",
     lambda r: float(r["delay_macro"]) * 1e9, 12.5, "gate", "%.2f", max),
    ("dout fall 10–90 % into 10 fF (ns), 6 ns waived (ADR 0015)",
     lambda r: float(r["fall"]) * 1e9, 6.0, "waived", "%.2f", max),
    ("noise at the pins, own band (mV rms), gate < 1.2 mV",
     lambda r: float(r["noise"]) * 1e3, 1.2, "gate", "%.3f", max),
    ("systematic trip offset, inp − inn at the trip (mV), reported",
     lambda r: float(r["vtrip_off"]) * 1e3, None, None, "%+.2f", lambda v: max(v, key=lambda k: abs(v[k]))),
    ("mean supply power over the conversion (µW), reported",
     lambda r: float(r["p_avg"]) * 1e6, None, None, "%.1f", max),
]

fig, axs = plt.subplots(3, 2, figsize=(17, 12.6))
fig.subplots_adjust(hspace=0.48, wspace=0.12, left=0.06, right=0.99, top=0.95, bottom=0.06)
for ax, (title, f, gate, kind, fmt, pick) in zip(axs.flat, PANELS):
    vals = {(c, t, v): f(cell[(c, t, v)]) for c in CORNERS for t, v in COLS}
    worst = pick(vals) if pick is not max else max(vals, key=vals.get)
    nover = 0
    for i, c in enumerate(CORNERS):
        for j, (t, v) in enumerate(COLS):
            x = vals[(c, t, v)]
            if gate is None:
                fc = FILL_GREY
            elif x <= gate:
                fc = FILL_GREEN
            else:
                fc = FILL_ORANGE if kind == "waived" else FILL_RED
                nover += 1
            ax.add_patch(Rectangle((j, i), 1, 1, facecolor=fc, edgecolor="white", lw=1.5))
            ax.text(j + 0.5, i + 0.5, fmt % x, ha="center", va="center", fontsize=FS_T + 0.5)
    wi = CORNERS.index(worst[0])
    wj = COLS.index((worst[1], worst[2]))
    ax.add_patch(Rectangle((wj, wi), 1, 1, facecolor="none", edgecolor=RED if gate else INK, lw=2.4))
    ax.set_xlim(0, 9)
    ax.set_ylim(5, 0)
    ax.set_yticks([k + 0.5 for k in range(5)])
    ax.set_yticklabels(["tt" if c == "typical" else c for c in CORNERS], fontsize=FS_S)
    ax.set_xticks([k + 0.5 for k in range(9)])
    ax.set_xticklabels(["%s V" % ("3.0" if v == "3" else v) for _, v in COLS], fontsize=FS_T)
    for k, tc in enumerate(TEMPS):
        ax.text(3 * k + 1.5, -0.12, "%s °C" % tc, ha="center", va="bottom", fontsize=FS_S)
    for k in (3, 6):
        ax.axvline(k, color=INK, lw=1.2)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.text(0, -0.75, title, fontsize=FS, va="bottom")
    wl = "%s/%s °C/%s V %s" % ("tt" if worst[0] == "typical" else worst[0], worst[1],
                               "3.0" if worst[2] == "3" else worst[2], fmt % vals[worst])
    if gate is not None:
        note = "%d/45 within; worst %s" % (45 - nover, wl)
    else:
        lo, hi = min(vals.values()), max(vals.values())
        note = "range %s .. %s; largest %s" % (fmt % lo, fmt % hi, wl)
    ax.text(9, 5.55, note, ha="right", va="top", fontsize=FS_S)
fig.text(0.06, 0.0, "dout armed at the ramp start %d/45 cells; one falling dout crossing over the whole "
         "conversion %d/45 cells; 12-device comparator on the same bench: %.2f..%.2f ns at 1.931 µA, %d/45 "
         "within 12.5 ns" % (meta["armed"], meta["polarity_cells"], meta["base_delay_min_ns"],
                            meta["base_delay_max_ns"], meta["base_delay_le_12p5"]),
         ha="left", va="bottom", fontsize=FS_S)
save_fig(fig, "comparator_05_pvt")
