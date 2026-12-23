"""fig_s4_gdsfactory -- slide 4: flow B, gdsfactory alone. B1 CMP_LP (plugin transistors; numbers from
ADR 0010, its run record was deleted), B2 comparator_d (runs/comparator-layout/20261113T094127Z,
runs/comparator-pex/20261113T094422Z)."""
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402
import lc  # noqa: E402

fig = K.slide("B. gdsfactory alone: Python draws every shape and wire")
p1 = K.panel(fig, 0.025, 0.345, "B1", "Plugin transistors (CMP_LP)")
p2 = K.panel(fig, 0.360, 0.680, "B2", "Own rows (comparator_d)")
p3 = K.panel(fig, 0.695, 0.975, None, "How the B2 generator works")
K.arrow(fig, 0.3525)
K.arrow(fig, 0.6875)

ok = {"color": K.GD, "weight": "bold"}
bad = {"color": K.RED, "weight": "bold"}
b = {"weight": "bold"}

# ---- B1
w, h = lc.DOC["cmp_lp_size_um"]
lc.render(fig, "cmp_lp", p1.xl, 0.555, p1.xr, 0.75)
K.table(fig, p1.xl, p1.xr, 0.535, [
    ["Circuit", ("13 transistors, 8-bit", b)],
    ["Size", ("%.1f × %.1f = %d µm²" % (w, h, lc.DOC["cmp_lp_area_um2"]), b)],
    ["DRC / LVS / names", ("0 / match / ok", ok)],
    ["Input pair", ("side by side", bad)],
    ["Extracted delay", ("never simulated", bad)],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.047, size=12.5)
K.bottom_takeaway(fig, p1, "Plugin FETs fail M1.2a as drawn:\n54 errors on the first inverter.\n"
                  "Their gate pads are cut off.", h=0.13, size=12.5)

# ---- B2
mm = lc.RUNS["bc_layout"]["metrics"]
lc.render(fig, "comparator_d", p2.xl, 0.555, p2.xr, 0.75)
d = lc.m("bc_pex", "pex_hand_tt_delay_max_ns")
K.table(fig, p2.xl, p2.xr, 0.535, [
    ["Circuit", ("11 transistors (+9 dummies)", b)],
    ["Size", ("%.2f × %.2f = %.1f µm²" % (mm["comparator_d_width_um"], mm["comparator_d_height_um"],
                                           mm["comparator_d_area_um2"]), b)],
    ["DRC / LVS / names", ("%d / match / %d of %d" % (mm["comparator_d_drc_violations"],
                                                      mm["comparator_d_names_devices"],
                                                      mm["comparator_d_names_devices"]), ok)],
    ["Input pair", ("ABBA ×3, common centroid", ok)],
    ["Extracted delay, tt", ("%.2f ns > 12.5" % d, bad)],
], cols=[(0.0, "left"), (1.0, "right")], dy=0.047, size=12.5)
K.bottom_takeaway(fig, p2, "Matched and clean, but the drain\ntracks of the 24-finger pair put\n"
                  "~10 fF on outa: too slow.", h=0.13, size=12.5)

# ---- how
y = p3.yc
for n, head, body in [
    ("1", "A person writes the rows", "[net, (device, gate), net, ...]:\norder, ABBA, dummies, all in data"),
    ("2", "Each finger from DRC numbers", "gate pitch L + 0.52 µm, contact 0.22,\nM1 column 0.34; nothing by mouse"),
    ("3", "Wires by a rule", "a strap takes the lowest level where\nit clears the others by 0.45 µm"),
    ("4", "Checked every run", "fingers vs netlist, DRC, LVS, names,\nthen extraction and the delay"),
]:
    K.box(fig, p3.xl, y - 0.03, p3.xl + 0.026, y + 0.004, fc=K.GD)
    K.txt(fig, p3.xl + 0.013, y - 0.013, n, size=14, weight="bold", color="white", ha="center", va="center")
    K.txt(fig, p3.xl + 0.035, y, head, size=13.5, weight="bold")
    K.txt(fig, p3.xl + 0.035, y - 0.035, body, size=12)
    y -= 0.135
K.bottom_takeaway(fig, p3, "Change L, W or a finger and\nevery shape moves with it.", h=0.10, size=13)
K.footnote(fig, "B1: ADR 0010 (run runs/gf-comparator/20260925T041246Z, deleted 2026-11-05). "
           "B2: runs/comparator-layout/20261113T094127Z, runs/comparator-pex/20261113T094422Z.")
K.save(fig, "layout_compare_s4_gdsfactory")
