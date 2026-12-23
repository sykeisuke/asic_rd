"""fig03 -- timing diagrams of the controller, drawn from its state machine (model.py). Not a simulation record."""
import matplotlib.pyplot as plt
import numpy as np

import style

style.set_block(__file__)
import model as M  # noqa: E402
from style import BLUE, FILL_BLUE, FILL_GREEN, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED  # noqa: E402

SH = {"IDLE": "white", "SAMPLE": "#FDF0E6", "WAIT": "#F2F2F2", "CONVERT": "#EEF4FB", "DRAIN": "#FBE5E5", "RETRACK": "#E7F4EC"}


def step(ev, t1):
    t = [a for a, _ in ev] + [t1 + 1e4]
    v = [b for _, b in ev]
    return np.array(t), np.array(v + v[-1:], float)


def draw(ev, rows, t0, t1, size, ns=True, names=True, ratio=2.4, cmax=None, fs=FS_S):
    k = 1.0 if ns else 1e-3
    fig, (ax, ac) = plt.subplots(2, 1, figsize=size, sharex=True, gridspec_kw={"height_ratios": [len(rows) + 1, ratio], "hspace": 0.05})
    y = 0
    for lab, key, col in rows:
        if key == "clk":
            t = np.arange(np.floor(t0 / 50) * 50 - 50, t1 + 100, 25.0)
            v = np.array([1.0 if round(a / 25) % 2 == 0 else 0.0 for a in t])
        else:
            t, v = step(ev[key], t1)
        ax.step(t * k, y + 0.62 * v, where="post", color=col, lw=1.6)
        ax.text((t0 - 0.012 * (t1 - t0)) * k, y + 0.31, lab, ha="right", va="center", fontsize=fs, color=col)
        y -= 1
    st = ev["state"]
    for i, (t, s) in enumerate(st):
        a, b = max(t, t0), min(st[i + 1][0] if i + 1 < len(st) else 1e9, t1)
        if b <= a:
            continue
        for x in (ax, ac):
            x.axvspan(a * k, b * k, color=SH[s], zorder=0, lw=0)
        if names and (b - a) > 0.05 * (t1 - t0):
            ax.text((a + b) / 2 * k, 0.85, s, ha="center", va="bottom", fontsize=fs, color=INK)
    ax.set_ylim(y + 0.6, 1.5)
    ax.set_xlim(t0 * k, t1 * k)
    ax.set_yticks([])
    for x in (ax, ac):
        x.tick_params(labelsize=fs)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="x", length=0, labelbottom=False)
    t, v = step(ev["count"], t1)
    ac.step(t * k, v, where="post", color=GREEN, lw=1.6)
    ac.set_ylabel("counter", fontsize=fs)
    if cmax:
        ac.set_ylim(*cmax)
    ac.set_xlabel("time after start (%s)" % ("ns" if ns else "µs"), fontsize=fs)
    return fig, ax, ac


R = [("clk", "clk", GREEN), ("acq", "acq", ORANGE), ("ramp_rst", "ramp_rst", ORANGE), ("q[0]", "q0", BLUE), ("q[1]", "q1", BLUE)]
# (a) start: decisions in counts 2 and 4, so that a capture is visible on the same picture
ev, code, _ = M.run([2.2, 4.2, 27.2, 200.2])
fig, ax, ac = draw(ev, R, -60, 860, (11, 6.0), cmax=(-0.5, 8.5))
for i in range(4):
    x = 50 * (i + 1)
    ax.annotate("", xy=(x, -4.25), xytext=(x, -4.85), arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.3))
