"""fig_f03_chip_checks -- chip-level checks that are reported only, or not made. Chip numbers: data/chip.json.
Gates and reports: chip_integration/scripts/check-chip.awk (Netgen LVS, setup, hold are reported). Timing of the macro
pins: chip_integration/librelane/chip_top.sdc (q0..q3 as inputs launched on the falling edge). Acquire setup:
mixed_signal/Analog_top/PIN_LIST.md 3.1."""
import dk

K = dk.K

C = dk.chip()

fig = K.slide("Chip level: checks that are reported only, or not made")
p1 = K.panel(fig, 0.025, 0.335, 1, "Layout against circuit")
p2 = K.panel(fig, 0.350, 0.660, 2, "Timing at the macro's pins")
p3 = K.panel(fig, 0.675, 0.975, 3, "Chip wires and supplies")
K.arrow(fig, 0.3425)
K.arrow(fig, 0.6675)


def block(p, items, y=None):
    y = p.yc + 0.012 if y is None else y
    for head, body, col in items:
        K.section(fig, p.xl, y, head)
        y = dk.para(fig, p.xl, y - 0.026, body, size=11, color=col) - 0.010
    return y


block(p1, [
    ("the requirement", "The drawn chip must contain exactly the\ndesigned circuit, down to every transistor.", K.INK),
    ("today", "The chip-level comparison treats the\ndigital part and the analog macro as\nclosed boxes. It checks pads, glue logic\nand the boxes' pins: %d errors. The result\nis printed, but it is not one of the %d\nconditions the chip build must pass." % (C["lvs_errors"], C["gates_total"]), K.INK),
    ("effect", "Harmless while each macro passes its own\ncomparison. A broken chip-level\nresult would not stop the build.", dk.AMBER),
    ("what to do", "Make the result a pass / fail condition of\nthe chip build (its check script), then\nre-run the chip build.", K.INK),
])
K.bottom_takeaway(fig, p1, "Passes, but nothing enforces it.", h=0.065, size=13)

# panel 2: small drawing + text
ax = dk.canvas(fig, p2.xl, 0.640, p2.xr, 0.775, w=100, h=40)
W = "white"
dk.blk(ax, 0, 14, 14, 12, "clock\npad", fc=W, size=9)
dk.blk(ax, 26, 4, 30, 32, "digital part:\nclock buffer,\nacquire flip-flop", fc=W, size=9)
dk.blk(ax, 74, 4, 26, 32, "analog macro:\nsequencer's\nfirst flip-flop", fc=W, size=9)
dk.arr(ax, (14, 20), (26, 20))
dk.arr(ax, (56, 28), (74, 28))
dk.arr(ax, (56, 12), (74, 12), color=K.PAIR, lw=1.6)
dk.lab(ax, 65, 31.5, "clock", size=9.5, weight="bold")
dk.lab(ax, 65, 8, "acquire", size=9.5, color=K.PAIR, weight="bold")
block(p2, [
    ("the requirement", "Acquire must change after one clock edge\nat the macro and be steady about 0.3 ns\nbefore the next.", K.INK),
    ("today", "Chip timing: worst margins %+.2f ns (setup)\nand %+.3f ns (hold). The four decisions are\nin it; clock, acquire and ramp reset at the\nmacro's own pins are not." % (C["setup_ws_ns"], C["hold_ws_ns"]), K.INK),
    ("effect (reasoned)", "Likely fine: there are 50 ns. A late clock\nwould move all samples one period earlier.", dk.AMBER),
    ("what to do", "Report both arrival times at the macro and\ncompare them. Also open: the %d load,\n%d slew and %d fan-out reports, all at pads."
     % (C["max_cap"], C["max_slew"], C["max_fanout"]), K.INK),
], y=0.628)
K.bottom_takeaway(fig, p2, "Not checked; likely fine.", h=0.065, size=13)

block(p3, [
    ("the requirement", "After layout, the critical analog paths are\nsimulated again with the wires' resistance\nand capacitance.", K.INK),
    ("today", "Not simulated: the wire from the input\npad to the macro, and the analog supply\nstrap. No decoupling capacitors are\ndesigned. The foundry service's automatic\npre-check has not been run on this chip.", K.RED),
    ("effect", "Not analysed.", dk.AMBER),
    ("what to do", "Extract the two wires, repeat the macro's\nsimulation with them; run the pre-check\non the finished chip file.", K.INK),
])
K.bottom_takeaway(fig, p3, "Open work, not a known fault.", h=0.065, size=13)
K.footnote(fig, "The chip build passes %d of its %d conditions (design rules, routing, connections, antenna, density), "
           "with the drawn analog macro placed and wired." % (C["gates_pass"], C["gates_total"]))
dk.save(fig, "f03", "chip_checks")
