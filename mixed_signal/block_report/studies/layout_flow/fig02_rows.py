"""fig02_rows -- the row description of comparator_opt12 (gfp_misc/cells/comparator_opt12.py ROWS):
every finger in drawing order, coloured by device, dummies grey; the diffusion nets between
fingers as small labels. Data: data/opt12_geometry.json (extract.py, from the generator)."""
import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

import lf  # noqa: E402
from style import FS_S, FS_T, GREY, INK, LIGHT, save_fig  # noqa: E402

g = lf.load("opt12_geometry.json")
rows = g["rows"]
DEV = {"XINP": "#0070C0", "XINN": "#C00000", "XLOADD": "#00843D", "XLOADM": "#6FBF73",
       "XTAIL": "#7030A0", "XBST": "#B48AD8", "XREFP": "#E36C09",
       "XBUF1": "#5A5A5A", "XBUF2": "#5A5A5A", "XBUF3": "#8C8C8C", "XBUF4": "#8C8C8C",
       "XBUF5": "#B0B0B0", "XBUF6": "#B0B0B0"}
ORDER = ["P2", "PA", "PB", "N"]          # top to bottom, as drawn
NAME = {"P2": "P2  bias row", "PA": "PA  pair, row A", "PB": "PB  pair, row B + buffers",
        "N": "N   loads + buffers"}

fig, ax = plt.subplots(figsize=(18, 6.2))
U = 0.42           # width of one finger tile
y = 0
for r in ORDER:
    row = rows[r]
    x = 0
    ax.text(-0.3, y + 0.35, NAME[r], ha="right", va="center", fontsize=FS_S)
    for si, seg in enumerate(row["segs"]):
        seq = seg["seq"]
        n = (len(seq) - 1) // 2
        x0 = x
        for i in range(1, len(seq), 2):
            dev, gate = seq[i]
            c = LIGHT if dev == "DUMMY" else DEV.get(dev, INK)
            ax.add_patch(Rectangle((x, y), U * 0.86, 0.7, facecolor=c, edgecolor="white", lw=0.5))
            if dev == "DUMMY":
                ax.text(x + U * 0.43, y + 0.35, "D", ha="center", va="center", fontsize=9, color=GREY)
            x += U
        ax.add_patch(Rectangle((x0 - 0.05, y - 0.08), x - x0 + 0.02, 0.86, fill=False,
                               edgecolor=INK, lw=0.9))
        sep = "  " if n >= 4 else "\n"
        ax.text((x0 + x) / 2, y - 0.2, f"L {seg['L']:g}{sep}W {seg['W']:g}", ha="center",
                va="top", fontsize=9.5, color=GREY, linespacing=1.0)
        x += 0.9
    y -= 1.6

# legend
lx, ly = 0, 0.95
for d in ["XINP", "XINN", "XLOADD", "XLOADM", "XTAIL", "XBST", "XREFP", "XBUF1", "XBUF3", "XBUF5"]:
    ax.add_patch(Rectangle((lx, ly), 0.3, 0.3, facecolor=DEV[d], edgecolor="none"))
    lab = d if d not in ("XBUF1", "XBUF3", "XBUF5") else {"XBUF1": "XBUF1/2", "XBUF3": "XBUF3/4",
                                                          "XBUF5": "XBUF5/6"}[d]
    ax.text(lx + 0.4, ly + 0.15, lab, va="center", fontsize=FS_T)
    lx += 2.05
ax.add_patch(Rectangle((lx, ly), 0.3, 0.3, facecolor=LIGHT, edgecolor="none"))
ax.text(lx + 0.4, ly + 0.15, "dummy", va="center", fontsize=FS_T)

nd = sum(1 for f in g["fingers"] if f[1] == "DUMMY")
ax.text(0, y + 0.55, f"{len(g['fingers'])} fingers, {nd} of them dummies; one box = one diffusion (COMP strip)",
        fontsize=FS_T, color=GREY)
ax.set_xlim(-5.6, 21.5)
ax.set_ylim(y + 0.3, 1.45)
ax.axis("off")
save_fig(fig, "layout_flow_02_rows")
