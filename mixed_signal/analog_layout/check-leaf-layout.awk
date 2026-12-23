# Acceptance for the leaf layouts of the analog macro that have no bench of
# their own (`make atop-sw-layout`, `atop-dig-layout`, `bias-gen-s-layout`):
#
#   awk -v cell=atop_sw -f check-leaf-layout.awk atop_sw/build/layout-signoff.txt
#
# Gates, from the lines the block's own run_layout.sh writes: KLayout
# gf180mcu.drc clean (density apart), KLayout LVS match, every device on the
# nets the reference names (where the block reports it), and every negative
# control of the block rejected. Reported, not judged: the die-level density
# rules and the size.

/^[A-Za-z_0-9]+ = / { v[$1] = substr($0, index($0, "= ") + 2); order[++n] = $1 }

function need(name, want, label) {
    if (!(name in v)) { printf "FAIL: %s: %s not reported\n", label, name; bad = 1 }
    else if (v[name] != want) {
        printf "FAIL: %s: %s = %s (want %s)\n", label, name, v[name], want; bad = 1
    } else printf "PASS: %s: %s = %s\n", label, name, v[name]
}

END {
    if (cell == "") { print "FAIL: no cell given (-v cell=...)"; exit 1 }
    need(cell "_drc_violations", "0", "KLayout gf180mcu.drc, density apart")
    need(cell "_lvs", "match", "KLayout LVS against " v[cell "_lvs_netlist"])
    if ((cell "_names_unmatched") in v) {
        need(cell "_names_unmatched", "0", "devices on nets the reference does not name")
        need(cell "_names_short", "0", "reference devices not found on their nets")
    }
    if ((cell "_layout_devices_total") in v)
        need(cell "_layout_devices_total", v[cell "_reference_devices_total"], "devices, layout = reference (combined)")
    if ((cell "_cell_count_mismatches") in v)
        need(cell "_cell_count_mismatches", "0", "standard cells, layout = schematic")
    if ((cell "_ports_not_in_layout") in v)
        need(cell "_ports_not_in_layout", "none", "reference ports labelled in the layout")
    controls = 0
    for (i = 1; i <= n; i++) {
        k = order[i]
        if (k ~ ("^" cell "_ctl.*_lvs$")) {
            controls++
            need(k, "mismatch", "negative control rejected")
        }
    }
    if (controls == 0) { print "FAIL: no negative control reported"; bad = 1 }
    if (cell == "atop_sw") {
        need("atop_sw_single_cut_via_connections", "0", "Via1..Via4 connections with one cut")
        need("atop_sw_single_cut_gate_connections", "0", "gate poly heads with one contact")
        need("atop_sw_single_cut_unlisted", "0", "single-cut connections without a listed reason")
        need("atop_sw_pin_diff_vs_prev", "0", "pins moved against the single-cut layout")
        need("atop_sw_size_diff_vs_prev", "0", "outline changed against the single-cut layout")
    }
    if (cell == "bias_gen_s") {
        need("bias_gen_s_single_cut_connections", "0", "contact and Via1..Via4 connections with one cut")
        need("bias_gen_s_cuts_gate_contact_min", "2", "fewest contacts on a gate poly head")
        need("bias_gen_s_pin_changes", "0", "outline, pins against the single-cut layout")
        need("bias_gen_s_centroid_worst_um", "0.0000", "worst centroid error of a matched device")
    }
    if (cell == "atop_dig") {
        need("atop_dig_single_cut_wrapper", "0", "wrapper connections with one cut")
        need("atop_dig_single_cut_router", "0", "router vias with one cut")
        need("atop_dig_antenna_violations", "0", "PDK antenna rules (ANT.*) of this run's DRC report, " v["atop_dig_antenna_rules_run"] " rules")
        need("atop_dig_grp_router_shapes_removed_um2", "0.0000", "router shapes moved or removed by the second-cut pass")
        need("atop_dig_group_wiring_xor_um2", "0.0000", "groups 1..3 against group 0")
        need("atop_dig_pin_diff_vs_prev", "0", "outline, pins, DNWELL against the single-cut layout")
    }
    printf "REPORT: %s %s x %s um; die-level density rules not met by the cell alone: %s (%s)\n",
        cell, v[cell "_width_um"] v[cell "_size_um"], v[cell "_height_um"],
        v[cell "_density_violations"], v[cell "_density_rules"]
    exit bad
}
