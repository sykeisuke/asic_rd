# Acceptance for `make comparator-layout` (scripts/run-comparator-layout.sh).
#
# Stage cell: the hand-routed gdsfactory cell comparator_d is drawn with
# every finger of Analog_top's comparator_d on its own nets, passes the
# PDK's KLayout DRC (density apart) and KLayout LVS against the reference
# generated from analog_top.spice, and its nets carry the right names
# (a copy with inp/inn swapped must fail that name check).
#
# Stage macro: the three gdsfactory row macros pass KLayout DRC each;
# LibreLane places and routes them (route DRC 0); the streamed-out GDS,
# flattened, passes the same KLayout DRC, LVS and name check as the cell.
#
# Stage compact: the same gates on comparator_pnrc, the row macros in the
# hand-routed cell's floorplan; its die area is reported against both
# other layouts.
#
# Density is reported, never judged (die-level rules). LibreLane's own
# KLayout DRC count is reported next to the signoff verdict.
#
#   awk -v stage=all|cell|macro -f check-comparator-layout.awk results.txt

/^[a-z_0-9]+ = / { v[$1] = substr($0, index($0, "= ") + 2) }
/^REPORT: / { print }

function has(k) { return (k in v) }
function gate(ok, pass, failmsg) {
    if (ok) print "PASS: " pass
    else { print "FAIL: " failmsg; fail = 1 }
}
function signoff(c, what) {
    if (!has(c "_drc_violations")) { print "FAIL: " what " KLayout DRC did not run"; fail = 1 }
    else gate(v[c "_drc_violations"] + 0 == 0,
              what " KLayout DRC clean (gf180mcu.drc, density apart)",
              what " has " v[c "_drc_violations"] " KLayout DRC violations: " v[c "_drc_rules"])
    if (has(c "_density_violations"))
        print "REPORT: " what " die-density rules not met at cell level: " v[c "_density_violations"] " (" v[c "_density_rules"] ")"
}

