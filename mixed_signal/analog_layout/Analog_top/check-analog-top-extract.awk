# Gates of the analog macro's parasitic extraction (build/extract.txt, written
# by extract.py). One PASS / FAIL line per gate; exit 1 on any FAIL.
#
#   awk -f check-analog-top-extract.awk build/extract.txt
#
# The Magic-vs-kpex ratios, the macro-vs-blocks differences and the Magic
# extresist findings are REPORT: lines of the run; they are not judged here.

/^[a-z0-9_]+ = / { v[$1] = $3 }

function has(k) { return (k in v) }
function gate(ok, text) {
    if (ok) { printf "PASS: %s\n", text } else { printf "FAIL: %s\n", text; bad++ }
}
function census(model,   a, b) {
    a = v["pex_census_" model "_ref"]; b = v["pex_census_" model "_layout"]
    gate(has("pex_census_" model "_ref") && a > 0 && (a - b <= 0.001 * a) && (b - a <= 0.001 * a),
         "census " model ": layout " b " = reference " a)
}

END {
    gate(v["pex_magic_other_devices"] == 0 && has("pex_magic_other_devices"),
         "Magic extracted no device of an unknown kind (" v["pex_magic_other_devices"] ")")
    census("nfet_03v3"); census("pfet_03v3")
    census("ppolyf_u"); census("ppolyf_u_3k"); census("cap_mim_2f0ff")
    gate(v["pex_census_models_differing"] == 0 && has("pex_census_models_differing"),
         "device census by model equal, MOS W / resistor L / MIM area and MIM count (" v["pex_census_models_differing"] " models differ)")
    gate(v["pex_pairing"] == "match" && v["pex_pairing_nets_unpaired"] == 0 && v["pex_pairing_devices_unpaired"] == 0,
         "every extracted device and net pairs with the LVS reference (" v["pex_pairing"] ", " v["pex_pairing_devices_unpaired"] " devices, " v["pex_pairing_nets_unpaired"] " nets unpaired)")
    gate(v["pex_pairing_ambiguous_nets"] == 0 && v["pex_pairing_labels_on_other_net"] == 0 && has("pex_pairing_ambiguous_nets"),
         "pairing unambiguous, every label on the reference net of its name (" v["pex_pairing_ambiguous_nets"] " ambiguous, " v["pex_pairing_labels_on_other_net"] " labels elsewhere)")
    gate(v["pex_device_nets_without_name"] == 0 && v["pex_name_collisions"] == 0 && has("pex_name_collisions"),
         "every device net has one name, no two nets share one (" v["pex_device_nets_without_name"] " unnamed, " v["pex_name_collisions"] " collisions)")
    gate(v["pex_ports"] == 12 && v["pex_ports_absent"] == 0 && v["pex_ports_shorted"] == 0,
         "12 ports present, none shorted to another (" v["pex_ports_absent"] " absent, " v["pex_ports_shorted"] " shorted)")
    gate(v["pex_supplies_distinct"] == 4, "avdd, avss, dvdd, dvss are four nets (" v["pex_supplies_distinct"] ")")
    gate(v["pex_floating_nodes"] == v["pex_planned_stubs_found"] && v["pex_planned_stubs_found"] == 7,
         "the only nets without a device are the 7 planned pin stubs (" v["pex_floating_nodes"] " floating nodes)")
    gate(v["pex_spread_bot_pct"] <= 1.0 && has("pex_spread_bot_pct"),
         "bot_k total C of the four cells within 1 % (" v["pex_spread_bot_pct"] " %)")
    gate(v["pex_spread_top_pct"] <= 2.0 && v["pex_spread_dout_pct"] <= 2.0 && v["pex_spread_s0_pct"] <= 2.0 && v["pex_spread_s1_pct"] <= 2.0 && v["pex_spread_s2_pct"] <= 2.0 && has("pex_spread_s2_pct"),
         "top_k, dout_k, s0/s1/s2_k total C of the four cells within 2 % (" v["pex_spread_top_pct"] ", " v["pex_spread_dout_pct"] ", " v["pex_spread_s0_pct"] ", " v["pex_spread_s1_pct"] ", " v["pex_spread_s2_pct"] " %)")
    gate(v["pex_c_vramp_ff"] > 0 && v["pex_c_vref_ff"] > 0 && v["pex_c_vin_ff"] > 0 && v["pex_c_vrlo_ff"] > 0 && v["pex_c_vmid_ff"] > 0 && v["pex_c_bot_0_ff"] > 0 && v["pex_c_dout_3_ff"] > 0,
         "the critical nets carry extracted C (vramp " v["pex_c_vramp_ff"] ", vref " v["pex_c_vref_ff"] ", vin " v["pex_c_vin_ff"] ", bot_0 " v["pex_c_bot_0_ff"] " fF)")
    gate(v["pex_netlist_capacitors"] > 0 && v["pex_netlist_capacitors"] < 20000,
         "netlist size: " v["pex_netlist_device_lines"] " device lines, " v["pex_netlist_capacitors"] " capacitors (< 20000), " v["pex_netlist_bytes"] " bytes")
    d = v["pex_netlist_cap_total_ff"] - v["pex_cap_total_ff"] - v["pex_prune_coupling_lumped_ff"]
    gate(has("pex_prune_coupling_lumped_ff") && d < 0.05 && d > -0.05,
         "pruning keeps every net's total C: " v["pex_prune_coupling_lumped_ff"] " fF of coupling below " v["pex_prune_threshold_af"] " aF moved to avss")
    gate(v["pex_probe_vectors_unmapped"] == 0 && v["pex_documented_nets_absent"] == 0 && has("pex_probe_vectors"),
         "probe table: all " v["pex_probe_vectors"] " bench vectors and every documented net exist (" v["pex_probe_vectors_not_available"] " not available)")
    if (has("pex_bench_probe_rows"))
        gate(v["pex_bench_probe_rows_without_vector"] == 0 && v["pex_gen_tb_analog_top_pex"] == "pass" && v["pex_gen_tb_analog_top_pex_rc"] == "pass",
             "post-layout bench: " v["pex_bench_probe_rows"] " probe rows all filled, its generator gen_tb.py accepts both netlists (" v["pex_gen_tb_analog_top_pex"] ", " v["pex_gen_tb_analog_top_pex_rc"] ")")
    d = v["pex_smoke_ammeter_sum_ua"] - v["pex_smoke_avdd_pin_ua"]
    gate(has("pex_smoke_ammeter_sum_ua") && d < 0.5 && d > -0.5,
         "the eight re-inserted ammeters add up to the avdd pin current (" v["pex_smoke_ammeter_sum_ua"] " vs " v["pex_smoke_avdd_pin_ua"] " uA)")
    gate(v["pex_smoke"] == "pass" && v["pex_smoke_measures_pex"] == v["pex_smoke_measures_expected"],
         "ngspice: the macro bench runs 1 us on the extracted netlist (" v["pex_smoke_measures_pex"] " of " v["pex_smoke_measures_expected"] " measures, " v["pex_smoke_problems_pex"] " problems)")
    gate(v["pex_rc_smoke"] == "pass" && v["pex_rc_smoke_max_dv_mv"] < 5,
         "ngspice: the RC variant runs the same 1 us, node voltages within 5 mV of the C netlist (" v["pex_rc_smoke_max_dv_mv"] " mV)")
    printf "REPORT: kpex cross-check: %s (kpex / Magic over the critical nets %s .. %s)\n", v["pex_kpex"], v["pex_kpex_ratio_min"], v["pex_kpex_ratio_max"]
    printf "REPORT: Magic extresist: %s (%s nets split)\n", v["pex_magic_rc"], v["pex_magic_rc_nets_split"]
    if (bad) { printf "FAIL: analog-top-extract: %d gate(s) failed\n", bad; exit 1 }
    printf "PASS: analog-top-extract: all gates\n"
}
