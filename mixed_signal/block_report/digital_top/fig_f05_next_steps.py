"""fig_f05_next_steps -- the fixes of the digital part and the chip, in order. Files: chip_integration/src/chip_core.sv (pulls),
chip_integration/scripts/check-chip.awk (gates), docs/PROTOTYPE_SPECIFICATION.md 5.3 and Analog_top/tb_params.inc (ramp end)."""
import dk

K = dk.K
fig = K.slide("Next steps for the digital part and the chip, in order")
p = K.panel(fig, 0.025, 0.975, "", "What to change, where, and what proves it")
N, H = {"weight": "bold", "color": K.GD}, dk.B
rows = [
    [("1", N), ("Pull-downs on the test and select pads", H), "chip wiring source\n(pad settings)", "a new chip build", "a few lines"],
    [("2", N), ("Simulate the real controller with the analog\nmacro's decision times", H), "a new test bench\n(does not exist)",
     "the four codes with the chip's\nown timing", "new work"],
    [("3", N), ("Make chip layout-against-circuit a pass / fail;\ncompare clock and acquire arrival at the macro", H), "chip check script;\nchip timing report",
     "the chip build stops on an error", "small"],
    [("4", N), ("Chip wires with their parasitics; pre-check of\nthe foundry service", H), "extraction of the input\nwire and supply strap",
     "macro simulation with them;\npre-check on the chip file", "new work"],
    [("5", N), ("Analog test access: ramp switch, monitor,\nfifth comparator, replica; input protection", H), "analog macro:\nnew circuits",
     "macro simulation, layout and\nchecks, then the chip build", "design decision;\nthe largest item"],
    [("6", N), ("Documents: ramp end 259 → 256; pin list", H), "specification 0.8 draft,\nbench parameters, pin list", "the macro's bench passes\nwith the new end", "small"],
    [("7", N), ("Wait 60 µs after power-up, clock running,\nbefore the first start", H), "board and test\nprocedure", "on the bench", "a note"],
]
K.table(fig, p.xl, p.xr, p.yc + 0.012, rows, cols=[(0.0, "left"), (0.03, "left"), (0.385, "left"), (0.575, "left"), (0.845, "left")],
        dy=0.0705, size=11.5, header=["", "Step", "Where", "Proved by", "Effort"])
K.takeaway(fig, p.xl, p.y0 + 0.022, p.xr, p.y0 + 0.080, "Only step 5 needs new analog circuits; nothing on this list has been applied yet.", size=13)
K.footnote(fig, "259 and 60 µs: design values (specification 0.8 draft, not yet on main).", y=0.066)
K.footnote(fig, "A configuration register that would make waits, ramp end and test sources adjustable is a proposal with its own deck "
           "(config_register); it is not in the chip.", y=0.040)
dk.save(fig, "f05", "next_steps")
