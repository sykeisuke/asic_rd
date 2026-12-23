"""pvtmap -- one PVT heat map: rows = process corner, columns = temperature x AVDD.

heat(ax, cells, key, gate, sense, fmt, title): cells is a list of dicts with
'corner', 'temp', 'vdd' and the value under `key`. Colour = fraction of the
gate used (white -> green, red where the gate fails); the worst cell is boxed
and named under the map. sense 'max' (value <= gate) or 'min' (value >= gate);
gate None only reports (grey scale).
"""
import matplotlib.colors as mcolors
import numpy as np

from style import FS_T, GREEN, GREY, INK, RED

CORNERS = ["typical", "ff", "ss", "fs", "sf"]
CLAB = {"typical": "tt", "ff": "ff", "ss": "ss", "fs": "fs", "sf": "sf"}
TEMPS = [0, 27, 85]
VDDS = [3.0, 3.3, 3.6]
CM_OK = mcolors.LinearSegmentedColormap.from_list("ok", ["#FFFFFF", "#9FD8B4", GREEN])
CM_REP = mcolors.LinearSegmentedColormap.from_list("rep", ["#FFFFFF", "#BDBDBD"])


def heat(ax, cells, key, gate, sense, fmt, title, scale=1.0, worst_by=None):
    grid = np.full((len(CORNERS), 9), np.nan)
    for c in cells:
        try:
            i = CORNERS.index(c["corner"])
        except ValueError:
            continue
        j = TEMPS.index(int(float(c["temp"]))) * 3 + min(range(3), key=lambda k: abs(VDDS[k] - float(c["vdd"])))
        grid[i, j] = float(c[key]) * scale
    if gate is None:
        frac = (grid - np.nanmin(grid)) / max(np.nanmax(grid) - np.nanmin(grid), 1e-30)
        cm = CM_REP
    else:
        frac = grid / gate if sense == "max" else gate / grid
        cm = CM_OK
    ax.imshow(np.clip(frac, 0, 1), cmap=cm, vmin=0, vmax=1.15, aspect="auto")
    wi = np.unravel_index(np.nanargmax(grid) if (worst_by or sense) == "max" else np.nanargmin(grid), grid.shape)
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            v = grid[i, j]
            if np.isnan(v):
                continue
            bad = gate is not None and frac[i, j] > 1
            ax.text(j, i, fmt % v, ha="center", va="center", fontsize=FS_T - 1.5,
                    color=RED if bad else INK)
    ax.add_patch(__import__("matplotlib").patches.Rectangle((wi[1] - 0.5, wi[0] - 0.5), 1, 1, fill=False,
                                                            ec=INK, lw=2.0, zorder=5))
    ax.set_yticks(range(len(CORNERS)))
    ax.set_yticklabels([CLAB[c] for c in CORNERS], fontsize=FS_T)
    ax.set_xticks(range(9))
    ax.set_xticklabels(["%.1f" % v for v in VDDS] * 3, fontsize=FS_T - 2)
    for k, tc in enumerate(TEMPS):
        ax.text(3 * k + 1, -0.85, "%d °C" % tc, ha="center", va="bottom", fontsize=FS_T)
        if k:
            ax.axvline(3 * k - 0.5, color="white", lw=3)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, fontsize=FS_T + 1, pad=34)
    wv = grid[wi]
    ax.text(4, len(CORNERS) + 0.55, "worst %s at %s / %d °C / %.1f V" % (fmt % wv, CLAB[CORNERS[wi[0]]],
                                                                       TEMPS[wi[1] // 3], VDDS[wi[1] % 3]),
            ha="center", va="top", fontsize=FS_T, color=INK)
    return grid
