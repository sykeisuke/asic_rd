"""fig_g15_left -- slide 15: what is done and what is left to put the register in this chip.
Done: data/record.json (the run of 2026-12-21). Not done: mixed_signal/config_register/
VERIFICATION.md "Not covered" and README.md section 7; chip facts from data/record.json."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402

R, C = gk.R, gk.CHIP
fig = K.slide("To put it in this chip: done, and what is left")
p1 = K.panel(fig, 0.025, 0.590, 1, "Step by step")
p2 = K.panel(fig, 0.605, 0.975, 2, "Decisions")
K.arrow(fig, 0.5975)

D = {"weight": "bold", "color": K.GD}
N = {"weight": "bold", "color": K.RED}
K.table(fig, p1.xl, p1.xr, p1.yc, [
    ["Register with the earlier digital block, in RTL", ("simulated, %d of %d" % (R["n_pass"], R["n_checks"]), D)],
    ["Mapped to the 3.3 V cell library", ("%d cells, %d flip-flops" % (R["synth_cells"], R["synth_flops"]), D)],
    ["Moved to the present digital block (ports, capture)", ("not done", N)],
    ["Chip glue: the new top, 8 pads, pull-downs", ("not done", N)],
    ["Timing with the register clock as its own clock", ("not done", N)],
    ["Digital macro, place and route\n(without the register: %d flip-flops, %.1f %% full)"
     % (C["flops_today"], C["util_today_pct"]), ("not run", N)],
    ["Chip rebuilt and checked with the new macro", ("not run", N)],
    ["Specification revision and decision record\n(pad map and interface change)", ("not written", N)],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.0655, size=12)
K.bottom_takeaway(fig, p1, "The idea is tested in simulation. Porting and everything physical is still to do.", h=0.085, size=13)

gk.steps(fig, p2, [
    ("1", "Which bits go in: the digital ones only,\nor also the select lines to the four\nstub pins of the macro"),
    ("2", "Which 8 of the %d unused pads" % C["pads_idle"]),
    ("3", "Analog monitor select: 3 register bits,\n2 pins on the macro"),
    ("4", "Monitor taps from inside the macro:\nnone exist, so those inputs are tied low"),
], dy=0.105, size=12, num_w=0.07)
K.bottom_takeaway(fig, p2, "The digital bits need no change\nin the analog macro.", h=0.12, size=13.5)
K.footnote(fig, "The specification's clean-GDS date was 2026-12-16. Whether the register goes into this tape-out "
           "is a schedule decision, not a result of these slides.")
K.save(fig, "config_register_slide15_left")
