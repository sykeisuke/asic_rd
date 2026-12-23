#!/usr/bin/env python3
"""Figures of the pre-layout vs extracted comparison (pex/assets/*.png).

    python3 pex/plots.py         # after pex/sim.py, from mixed_signal/comparator

Reads data/pex_compare.csv and the typical-corner waveforms sim.py keeps in
pex/work/plot/. Series colours are fixed by entity (pre / hand / pnr / pnrc / pnr2 /
pnr1 = the reference palette's slots 1-6, validated: CVD dE 9.2, slot 3 under 3:1 on
the surface, so every series also has its own line style or position and a
legend). No explanation on the plots; captions live in README.md.
"""

import csv
import os
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PLOT = os.path.join(HERE, "work", "plot")
ASSETS = os.path.join(HERE, "assets")
MISC = os.path.join(os.path.dirname(os.path.dirname(HERE)), "analog_layout", "misc")

DUTS = ("pre", "sk")
LABEL = {"pre": "pre-layout", "sk": "PEX, comparator_sk"}
COLOR = {"pre": "#2a78d6", "sk": "#6b4fd8"}
STYLE = {"pre": "-", "sk": (0, (8, 2))}
CORNERS = ("tt", "ss", "ff", "tti")
CNAME = {"tt": "tt 27 C 3.3 V", "ss": "ss 85 C 3.0 V", "ff": "ff 0 C 3.6 V",
         "tti": "tt, 1.931 uA"}
INK, INK2, GRID, SURF = "#1f1f1e", "#5f5e58", "#e4e3de", "#fcfcfb"

plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "font.size": 10, "axes.titlesize": 11, "axes.titlecolor": INK,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "legend.frameon": False,
    "lines.linewidth": 1.6})


def table():
    out = {}
    with open(os.path.join(HERE, "data", "pex_compare.csv")) as f:
        for r in csv.DictReader(f):
            for d in DUTS:
                if r[d]:
                    out[(r["corner"], r["metric"], d)] = float(r[d])
    return out


def load(name):
    return np.loadtxt(os.path.join(PLOT, name), skiprows=1, ndmin=2)


def save(fig, name):
    fig.savefig(os.path.join(ASSETS, name), dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"pex_fig_{name.split('.')[0]} = {os.path.getsize(os.path.join(ASSETS, name))}")


def bars(ax, t, metric, scale=1.0, ref=None, unit=""):
    x = np.arange(len(CORNERS))
    w = 0.8 / len(DUTS)
    for i, d in enumerate(DUTS):
        v = [t.get((c, metric, d), np.nan) * scale for c in CORNERS]
        ax.bar(x + (i - (len(DUTS) - 1) / 2) * w, v, w, color=COLOR[d], edgecolor=SURF, linewidth=1.5, label=LABEL[d],
               zorder=3)
    if ref is not None:
        ax.axhline(ref, color=INK, linewidth=1.0, linestyle=(0, (4, 3)), zorder=4)
        ax.annotate(f"{ref:g} {unit}", (x[0] - 0.45, ref), color=INK, fontsize=9, va="bottom",
                    ha="left", xytext=(0, 2), textcoords="offset points")
    ax.set_xticks(x, [CNAME[c] for c in CORNERS])
    ax.grid(axis="x", visible=False)


