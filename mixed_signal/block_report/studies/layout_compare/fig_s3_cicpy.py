"""fig_s3_cicpy -- slide 3: flow A, cicpy. Render of physical/final_views/gds/CMP.gds;
DRC/LVS from runs/drc/20261106T133158Z and runs/lvs/20261106T133311Z; size and traps from
analog_layout/README.md and ADR 0006 (no surviving metrics.json holds the size)."""
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import lc  # noqa: E402

fig = K.slide("A. cicpy: placed and DRC clean, but never wired")
p1 = K.panel(fig, 0.025, 0.975, 1, "How it drew the comparator (retired 6-bit design, 9 transistors)",
             y0=0.565)
p2 = K.panel(fig, 0.025, 0.47, 2, "Result", y1=0.545)
p3 = K.panel(fig, 0.485, 0.975, 3, "Problems found on the way", y1=0.545)

w, h = lc.DOC["cmp_size_um"]
lc.render(fig, "cmp", p1.xl, 0.62, p1.xr, 0.765)
K.txt(fig, p1.xl, 0.612, "%.1f × %.1f µm. Each box is one transistor in its own guard ring and well; "
      "cicpy put all nine in one row, 1.5 µm apart. Signal nets: not connected." % (w, h),
      size=12.5, color=K.MUTED)

ok = {"color": K.GD, "weight": "bold"}
bad = {"color": K.RED, "weight": "bold"}
K.table(fig, p2.xl, p2.xr, p2.yc, [
    ["Size", ("%.1f × %.1f µm = %.0f µm²" % (w, h, w * h), {"weight": "bold"})],
    ["KLayout DRC (density apart)", ("%d" % lc.m("a_drc", "cmp_drc_violations"), ok)],
    ["KLayout LVS", ("FAIL: nets unrouted" if lc.m("a_lvs", "cmp_lvs_match") == 0 else "match", bad)],
    ["Matching", ("none", bad)],
    ["Extraction / delay", ("not possible", bad)],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.052, size=13)
K.txt(fig, p2.xl, 0.105, "runs/drc/20261106T133158Z, runs/lvs/20261106T133311Z", size=11, color=K.MUTED,
      italic=True)

y = p3.yc + 0.015
for head, body in [
    ("Magic's gf180 device generator ties nothing together.",
     "nf = 4 gives four separate transistors; Claude's ~400-line\nprovider adds the straps."),
    ("cicpy assumes sky130 units, wrong by 5× here.",
     "A 0.26 µm via came out 0.25 µm and failed V1.1;\nthe output scale had to be patched."),
    ("Magic's DRC passed a cell that KLayout failed.",
     "NW.2b_LV (wells 1.4 µm apart): Magic checks only 0.6 µm.\nThe devices were moved 1.5 µm apart."),
    ("One row, straight routes: shorts.",
     "M3 shorted outa–vss, left–outa, tail–vss; M3–M5 still left\ntwo shorts. Routing was stopped."),
]:
    K.txt(fig, p3.xl, y, head, size=13, weight="bold")
    K.txt(fig, p3.xl, y - 0.03, body, size=11.8)
    y -= 0.094
K.txt(fig, p2.xl, 0.175, "Missing: a floorplan (rows, channels).\nThe flow was not continued.",
      size=13, color=lc.CA, weight="bold")
K.save(fig, "layout_compare_s3_cicpy")
