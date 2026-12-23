"""fig03_blocks -- one figure per block: old PDK f6eeac7d vs new 792ef670.

(a) typical / paired records: (new - old) / max(|old|, |new|) for every result metric both
    metrics.json carry (run times excluded; data/pair_metrics.csv, pairs in data/pairs.csv).
(b), (c) per PVT cell / MC draw, where the block's data files hold them, old (open grey circle)
    over new (blue dot) (data/percell_series.csv): old = the old tree's data file written by the
    old-PDK run named in data/percell_compare.csv, new = the new tree's, written by the new run.
Output: fig/<block>_pdk.png
"""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from pc_common import rows, short_run, tf  # noqa: E402
from style import BLUE, FS_S, FS_T, GREEN, GREY, INK, RED, save_fig  # noqa: E402

PAIRS = rows("pairs.csv")
PM = rows("pair_metrics.csv")
SER = rows("percell_series.csv")
PC = rows("percell_compare.csv")

BLOCKS = {  # block: (targets, pair label filter, text when no per-cell data)
    "comparator": (["comparator", "comparator-schematic"], None,
                   "PVT / MC not re-run under the old PDK:\nMOS-only netlist, MOS corner models\n"
                   "byte-identical between the commits"),
    "latch": (["latch"], None, "PVT not re-run under the old PDK:\nstandard cell (MOS only),\n"
                               "MOS corner models byte-identical"),
    "sample_seq": (["sample-seq"], None, "PHASES=schematic typ check: 39 of 39\ncheck lines equal, "
                                         "no metrics recorded.\nPVT not re-run: standard cells (MOS only)"),
    "bias_gen": (["bias-gen"], "pair 2", None),
    "midrail_ref": (["midrail-ref"], None, None),
    "vrlo_ref": (["vrlo-ref"], None, None),
    "ramp_simple": (["ramp-simple"], None, None),
    "ic_source": (["ic-source"], None, None),
    "analog_top": (["analog-top"], "func", "no PVT phase existed for analog-top\non 2026-11-05 "
                                           "(typical only, both PDKs)"),
    "cell_trannoise": (["cell-trannoise"], None, "typical only (one cell, VACASK);\nnew FAIL is the "
                                                 "schematic step (par=1), not a number"),
}

# the design each pair simulated: the code of 2026-11-04 (both trees); "current" = the latest record
DESIGN = {
    "comparator": "design of 2026-11-05: the 10-device comparator (now comparator_bkp/comparator_10dev), "
                  "not the current 11-device comparator (ADR 0033)",
    "latch": "design of 2026-11-05: one dfxtn_2, the same latch as the current record",
    "sample_seq": "design of 2026-11-05: the ADR 0027 flop pipeline (now sample_seq_bkp/sample_seq_v1), "
                  "not the current ADR 0031 sequencer",
    "bias_gen": "design of 2026-11-05 = the current bias_gen (latest record 20261222T015024Z, comparator benches since changed)",
    "midrail_ref": "design of 2026-11-05: midref before its tap MIM grew to 5 × 5 µm (latest record 20261217T013936Z)",
    "vrlo_ref": "design of 2026-11-05 = the current vrlo_ref (latest record 20261118T211050Z: every line equal)",
    "ramp_simple": "design of 2026-11-05 = the current ramp_simple (latest record 20261118T211331Z: every line equal)",
    "ic_source": "design of 2026-11-05 = the current ic_source (its latest record is the new run below)",
    "analog_top": "design of 2026-11-05: macro v7 (ADR 0027 sequencer, 10-device comparator, codes "
                  "17/81/160/239), not the current v9",
    "cell_trannoise": "design of 2026-11-05: one v7 cell (10-device comparator), not the current v9 cell",
}


QFILE = {  # per-cell quantity -> the data file it is read from (extract.py, percell_series)
    "comparator current icmp0": "verify_op.csv",
    "comparator delay at 4.5 LSB on the generator": "verify_cmp.csv",
    "S2 kick: return to 1/2 LSB": "verify_kick.json",
    "MC VDD/2 error (typical)": "mc_typ.csv",
    "vrlo - 7/55 AVDD": "verify_tran.json",
    "loop phase margin": "verify_loop.json",
    "slope deviation": "pvt.csv",
    "ramp INL (end point)": "pvt.csv",
    "current error vs C V f": "pvt.csv",
    "worst headroom": "pvt.csv",
    "MC current error (typical)": "mc.csv",
}


def pick_pairs(targets, filt):
    out = []
    for r in PAIRS:
        if r["target"] in targets and (filt is None or r["pair"].startswith(filt)):
            out.append(r)
    if "ic-source" in targets:   # prefer the full-phase pair when it exists
        full = [r for r in out if r["pair"].startswith("full")]
        out = full or out
    return out


