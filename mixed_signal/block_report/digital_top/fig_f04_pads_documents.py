"""fig_f04_pads_documents -- pads, protection, documents that lag, dates. Pulls and pad map: chip_integration/src/chip_core.sv
(input_pd = 0; bidir_pd = 0 on bidir[26:23]) and chip_top.sv (analog[3] = asig_5p0). Pin list: mixed_signal/Analog_top/PIN_LIST.md
2 and 6. Ramp end: parallel_wilkinson_controller.v (reset on the edge that reads 255) against Analog_top/tb_params.inc
(TOVR = 3 counts) and the specification 5.3 (0.8 draft, not on main). Dates: docs/PROTOTYPE_SPECIFICATION.md header and 12."""
import dk

K = dk.K
fig = K.slide("Pads, protection and documents: what is still open")
p = K.panel(fig, 0.025, 0.975, "", "Each item checked against the source files")
H = dk.B
REAL, OPEN = {"weight": "bold", "color": K.RED}, {"weight": "bold", "color": dk.AMBER}
rows = [
    [("Test pads without a\npull-down", H),
     "Test mode, external compare, start, shift enable and the 4 select pads have both pulls off.\nAn open test-mode pad that reads high replaces all four decisions by one pad.",
     ("to fix", REAL), "switch pull-downs on in the chip\nwiring, or tie the pads on the board"],
    [("Protection of the analog\ninput pad", H),
     "The pad has its main protection diodes only; a straight wire goes to the input switches.\nThe planned second stage (series resistor and small diodes) is not designed.",
     ("open", OPEN), "add it, or record why it is\nnot needed"],
    [("Foundry service's\npre-check", H),
     "Passed earlier on the pad ring with a stand-in macro. Not run on this chip.",
     ("open", OPEN), "run it on the finished chip file"],
    [("Where the ramp ends", H),
     "The controller resets the ramp 256 periods after its release. The analog test\nbench uses 259, the design value (specification 0.8 draft, not yet on main).\nThe chip is on the safe side: its ramp ends lower.",
     ("documents", OPEN), "write 256 in the 0.8 draft\nand in the bench"],
    [("Pin list of the analog\nmacro", H),
     "Still counts six analog pads and an external ramp start level. The chip has four analog\npads, and the start level is made on chip.",
     ("documents", OPEN), "update it; the chip wiring is\nthe reference"],
    [("Dates", H),
     "Slot purchase deadline 2026-12-09 and clean-layout date 2026-12-16 have both passed.\nThe repository records no purchase.",
     ("to decide", REAL), "a schedule decision for the owner"],
]
K.table(fig, p.xl, p.xr, p.yc + 0.012, rows, cols=[(0.0, "left"), (0.175, "left"), (0.700, "left"), (0.780, "left")],
        dy=0.080, size=11.3, header=["Item", "What the files say", "State", "What to do"])
K.takeaway(fig, p.xl, p.y0 + 0.022, p.xr, p.y0 + 0.080, "One wiring change; the rest are decisions, documents and one check to run.", size=13)
K.footnote(fig, "The specification asks for the second protection stage at pads that reach a transistor gate; the analog input reaches switch "
           "terminals, so whether the rule applies is open.")
dk.save(fig, "f04", "pads_documents")
