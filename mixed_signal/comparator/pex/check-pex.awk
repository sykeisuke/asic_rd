# Acceptance for comparator-pex (pex/run.sh): the extracted comparator_d of
# the comparator_sk layout (skewed-inverter comparator + XREFP, plate on inp)
# against the pre-layout comparator_d of analog_top.spice, same benches.
#
# Gates:
#   extraction  kpex's LVS matches; every finger merged onto its device
#               (W exact, finger count = nf); no net outside the ports and
#               the labelled internal nets
#   RC bound    wiring R bound from geometry (PDK sheet / via R [P], a path
#               of twice the layout's half-perimeter, 20 vias, one poly
#               finger [A]) x the largest signal-net C <= 0.125 ns (1 % of
#               the delay budget) [A]. Magic's RC split is reported.
#   benches     DC trip found, AC and noise ran, four transients each with
#               exactly one dout fall and no rise, at every DUT x corner
#               (tt / ss / ff at 3.25 uA, tti at 1.931 uA)
#   delay       from the static trip <= 12.5 ns [U] at tt with the macro's
#               3.25 uA (the convention of the 10-device PEX record). At the
#               comparator block's own 1.931 uA (tti) and at ss / ff it is
#               reported: pre-layout already misses 12.5 ns at 1.931 uA
#               (ADR 0032, proposed, a user decision)
#   noise       at the pins, own band (outa noise / DC gain to outa) < 1.2 mV [C]
#   offset      code offset spread over the four levels <= 0.1 LSB [C]
#               (signal independence, ADR 0015)
# Reported: every PEX - pre difference, the capacitances across a gain
# stage, the delay sensitivity (sim.py sensitivity()).

/^[a-z_0-9.]+ = / { v[$1] = substr($0, index($0, "= ") + 2) }

function gate(ok, pass, failmsg) {
    if (ok) print "PASS: " pass
    else { print "FAIL: " failmsg; fail = 1 }
}

