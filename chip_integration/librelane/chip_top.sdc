# Timing constraints of the 1x0p5 chip. The shape follows the template's
# librelane/chip_top.sdc; the clocks are the digital top's
# (digital/asic_digital_top/physical/physical.sdc) moved to where they
# enter the core on this chip. One clock: q[3:0] are sampled as data.
current_design $::env(DESIGN_NAME)
set_units -time ns

# Conversion clock, 20 MHz, from the clk pad's core-side output. It also
# drives the analog macro's cnt_clk.
create_clock -name conversion_clk -period $::env(CLOCK_PERIOD) \
    [get_pins {clk_pad/Y}]

# The digital macro forwards the clock to the analog macro (cnt_clk, a
# buffer inside the macro). The analog macro has no timing arcs, so its
# latched outputs q0..q3 are given as inputs launched on the falling edge
# (dfxtn_2, clock to q <= 1.49 ns over PVT, plus 3.5 ns for cnt_clk, the
# macro's wiring and the extraction).
set_input_delay -clock conversion_clk -clock_fall -max 5.0 \
    [get_pins {i_chip_core.u_analog/q0 i_chip_core.u_analog/q1 i_chip_core.u_analog/q2 i_chip_core.u_analog/q3}]
set_input_delay -clock conversion_clk -clock_fall -min 0.0 \
    [get_pins {i_chip_core.u_analog/q0 i_chip_core.u_analog/q1 i_chip_core.u_analog/q2 i_chip_core.u_analog/q3}]

set conv [get_clocks conversion_clk]
set input_delay_value [expr $::env(CLOCK_PERIOD) * $::env(IO_DELAY_CONSTRAINT) / 100]
set output_delay_value [expr $::env(CLOCK_PERIOD) * $::env(IO_DELAY_CONSTRAINT) / 100]
puts "\[INFO] Setting output delay to: $output_delay_value"
puts "\[INFO] Setting input delay to: $input_delay_value"

set_max_fanout $::env(MAX_FANOUT_CONSTRAINT) [current_design]
if { [info exists ::env(MAX_TRANSITION_CONSTRAINT)] } {
    set_max_transition $::env(MAX_TRANSITION_CONSTRAINT) [current_design]
}
if { [info exists ::env(MAX_CAPACITANCE_CONSTRAINT)] } {
    set_max_capacitance $::env(MAX_CAPACITANCE_CONSTRAINT) [current_design]
}

# Reset is asynchronous.
set_false_path -from [get_ports {rst_n_PAD}]

# start, shift_en, test_mode and the board-driven sampling/test controls
# (bidir[26:15]) are conversion-clock inputs. input_PAD[3] is
# ext_compare, asynchronous, into a synchronizer.
set_false_path -from [get_ports {input_PAD[3]}]
set clk_core_input_ports [get_ports {input_PAD[0] input_PAD[1] input_PAD[2] bidir_PAD[15] bidir_PAD[16] bidir_PAD[17] bidir_PAD[18] bidir_PAD[19] bidir_PAD[20] bidir_PAD[21] bidir_PAD[22] bidir_PAD[23] bidir_PAD[24] bidir_PAD[25] bidir_PAD[26]}]
set_input_delay -min 0 -clock $conv $clk_core_input_ports
set_input_delay -max $input_delay_value -clock $conv $clk_core_input_ports

# Outputs, all on bidirectional pads
set clk_core_output_ports [get_ports {bidir_PAD[*]}]
set_output_delay $output_delay_value -clock $conv $clk_core_output_ports

# Output load
set cap_load [expr $::env(OUTPUT_CAP_LOAD) / 1000.0]
puts "\[INFO] Setting load to: $cap_load"
set_load $cap_load [all_outputs]

puts "\[INFO] Setting clock uncertainty to: $::env(CLOCK_UNCERTAINTY_CONSTRAINT)"
set_clock_uncertainty $::env(CLOCK_UNCERTAINTY_CONSTRAINT) [all_clocks]

puts "\[INFO] Setting clock transition to: $::env(CLOCK_TRANSITION_CONSTRAINT)"
set_clock_transition $::env(CLOCK_TRANSITION_CONSTRAINT) [all_clocks]

puts "\[INFO] Setting timing derate to: $::env(TIME_DERATING_CONSTRAINT)%"
set_timing_derate -early [expr 1-[expr $::env(TIME_DERATING_CONSTRAINT) / 100]]
set_timing_derate -late [expr 1+[expr $::env(TIME_DERATING_CONSTRAINT) / 100]]

if { [info exists ::env(OPENLANE_SDC_IDEAL_CLOCKS)] && $::env(OPENLANE_SDC_IDEAL_CLOCKS) } {
    unset_propagated_clock [all_clocks]
} else {
    set_propagated_clock [all_clocks]
}
