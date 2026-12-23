"""fig_g05_word -- slide 5: the 64 settings as a map, how to build a word, how to read the status.
Fields: gk.FIELDS / gk.STAT (REGISTER_MAP.md). Words are built by gk.word(); the status example
is the word the bench read in the CNT_STOP = 100 test (data/record.json status_example)."""
import style

style.set_block(__file__)
import gk  # noqa: E402
import slide_kit as K  # noqa: E402

fig = K.slide("The word: 64 bits, each field one setting")
p1 = K.panel(fig, 0.025, 0.975, 1, "The fields and their default values", y0=0.500)
p2 = K.panel(fig, 0.025, 0.560, 2, "Build a word: the default with one field changed", y1=0.475)
p3 = K.panel(fig, 0.575, 0.975, 3, "Read back: the 32 status bits", y1=0.475)

ax = gk.canvas(fig, p1.xl, 0.515, p1.xr, 0.775)
BOX = [  # bits, name, default, what, kind
    ("63:44", "20 bits", "0", "inside analog\nblocks: not built", "none"),
    ("43:36", "analog\nselects", "0", "macro pins\nare stubs", "stub"),
    ("33:30", "DMON1\nSEL", "0", "signal on\nmonitor pad 1", "ok"),
    ("29:26", "DMON0\nSEL", "0", "signal on\nmonitor pad 0", "ok"),
    ("25", "SER\nPAT", "0", "fixed test\nframe", "ok"),
    ("24:22", "DRAIN\nCYCLES", "3", "clocks after\nthe ramp", "ok"),
    ("21:14", "CNT\nSTOP", "255", "count where\nthe ramp ends", "ok"),
    ("13:8", "CONNECT\nCYCLES", "10", "ramp-release\ndelay, clocks", "ok"),
    ("7:6", "RST\nFORCE", "0", "hold the\nramp reset", "ok"),
    ("5:4", "ACQ\nFORCE", "0", "hold track\nor hold", "ok"),
    ("3:0", "CMP\nSRC", "0000", "cell i: pad\nor comparator", "ok"),
]
n = len(BOX)
w = 100.0 / n
for k, (bits, name, dflt, what, kind) in enumerate(BOX):
    x = k * w
    ec = K.GD if kind == "ok" else K.REFC
    fc = K.FILL if kind == "ok" else "#F2F2F2"
    col = K.GD if kind == "ok" else K.MUTED
    gk.lab(ax, x + w / 2, 95, ("bit " if ":" not in bits else "bits ") + bits, size=9.5, color=K.MUTED)
    gk.blk(ax, x + 0.4, 34, w - 0.8, 52, "", fc=fc, ec=ec, ls="-" if kind == "ok" else "--", lw=1.3)
    gk.lab(ax, x + w / 2, 70, name, size=10, color=col, weight="bold")
    gk.lab(ax, x + w / 2, 45, dflt, size=13, color=K.INK if kind == "ok" else K.MUTED, weight="bold")
    gk.lab(ax, x + w / 2, 14, what, size=9.5, color=K.INK if kind == "ok" else K.MUTED)

B = {"weight": "bold"}


def M(s):
    return (s, {"size": 11})


rows = [["The normal chip", "(nothing changed)", gk.fmt(gk.DEFAULT)]]
for want, kw in (("A pad replaces cell 2", {"CMP_SRC": 0b0100}),
                 ("Ramp-release delay 20 clocks", {"CONNECT_CYCLES": 20}),
                 ("Ramp ends at count 200", {"CNT_STOP": 200}),
                 ("Fixed frame on the serial port", {"SER_PAT": 1}),
                 ("Clock ÷ 16 on monitor pad 0", {"DMON0_SEL": 1})):
    k, v = list(kw.items())[0]
    val = format(v, "04b") if k == "CMP_SRC" else "%d" % v
    rows.append([want, "%s = %s" % (k, val), gk.fmt(gk.word(**kw))])
y = p2.yc - 0.012
for want, field, wd in rows:
    K.txt(fig, p2.xl, y, want, size=11.5, va="center")
    K.txt(fig, p2.xl + 0.185, y, field, size=10.5, va="center", color=K.MUTED)
    gk.mono(fig, p2.xr, y, wd, size=10.5, ha="right", va="center", weight="bold")
    y -= 0.043
    K.rule(fig, p2.xl, p2.xr, y + 0.0215)

S = int(gk.R["status_example"], 16)
F = gk.stat_fields(S)
gk.mono(fig, p3.xl, p3.yc + 0.012, "status = 0x%08X" % S, size=11.5, weight="bold")
K.table(fig, p3.xl, p3.xr, p3.yc - 0.022, [
    ["ID", ("0x%02X" % F["ID"], B), "the chip answers"],
    ["Controller state", ("%d" % F["FSM"], B), "idle"],
    ["Cells captured", (format(F["CAPTURED"], "04b"), B), "cells 0 and 1"],
    ["Cells timed out", (format(F["TIMEOUT"], "04b"), B), "cells 2 and 3"],
    ["Comparator outputs", (format(F["Q"], "04b"), B), "levels at the read"],
    ["Counter", ("%d" % F["COUNT"], B), "stopped at the ramp end"],
], cols=[(0.0, "left"), (0.50, "center"), (1.0, "right")], dy=0.041, size=11)
K.footnote(fig, "Green fields are built and simulated, with the earlier digital block. DRAIN CYCLES has no use in the present one, which needs one clock. "
           "Bits 35:34 are spare.", y=0.045)
K.save(fig, "config_register_slide05_word")
