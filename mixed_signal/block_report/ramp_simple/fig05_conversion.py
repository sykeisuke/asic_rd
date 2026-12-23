"""fig05_conversion -- ramp_simple in the conversion: four cells (the frozen v5 Analog_top bench) at
32 levels on this ramp (ideal 0.5452 uA) vs on an ideal ramp. The ramp's own share is real - ideal;
after a gain + offset line its residual is the ramp's INL in the conversion (R6, gate 0.30 LSB).
No Monte Carlo of the cell is on record (73 MIMs + one switch); the ramp current's mismatch is
ic_source's (its fig05).

Data: data/adc4_levels.csv (ramp_simple/data/adc4_levels.csv of runs/ramp-simple/20261118T211331Z).
"""
import json
import os

import style

style.set_block(__file__)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from style import BLUE, FS_S, FS_T, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
A = np.genfromtxt(os.path.join(D, "adc4_levels.csv"), delimiter=",", names=True)
R = json.load(open(os.path.join(D, "record.json")))

fig, ax = plt.subplots(1, 2, figsize=(15, 4.8), gridspec_kw=dict(wspace=0.28))
a = ax[0]
a.plot(A["pos"], A["err_ideal_lsb"], "s--", color=GREY, ms=4, lw=1.0, label="ideal ramp (cells, references)")
a.plot(A["pos"], A["err_real_lsb"], "o-", color=ORANGE, ms=4, lw=1.4, label="ramp_simple")
a.set_xlabel("input position (LSB above the reset level)")
a.set_ylabel("input-referred error (LSB)")
a.legend(loc="lower left", fontsize=FS_T, frameon=False)
a.set_title("(a) four cells, 32 levels, typical", fontsize=FS_S, loc="left")

b = ax[1]
b.plot(A["pos"], A["ramp_resid_lsb"], "o-", color=ORANGE, ms=4, lw=1.4)
for s in (-1, 1):
    b.axhline(0.30 * s, color=RED, lw=1.0, ls="--")
b.text(5, 0.31, "gate ±0.30 LSB (ADR 0025)", color=RED, fontsize=FS_T, va="bottom")
b.set_ylim(-0.4, 0.4)
b.set_xlabel("input position (LSB above the reset level)")
b.set_ylabel("ramp share after gain + offset (LSB)")
b.set_title("(b) INL in the conversion %.3f LSB; gain %+.3f %%, offset %+.3f LSB"
            % (R["adc4_ramp_inl_lsb"], R["adc4_ramp_gain_err_pct"], R["adc4_ramp_offset_lsb"]),
            fontsize=FS_S, loc="left")
save_fig(fig, "ramp_simple_05_conversion")
