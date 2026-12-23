"""fig_g06_default -- slide 6: the default with nothing connected, and the ways back.
Waveform: data/wave.json window cfg_en_off (a test word loaded, then CFG_EN goes low).
Mechanism: config_register.v (asynchronous preset while rst_n = 0 or cfg_en = 0)."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402
import wavekit  # noqa: E402

fig = K.slide("Safe by default: with CFG_EN low it is the normal chip")
p1 = K.panel(fig, 0.025, 0.330, 1, "Nothing connected")
p2 = K.panel(fig, 0.345, 0.670, 2, "Simulated: CFG_EN goes low")
p3 = K.panel(fig, 0.685, 0.975, 3, "Three ways back")
K.arrow(fig, 0.3375)
K.arrow(fig, 0.6775)

gk.steps(fig, p1, [
    ("1", "The CFG_EN pad gets a pull-down\n(still to be added): open reads 0."),
    ("2", "CFG_EN = 0 holds each setting\nflip-flop in its default: set for\na 1, clear for a 0."),
    ("3", "Clocks, data and LOAD are\nignored while it is low."),
    ("4", "Default: delay 10 clocks, ramp\nend 255, every test bit 0."),
], dy=0.105, size=12)
K.bottom_takeaway(fig, p1, "With CFG_EN low the logic behaves\nas it does without the register.", h=0.12, size=13.5)

aw = K.inset(fig, p2.xl + 0.078, 0.31, p2.xr - 0.004, 0.765)
wavekit.draw(aw, "cfg_en_off", [
    ("cfg_en", "CFG_EN", "b", K.RED),
    ("f_cmp_src", "pad select", "h", K.BIAS),
    ("f_connect", "delay", "d", K.BIAS),
    ("f_cnt_stop", "ramp end", "d", K.BIAS),
    ("ramp_reset", "ramp_reset", "b", K.INK),
    ("code0", "code 0", "d", K.GD),
    ("code1", "code 1", "d", K.GD),
    ("code2", "code 2", "d", K.GD),
    ("code3", "code 3", "d", K.GD),
])
K.bottom_takeaway(fig, p2, "The test word is gone at once.\nThe next conversion is normal.", h=0.12, size=13.5)

B = {"weight": "bold"}
y = K.table(fig, p3.xl, p3.xr, p3.yc, [
    [("CFG_EN low\nor open", B), "default word held,\nno clock needed"],
    [("RST_N pulse", B), "default word"],
    [("test_mode pad", B), "digital test with\nno register at all"],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.085, size=12)
K.txt(fig, p3.xl, y - 0.03, "Lowering CFG_EN discards the loaded\nword. Write it again after raising it.",
      size=11.5, color=K.MUTED, italic=True)
K.bottom_takeaway(fig, p3, "Default word\n%s" % gk.fmt(gk.DEFAULT), h=0.12, size=13)
K.footnote(fig, "RTL simulation: a word with pad select F, delay 63 and ramp end 5 is loaded, then CFG_EN goes low. "
           "The pull-downs on the five register input pads are a chip-glue change that is not made yet.")
K.save(fig, "config_register_slide06_default")
