# Acceptance for `make analog-top-layout`: the analog macro is placed, wired
# and signed off with the PDK's KLayout decks.
#
#   awk -f check-analog-top-layout.awk build/layout-signoff.txt
#
# Gates: the 14 block layouts placed and no place holder; the 19 interface
# pins; all 42 nets routed; the four cells' bot / dout / switch-control wires
# of one length; KLayout gf180mcu.drc clean (density apart) and its antenna
# rules clean; the LVS reference is the schematic (every block reference =
# schematic devices + dummies, no device unplaced, no net missing, no
# override); KLayout LVS match with no short, no open, every label on the
# reference net of its name, every pin label on a net; the four negative
# controls rejected; PR boundary readable by Magic.StreamOut.
# Reported, not judged: the die-level density rules, path resistances, sizes
# that differ inside the layout grid, the planned pins.

/^[a-z_0-9]+ = / { v[$1] = substr($0, index($0, "= ") + 2) }
/^REPORT: reference .*: size inside/ { notes = notes "\n  " substr($0, 9) }

function need(name, want, label) {
    if (!(name in v)) { printf "FAIL: %s: %s not reported\n", label, name; bad = 1 }
    else if (v[name] != want && !(v[name] ~ /^[-0-9.]+$/ && want ~ /^[-0-9.]+$/ && v[name] + 0 == want + 0)) {
        printf "FAIL: %s: %s = %s (want %s)\n", label, name, v[name], want; bad = 1
    } else printf "PASS: %s: %s = %s\n", label, name, v[name]
}

END {
    c = "wsa_analog_top"
    need(c "_blocks", 14, "block layouts placed (4 atop_sw, 4 comparator_sk, atop_dig, midref, ramp_simple, ic_source, bias_gen_s, vrlo_ref)")
    need(c "_placeholders", 0, "place holders")
    need(c "_pins", 19, "interface pins (12 connected, 7 planned stubs)")
    need(c "_routed_nets", 42, "nets routed between blocks, rings and pins")
    need(c "_spread_bot_um", 0, "bot wire, spread over the four cells")
    need(c "_spread_dout_um", 0, "dout wire, spread over the four cells")
    need(c "_spread_s_control_um", 0, "s0 / s1 / s2 wires, spread over the four cells")
    need(c "_drc_violations", 0, "KLayout gf180mcu.drc all,-density")
    need(c "_antenna_violations", 0, "KLayout gf180mcu.drc antenna rules")
    need(c "_magic_bbox_fields", 4, "PR boundary readable by Magic.StreamOut")
    need(c "_ref_blocks_different", 0, "block references = schematic devices + dummies (" v[c "_ref_blocks"] " block instances)")
    need(c "_ref_schematic_devices_unplaced", 0, "schematic devices in no block layout")
    need(c "_ref_top_nets_missing", 0, "nets and ports of analog_top in the reference")
    need(c "_ref_overrides", 0, "overrides applied to the reference")
    need(c "_lvs", "match", "KLayout LVS (deep, 5LM, MIM B, 3k, combined)")
    need(c "_lvs_devices_layout", v[c "_lvs_devices_reference"], "devices, layout = reference (combined)")
    need(c "_lvs_shorts", 0, "layout nets with two labels")
    need(c "_lvs_opens", 0, "labels on more than one layout net")
    need(c "_lvs_names_mismatched", 0, "labels on the reference net of their name (" v[c "_lvs_labelled_nets"] " nets)")
    need(c "_lvs_pin_labels_without_net", 0, "pin labels without a net")
    need(c "_ctl_pbias_swap_rejected", 1, "control: pbias0 / pbias1 crossed at the comparators")
    need(c "_ctl_vref_vramp_swap_rejected", 1, "control: vref / vramp crossed at cell 2")
    need(c "_ctl_q_label_swap_rejected", 1, "control: q0 / q1 pin labels swapped")
    need(c "_ctl_avdd_open_rejected", 1, "control: comparator 2 AVDD strap open")
    printf "REPORT: macro %s x %s um; block layouts %s %% of the outline; %s cuts; %s planned pins (labelled stubs, no circuit)\n",
        v[c "_width_um"], v[c "_height_um"], v[c "_block_area_pct"], v[c "_cuts"], v[c "_pins_planned"]
    printf "REPORT: reference: %s schematic devices, %s reference devices of which %s dummies; LVS %s devices after combining\n",
        v[c "_ref_schematic_devices"], v[c "_ref_devices"], v[c "_ref_dummies"], v[c "_lvs_devices_layout"]
    printf "REPORT: block sizes that differ from the schematic inside the layout grid (%s):%s\n",
        v[c "_ref_size_notes"], notes == "" ? " none" : notes
    printf "REPORT: estimated wire resistance, ohm (min max): vref to S2 %s, vref to inn %s, vramp trunk centre to a cell %s\n",
        v[c "_vref_s2_r_ohm_min_max"], v[c "_vref_inn_r_ohm_min_max"], v[c "_vramp_cell_r_ohm_min_max"]
    printf "REPORT: die-level density rules not met by the macro alone: %s\n", v[c "_density_violations"]
    exit bad
}
