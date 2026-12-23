"""fig_f17_red_lines -- records that read FAIL for a reason other than the circuit. Sources: data/f_noise.json
(cell-trannoise 20261130T083549Z), data/f_bias_rerun.json totals.pex_sk (cell-trannoise-pex-mars 20261222T063422Z),
analog_layout/ramp_simple/REPORT.md (alone 12 of 15, chain 9 of 9), data/f_other.json (chip-floorplan, lvs records)."""
import fk
import pages
import style

style.set_block(__file__)
import slide_kit as K  # noqa: E402

O, N, L = fk.load("f_other.json"), fk.load("f_noise.json"), fk.load("f_bias_rerun.json")
assert L["pex_sk"]["pass"] and L["pex_sk"]["counts"] == [37, 0]
assert any("42.6 %" in c for c in O["floorplan"]["fails"]) and O["lvs"]["counts"][1] == 1
LT = L["totals"]["pex_sk"]

fig = K.slide("Records that read FAIL without a fault in the circuit")
p = K.panel(fig, 0.025, 0.975, "", "What each record says, and why it does not point at the macro")
B = fk.B
K.table(fig, p.xl, p.xr, p.yc + 0.005, [
    [("Noise of one cell,\nschematic run", B), "Noise passes: %.3f / %.3f step, limit %.2f.\n5 of 68 simulations stopped early; the\ntolerance check is off (× %.2f, limit × %.2f)"
     % (N["c16"]["sigma"], N["c240"]["sigma"], N["share"], N["tol_ratio"], 1 + N["tol_tol"]),
     ("Numerical", B), "The same bench with the laid-out comparator\npasses all 37 checks, no simulation lost:\n%.3f / %.3f step." % (LT["c16"][0], LT["c240"][0]),
     "Noise is done;\nrepeat the five runs\nto clear the record."],
    [("Ramp capacitors alone,\nafter layout", B), "3 of 15 checks fail: slope −1.56 %\nagainst ±0.5 % (twice); ramp top\n2.075 V against 2.100 V",
     ("By design", B), "Tested on an ideal, fixed current. On the\nreal current source the strays of the two\nblocks partly cancel: the chain passes 9 of 9.",
     "Keep; judge the ramp\nby the chain test."],
    [("Chip area estimate", B), "Fill 42.6 % against a 45 % target",
     ("Superseded", B), "An early plan made before any layout.\nThe macro is drawn and in the chip build.", "Retire the estimate."],
    [("Layout tool example", B), "Connectivity check of one example\ncell fails",
     ("Not in the chip", B), "The cell is the comparator of the retired\n6-bit design, kept as a tooling example.", "Mark as an example."],
], cols=[(0.0, "left"), (0.165, "left"), (0.445, "left"), (0.550, "left"), (0.845, "left")], dy=0.120, size=11.5,
    header=["Record", "What it reads", "Kind", "Why it is not a circuit failure", "What to do"])
K.takeaway(fig, p.xl, p.y0 + 0.025, p.xr, p.y0 + 0.090,
           "None of these needs a design change. The comparator's offset check (page %d) is the fifth: its test level lies below the input range." % pages.page("f13"), size=12.5)
K.footnote(fig, "Noise: typical conditions, one cell, one sigma, low / high code. Noise of the whole laid-out macro has not been simulated.")
fk.save(fig, "f17", "red_lines")