END {
    fail = 0
    if (stage == "") stage = "all"
    c = "comparator_d"

    if (stage == "all" || stage == "cell") {
        gate(v[c "_gds_bytes"] + 0 > 0 && v[c "_render_bytes"] + 0 > 0,
             "comparator_d drawn with gdsfactory and rendered: " v[c "_devices"] " fingers, " \
             v[c "_width_um"] " x " v[c "_height_um"] " um (" v[c "_area_um2"] " um^2)",
             "comparator_d wrote no GDS or no render")
        gate(has(c "_finger_mismatches") && v[c "_finger_mismatches"] + 0 == 0,
             "every finger on its device's nets, W and L of analog_top.spice (" \
             v[c "_ref_devices"] " devices, " v[c "_ref_dummies"] " dummies declared)",
             "drawing vs analog_top.spice: " v[c "_finger_detail"])
        gate(v[c "_pins"] + 0 == v[c "_pins_expected"] + 0 && v[c "_pins"] + 0 == 6,
             "comparator_d pins " v[c "_pin_names"],
             "comparator_d has " v[c "_pins"] " of 6 pins")
        signoff(c, "comparator_d")
        gate(v[c "_lvs_match"] + 0 == 1,
             "comparator_d KLayout LVS matches " v[c "_lvs_netlist"],
             "comparator_d KLayout LVS: " v[c "_lvs"])
        gate(has(c "_names_unmatched") && v[c "_names_unmatched"] + 0 == 0 && v[c "_names_short"] + 0 == 0,
             "comparator_d nets by name: " v[c "_names_devices"] " extracted devices on their reference nets",
             "comparator_d name check: " v[c "_names_unmatched"] " unmatched, " v[c "_names_short"] " short")
        gate(v[c "_ctl_swapped_labels"] + 0 == 2 && v[c "_ctl_names_unmatched"] + 0 > 0,
             "control with inp/inn swapped rejected by the name check (" v[c "_ctl_names_unmatched"] \
             " devices off their nets; topological LVS: " v[c "_ctl_lvs"] ")",
             "control with inp/inn swapped was not rejected")
    }

    if (stage == "all" || stage == "opt") {
        o = "comparator_opt"
        cellgates(o)
        if (has(o "_area_um2") && has(c "_area_um2"))
            print "REPORT: area comparator_opt " v[o "_area_um2"] " um^2 vs comparator_d " v[c "_area_um2"] " um^2"
        print "REPORT: comparator_opt via cuts [via1, via2, via3] " v[o "_cuts"] ", S/D contacts per finger at least [N, P] " \
              v[o "_sd_contacts_min"] ", side tap contacts " v[o "_side_tap_contacts"]
        print "REPORT: comparator_opt shared tracks (um) " v[o "_track_um"] "; verticals (um) " v[o "_vertical_um"] \
              "; inn / inp from the pair centre (um) " v[o "_pin_dx"]
    }

    if (stage == "all" || stage == "opt12") {
        o = "comparator_opt12"
        cellgates(o)
        if (has(o "_area_um2") && has("comparator_opt_area_um2"))
            print "REPORT: area comparator_opt12 " v[o "_area_um2"] " um^2 vs comparator_opt (11 devices) " v["comparator_opt_area_um2"] " um^2"
        print "REPORT: comparator_opt12 via cuts [via1, via2, via3] " v[o "_cuts"] ", S/D contacts per finger at least [N, P] " \
              v[o "_sd_contacts_min"] ", side tap contacts " v[o "_side_tap_contacts"] ", levels " v[o "_levels"]
        print "REPORT: comparator_opt12 shared tracks (um) " v[o "_track_um"] "; verticals (um) " v[o "_vertical_um"] \
              "; inp (plate) / inn from the pair centre (um) " v[o "_pin_dx"]
    }

    if (stage == "all" || stage == "sk") {
        o = "comparator_sk"
        cellgates(o)
        if (!has(o "_single_cut_connections")) { print "FAIL: comparator_sk cut census did not run"; fail = 1 }
        else gate(v[o "_single_cut_connections"] + 0 == 0,
                  "comparator_sk cut census: no Via1..Via4 or gate-contact connection on a single cut (" v[o "_single_sd_contact_connections"] " S/D contacts of 0.5 / 0.22 um fingers single, listed)",
                  "comparator_sk has " v[o "_single_cut_connections"] " Via1..Via4 / gate-contact connections on a single cut")
        if (has(o "_area_um2") && has("comparator_opt12_area_um2"))
            print "REPORT: area comparator_sk " v[o "_area_um2"] " um^2 vs comparator_opt12 (12-device cell) " v["comparator_opt12_area_um2"] " um^2"
        print "REPORT: comparator_sk via cuts [via1, via2, via3] " v[o "_cuts"] ", S/D contacts per finger at least [N, P] " \
              v[o "_sd_contacts_min"] ", side tap contacts " v[o "_side_tap_contacts"] ", levels " v[o "_levels"] \
              ", narrow (0.22 um) diffusions " v[o "_narrow_devices"]
        print "REPORT: comparator_sk shared tracks (um) " v[o "_track_um"] "; verticals (um) " v[o "_vertical_um"] \
              "; inp (plate) / inn from the pair centre (um) " v[o "_pin_dx"]
    }

    if (stage == "all" || stage == "macro") {
        n = split("cmp_row_n cmp_row_p1 cmp_row_p2", rows, " ")
        for (i = 1; i <= n; i++) {
            if (has(rows[i] "_size_um"))
                print "REPORT: " rows[i] " " v[rows[i] "_size_um"] " um, " v[rows[i] "_pins"] " pins"
            signoff(rows[i], rows[i])
        }
        routed("pnr")
    }
    if (stage == "all" || stage == "compact") {
        routed("pnrc")
        if (has(c "_area_um2") && has("pnrc_die_area_um2"))
            print "REPORT: area comparator_pnrc " v["pnrc_die_area_um2"] " um^2 vs comparator_d " \
                  v[c "_area_um2"] (has("pnr_die_area_um2") ? " and comparator_pnr " v["pnr_die_area_um2"] : "") " um^2"
    }
    if (stage == "all" || stage == "two") {
        routed("pnr2")
        if (has(c "_area_um2") && has("pnr2_die_area_um2"))
            print "REPORT: area comparator_pnr2 " v["pnr2_die_area_um2"] " um^2 vs comparator_d " \
                  v[c "_area_um2"] (has("pnrc_die_area_um2") ? " and comparator_pnrc " v["pnrc_die_area_um2"] : "") " um^2"
    }
    if (stage == "all" || stage == "one") {
        n = split("cmp_row1_n cmp_row1_p", rows1, " ")
        for (i = 1; i <= n; i++) {
            if (has(rows1[i] "_size_um"))
                print "REPORT: " rows1[i] " " v[rows1[i] "_size_um"] " um, " v[rows1[i] "_pins"] " pins"
            signoff(rows1[i], rows1[i])
        }
        gate(has("pnr1_finger_mismatches") && v["pnr1_finger_mismatches"] + 0 == 0,
             "comparator_pnr1: every finger on its device's nets, W and L of analog_top.spice (" \
             v["pnr1_ref_devices"] " devices, " v["pnr1_ref_dummies"] " dummies declared)",
             "comparator_pnr1 drawing vs analog_top.spice: " v["pnr1_finger_detail"])
        routed("pnr1")
        if (has(c "_area_um2") && has("pnr1_die_area_um2"))
            print "REPORT: area comparator_pnr1 " v["pnr1_die_area_um2"] " um^2 vs comparator_d " \
                  v[c "_area_um2"] (has("pnr2_die_area_um2") ? " and comparator_pnr2 " v["pnr2_die_area_um2"] : "") " um^2"
    }
    exit fail
}

