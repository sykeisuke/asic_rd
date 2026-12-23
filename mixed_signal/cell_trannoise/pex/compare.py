#!/usr/bin/env python3
"""Schematic cell vs the same cell with the extracted comparator: transient noise.

    python3 pex/compare.py        (ct_pex.sh runs it; container)

Reads ../data/ct_summary.json (the schematic record of cell-trannoise) and
pex/<layout>/data/ct_summary.json for every layout that has one. Writes
pex/data/compare.csv, pex/assets/fig_sigma.png, pex/assets/fig_groups.png and
prints `name = value` and REPORT lines. No gate of its own: each variant's
ct.sh run carries check-ct.awk's gates (0.25 LSB noise share, one q fall on
Clk / Clk+1, translation vs ngspice, reltol and band checks).
"""

import csv
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = os.path.dirname(HERE)
VARIANTS = (("sch", "schematic comparator", os.path.join(BLOCK, "data", "ct_summary.json")),
            ("sk", "PEX, comparator_sk", os.path.join(HERE, "sk", "data", "ct_summary.json")))
COLOR = {"sch": "#2a78d6", "sk": "#eb6834"}
LEVELS = (("c16", "mid-code 16.5"), ("c240", "mid-code 240.5"))
GROUPS = (("cmp", "comparator"), ("sw", "switches"), ("ramp", "ramp"), ("ff", "latch"))
SHARE = 0.25
INK, INK2, GRID, SURF = "#1f1f1e", "#5f5e58", "#e4e3de", "#fcfcfb"
METRICS = ("sigma_lsb", "sigma_ci95_lsb", "jitter_ns", "alpha_trip", "quiet_td_minus_ideal_ns",
           "quiet_code", "frac_clk1", "plate_tm_uv", "g_cmp_sigma_lsb", "g_sw_sigma_lsb",
           "g_ramp_sigma_lsb", "g_ff_sigma_lsb", "groups_rss_over_total", "bad_conversions")

plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "font.size": 10, "axes.titlesize": 11, "axes.titlecolor": INK,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "legend.frameon": False})


def main():
    have = [(k, lab, json.load(open(p))) for k, lab, p in VARIANTS if os.path.exists(p)]
    if len(have) < 2:
        print("FAIL: compare: fewer than two summaries (schematic + one PEX layout)")
        return 1
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "assets"), exist_ok=True)

    with open(os.path.join(HERE, "data", "compare.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["level", "metric"] + [k for k, _, _ in have])
        for lv, _ in LEVELS:
            for m in METRICS:
                key = f"ct_{lv}_{m}"
                w.writerow([lv, m] + [f"{d[key]:.6g}" if key in d else "" for _, _, d in have])
    base = have[0][2]
    for k, lab, d in have:
        for lv, _ in LEVELS:
            for m in ("sigma_lsb", "sigma_ci95_lsb", "g_cmp_sigma_lsb", "jitter_ns",
                      "alpha_trip", "quiet_td_minus_ideal_ns"):
                key = f"ct_{lv}_{m}"
                if key in d:
                    print(f"cmp_{k}_{lv}_{m} = {d[key]:.6g}")
        if k == "sch":
            continue
        for lv, name in LEVELS:
            s, s0 = d.get(f"ct_{lv}_sigma_lsb"), base.get(f"ct_{lv}_sigma_lsb")
            c, c0 = d.get(f"ct_{lv}_g_cmp_sigma_lsb"), base.get(f"ct_{lv}_g_cmp_sigma_lsb")
            t, t0 = d.get(f"ct_{lv}_quiet_td_minus_ideal_ns"), base.get(f"ct_{lv}_quiet_td_minus_ideal_ns")
            if None in (s, s0, c, c0, t, t0):
                continue
            print(f"REPORT: {lab} vs schematic, {name}: sigma {s0:.4f} -> {s:.4f} LSB "
                  f"({(s / s0 - 1) * 100:+.1f} %), comparator alone {c0:.4f} -> {c:.4f} LSB, "
                  f"noiseless decision {t - t0:+.2f} ns, of the {SHARE} LSB share {s / SHARE * 100:.0f} %")

    # -- total sigma per level, with the 95 % interval
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    x = np.arange(len(LEVELS))
    wd = 0.8 / len(have)
    for i, (k, lab, d) in enumerate(have):
        v = [d.get(f"ct_{lv}_sigma_lsb", np.nan) for lv, _ in LEVELS]
        e = [d.get(f"ct_{lv}_sigma_ci95_lsb", 0.0) for lv, _ in LEVELS]
        ax.bar(x + (i - (len(have) - 1) / 2) * wd, v, wd, yerr=e, color=COLOR[k], edgecolor=SURF,
               linewidth=1.5, label=lab, zorder=3, error_kw=dict(ecolor=INK, lw=1, capsize=3))
    ax.set_xticks(x, [n for _, n in LEVELS])
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("conversion noise sigma (LSB)")
    ax.set_title("Cell transient noise, typical (bars: 95 % interval)")
    ax.legend(loc="upper left", ncols=3, fontsize=9, bbox_to_anchor=(0, -0.12))
    fig.savefig(os.path.join(HERE, "assets", "fig_sigma.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)

    # -- each block alone noisy, per level (small multiples)
    fig, axs = plt.subplots(1, len(LEVELS), figsize=(10, 3.4), sharey=True)
    for ax, (lv, name) in zip(axs, LEVELS):
        xg = np.arange(len(GROUPS))
        for i, (k, lab, d) in enumerate(have):
            v = [d.get(f"ct_{lv}_g_{g}_sigma_lsb", np.nan) for g, _ in GROUPS]
            e = [1.96 * d.get(f"ct_{lv}_g_{g}_sigma_se_lsb", 0.0) for g, _ in GROUPS]
            ax.bar(xg + (i - (len(have) - 1) / 2) * wd, v, wd, yerr=e, color=COLOR[k], edgecolor=SURF,
                   linewidth=1.5, label=lab, zorder=3, error_kw=dict(ecolor=INK, lw=1, capsize=2))
        ax.set_xticks(xg, [n for _, n in GROUPS])
        ax.grid(axis="x", visible=False)
        ax.set_title(f"One block noisy, {name}")
    axs[0].set_ylabel("sigma (LSB)")
    axs[0].legend(loc="upper left", ncols=3, fontsize=9, bbox_to_anchor=(0, -0.12))
    fig.savefig(os.path.join(HERE, "assets", "fig_groups.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)
    print("cmp_figures = 2")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
