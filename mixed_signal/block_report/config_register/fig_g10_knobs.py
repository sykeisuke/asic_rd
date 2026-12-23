"""fig_g10_knobs -- slide 10: test 4, the two timing settings the analog macro cares about.
Waveforms: data/wave.json windows connect_2, connect_20 (acquire to ramp release) and cnt_stop
(CNT_STOP = 100). Analog facts: specification 5.2 / 5.4 (300 ns, >= 10 clocks), the over-voltage
row of docs/VERIFICATION_MATRIX.md (3.335 V at a 3.6 V supply, waived, ADR 0034). The effect of
either setting on the analog macro is not simulated."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402
import wavekit  # noqa: E402

C = gk.CHIP
fig = K.slide("Test 4: two timings the analog macro depends on")
p1 = K.panel(fig, 0.025, 0.495, 1, "Ramp-release delay  (CONNECT_CYCLES)")
p2 = K.panel(fig, 0.510, 0.975, 2, "Ramp end  (CNT_STOP)")

xt = p1.xl + 0.215
K.txt(fig, p1.xl, p1.yc, "After the last cell is\nconnected, the ramp's start\nlevel needs 300 ns to settle:\nat least %d clocks.\n\n"
      "The chip: %d, fixed\n(the minimum).\nRegister: 1 to 63,\ndefault 10." % (C["connect_cycles_needed"], C["connect_cycles_today"]),
      size=12)
ROWS = [("acquire", "acquire", "b", K.INK), ("ramp_reset", "ramp_reset", "b", K.GD)]
K.section(fig, xt, 0.762, "delay = 2")
a1 = K.inset(fig, xt + 0.072, 0.615, p1.xr - 0.005, 0.735)
wavekit.draw(a1, "connect_2", ROWS, z1=1.5, size=10.5, xlabel=False)
K.section(fig, xt, 0.555, "delay = 20")
a2 = K.inset(fig, xt + 0.072, 0.405, p1.xr - 0.005, 0.525)
wavekit.draw(a2, "connect_20", ROWS, z1=1.5, size=10.5)
K.section(fig, p1.xl, 0.325, "on the bench")
K.txt(fig, p1.xl, 0.295, "Set 5, 6, 8, 10, 14, 20, 40 at a fixed input. The codes move while\nthe delay is too short, then stay.",
      size=12)
K.bottom_takeaway(fig, p1, "The 300 ns requirement, measured on silicon.", h=0.085, size=13.5)

xt2 = p2.xl + 0.215
K.txt(fig, p2.xl, p2.yc, "At a 3.6 V supply the\nsampled plate is simulated\nat 3.335 V, above the 3.3 V\ndevice limit (waived).\n\n"
      "A lower ramp end stops\nthe ramp earlier.\nRegister: 0 to 255.", size=12)
aw = K.inset(fig, xt2 + 0.068, 0.405, p2.xr - 0.005, 0.745)
wavekit.draw(aw, "cnt_stop", [
    ("f_cnt_stop", "ramp end", "d", K.BIAS),
    ("ramp_reset", "ramp_reset", "b", K.GD),
    ("conversion_timeout", "timeout", "h", K.RED),
    ("code0", "code 0", "d", K.GD),
    ("code1", "code 1", "d", K.GD),
    ("code2", "code 2", "d", K.RED),
    ("code3", "code 3", "d", K.RED),
], z1=7.0, size=10.5)
K.section(fig, p2.xl, 0.325, "the price")
K.txt(fig, p2.xl, 0.295, "Inputs that would cross after the stop read 255 with a timeout:\nhere cells 2 and 3, with the ramp end at 100 (timeout C = binary 1100).",
      size=12)
K.bottom_takeaway(fig, p2, "A shorter ramp for the high-supply test.", h=0.085, size=13.5)
K.footnote(fig, "RTL simulation, earlier digital block. In the present one the delay includes the four sampling clocks, so 5 is the shortest. "
           "The effect on the analog macro is not simulated.")
K.save(fig, "config_register_slide10_knobs")
