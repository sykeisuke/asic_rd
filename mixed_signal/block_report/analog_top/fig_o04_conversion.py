"""fig_o04_conversion -- slide 4: one real conversion (cell 1, macro schematic, typical conditions).
Waveforms: data/wave_sch.npz (extract.py); numbers data/cases.json."""
import ok

K = ok.K
c = ok.C["sch"]
fig = K.slide("A real conversion: 0.96 V is sampled and comes out as code 79")
p = K.panel(fig, 0.025, 0.975, "", "Cell 1 of the macro schematic, simulated at typical conditions")
ok.plot(fig, ok.plots.fig_one_conversion, p.xl, 0.345, p.xr, 0.79)
ok.cols(fig, p, 0.335, [
    [("a  Sampling", ok.B), "The three switches act in order within\nabout 1.5 ns: reference, input, ramp.",
     "The input-side plate drops to the ramp's start\nlevel; the floating plate drops with it."],
    [("b  Ramp", ok.B), "The ramp rises by 0.136 V per µs.", "The floating plate follows it up\nto the reference."],
    [("c  Decision", ok.B), "The comparator falls %.1f ns before the\nplate reaches the reference." % (-c["cmp_delay_ns"][1]),
     "The latch passes it on at the next\nfalling clock edge: the counter reads 79."],
], size=11.5, gap=0.008)
ok.strip(fig, p, "Ideal code for this input: 80. The comparator switches about 2 mV early, the same for every "
         "input: part of the pedestal.", h=0.062, size=13)
K.footnote(fig, "Pedestal: a constant error, the same for every input value, measured once per cell and subtracted.")
ok.save(fig, 4, "conversion")
