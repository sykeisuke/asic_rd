"""135-cell PVT heat map helper for the bias_gen slides (rows corner x resistor corner,
columns temperature x supply). Imported by fig04 / fig06; draws nothing on its own."""
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from style import FS_T, INK, RED

CORNERS = ("typical", "ff", "ss", "sf", "fs")
CLAB = dict(typical="tt", ff="ff", ss="ss", sf="sf", fs="fs")
RC = ("res_typical", "res_ss", "res_ff")
RLAB = dict(res_typical="R typ", res_ss="R ss", res_ff="R ff")
TEMPS = (0.0, 27.0, 85.0)
VDDS = (3.0, 3.3, 3.6)
BLUES = LinearSegmentedColormap.from_list("b", ["#F2F7FC", "#9CC3E6", "#2F6EA8", "#0B3C6B"])


def grid(rows, key):
    """rows: dicts with corner, rcorner, temp, vdd -> 15 x 9 array."""
    a = np.full((15, 9), np.nan)
    for r in rows:
        i = CORNERS.index(r["corner"]) * 3 + RC.index(r["rcorner"])
        j = TEMPS.index(float(r["temp"])) * 3 + VDDS.index(float(r["vdd"]))
        a[i, j] = float(r[key])
    return a


def draw(ax, a, fmt, vmin, vmax, worst_ij=None, bad=None, cmap=BLUES, fs=FS_T - 2.5):
    im = ax.imshow(a, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    for i in range(a.shape[0]):
        for j in range(a.shape[1]):
            v = a[i, j]
            if np.isnan(v):
                continue
            light = (v - vmin) / (vmax - vmin) > 0.55
            isbad = bad is not None and bad(v)
            col = RED if isbad else ("white" if light else INK)
            # a failing cell: red value on a white tag, legible on any shade
            box = dict(boxstyle="square,pad=0.12", fc="white", ec="none") if isbad else None
            ax.text(j, i, fmt % v, ha="center", va="center", fontsize=fs, color=col, bbox=box)
    for k in (3, 6, 9, 12):
        ax.axhline(k - 0.5, color="white", lw=2.5)
    for k in (3, 6):
        ax.axvline(k - 0.5, color="white", lw=2.5)
    ax.set_xticks(range(9))
    ax.set_xticklabels(["%.1f" % v for _ in TEMPS for v in VDDS], fontsize=FS_T - 1)
    ax.set_yticks(range(15))
    ax.set_yticklabels([f"{CLAB[c]}  {RLAB[r]}" for c in CORNERS for r in RC], fontsize=FS_T - 1)
    for k, t in enumerate(TEMPS):
        ax.text(3 * k + 1, -0.9, "%g °C" % t, ha="center", va="bottom", fontsize=FS_T)
    ax.set_xlabel("$V_{DD}$ [V]", fontsize=FS_T)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    if worst_ij is not None:
        i, j = worst_ij
        ax.add_patch(__import__("matplotlib").patches.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, ec=RED, lw=2.2))
    return im