ax.set_ylim(-5.6, 1.5)
ax.text(125, -4.9, "cells 0 to 3 sample", ha="center", va="top", fontsize=FS_S, color=ORANGE)
ax.annotate("", xy=(500, -2.16), xytext=(0, -2.16), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.1))
ax.text(250, -2.06, "10 periods = 500 ns", ha="center", va="bottom", fontsize=FS_S)
for i, c in enumerate(code[:2]):
    tq = ev["q%d" % i][1][0]
    ac.plot([tq + 25], [c], "o", color=BLUE, ms=6)
    ac.text(tq + 10, c + 0.7, "code %d" % c, fontsize=FS_S, color=BLUE, ha="right")
style.save_fig(fig, "digital_03a_start")

# (b) a whole conversion
R = [("acq", "acq", ORANGE), ("ramp_rst", "ramp_rst", ORANGE)] + [("q[%d]" % i, "q%d" % i, BLUE) for i in range(4)] + [("done", "done", INK)]
ev, code, tmo = M.run([16.2, 20.2, 27.2, 200.2])
assert code == [16, 20, 27, 200]
fig, ax, ac = draw(ev, R, -400, 11400, (10, 5.6), ns=False, cmax=(-8, 290))
for i, c in enumerate(code):
    t = (M.TR + 50 * (c + 1)) * 1e-3
    ac.plot([t], [c], "o", color=BLUE, ms=5)
ac.text(1.2, 95, "16, 20, 27", ha="left", va="center", fontsize=FS_S, color=BLUE)
ac.text(10.3, 215, "200", ha="right", va="center", fontsize=FS_S, color=BLUE)
style.save_fig(fig, "digital_03b_conversion")

# (c) the serial word
fig, ax = plt.subplots(figsize=(12, 3.0))
ax.set_xlim(-0.6, 31.6)
ax.set_ylim(-0.7, 2.4)
ax.axis("off")
word = sum(c << (8 * i) for i, c in enumerate(code))
assert word == 0xC81B1410
for k in range(32):
    ax.add_patch(plt.Rectangle((k - 0.5, 0.2), 1, 1.0, fc=[FILL_GREEN, FILL_BLUE][(k // 8) % 2], ec=GREY, lw=0.7))
    ax.text(k, 0.7, str((word >> k) & 1), ha="center", va="center", fontsize=17)
for c in range(4):
    ax.text(8 * c + 3.5, 1.5, "cell %d = %d" % (c, code[c]), ha="center", va="bottom", fontsize=19, color=BLUE)
ax.annotate("", xy=(8, -0.35), xytext=(0, -0.35), arrowprops=dict(arrowstyle="<|-", color=INK, lw=1.4))
ax.text(8.4, -0.35, "bit 0 leaves first", ha="left", va="center", fontsize=17)
style.save_fig(fig, "digital_03c_word")

# (d) end of the ramp: cell 2 never decides, cell 3 decides in the last count
R = [("clk", "clk", GREEN), ("acq", "acq", ORANGE), ("ramp_rst", "ramp_rst", ORANGE), ("q[2]", "q2", BLUE), ("q[3]", "q3", BLUE),
     ("timeout[2]", "timeout", RED), ("done", "done", INK)]
ev, code, tmo = M.run([40.2, 100.2, None, 255.2])
assert code == [40, 100, 255, 255] and tmo == [0, 0, 1, 0]
ev["timeout"] = [(t, 1 if v else 0) for t, v in ev["timeout"]]
T0, T1 = M.TR + 50 * 251, M.TR + 50 * 251 + 480
fig, ax, ac = draw(ev, R, T0, T1, (11, 6.0), cmax=(250, 257), names=False)
for i, (t, s) in enumerate(ev["state"]):
    b = min(ev["state"][i + 1][0] if i + 1 < len(ev["state"]) else T1, T1)
    a = max(t, T0)
    if b > a:
        ax.text((a + b) / 2, 0.85, {"RETRACK": "RETR."}.get(s, s), ha="center", va="bottom", fontsize=FS_T if s in ("DRAIN", "RETRACK") else FS_S,
                color=RED if s == "DRAIN" else INK)
ac.set_yticks([251, 253, 255])
style.save_fig(fig, "digital_03d_drain")
