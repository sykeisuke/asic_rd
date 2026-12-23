#!/usr/bin/env python3
"""Bundle verified ramp_simple layout, dual-extractor PEX, Pre/PEX, PVT, adc4, Co-PEX,
and ablation data into mixed_signal/block_report/ramp_simple/data/.

Never touches existing data/, SLIDES.md, or fig/ramp_simple_01..06.*.
"""

import csv
import json
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
MS = os.path.dirname(os.path.dirname(HERE))
LAY = os.path.join(MS, "analog_layout", "ramp_simple")
OUT = os.path.join(HERE, "data")


def parse_kv(path: str) -> dict:
    out = {}
    for ln in open(path):
        m = re.match(r"^([a-z_0-9]+)\s*=\s*(.+)$", ln.strip())
        if m:
            k, v = m.group(1), m.group(2).strip()
            try:
                out[k] = float(v)
            except ValueError:
                out[k] = v
    return out


def parse_pvt_csv(path: str) -> list[dict]:
    rows = []
    for r in csv.DictReader(open(path)):
        # cell format: pvt_<corner>_<temp>c_<vdd>v_<mim>
        parts = r["cell"].split("_")
        corner = parts[1]
        temp = float(parts[2].rstrip("c"))
        vdd = float(parts[3].rstrip("v").replace("p", "."))
        mim = parts[4]
        rows.append(dict(
            cell=r["cell"], corner=corner, temp=temp, vdd=vdd, mim=mim,
            slope_err_pct=float(r["slope_err_pct"]),
            slope_dev_pct=float(r["slope_dev_pct"]),
            inl_end_lsb=float(r["inl_end_lsb"]),
            drop_tr_lsb=float(r["drop_tr_lsb"]),
            start_settle_k=int(float(r["start_settle_k"])),
            vr_255_v=float(r["vr_255_v"]),
            passed=r["pass"],
        ))
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)

    signoff = parse_kv(os.path.join(LAY, "build", "layout-signoff.txt"))
    pex_sum = json.load(open(os.path.join(LAY, "data", "pex_summary.json")))
    sizing = json.load(open(os.path.join(MS, "ramp_simple", "data", "sizing.json")))
    pre_ramp = json.load(open(os.path.join(LAY, "data", "pre", "ramp_results.json")))
    pex_ramp = json.load(open(os.path.join(LAY, "data", "pex", "ramp_results.json")))
    pre_pvt = json.load(open(os.path.join(LAY, "data", "pre", "pvt_summary.json")))
    pex_pvt = json.load(open(os.path.join(LAY, "data", "pex", "pvt_summary.json")))
    pre_adc4 = json.load(open(os.path.join(LAY, "data", "pre", "adc4_summary.json")))
    pex_adc4 = json.load(open(os.path.join(LAY, "data", "pex", "adc4_summary.json")))
    copex_chain = json.load(open(os.path.join(LAY, "data", "copex", "standalone_chain.json")))
    pre_src = json.load(open(os.path.join(LAY, "data", "copex", "pre_src", "src_summary.json")))
    pex_src = json.load(open(os.path.join(LAY, "data", "copex", "pex_src", "src_summary.json")))
    ablation = json.load(open(os.path.join(LAY, "data", "sens", "ablation.json")))
    dummy_leak = json.load(open(os.path.join(LAY, "data", "dummy_leakage.json")))

    # Sanity assertions against signoff & simulation truth
    assert int(signoff["ramp_simple_drc_violations"]) == 0
    assert signoff["ramp_simple_lvs"] == "match"
    assert signoff["ramp_simple_ctl_lvs"] == "mismatch"
    assert int(pex_sum["mims_magic"]) == 73
    assert float(pex_sum["klayout_vs_magic_sd_max_dev"]) == 0.0
    assert pre_adc4["n_fail"] == 0 and pex_adc4["n_fail"] == 0
    assert pre_src["n_fail"] == 0 and pex_src["n_fail"] == 0

    summary = dict(
        layout=dict(
            width_um=float(signoff["ramp_simple_width_um"]),
            height_um=float(signoff["ramp_simple_height_um"]),
            area_um2=float(signoff["ramp_simple_area_um2"]),
            aspect=round(float(signoff["ramp_simple_width_um"]) / float(signoff["ramp_simple_height_um"]), 2),
            mim_units=int(signoff["ramp_simple_mim_units"]),
            fingers_real=int(signoff["ramp_simple_fingers_real"]),
            fingers_dummy=int(signoff["ramp_simple_fingers_dummy"]),
            tap_contacts=int(signoff["ramp_simple_tap_contacts"]),
            mim_x_centroid_err_um=float(signoff["ramp_simple_mim_x_centroid_err_um"]),
            drc_violations=int(signoff["ramp_simple_drc_violations"]),
            density_waived=int(signoff["ramp_simple_density_violations"]),
            lvs=signoff["ramp_simple_lvs"],
            ctl_lvs=signoff["ramp_simple_ctl_lvs"],
            gds_sha256=pex_sum["gds_sha256"],
        ),
        sizing=sizing["predicted"],
        grid=sizing["grid"],
        pex_extraction=pex_sum,
        dummy_leakage=dummy_leak,
        ramp=dict(pre=pre_ramp, pex=pex_ramp),
        pvt=dict(pre=pre_pvt, pex=pex_pvt),
        adc4=dict(pre=pre_adc4, pex=pex_adc4),
        copex=dict(standalone_chain=copex_chain, pre_src=pre_src, pex_src=pex_src),
        ablation=ablation,
    )
    json.dump(summary, open(os.path.join(OUT, "summary_pex.json"), "w"), indent=2)

    # Copy compact CSVs needed by figures
    copies = [
        ("pre/ramp/nom_wave.csv", "wave_pre.csv"),
        ("pex/ramp/nom_wave.csv", "wave_pex.csv"),
        ("copex/pex_chain_magic_typical_wave.csv", "wave_copex.csv"),
        ("pre/ramp/nom_residual.csv", "res_pre.csv"),
        ("pex/ramp/nom_residual.csv", "res_pex.csv"),
        ("copex/pex_chain_magic_typical_residual.csv", "res_copex.csv"),
        ("pre/adc4_levels.csv", "adc4_levels_pre.csv"),
        ("pex/adc4_levels.csv", "adc4_levels_pex.csv"),
        ("pre/adc4_xt.csv", "adc4_xt_pre.csv"),
        ("pex/adc4_xt.csv", "adc4_xt_pex.csv"),
        ("copex/pre_src/src_levels.csv", "src_levels_pre.csv"),
        ("copex/pex_src/src_levels.csv", "src_levels_pex.csv"),
        ("sens/ablation.csv", "ablation.csv"),
        ("pex_caps.csv", "pex_caps.csv"),
    ]
    for src_rel, dst_name in copies:
        shutil.copy2(os.path.join(LAY, "data", src_rel), os.path.join(OUT, dst_name))

    # Write parsed PVT CSVs with corner/temp/vdd/mim columns for pvtmap.py
    for mode in ("pre", "pex"):
        rows = parse_pvt_csv(os.path.join(LAY, "data", mode, "pvt.csv"))
        with open(os.path.join(OUT, f"pvt_{mode}.csv"), "w", newline="") as fo:
            w = csv.DictWriter(fo, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    print(f"extract_pex.py: wrote {OUT}/summary_pex.json + {len(copies) + 2} CSVs (all assertions PASS)")


if __name__ == "__main__":
    main()
