"""extract_pex.py -- midref (midrail_ref) post-layout (PEX) data bundler & assertion checker.

Reads read-only signoff, dual-extractor PEX, and Pre vs PEX simulation records from
mixed_signal/analog_layout/midrail_ref/ and writes compact verified data to ./data/
for fig_pex_01..06 and SLIDES_PEX.md.

Never touches ./data/, ./SLIDES.md, or mixed_signal/midrail_ref/.
"""
import json
import os
import shutil

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LAY = os.path.join(ROOT, "mixed_signal", "analog_layout", "midrail_ref")
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)


def parse_kv(path: str) -> dict[str, str]:
    out = {}
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("#") or " = " not in line:
            continue
        k, v = line.split(" = ", 1)
        out[k.strip()] = v.strip()
    return out


def close(a: float, b: float, tol: float):
    assert abs(a - b) <= tol, (a, b, tol)


def main():
    sign = parse_kv(os.path.join(LAY, "build", "layout-signoff.txt"))
    assert int(sign["midref_drc_violations"]) == 0, "DRC must be 0"
    assert sign["midref_lvs"] == "match", "LVS must match"
    assert int(sign["midref_names_unmatched"]) == 0, "Pin names must match"
    assert int(sign["midref_names_short"]) == 0, "Pin names must have 0 short"
    assert sign["midref_ctl_lvs"] == "mismatch", "Swapped-pin negative control must fail"

    layout_info = dict(
        width_um=float(sign["midref_width_um"]),
        height_um=float(sign["midref_height_um"]),
        area_um2=float(sign["midref_area_um2"]),
        fingers_real=int(sign["midref_fingers_real"]),
        fingers_dummy=int(sign["midref_fingers_dummy"]),
        fingers_total=int(sign["midref_fingers_total"]),
        resistors_real=int(sign["midref_resistors_real"]),
        resistors_dummy=int(sign["midref_resistors_dummy"]),
        tap_contacts=int(sign["midref_tap_contacts"]),
        centroid_worst_um=float(sign["midref_centroid_worst_um"]),
        drc_violations=int(sign["midref_drc_violations"]),
        density_rules=sign["midref_density_rules"].split(","),
        lvs=sign["midref_lvs"],
        names_devices=int(sign["midref_names_devices"]),
        ctl_lvs=sign["midref_ctl_lvs"],
        ctl_unmatched=int(sign["midref_ctl_names_unmatched"]),
        ctl_short=int(sign["midref_ctl_names_short"]),
        xct_legalized_um=sign.get("midref_xct_legalized_um", "n/a"),
    )

    pex_ext = json.load(open(os.path.join(LAY, "data", "pex_summary.json")))
    pre_sum = json.load(open(os.path.join(LAY, "data", "pre", "summary.json")))
    pex_sum = json.load(open(os.path.join(LAY, "data", "pex", "summary.json")))
    ablation = json.load(open(os.path.join(LAY, "data", "sens", "ablation.json")))
    mc_corr = json.load(open(os.path.join(LAY, "data", "sens", "mc_corr.json")))

    assert pre_sum["checks_fail"] == 0, f"Pre had fails: {pre_sum['checks_fail']}"
    assert pex_sum["checks_fail"] == 0, f"PEX had fails: {pex_sum['checks_fail']}"
    assert pex_ext["klayout_vs_magic_sd_max_dev"] == 0.0
    assert pex_ext["stray_nets"] == []
    assert pex_sum["opdev"]["dummy_max_pa"] == 0.0

    # Copy compact CSVs into data/ so figures rebuild standalone
    copies = [
        (os.path.join(LAY, "data", "pex_caps.csv"), "pex_caps.csv"),
        (os.path.join(LAY, "data", "pre", "pvt_op.csv"), "pre_pvt_op.csv"),
        (os.path.join(LAY, "data", "pex", "pvt_op.csv"), "pex_pvt_op.csv"),
        (os.path.join(LAY, "data", "pre", "pvt_kick.csv"), "pre_pvt_kick.csv"),
        (os.path.join(LAY, "data", "pex", "pvt_kick.csv"), "pex_pvt_kick.csv"),
        (os.path.join(LAY, "data", "pre", "wave_kick_c1.csv"), "pre_wave_kick_c1.csv"),
        (os.path.join(LAY, "data", "pre", "wave_kick_c2.csv"), "pre_wave_kick_c2.csv"),
        (os.path.join(LAY, "data", "pex", "wave_kick_c1.csv"), "pex_wave_kick_c1.csv"),
        (os.path.join(LAY, "data", "pex", "wave_kick_c2.csv"), "pex_wave_kick_c2.csv"),
        (os.path.join(LAY, "data", "pre", "noise_psd.csv"), "pre_noise_psd.csv"),
        (os.path.join(LAY, "data", "pex", "noise_psd.csv"), "pex_noise_psd.csv"),
        (os.path.join(LAY, "data", "pre", "mc_typ.csv"), "pre_mc_typ.csv"),
        (os.path.join(LAY, "data", "pex", "mc_typ.csv"), "pex_mc_typ.csv"),
        (os.path.join(LAY, "data", "pre", "mchr_ff.csv"), "pre_mchr_ff.csv"),
        (os.path.join(LAY, "data", "pex", "mchr_ff.csv"), "pex_mchr_ff.csv"),
        (os.path.join(LAY, "data", "pre", "mchr_ss.csv"), "pre_mchr_ss.csv"),
        (os.path.join(LAY, "data", "pex", "mchr_ss.csv"), "pex_mchr_ss.csv"),
    ]
    for src, dst in copies:
        shutil.copy2(src, os.path.join(OUT, dst))

    # Cross-check MC CSVs against summary JSONs
    for tag, summ in (("pre", pre_sum), ("pex", pex_sum)):
        mc = np.loadtxt(os.path.join(OUT, f"{tag}_mc_typ.csv"), delimiter=",", skiprows=1)
        assert mc.shape[0] == 201
        close(float(np.std(mc[1:, 1], ddof=1) * 1e3), summ["mc"]["sigma_mv"], 1e-3)
        close(float(np.mean(mc[1:, 1]) * 1e3), summ["mc"]["mean_mv"], 1e-3)

    bundle = dict(
        layout=layout_info,
        pex_extraction=pex_ext,
        pre=pre_sum,
        pex=pex_sum,
        ablation=ablation,
        mc_corr=mc_corr,
    )
    with open(os.path.join(OUT, "summary_pex.json"), "w") as fo:
        json.dump(bundle, fo, indent=2)
    print(f"extract_pex.py OK: Pre {pre_sum['checks_pass']}/{pre_sum['checks_pass']+pre_sum['checks_fail']}, "
          f"PEX {pex_sum['checks_pass']}/{pex_sum['checks_pass']+pex_sum['checks_fail']}, "
          f"MC r={mc_corr['typ_r']:.6f}, wrote data/summary_pex.json")


if __name__ == "__main__":
    main()