END {
    fail = 0
    n = split("sk", L, " ")
    for (i = 1; i <= n; i++) {
        p = "pex_" L[i]
        gate(v[p "_kpex_lvs"] == "match" && v[p "_nf_mismatches"] == "0" \
             && v[p "_w_max_rel_dev"] + 0 < 1e-9 && v[p "_stray_nets"] == "none",
             L[i] " extraction: kpex LVS match, " v[p "_fingers"] " fingers onto " v[p "_devices"] \
             " devices + " v[p "_dummy_groups"] " dummy groups, " v[p "_caps"] " capacitors",
             L[i] " extraction: lvs " v[p "_kpex_lvs"] ", nf mismatches " v[p "_nf_mismatches"] \
             ", W dev " v[p "_w_max_rel_dev"] ", stray " v[p "_stray_nets"])
        gate((p "_rc_tau_bound_ps") in v && v[p "_rc_tau_bound_ps"] + 0 <= 125,
             L[i] " RC bound " v[p "_rc_tau_bound_ps"] " ps (R <= " v[p "_rc_r_bound_ohm"] \
             " ohm x C of " v[p "_rc_tau_bound_net"] ") <= 125 ps",
             L[i] " RC bound " v[p "_rc_tau_bound_ps"] " ps on " v[p "_rc_tau_bound_net"])
        print "REPORT: " L[i] " Magic RC: " v[p "_rc_resistors"] " resistors, signal nets split " \
              v[p "_rc_signal_nets_split"] "; supply wiring (sum of segments) vdd " v[p "_rc_r_vdd_ohm"] \
              " ohm, vss " v[p "_rc_r_vss_ohm"] " ohm (not simulated)"
        print "REPORT: " L[i] " extracted C: inp (plate) " v[p "_c_inp_ff"] " fF (to inn " v[p "_c_inp_inn_ff"] \
              ", to outa " v[p "_c_inp_outa_ff"] ", to left " v[p "_c_inp_to_left_ff"] "), outa " v[p "_c_outa_ff"] \
              ", outb " v[p "_c_outb_ff"] ", outc " v[p "_c_outc_ff"] ", dout " v[p "_c_dout_ff"] ", tail " v[p "_c_tail_ff"] " fF"
        print "REPORT: " L[i] " C across a gain stage: outa-outb " v[p "_c_outa_to_outb_ff"] ", outa-left " \
              v[p "_c_outa_to_left_ff"] ", outb-outc " v[p "_c_outb_to_outc_ff"] ", outc-dout " v[p "_c_outc_to_dout_ff"] \
              " fF; outa by kind: sidewall " v[p "_k_outa_sidewall_ff"] ", fringe " v[p "_k_outa_fringe_ff"] \
              ", overlap " v[p "_k_outa_overlap_ff"] " fF"
    }

    nd = split("pre sk", D, " ")
    nc = split("tt ss ff tti", C, " ")
    for (i = 1; i <= nd; i++) for (j = 1; j <= nc; j++) {
        p = "pex_" D[i] "_" C[j]
        ok = v[p "_dc_ok"] == "1" && v[p "_ac_ok"] == "1" && v[p "_tran_ok"] == "4" \
             && v[p "_single_fall"] == "4"
        gate(ok, D[i] " " C[j] ": trip, AC/noise and 4 transients with one dout fall each",
             D[i] " " C[j] ": dc " v[p "_dc_ok"] " ac " v[p "_ac_ok"] " tran " v[p "_tran_ok"] \
             " single falls " v[p "_single_fall"])
        if (!ok) continue
        gate(v[p "_noise_in_uv"] + 0 < 1200,
             D[i] " " C[j] ": noise at the pins " sprintf("%.0f", v[p "_noise_in_uv"]) " uV < 1.2 mV",
             D[i] " " C[j] ": noise at the pins " v[p "_noise_in_uv"] " uV")
        gate(v[p "_code_off_spread_lsb"] + 0 <= 0.1,
             D[i] " " C[j] ": code offset spread over 4 levels " sprintf("%.4f", v[p "_code_off_spread_lsb"]) " LSB <= 0.1",
             D[i] " " C[j] ": code offset spread " v[p "_code_off_spread_lsb"] " LSB")
        if (C[j] == "tt")
            gate(v[p "_delay_max_ns"] + 0 <= 12.5,
                 D[i] " tt (3.25 uA): delay from the static trip " sprintf("%.2f", v[p "_delay_max_ns"]) " ns <= 12.5 ns",
                 D[i] " tt (3.25 uA): delay from the static trip " sprintf("%.2f", v[p "_delay_max_ns"]) " ns > 12.5 ns")
        else if (C[j] == "tti")
            print "REPORT: " D[i] " tt at 1.931 uA (the comparator block's gate bias): delay from the static trip " \
                  sprintf("%.2f", v[p "_delay_max_ns"]) " ns against 12.5 ns (not gated here; ADR 0032 open)"
        else
            print "REPORT: " D[i] " " C[j] ": delay from the static trip " sprintf("%.2f", v[p "_delay_max_ns"]) \
                  " ns at the constant 3.25 uA bias (not gated, ADR 0015)"
    }
    for (i = 2; i <= nd; i++) for (j = 1; j <= nc; j++) {
        p = "pex_" D[i] "_" C[j]; q = "pex_pre_" C[j]
        printf "REPORT: %s - pre %s: delay %.2f -> %.2f ns (%+.2f), alpha %+.3f, code offset %+.3f LSB, kick %+.2f mV, OTA -3 dB %.1f -> %.1f MHz, noise %+.0f uV, fall %.2f -> %.2f ns\n",
            D[i], C[j], v[q "_delay_max_ns"], v[p "_delay_max_ns"], v[p "_delay_max_ns"] - v[q "_delay_max_ns"],
            v[p "_alpha"] - v[q "_alpha"], v[p "_code_off_mean_lsb"] - v[q "_code_off_mean_lsb"],
            v[p "_kick_mv"] - v[q "_kick_mv"], v[q "_f3db_khz"] / 1000, v[p "_f3db_khz"] / 1000,
            v[p "_noise_in_uv"] - v[q "_noise_in_uv"], v[q "_fall_max_ns"], v[p "_fall_max_ns"]
    }
    #- what the typical delay of the layout is made of (sim.py sensitivity; reported)
    for (i = 1; i <= n; i++) {
        s = "pex_sens_" L[i]
        if (v[s "_ok"] != "1") continue
        printf "REPORT: %s delay %.2f ns at 128.5 LSB changes by: no wiring C at all %+.2f, pre-layout junction areas %+.2f, no dummies %+.2f ns; without the wiring C of outa %+.2f, outb %+.2f, outc %+.2f, dout %+.2f, left %+.2f, tail %+.2f, inp %+.2f, inn %+.2f, ibias %+.2f ns\n",
            L[i], v[s "_base_delay_ns"], v[s "_nowire_delta_ns"], v[s "_prejunction_delta_ns"], v[s "_nodummies_delta_ns"],
            v[s "_no_outa_delta_ns"], v[s "_no_outb_delta_ns"], v[s "_no_outc_delta_ns"], v[s "_no_dout_delta_ns"],
            v[s "_no_left_delta_ns"], v[s "_no_tail_delta_ns"], v[s "_no_inp_delta_ns"], v[s "_no_inn_delta_ns"],
            v[s "_no_ibias_delta_ns"]
        line = ""
        for (k in v) if (index(k, s "_pair_") == 1) {
            pr = substr(k, length(s "_pair_") + 1); sub(/_delta_ns$/, "", pr); sub(/_/, "-", pr)
            line = line sprintf(", %s %+.2f", pr, v[k])
        }
        if (line != "") print "REPORT: " L[i] " delay change without one capacitor pair (ns)" substr(line, 2)
    }
    nf = 0
    nfig = split("fig_delay fig_cell fig_transient fig_dc fig_ac fig_noise fig_caps layout_sk", F, " ")
    for (k in F) if (v["pex_fig_" F[k]] + 0 > 0) nf++
    gate(nf == nfig, nfig " figures in pex/assets/", nf " of " nfig " figures written")
    exit fail
}