for blk, (targets, filt, nopvt) in BLOCKS.items():
    prs = pick_pairs(targets, filt)
    keys = {(r["target"], r["pair"]) for r in prs}
    mets = [m for m in PM if (m["target"], m["pair"]) in keys and m["cls"] == "result"]
    vals = []
    for m in mets:
        o, n = tf(m["old"]), tf(m["new"])
        if o is None or n is None:
            vals.append(0.0 if m["old"] == m["new"] else np.nan)
        else:
            d = max(abs(o), abs(n))
            vals.append(0.0 if d == 0 else (n - o) / d)
    vals = np.array(vals, dtype=float)
    ser = [s for s in SER if s["block"] == blk]
    qtys = list(dict.fromkeys(s["quantity"] for s in ser))[:2]
    npan = 1 + max(len(qtys), 1)
    fig, axs = plt.subplots(1, npan, figsize=(5.2 * npan, 4.4),
                            gridspec_kw=dict(width_ratios=[1] * npan, wspace=0.38))
    a = axs[0]
    if len(vals):
        a.plot(np.arange(len(vals)), np.clip(vals, -0.01, 0.01), "o", ms=3.5, color=BLUE, alpha=0.8)
    a.axhline(0, color=GREY, lw=0.8)
    a.set_ylim(-0.012, 0.012)
    a.set_yticks([-0.01, 0, 0.01])
    a.set_yticklabels(["−1 %", "0", "+1 %"])
    a.set_xlabel("metric # (both records)", fontsize=FS_S)
    a.set_ylabel("(new − old) / |x|", fontsize=FS_S)
    a.tick_params(labelsize=FS_T)
    nd = int(np.sum(vals != 0)) if len(vals) else 0
    mx = np.nanmax(np.abs(vals)) if len(vals) else 0.0
    chk = " / ".join(f"{r['old_checks']}→{r['new_checks']}" for r in prs)
    ver = " / ".join(("PASS" if r["old_pass"] == "True" else "FAIL") + "→" +
                     ("PASS" if r["new_pass"] == "True" else "FAIL") for r in prs)
    a.text(0.0, 1.03, f"{len(vals)} metrics, {nd} differ, max |Δ| {mx:.3g}\nchecks {chk}, {ver}",
           transform=a.transAxes, fontsize=FS_T, va="bottom", color=GREEN if nd == 0 else RED)
    runs = "\n".join("old " + short_run(r["old_run"]).replace("old tree ", "") + "\nnew " +
                     short_run(r["new_run"]) for r in prs)
    a.text(0.0, -0.24, "(a) paired records (old: local copy of the tree on f6eeac7d)\n" + runs,
           transform=a.transAxes,
           fontsize=FS_T - 2, color=GREY, va="top")
    if not qtys:
        b = axs[1]
        b.axis("off")
        b.text(0.05, 0.6, nopvt or "no per-cell data", fontsize=FS_S, va="center", color=INK)
    for i, q in enumerate(qtys):
        b = axs[1 + i]
        ss = [s for s in ser if s["quantity"] == q]
        o = np.array([float(s["old"]) for s in ss])
        n = np.array([float(s["new"]) for s in ss])
        x = np.arange(len(o))
        b.plot(x, o, "o", mfc="none", mec=GREY, ms=7, label="f6eeac7d")
        b.plot(x, n, ".", color=BLUE, ms=5, label="792ef670")
        b.set_xlabel("cell / draw #", fontsize=FS_S)
        b.set_ylabel(f"{q} ({ss[0]['unit']})", fontsize=FS_T)
        b.tick_params(labelsize=FS_T)
        dmax = float(np.max(np.abs(n - o)))
        b.text(0.0, 1.03, f"{len(o)} rows, max |new − old| = {dmax:.3g} {ss[0]['unit']}",
               transform=b.transAxes, fontsize=FS_T, va="bottom", color=GREEN if dmax == 0 else RED)
        if i == 0:
            b.legend(fontsize=FS_T, frameon=False, loc="lower left", bbox_to_anchor=(-0.02, 1.09), ncol=2,
                     handletextpad=0.2, columnspacing=0.8)
        qfile = QFILE.get(q)
        src = [p for p in PC if p["block"] == blk and p["file"] == qfile]
        prod = sorted({(short_run(p["old_producer"]), short_run(p["new_producer"])) for p in src})
        cap = f"({'bc'[i]}) per cell, data/{qfile} of both trees"
        if prod:
            cap += "\n" + "\n".join(f"old {po.replace('old tree ', '')}\nnew {pn}" for po, pn in prod[:1])
        b.text(0.0, -0.24, cap, transform=b.transAxes, fontsize=FS_T - 2, color=GREY, va="top")
    fig.text(axs[0].get_position().x0, 1.10, DESIGN[blk], fontsize=FS_T - 1, color=INK, va="bottom")
    save_fig(fig, f"{blk}_pdk")
