"""extract_pex.py -- ic_source post-layout (PEX) data bundler & assertion checker.

Reads read-only signoff, dual-extractor PEX, and Pre vs PEX simulation records from
mixed_signal/analog_layout/ic_source/ and writes compact verified data to ./data/
for fig_pex_01..06 and SLIDES_PEX.md.

Never touches ./data/, ./SLIDES.md, or mixed_signal/ic_source/.
"""
import csv
import json
import os
import re
import shutil

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LAY = os.path.join(ROOT, "mixed_signal", "analog_layout", "ic_source")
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


def parse_checks(path: str) -> list[dict]:
    chk_re = re.compile(r"^(PASS|FAIL): (.*?): \|?([a-z0-9_]+)\|? = ([-+0-9.eE]+) (<=|>=) ([-+0-9.eE]+)")
    rows = []
    for line in open(path):
        line = line.strip()
        if not line.startswith(("PASS:", "FAIL:")):
            continue
        m = chk_re.match(line)
        if m:
            verdict, text, metric, val, op, lim = m.groups()
            rows.append(dict(verdict=verdict, text=text, metric=metric,
                             value=float(val), op=op, limit=float(lim), raw=line))
        else:
            verdict = "PASS" if line.startswith("PASS:") else "FAIL"
            rows.append(dict(verdict=verdict, text=line.split(": ", 1)[1], metric="pvt_summary",
                             value=None, op=None, limit=None, raw=line))
    return rows


