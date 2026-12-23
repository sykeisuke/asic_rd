"""fig_g11_effect -- slide 11: what the register changes in the real test of the chip.
"Today's chip" = chip_integration/src/chip_core.sv (test_mode / ext_compare pads,
q on pads, 10 clocks from acq to the ramp, fixed). "With the register" = the digital bits that are
simulated. Last column = the fault table of mixed_signal/config_register/TEST_SETS.md section 3:
circuits that do not exist. Reasoning, not simulation."""
import style

style.set_block(__file__)
import gk  # noqa: E402,F401
import slide_kit as K  # noqa: E402

fig = K.slide("How it changes the test of the real chip")
p = K.panel(fig, 0.025, 0.975, "", "Symptom on the bench, and what we can do about it")

B = {"weight": "bold"}
G = {"color": K.GD, "weight": "bold"}
M = {"color": K.MUTED}
K.table(fig, p.xl, p.xr, p.yc + 0.005, [
    [("No frame at all", B), "No way to tell clock, controller\nand serial port apart",
     ("Read the ID; ask for the fixed frame;\nclock ÷ 16 and controller state on a pad", G), ("–", M)],
    [("All four codes 255", B), "test_mode pad: the logic works.\nNothing more",
     ("Same check, plus the comparator outputs\nread with the clock stopped", G), ("ramp, bias, references\non the monitor pad", M)],
    [("One cell wrong", B), "The pad replaces all four\ncells or none",
     ("The pad replaces that one cell;\nthree cells keep measuring", G), ("that cell's node\nvoltages (replica cell)", M)],
    [("All codes shifted", B), "Ramp-release delay fixed\nat 10 clocks, the minimum",
     ("Sweep the delay up to 63 clocks", G), ("ramp start level on\nthe monitor pad", M)],
    [("Fails at a 3.6 V supply", B), "Ramp end fixed at 255",
     ("Lower the ramp end", G), ("the ramp on the\nmonitor pad", M)],
], cols=[(0.0, "left"), (0.19, "left"), (0.45, "left"), (0.79, "left")], dy=0.100, size=12,
    header=["Symptom", "The chip now", "With the register (digital bits)", "Still needs an analog test circuit"])
K.takeaway(fig, p.xl, p.y0 + 0.025, p.xr, p.y0 + 0.105,
           "The register tells a digital fault from an analog one and adjusts the timings. "
           "It does not show an analog voltage.", size=13.5)
K.footnote(fig, "Middle columns: what the pads and the simulated register bits allow. Right column: circuits that are "
           "planned in the test-access list and not designed.")
K.save(fig, "config_register_slide11_effect")