#- a generator-routed cell (comparator_opt): the gates of stage `cell`
function cellgates(c) {
    gate(v[c "_gds_bytes"] + 0 > 0 && v[c "_render_bytes"] + 0 > 0,
         c " drawn with gdsfactory and rendered: " v[c "_devices"] " fingers, " \
         v[c "_width_um"] " x " v[c "_height_um"] " um (" v[c "_area_um2"] " um^2)",
         c " wrote no GDS or no render")
    gate(has(c "_finger_mismatches") && v[c "_finger_mismatches"] + 0 == 0,
         c ": every finger on its device's nets, W and L of analog_top.spice (" \
         v[c "_ref_devices"] " devices, " v[c "_ref_dummies"] " dummies declared)",
         c " drawing vs analog_top.spice: " v[c "_finger_detail"])
    gate(v[c "_pins"] + 0 == v[c "_pins_expected"] + 0 && v[c "_pins"] + 0 == 6,
         c " pins " v[c "_pin_names"], c " has " v[c "_pins"] " of 6 pins")
    signoff(c, c)
    gate(v[c "_lvs_match"] + 0 == 1, c " KLayout LVS matches " v[c "_lvs_netlist"],
         c " KLayout LVS: " v[c "_lvs"])
    gate(has(c "_names_unmatched") && v[c "_names_unmatched"] + 0 == 0 && v[c "_names_short"] + 0 == 0,
         c " nets by name: " v[c "_names_devices"] " extracted devices on their reference nets",
         c " name check: " v[c "_names_unmatched"] " unmatched, " v[c "_names_short"] " short")
    gate(v[c "_ctl_swapped_labels"] + 0 == 2 && v[c "_ctl_names_unmatched"] + 0 > 0,
         "control of " c " with inp/inn swapped rejected by the name check (" v[c "_ctl_names_unmatched"] \
         " devices off their nets; topological LVS: " v[c "_ctl_lvs"] ")",
         "control of " c " with inp/inn swapped was not rejected")
}

#- LibreLane run of one floorplan variant (build_pnr.py): flow, route DRC,
#- then the cell's signoff gates on the flattened routed GDS
function routed(x,    p) {
    p = "comparator_" x
    gate(v[x "_librelane_exit"] == "0", p ": LibreLane flow finished (die " v[x "_die_um"] " um, " \
         v[x "_die_area_um2"] " um^2)",
         p ": LibreLane exited " v[x "_librelane_exit"])
    gate(v[x "_gds_found"] + 0 == 1, p ": LibreLane streamed out the routed GDS",
         p ": no routed GDS from LibreLane")
    gate(has(x "_route_drc_errors") && v[x "_route_drc_errors"] + 0 == 0,
         p ": LibreLane detailed routing DRC 0 (wirelength " v[x "_wirelength_um"] " um)",
         p ": LibreLane route DRC: " v[x "_route_drc_errors"])
    if (has(x "_librelane_klayout_drc"))
        print "REPORT: " p ": LibreLane's own KLayout DRC step: " v[x "_librelane_klayout_drc"] " violations"
    print "REPORT: " p ": top port labels streamed " v[x "_top_labels_streamed"] ", added from DEF " v[x "_top_labels_added"]
    signoff(p, p " (routed)")
    gate(v[p "_lvs_match"] + 0 == 1,
         p " (routed) KLayout LVS matches " v[p "_lvs_netlist"],
         p " KLayout LVS: " v[p "_lvs"])
    gate(has(p "_names_unmatched") && v[p "_names_unmatched"] + 0 == 0 && v[p "_names_short"] + 0 == 0,
         p " nets by name: " v[p "_names_devices"] " extracted devices on their reference nets",
         p " name check: " v[p "_names_unmatched"] " unmatched, " v[p "_names_short"] " short")
}
