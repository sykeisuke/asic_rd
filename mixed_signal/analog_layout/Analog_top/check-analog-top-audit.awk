# Acceptance for `make analog-top-audit`: what DRC and LVS do not judge on
# the analog macro (cut redundancy, gate contacts, name-only connections,
# floating gates and wells, guard rings).
#
#   awk -f check-analog-top-audit.awk audit_exceptions.csv build/audit.txt
#
# A "bridge" is one cut between two conductor shapes with device terminals
# on both sides: its loss disconnects them (audit.py, section 1b).
# Gates: the audit read the LVS database of this GDS; no single-cut bridge
# on a real device in Via1..Via4 of the top wiring, the block generators and
# the atop_dig wrapper; none on a router via of a critical net
# (audit_critical_nets.csv); no gate head of our own devices with one
# contact; no single contact as the only link of a source / drain of 0.83 um
# or wider; no connection by name only; no floating gate, untied well or
# unlabelled floating metal; the closed guard rings closed in COMP and in
# Metal1 and none lost.
# Exceptions are counted and printed, never dropped; each needs a row with a
# reason in audit_exceptions.csv, and an exception without a row FAILs.

BEGIN { RINGS = 7 }

FNR == NR {
    if (FNR > 1) {
        n = index($0, ",")
        id = substr($0, 1, n - 1)
        why[id] = substr($0, n + 1)
    }
    next
}
/^audit_[a-z_0-9A-Z]+ = / { v[$1] = substr($0, index($0, "= ") + 2) }

function need(name, want, label) {
    if (!(name in v)) { printf "FAIL: %s: %s not reported\n", label, name; bad = 1 }
    else if (v[name] + 0 != want + 0) { printf "FAIL: %s: %s = %s (want %s)\n", label, name, v[name], want; bad = 1 }
    else printf "PASS: %s: %s = %s\n", label, name, v[name]
}

END {
    need("audit_lvsdb_older_than_gds", 0, "LVS database not older than the GDS (" v["audit_lvsdb"] ")")
    need("audit_labelled_gds_older_than_gds", 0, "labelled GDS not older than the GDS")
    need("audit_gate_fingers_named", v["audit_gate_fingers"], "every gate finger has its LVS device name")
    need("audit_nets_conflicting", 0, "metal nets that carry two reference nets")
    need("audit_dig_groups_found", 4, "routed groups recognised in atop_dig (router / wrapper / library split)")
    need("audit_orphan_cuts", 0, "cuts outside any overlap of their two conductors")
    need("audit_top_wiring_single_cut_connections", 0, "top wiring: connections with one cut")
    need("audit_bridges_via_top", 0, "top wiring: single Via1..Via4 that isolate a real device")
    need("audit_bridges_via_block", 0, "block generators: single Via1..Via4 that isolate a real device")
    need("audit_bridges_via_wrapper", 0, "atop_dig wrapper: single Via1..Via4 that isolate a real device")
    need("audit_bridges_via_router_critical", 0, "router: single vias on the critical nets")
    need("audit_analog_gate_heads_one_contact", 0, "gate heads of our own devices with one contact")
    need("audit_bridges_contact_sd_wide", 0, "single contact as the only link of a source / drain of 0.83 um or wider")
    need("audit_reference_nets_split_in_metal", 0, "reference nets joined by something else than metal")
    need("audit_top_labels_split_in_metal", 0, "top labels on more than one metal net")
    need("audit_poly_shapes_without_contact_with_gates", 0, "floating gates")
    need("audit_nwells_without_tap", 0, "n-wells without a tap")
    need("audit_fingers_without_tap_in_their_well", 0, "devices with no tap in their well")
    need("audit_floating_metal_without_pin_label", 0, "floating metal that is not a labelled pin stub")
    need("audit_closed_rings_metal1_not_closed", 0, "closed guard rings whose Metal1 is open")
    if (!("audit_closed_rings" in v) || v["audit_closed_rings"] + 0 < RINGS) {
        printf "FAIL: closed guard rings: audit_closed_rings = %s (want at least %d)\n", v["audit_closed_rings"], RINGS; bad = 1
    } else printf "PASS: closed guard rings (COMP + contacts + Metal1): audit_closed_rings = %s (at least %d)\n", v["audit_closed_rings"], RINGS

    unlisted = 0
    for (k in v) if (k ~ /^audit_exception_/) {
        id = substr(k, 17)
        if (id in why) printf "REPORT: exception %s: %s (%s)\n", id, v[k], why[id]
        else { printf "REPORT: exception %s: %s has no row in audit_exceptions.csv\n", id, v[k]; unlisted++ }
    }
    if (unlisted) { printf "FAIL: exceptions without a written reason: %d\n", unlisted; bad = 1 }
    else printf "PASS: every counted exception has a row with its reason in audit_exceptions.csv\n"

    printf "REPORT: single-cut bridges on real devices by class: top %s, block generators %s, wrapper %s, router %s, library %s\n",
        v["audit_single_cut_bridges_real_devices_class_a"], v["audit_single_cut_bridges_real_devices_class_b"],
        v["audit_single_cut_bridges_real_devices_class_w"], v["audit_single_cut_bridges_real_devices_class_r"],
        v["audit_single_cut_bridges_real_devices_class_c"]
    printf "REPORT: single contacts on a gate or resistor head that are a bridge: %s; library gate heads with one contact: %s\n",
        v["audit_bridges_contact_gate_or_resistor_head"], v["audit_library_gate_heads_one_contact"]
    printf "REPORT: farthest device from its tap: PMOS %s um, NMOS %s um; resistor heads, fewest contacts: %s\n",
        v["audit_max_pmos_to_ntap_um"], v["audit_max_nmos_to_ptap_um"], v["audit_resistor_heads_min_cuts"]
    exit bad
}
