"""wavekit -- draw logic waveforms from data/wave.json into a slide panel.

rows: (signal key, label, format, colour); format 'b' = one bit, 'd' / 'h' = bus
shown with its value in decimal / hex.
"""
import json
import os

import slide_kit as K

WAVE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "wave.json")))


def draw(ax, window, rows, z0=0.0, z1=None, size=11.5, xlabel=True):
    """z0, z1 in us from the window start."""
    win = WAVE[window]
    t0 = z0 * 1e3
    t1 = win["len"] if z1 is None else min(win["len"], z1 * 1e3)
    span = t1 - t0
    n = len(rows)
    for r, (key, label, fmt, color) in enumerate(rows):
        y = n - 1 - r
        s = win["sig"][key]
        ev = s["ev"]
        segs = []
        for i, (t, v) in enumerate(ev):
            te = ev[i + 1][0] if i + 1 < len(ev) else win["len"]
            a, b = max(t, t0), min(te, t1)
            if b > a:
                segs.append((a, b, v))
        if fmt == "b":
            xs, ys = [], []
            for a, b, v in segs:
                lvl = y + (0.62 if v else 0.0)
                xs += [(a - t0) / 1e3, (b - t0) / 1e3]
                ys += [lvl, lvl]
            ax.plot(xs, ys, color=color, lw=1.5, solid_joinstyle="miter")
        else:
            for a, b, v in segs:
                xa, xb = (a - t0) / 1e3, (b - t0) / 1e3
                ax.plot([xa, xb, xb, xa, xa], [y, y, y + 0.62, y + 0.62, y], color=color, lw=1.0)
                if v is None:
                    s_txt = ""
                elif fmt == "h":
                    s_txt = "%X" % v
                else:
                    s_txt = "%d" % v
                if s_txt and (b - a) / span > 0.022 * (len(s_txt) + 1):
                    ax.text((xa + xb) / 2, y + 0.30, s_txt, ha="center", va="center",
                            fontsize=size - 0.5, color=color, weight="bold", clip_on=True)
        ax.text(-0.02, y + 0.31, label, ha="right", va="center", fontsize=size, color=K.INK,
                transform=ax.get_yaxis_transform())
    ax.set_xlim(0, span / 1e3)
    ax.set_ylim(-0.25, n - 0.15)
    ax.set_yticks([])
    for side in ("left", "right", "top"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(K.MUTED)
    ax.tick_params(axis="x", labelsize=10.5, colors=K.MUTED, length=3)
    if xlabel:
        ax.set_xlabel("time (µs), simulated", fontsize=10.5, color=K.MUTED, labelpad=2)
