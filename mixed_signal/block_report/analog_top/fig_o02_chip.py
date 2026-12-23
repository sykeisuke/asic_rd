"""fig_o02_chip -- slide 2: what the chip does and the numbers that define it. Drawing: plots.fig_chain.
Numbers: docs/PROTOTYPE_SPECIFICATION.md (claims.py, slide 2)."""
import ok

K = ok.K
fig = K.slide("The chip turns four samples of a fast signal into four numbers")
p1 = K.panel(fig, 0.025, 0.975, 1, "From the input pin to the output bits", y0=0.47)
p2 = K.panel(fig, 0.025, 0.56, 2, "How a sample becomes a number", y1=0.455)
p3 = K.panel(fig, 0.575, 0.975, 3, "The numbers that define it", y1=0.455)
ok.plot(fig, ok.plots.fig_chain, p1.xl, 0.475, p1.xr, 0.775)
ok.steps(fig, p2, [
    ("1", "Four cells sample the input 50 ns apart; each keeps its\nsample as charge on a small capacitor"),
    ("2", "One rising voltage, the ramp, is compared with all four;\nthe clock periods until it reaches a sample are counted"),
    ("3", "That count is the number (Wilkinson conversion); the\ndigital part sends the four numbers out as 32 bits"),
], y=p2.yc + 0.02, dy=0.082, size=12, num_w=0.06)
K.table(fig, p3.xl, p3.xr, p3.yc + 0.03, [
    ["Sampling cells", "4"],
    ["Number per sample", "8 bits, codes 0 to 254"],
    ["Clock", "one clock, 20 MHz"],
    ["Time between samples", "50 ns"],
    ["Input range", "0.5 V to 2.0 V"],
    ["One code step (1 LSB)", "6.70 mV"],
    ["Conversion", "up to 256 clock periods = 12.8 µs"],
    ["Supply, process", "3.3 V, GF180MCU"],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.0335, size=11.5)
K.footnote(fig, "Code 255 means the ramp never reached the sample. The chip stops the ramp once all four samples are decided; "
           "the macro simulations run it for 259 periods.")
ok.save(fig, 2, "chip")
