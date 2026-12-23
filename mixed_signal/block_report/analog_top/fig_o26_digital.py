"""fig_o26_digital -- slide 26: what the digital part does and which lines cross to the macro.
Drawing: plots.fig_digital, from digital/parallel_wilkinson_controller, digital/asic_digital_top and
chip_integration/src/chip_core.sv (claims.py, slide 26)."""
import json
import os

import ok

K = ok.K
d = json.load(open(os.path.join(ok.DATA, "chip.json")))["digital"]
fig = K.slide("The digital part controls the macro with three lines, gets four back")
p = K.panel(fig, 0.025, 0.975, "", "Who controls what")
ok.plot(fig, ok.plots.fig_digital, p.xl, 0.395, p.xr, 0.775)
ok.cols(fig, p, 0.385, [
    [("Into the macro", ok.B), "The 20 MHz clock, shared by both.", "One level that starts the sampling.",
     "Ramp reset: high holds the ramp at its\nstart level, low lets it run."],
    [("Back from the macro", ok.B), "One line per cell, Q0 to Q3; each falls once\nduring the ramp, when its cell has decided.",
     "The next clock edge stores the counter value.", "Then one 32-bit serial word, lowest bit first.",
     "Test mode: one pad can replace Q0 to Q3."],
    [("Not driven today", ok.OPEN), "Ramp select (internal or external ramp): a pad\nwired to a macro pin with no circuit behind it.\nThe internal ramp is always used.",
     "Same for the two monitor selects and the\nstand-alone comparator enable."],
], size=11.5, gap=0.007, widths=[0.30, 0.35, 0.35])
ok.strip(fig, p, "The digital part times no switch: the sequencer inside the macro makes the 12 switch signals.",
         h=0.055, size=13)
K.footnote(fig, "The digital part: %.0f × %.0f µm, %d flip-flops, layout checks clean, setup margin %.2f ns, hold margin %.3f ns, "
           "about %.2f mW (estimate)." % (d["w"], d["h"], d["flops"], d["setup"], d["hold"], d["mw"]))
ok.save(fig, 26, "digital")