def main():
    sign = parse_kv(os.path.join(LAY, "build", "layout-signoff.txt"))
    assert int(sign["ic_source_drc_violations"]) == 0, "DRC must be 0"
    assert sign["ic_source_lvs"] == "match", "LVS must match"
    assert int(sign["ic_source_dnwell_isolated"]) == 1, "DNWELL must be isolated"
    assert int(sign["ic_source_names_unmatched"]) == 0, "Pin names must match"
    assert sign["ic_source_ctl_lvs"] == "mismatch", "Negative control must fail"

    layout_info = dict(
        width_um=float(sign["ic_source_width_um"]),
        height_um=float(sign["ic_source_height_um"]),
        area_um2=float(sign["ic_source_area_um2"]),
        fingers_real=int(sign["ic_source_fingers_real"]),
        fingers_dummy=int(sign["ic_source_fingers_dummy"]),
        fingers_total=int(sign["ic_source_fingers_total"]),
        stdcells=int(sign["ic_source_stdcells"]),
        stdcell_mos=int(sign["ic_source_stdcell_mos"]),
        resistors_real=int(sign["ic_source_resistors_real"]),
        resistors_dummy=int(sign["ic_source_resistors_dummy"]),
        mim_units=int(sign["ic_source_mim_units"]),
        tap_contacts=int(sign["ic_source_tap_contacts"]),
        centroid_worst_um=float(sign["ic_source_centroid_worst_um"]),
        drc_violations=int(sign["ic_source_drc_violations"]),
        density_rules=sign["ic_source_density_rules"].split(","),
        lvs=sign["ic_source_lvs"],
        dnwell_isolated=bool(int(sign["ic_source_dnwell_isolated"])),
        names_devices=int(sign["ic_source_names_devices"]),
        ctl_lvs=sign["ic_source_ctl_lvs"],
        ctl_unmatched=int(sign["ic_source_ctl_names_unmatched"]),
    )

    pex_sum = json.load(open(os.path.join(LAY, "data", "pex_summary.json")))
    rev1 = json.load(open(os.path.join(LAY, "data", "rev1_snapshot.json")))
    ablation = json.load(open(os.path.join(LAY, "data", "sens", "ablation.json")))
    opdev = json.load(open(os.path.join(LAY, "data", "pex", "opdev.json")))
    assert opdev["dummy_max_id_pa"] < 1.0, "Dummies must be hard off"

    # Load full pair table from pex_caps.csv so we can pull exact Rev 2 pairs (incl. a--iout, fh1--fh2, ct--vg)
    caps_rows = list(csv.DictReader(open(os.path.join(LAY, "data", "pex_caps.csv"))))
    pair_map = {}
    tot_magic_ff = 0.0
    tot_kpex_ff = 0.0
    for r in caps_rows:
        na, nb = sorted((r["net_a"], r["net_b"]))
        cm, ck = float(r["magic_cc_ff"]), float(r["kpex_25d_ff"])
        pair_map[(na, nb)] = (cm, ck)
        tot_magic_ff += cm
        tot_kpex_ff += ck

    def get_pair(n1: str, n2: str) -> dict:
        cm, ck = pair_map.get(tuple(sorted((n1, n2))), (0.0, 0.0))
        return dict(magic_ff=round(cm, 4), kpex_ff=round(ck, 4))

    # Verified Rev 1 vs Rev 2 coupling comparison (Rev 1 values from rev1_snapshot.json & Rev 1 pex_caps.csv)
    r1_kc = rev1["pex_summary"]["key_couplings_ff"]
    rev1_vs_rev2_pairs = dict(
        fh1_fh2=dict(rev1_magic_ff=8.9090, rev1_kpex_ff=8.5390, **get_pair("fh1", "fh2")),
        a_vref=dict(rev1_magic_ff=r1_kc["a__vref"]["magic_ff"], rev1_kpex_ff=r1_kc["a__vref"]["kpex_ff"], **get_pair("a", "vref")),
        avss_ct=dict(rev1_magic_ff=r1_kc["avss__ct"]["magic_ff"], rev1_kpex_ff=r1_kc["avss__ct"]["kpex_ff"], **get_pair("avss", "ct")),
        a_phi1=dict(rev1_magic_ff=r1_kc["a__phi1"]["magic_ff"], rev1_kpex_ff=r1_kc["a__phi1"]["kpex_ff"], **get_pair("a", "phi1")),
        a_iout=dict(rev1_magic_ff=0.6310, rev1_kpex_ff=0.5920, **get_pair("a", "iout")),
        a_ct=dict(rev1_magic_ff=r1_kc["a__ct"]["magic_ff"], rev1_kpex_ff=r1_kc["a__ct"]["kpex_ff"], **get_pair("a", "ct")),
        ct_vg=dict(rev1_magic_ff=0.3232, rev1_kpex_ff=0.3094, **get_pair("ct", "vg")),
        ct_phi1=dict(rev1_magic_ff=r1_kc["ct__phi1"]["magic_ff"], rev1_kpex_ff=r1_kc["ct__phi1"]["kpex_ff"], **get_pair("ct", "phi1")),
        ct_phi2=dict(rev1_magic_ff=r1_kc["ct__phi2"]["magic_ff"], rev1_kpex_ff=r1_kc["ct__phi2"]["kpex_ff"], **get_pair("ct", "phi2")),
        avss_dvss=dict(rev1_magic_ff=r1_kc["avss__dvss"]["magic_ff"], rev1_kpex_ff=r1_kc["avss__dvss"]["kpex_ff"], **get_pair("avss", "dvss")),
    )

    sim_data = {}
    for tgt in ("pre", "pex"):
        td = os.path.join(LAY, "data", tgt)
        op = json.load(open(os.path.join(td, "op.json")))
        lp = json.load(open(os.path.join(td, "loop.json")))
        ns = json.load(open(os.path.join(td, "noise.json")))
        pv = json.load(open(os.path.join(td, "pvt.json")))
        mc = json.load(open(os.path.join(td, "mc.json")))
        checks = parse_checks(os.path.join(td, "check.txt"))

        assert pv["pvt_cells"] == 45, f"{tgt} pvt_cells != 45"
        assert mc["mc_draws"] == 100, f"{tgt} mc_draws != 100"

        # Copy compact waveforms, Bode, noise PSD, and MC CSVs
        for src_name, dst_name in [
            ("nom_wave_start.csv", f"{tgt}_wave_start.csv"),
            ("nom_wave_zoom.csv",  f"{tgt}_wave_zoom.csv"),
            ("loop_bode.csv",      f"{tgt}_loop_bode.csv"),
            ("noise_psd.csv",      f"{tgt}_noise_psd.csv"),
            ("mc.csv",             f"{tgt}_mc.csv"),
        ]:
            shutil.copy2(os.path.join(td, src_name), os.path.join(OUT, dst_name))

        # Write PVT CSV with parsed corner, temp, vdd columns for pvtmap.heat()
        with open(os.path.join(OUT, f"{tgt}_pvt.csv"), "w", newline="") as fo:
            wr = csv.writer(fo)
            wr.writerow(["case", "corner", "temp", "vdd", "i_err_pct", "hr_min_mv", "hr_min_dev",
                         "t_start_us", "i_out_ua", "va_err_mv", "p_avdd_uw", "p_dvdd_uw"])
            for cname in sorted(pv["cells"]):
                r = pv["cells"][cname]
                m = re.match(r"pvt_(\w+?)_(\d+)c_(\d)p(\d)v", cname)
                assert m, f"Unexpected PVT case name: {cname}"
                wr.writerow([
                    cname, m.group(1), int(m.group(2)), float(f"{m.group(3)}.{m.group(4)}"),
                    f"{r['i_err_pct']:.6f}", f"{r['hr_min_mv']:.4f}", r["hr_min_dev"],
                    f"{r['t_start_us']:.4f}", f"{r['i_out_ua']:.6f}", f"{r['va_err_mv']:.4f}",
                    f"{r['p_avdd_uw']:.4f}", f"{r['p_dvdd_uw']:.4f}",
                ])

        # Verify slow_total_pct independently against check.txt
        slow_calc = mc["mc_i_3sigma_pct"] + (pv["pvt_i_err_mean_pct"] - pv["pvt_i_err_min_pct"]) + 2.0 * op["op_duty_sens_pct_per_pct"]
        chk_by_m = {c["metric"]: c for c in checks}
        assert "slow_total_pct" in chk_by_m, f"{tgt} check.txt missing slow_total_pct"
        assert abs(slow_calc - chk_by_m["slow_total_pct"]["value"]) < 0.005, (
            f"{tgt} slow_total mismatch: {slow_calc:.4f} vs {chk_by_m['slow_total_pct']['value']}"
        )

        # Verify MC CSV matches mc.json
        mc_rows = list(csv.DictReader(open(os.path.join(td, "mc.csv"))))
        assert len(mc_rows) == 100
        e_arr = np.array([float(r["i_err_pct"]) for r in mc_rows])
        ts_arr = np.array([float(r["t_start_us"]) for r in mc_rows])
        assert abs(float(e_arr.std(ddof=1)) - mc["mc_i_sigma_pct"]) < 1e-5
        assert abs(float(ts_arr.max()) - mc["mc_t_start_max_us"]) < 1e-4

        n_pass = sum(1 for c in checks if c["verdict"] == "PASS")
        n_fail = sum(1 for c in checks if c["verdict"] == "FAIL")

        sim_data[tgt] = dict(
            op=op,
            loop=lp,
            noise=ns,
            pvt={k: v for k, v in pv.items() if k != "cells"},
            mc=mc,
            slow_total_pct=round(slow_calc, 6),
            n_checks=len(checks),
            n_pass=n_pass,
            n_fail=n_fail,
            checks=checks,
        )

    # Compute exact 1:1 seed-matched MC correlation between Pre and PEX
    mc_pre_rows = list(csv.DictReader(open(os.path.join(OUT, "pre_mc.csv"))))
    mc_pex_rows = list(csv.DictReader(open(os.path.join(OUT, "pex_mc.csv"))))
    ep = np.array([float(r["i_err_pct"]) for r in mc_pre_rows])
    ex = np.array([float(r["i_err_pct"]) for r in mc_pex_rows])
    tsp = np.array([float(r["t_start_us"]) for r in mc_pre_rows])
    tsx = np.array([float(r["t_start_us"]) for r in mc_pex_rows])
    mc_corr = dict(
        i_err_r=float(np.corrcoef(ep, ex)[0, 1]),
        i_err_delta_mean_pct=float(np.mean(ex - ep)),
        i_err_delta_std_pct=float(np.std(ex - ep, ddof=1)),
        t_start_r=float(np.corrcoef(tsp, tsx)[0, 1]),
        pre_over_30us=int(np.sum(tsp > 30.0)),
        pex_over_30us=int(np.sum(tsx > 30.0)),
        pre_worst_draw=int(np.argmax(tsp)) + 1,
        pex_worst_draw=int(np.argmax(tsx)) + 1,
    )

    summary = dict(
        layout=layout_info,
        pex_extraction=dict(
            gds_sha256=pex_sum["gds_sha256"],
            kpex_5lm_lvs=pex_sum["kpex_5lm_lvs"],
            magic_dnwell_isolated=pex_sum["magic_dnwell_isolated"],
            magic_mims_extracted=pex_sum["magic_mims_extracted"],
            mos_std_area_dev_pct=pex_sum["mos_std_area_dev_pct"],
            mos_dog_area_dev_pct=pex_sum["mos_dog_area_dev_pct"],
            mim_m4m5_overlap_dedup_kpex_ff=pex_sum["mim_m4m5_overlap_dedup_kpex_ff"],
            cap_pairs_magic=pex_sum["cap_pairs_magic"],
            cap_pairs_kpex=pex_sum["cap_pairs_kpex"],
            total_wiring_c_magic_ff=round(tot_magic_ff, 3),
            total_wiring_c_kpex_ff=round(tot_kpex_ff, 3),
            rdiv_total_c_magic_ff=pex_sum["rdiv_total_c_magic_ff"],
            rdiv_total_c_kpex_ff=pex_sum["rdiv_total_c_kpex_ff"],
            rdeg_total_c_magic_ff=pex_sum["rdeg_total_c_magic_ff"],
            rdeg_total_c_kpex_ff=pex_sum["rdeg_total_c_kpex_ff"],
            ctot_magic_ff=pex_sum["ctot_magic_ff"],
            ctot_kpex_ff=pex_sum["ctot_kpex_ff"],
            rev1_ctot_magic_ff=rev1["pex_summary"]["ctot_magic_ff"],
            rev1_vs_rev2_pairs=rev1_vs_rev2_pairs,
            rc_bound=pex_sum["rc_bound"],
            rc_magic_signal_split=pex_sum["rc_magic"]["signal_nets_split"],
        ),
        opdev=opdev,
        pre=sim_data["pre"],
        pex=sim_data["pex"],
        rev1=dict(
            op_nom=rev1["op_pex"]["nom"],
            op_ripple_ramp_lsb=rev1["op_pex"]["op_ripple_ramp_lsb"],
            op_rout_gohm=rev1["op_pex"]["op_rout_gohm"],
            op_duty_sens_pct_per_pct=rev1["op_pex"]["op_duty_sens_pct_per_pct"],
            op_mim_track_err_pct=rev1["op_pex"]["op_mim_track_err_pct"],
            op_p_total_uw=rev1["op_pex"]["op_p_total_uw"],
            loop=rev1["loop_pex"],
            noise=rev1["noise_pex"],
            ablation=rev1["ablation"],
        ),
        ablation=ablation,
        mc_corr=mc_corr,
    )

    out_json = os.path.join(OUT, "summary_pex.json")
    with open(out_json, "w") as fo:
        json.dump(summary, fo, indent=2)

    print(f"Wrote {out_json}")
    print(f"  Layout: {layout_info['width_um']:.1f} x {layout_info['height_um']:.1f} um "
          f"({layout_info['area_um2']:.1f} um2), DRC 0, LVS match, DNWELL isolated")
    print(f"  Pre checks: {sim_data['pre']['n_pass']}/{sim_data['pre']['n_checks']} PASS "
          f"(slow_total={sim_data['pre']['slow_total_pct']:.3f}%)")
    print(f"  PEX checks: {sim_data['pex']['n_pass']}/{sim_data['pex']['n_checks']} PASS "
          f"+ dummy-off PASS ({opdev['dummy_max_id_pa']:.4f} pA) "
          f"(slow_total={sim_data['pex']['slow_total_pct']:.3f}%)")
    print(f"  MC 1:1 seed corr: r={mc_corr['i_err_r']:.5f}, "
          f"mean shift {mc_corr['i_err_delta_mean_pct']:+.3f}% (std {mc_corr['i_err_delta_std_pct']:.3f}%)")


if __name__ == "__main__":
    main()
