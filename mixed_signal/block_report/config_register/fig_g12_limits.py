"""fig_g12_limits -- slide 12: what the register cannot do on this chip.
Sources: chip_integration/src/chip_core.sv (seven stub pins, 19-pin contract),
mixed_signal/config_register/VERIFICATION.md "Not covered", REGISTER_MAP.md (tiers),
runs/sample-seq/20261115T105738Z (0.20-0.96 ns gaps, docs/VERIFICATION_MATRIX.md)."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402

C = gk.CHIP
fig = K.slide("Limits: what the register cannot do on this chip")
p1 = K.panel(fig, 0.025, 0.330, 1, "Bits with nothing behind them")
p2 = K.panel(fig, 0.345, 0.660, 2, "Limits of the method")
p3 = K.panel(fig, 0.675, 0.975, 3, "Not verified yet")
K.arrow(fig, 0.3375)
K.arrow(fig, 0.6675)

gk.steps(fig, p1, [
    ("1", "External ramp, analog monitor,\nstandalone comparator: the macro's\n%d test pins are metal stubs" % C["macro_stub_pins"]),
    ("2", "Monitor codes 12 to 15 (switch\ncontrols, comparator before the\nlatch): the macro has no such pins"),
    ("3", "Analog monitor select: 3 bits in\nthe register, 2 pins on the macro"),
    ("4", "20 bits for power-down, trim and\nswitch override: no circuit"),
], dy=0.112, size=11.5)
K.bottom_takeaway(fig, p1, "Setting these bits does nothing\non this chip.", h=0.12, size=13.5)

gk.steps(fig, p2, [
    ("1", "It moves digital levels only.\nNo analog voltage becomes visible"),
    ("2", "The 0.20 to 0.96 ns gaps between\nthe sampling switches are too\nshort to see at a pad"),
    ("3", "Write only while the controller is\nidle: a change during a conversion\nspoils it, and nothing enforces this"),
    ("4", "Status bits are not synchronised:\nread them idle or with the clock\nstopped"),
], dy=0.112, size=11.5)
K.bottom_takeaway(fig, p2, "The board has to keep two\nrules: write idle, read idle.", h=0.12, size=13.5)

gk.steps(fig, p3, [
    ("1", "RTL simulation only: no timing\nanalysis, no place and route,\nno gate-level run"),
    ("2", "The bench stands in for the\nanalog macro"),
    ("3", "The pad pull-downs that make\n\"open\" mean \"default\" are not\nin the chip glue"),
    ("4", "Never run with the present digital\nblock: bench and RTL were written\nfor the earlier one"),
], dy=0.112, size=11.5)
K.bottom_takeaway(fig, p3, "Simulated and synthesised,\nnot yet a layout.", h=0.12, size=13.5)
K.footnote(fig, "A dead digital core also stops the register's use for the analog side: "
           "it can replace a comparator, not a counter.")
K.save(fig, "config_register_slide12_limits")
