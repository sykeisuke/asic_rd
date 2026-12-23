"""fig_g14_driver -- slide 14: the board-side driver and a first session.
The code on the slide is the same sequence as mixed_signal/config_register/cfg_tasks.vh (the tasks
the RTL bench uses). Before it is drawn it is executed here against a Python model of
config_register.v (chain, load stage, capture, ID), so what is shown has run -- on a model,
not on hardware. Session: test sets T0-T2, T8.1 of TEST_SETS.md."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402

CODE = '''def clock():                    # one CFG_SCK pulse
    pin.sck = 1
    pin.sck = 0

def shift(bits):                # bit 0 first, in and out
    out = []
    for b in bits:
        pin.sdi = b
        out.append(pin.sdo)     # read before the edge
        clock()
    return out

def cfg_write(word):
    bits = [(word >> i) & 1 for i in range(64)]
    shift([0] * 32 + bits)      # 32 status places first
    pin.load = 1; clock(); pin.load = 0

def cfg_read():
    pin.cap = 1; clock(); pin.cap = 0
    r = shift([0] * 96)
    return r[:32], r[32:]       # status, word

def cfg_set(word):              # write, then verify
    cfg_write(word)
    status, back = cfg_read()
    assert back == [(word >> i) & 1 for i in range(64)]
    assert status[:8] == [1, 0, 1, 0, 0, 1, 0, 1]   # 0xA5
'''


class Pin:
    """Model of config_register.v with cfg_en = 1, rst_n = 1 (stat_in = 0)."""

    def __init__(self):
        object.__setattr__(self, "v", {"sck": 0, "sdi": 0, "load": 0, "cap": 0})
        object.__setattr__(self, "chain", 0)
        object.__setattr__(self, "active", gk.DEFAULT)

    def __setattr__(self, k, val):
        v = self.v
        if k == "sck" and val and not v["sck"]:
            chain, active = self.chain, self.active
            if v["cap"]:
                nchain = (active << 32) | 0xA5
            elif not v["load"]:
                nchain = (v["sdi"] << 95) | (chain >> 1)
            else:
                nchain = chain
            if v["load"] and not v["cap"]:
                object.__setattr__(self, "active", chain >> 32)
            object.__setattr__(self, "chain", nchain)
        v[k] = val

    @property
    def sdo(self):
        return self.chain & 1


pin = Pin()
ns = {"pin": pin}
exec(CODE, ns)
for w in (gk.word(CONNECT_CYCLES=2), gk.word(CMP_SRC=0b0100), gk.word(SER_PAT=1), gk.DEFAULT):
    ns["cfg_set"](w)
    assert pin.active == w
st, back = ns["cfg_read"]()
assert sum(b << i for i, b in enumerate(back)) == gk.DEFAULT

fig = K.slide("The driver is five short functions, and a first session")
p1 = K.panel(fig, 0.025, 0.490, 1, "Board-side code")
p2 = K.panel(fig, 0.505, 0.975, 2, "First session, command by command")
K.arrow(fig, 0.4975)

gk.mono(fig, p1.xl, p1.yc - 0.005, CODE, size=9.6)

B = {"weight": "bold", "color": K.GD}
K.table(fig, p2.xl, p2.xr, p2.yc, [
    [("0", B), "Power up, register wires idle,\none conversion at four inputs", "four codes that rise\nwith the input"],
    [("1", B), "cfg_read()", "ID 0xA5, word\n%s" % gk.short(gk.DEFAULT)],
    [("2", B), "CFG_EN = 1\ncfg_set(SER_PAT = 1), start", "frame 0xA5C33C5A"],
    [("3", B), "cfg_set(CMP_SRC = 1111)\npad falls at count 100", "100 four times"],
    [("4", B), "cfg_set(default)\nstep the input", "codes follow the input:\nnow an analog result"],
    [("5", B), "cfg_set(CONNECT_CYCLES = 5 … 40)", "codes stop moving\nabove a knee"],
], cols=[(0.0, "left"), (0.06, "left"), (1.0, "right")], dy=0.086, size=11.5,
    header=["", "Do", "Expect"])
K.bottom_takeaway(fig, p2, "Steps 1 to 3 need no analog side. A failure there is digital.", h=0.085, size=13.5)
K.footnote(fig, "\"pin\" stands for the controller board's I/O. The code was run against a model of the register, "
           "not on hardware; it follows the tasks of the RTL bench.")
K.save(fig, "config_register_slide14_driver")
