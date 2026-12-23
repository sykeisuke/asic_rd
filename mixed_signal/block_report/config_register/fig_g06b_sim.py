"""fig_g06b_sim -- after slide 6: the register with the ADC's digital top, simulated.
Waveforms: data/wave.json windows default and cmp_src_walk; checks: data/record.json."""
import json
import os

import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import wavekit  # noqa: E402

R = json.load(open(os.path.join("data", "record.json")))

fig = K.slide("Simulated with the earlier digital block")
p1 = K.panel(fig, 0.025, 0.360, 1, "Default: normal conversion")
p2 = K.panel(fig, 0.375, 0.710, 2, "One comparator replaced")
p3 = K.panel(fig, 0.725, 0.975, 3, "Checks")

# ---- 1: default
aw = K.inset(fig, p1.xl + 0.072, 0.31, p1.xr - 0.004, 0.765)
wavekit.draw(aw, "default", [
    ("cfg_en", "CFG_EN", "b", K.MUTED),
    ("acquire", "acquire", "b", K.INK),
    ("ramp_reset", "ramp_reset", "b", K.INK),
    ("q[0]", "q[0]", "b", K.PAIR),
    ("q[1]", "q[1]", "b", K.PAIR),
    ("q[2]", "q[2]", "b", K.PAIR),
    ("q[3]", "q[3]", "b", K.PAIR),
    ("code0", "code 0", "d", K.GD),
    ("code1", "code 1", "d", K.GD),
    ("code2", "code 2", "d", K.GD),
    ("code3", "code 3", "d", K.GD),
    ("data_ready", "data_ready", "b", K.INK),
], z1=13.0)
K.bottom_takeaway(fig, p1, "Register untouched: codes\n16, 20, 27, 200, as without it.", h=0.12, size=13.5)

# ---- 2: CMP_SRC = 0010
aw = K.inset(fig, p2.xl + 0.086, 0.31, p2.xr - 0.004, 0.765)
wavekit.draw(aw, "cmp_src_walk", [
    ("f_cmp_src", "CMP_SRC", "h", K.BIAS),
    ("ext_compare", "ext_compare", "b", K.RED),
    ("ramp_reset", "ramp_reset", "b", K.INK),
    ("compare_high[0]", "capture 0", "b", K.PAIR),
    ("compare_high[1]", "capture 1", "b", K.RED),
    ("compare_high[2]", "capture 2", "b", K.PAIR),
    ("compare_high[3]", "capture 3", "b", K.PAIR),
    ("code0", "code 0", "d", K.GD),
    ("code1", "code 1", "d", K.RED),
    ("code2", "code 2", "d", K.GD),
    ("code3", "code 3", "d", K.GD),
    ("data_ready", "data_ready", "b", K.INK),
], z1=13.0)
K.bottom_takeaway(fig, p2, "Cell 1 is clocked from a pad\nand reads 100; the others convert.", h=0.12, size=13.5)

# ---- 3: checks
OK = {"weight": "bold", "color": K.GD}
y = K.table(fig, p3.xl, p3.xr, p3.yc, [
    ["Same as the block\nwithout register", ("%d clocks,\n0 differences" % R["equal_clocks"], OK)],
    ["Register alone", ("%d patterns" % R["chain_patterns"], OK)],
    ["All four from the pad", ("0 … 254 exact", OK)],
    ["Ramp end at 100", ("50, 60, 255, 255", OK)],
    ["Serial pattern", ("0xA5C33C5A", OK)],
    ["Monitor pads", ("%d samples" % R["dmon_samples"], OK)],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.066, size=11.5)
K.txt(fig, p3.xl, y - 0.03, "%d of %d checks pass" % (R["n_pass"], R["n_checks"]), size=15, weight="bold",
      color=K.GD)
K.bottom_takeaway(fig, p3, "RTL simulation only,\nearlier digital block.", h=0.12, size=13.5)
K.footnote(fig, "The bench stands in for the analog macro. acquire and ramp_reset are the earlier names of acq and ramp_rst. "
           "Not simulated with the present digital block.")
K.save(fig, "config_register_slide06b_sim")