def main():
    os.makedirs(ASSETS, exist_ok=True)
    t = table()

    # -- delay from the static trip, per corner
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    bars(ax, t, "delay_max_ns", ref=12.5, unit="ns budget")
    ax.set_ylabel("delay from static trip (ns)")
    ax.set_title("Comparator delay, worst of four levels")
    ax.legend(loc="upper left", ncols=3, fontsize=9, bbox_to_anchor=(0, -0.12))
    save(fig, "fig_delay.png")

    # -- the cell-level effects: alpha, code offset, plate kick (small multiples)
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.4))
    for ax, (m, s, title, ylab) in zip(axs, (
            ("alpha", 1.0, "Plate attenuation alpha", "alpha (V/V)"),
            ("code_off_mean_lsb", 1.0, "Code offset (dout vs ideal crossing)", "LSB"),
            ("kick_mv", 1.0, "Plate kick 100 ns after decision", "mV"))):
        bars(ax, t, m, s)
        ax.set_title(title)
        ax.set_ylabel(ylab)
        ax.tick_params(axis="x", labelsize=8)
    axs[0].legend(loc="upper left", ncols=3, fontsize=9, bbox_to_anchor=(0, -0.14))
    save(fig, "fig_cell.png")

    # -- transient at 128.5 LSB, typical
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.2, 5.2), sharex=True)
    for d in DUTS:
        w = load(f"tran_{d}.csv")
        tt, top, dout = w[:, 0] * 1e9, w[:, 1], w[:, 2]
        a1.plot(tt, (top - 1.65) * 1e3, linestyle=STYLE[d], color=COLOR[d], label=LABEL[d])
        a2.plot(tt, dout, linestyle=STYLE[d], color=COLOR[d], label=LABEL[d])
    a1.set_ylabel("plate - VDD/2 (mV)")
    a1.set_title("Floating plate bot (inp), 128.5 LSB, typical")
    a2.set_ylabel("dout (V)")
    a2.set_xlabel("time from the ideal crossing (ns)")
    a2.set_title("dout")
    a1.set_xlim(-60, 120)
    a1.set_ylim(-2.5, 3.5)
    a1.legend(loc="upper left", fontsize=9)
    save(fig, "fig_transient.png")

    # -- DC transfer near the trip
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for d in DUTS:
        w = load(f"dc_{d}.csv")
        ax.plot((w[:, 1] - 1.65) * 1e3, w[:, 2], linestyle=STYLE[d], color=COLOR[d], label=LABEL[d])
    ax.set_xlabel("inp - inn (mV)")
    ax.set_ylabel("dout (V)")
    ax.set_title("Static transfer, typical")
    ax.legend(loc="upper right", fontsize=9)
    save(fig, "fig_dc.png")

    # -- AC gain to outa
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for d in DUTS:
        w = load(f"ac_{d}.csv")
        ax.semilogx(w[:, 0], 20 * np.log10(w[:, 1]), linestyle=STYLE[d], color=COLOR[d], label=LABEL[d])
    ax.set_xlim(1e4, 1e10)
    ax.set_ylim(-30, 40)
    ax.set_xlabel("frequency (Hz)")
    ax.set_ylabel("|outa / inp| (dB)")
    ax.set_title("OTA gain at the trip point, typical")
    ax.legend(loc="lower left", fontsize=9)
    save(fig, "fig_ac.png")

    # -- input-referred noise density
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for d in DUTS:
        w = load(f"noise_{d}.csv")
        ax.loglog(w[:, 0], w[:, 2] * 1e9, linestyle=STYLE[d], color=COLOR[d], label=LABEL[d])
    ax.set_xlim(1e3, 1e9)
    ax.set_xlabel("frequency (Hz)")
    ax.set_ylabel("input noise (nV/sqrt(Hz))")
    ax.set_title("Input-referred noise density, typical")
    ax.legend(loc="upper right", fontsize=9)
    save(fig, "fig_noise.png")

    # -- extracted capacitance per net (two layouts only; pre has none)
    caps = {}
    LAY = DUTS[1:]
    for d in LAY:
        for ln in open(os.path.join(HERE, "work", "extract.txt")):
            k, _, v = ln.strip().partition(" = ")
            if k.startswith(f"pex_{d}_c_") and k.endswith("_ff") and "inp_inn" not in k and "_to_" not in k \
                    and "inp_outa" not in k:
                caps[(d, k[len(f"pex_{d}_c_"):-3])] = float(v)
    nets = sorted({n for _, n in caps}, key=lambda n: -caps.get(("sk", n), 0))
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    y = np.arange(len(nets))
    hb = 0.8 / len(LAY)
    for i, d in enumerate(LAY):
        ax.barh(y + (i - (len(LAY) - 1) / 2) * hb, [caps.get((d, n), 0) for n in nets], hb, color=COLOR[d],
                edgecolor=SURF, linewidth=1.5, label=LABEL[d], zorder=3)
    ax.set_yticks(y, nets)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("extracted capacitance, total per net (fF)")
    ax.set_title("Wiring capacitance per net")
    ax.legend(loc="lower right", fontsize=9)
    save(fig, "fig_caps.png")

    # -- the layout, as rendered by the layout flow
    for src, dst in (("comparator_sk.png", "layout_sk.png"),):
        p = os.path.join(MISC, "build", "render", src)
        if os.path.exists(p):
            shutil.copy(p, os.path.join(ASSETS, dst))
            print(f"pex_fig_{dst.split('.')[0]} = {os.path.getsize(p)}")


if __name__ == "__main__":
    main()
