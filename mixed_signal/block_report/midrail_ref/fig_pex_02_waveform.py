"""midref_pex_02_waveform -- S0' (netlist S2) kick and recovery waveforms (Pre-layout vs PEX).

Compares typical / 27 C / 3.3 V sinking (case 1, -89.8 fC) and sourcing (case 2, +80.7 fC)
S0' events on V_REF and the internal divider tap (vin), demonstrating -9.8% lower V_REF peak
and -22.2% lower tap disturbance under PEX with 12.0 ns settling (<< 250 ns gate).
"""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import style  # noqa: E402
style.set_block(__file__)
from style import BLUE, FILL_GREEN, FS_S, FS_T, GREEN, GREY, INK, ORANGE, RED, save_fig  # noqa: E402

D = os.path.join(HERE, "data")
S = json.load(open(os.path.join(D, "summary_pex.json")))
def _d(k, c):   # PEX vs Pre in %
    return 100 * (S["pex"]["kick"][c][k] / S["pre"]["kick"][c][k] - 1)


TS = max(S["pex"]["kick"][c]["ts_ns"] for c in ("typ_c1", "typ_c2"))
EPS_MV = (1.5 / 256) / 2 * 1e3  # 2.930 mV = 1/2 LSB

pre1 = np.loadtxt(os.path.join(D, "pre_wave_kick_c1.csv"), delimiter=",", skiprows=1)
pre2 = np.loadtxt(os.path.join(D, "pre_wave_kick_c2.csv"), delimiter=",", skiprows=1)
pex1 = np.loadtxt(os.path.join(D, "pex_wave_kick_c1.csv"), delimiter=",", skiprows=1)
pex2 = np.loadtxt(os.path.join(D, "pex_wave_kick_c2.csv"), delimiter=",", skiprows=1)

fig, axs = plt.subplots(1, 3, figsize=(17.5, 5.2), gridspec_kw=dict(wspace=0.28))

# (a) V_REF excursion during S0' kick (both charge directions, -2..35 ns)
ax = axs[0]
ax.axhspan(-EPS_MV, EPS_MV, color=FILL_GREEN, zorder=0, label=f"±½ LSB (±{EPS_MV:.2f} mV)")
ax.axhline(EPS_MV, color=GREEN, lw=0.8, ls="--")
ax.axhline(-EPS_MV, color=GREEN, lw=0.8, ls="--")
ax.plot(pre1[:, 0], pre1[:, 1], color=BLUE, lw=1.4, ls="--", alpha=0.85,
        label=f"Pre c1 sink ({S['pre']['kick']['typ_c1']['pk_mv']:.1f} mV, {S['pre']['kick']['typ_c1']['ts_ns']:.1f} ns)")
ax.plot(pex1[:, 0], pex1[:, 1], color=BLUE, lw=2.0,
        label=f"PEX c1 sink ({S['pex']['kick']['typ_c1']['pk_mv']:.1f} mV, {S['pex']['kick']['typ_c1']['ts_ns']:.1f} ns)")
ax.plot(pre2[:, 0], pre2[:, 1], color=ORANGE, lw=1.4, ls="--", alpha=0.85,
        label=f"Pre c2 src ({S['pre']['kick']['typ_c2']['pk_mv']:.1f} mV, {S['pre']['kick']['typ_c2']['ts_ns']:.1f} ns)")
ax.plot(pex2[:, 0], pex2[:, 1], color=ORANGE, lw=2.0,
        label=f"PEX c2 src ({S['pex']['kick']['typ_c2']['pk_mv']:.1f} mV, {S['pex']['kick']['typ_c2']['ts_ns']:.1f} ns)")
ax.axvline(0, color=GREY, lw=0.9, ls=":")
ax.set_xlim(-2, 32)
ax.set_ylim(-210, 225)
ax.set_xlabel("time from S0′ closing [ns]", fontsize=FS_S)
ax.set_ylabel("$V_{REF} - V_{REF,0}$ [mV]", fontsize=FS_S)
ax.set_title("(a) $V_{REF}$ kick: PEX peak %+.0f%% (%.1f vs %.1f mV)" % (_d("pk_mv", "typ_c1"), S["pex"]["kick"]["typ_c1"]["pk_mv"], S["pre"]["kick"]["typ_c1"]["pk_mv"]), fontsize=FS_S, loc="left")
ax.legend(fontsize=FS_T - 1.5, frameon=False, loc="upper right")
ax.grid(True, color="#E6E6E6", lw=0.6)

# (b) Settling tail zoom (log |ΔV_REF| vs time, 0..60 ns)
ax = axs[1]
ax.axhline(EPS_MV, color=RED, lw=1.3, ls="--", label=f"½ LSB gate ({EPS_MV:.2f} mV)")
for arr, col, ls, lw, lab in (
    (pre1, BLUE, "--", 1.4, "Pre c1 sink"),
    (pex1, BLUE, "-",  2.0, "PEX c1 sink"),
    (pre2, ORANGE, "--", 1.4, "Pre c2 src"),
    (pex2, ORANGE, "-",  2.0, "PEX c2 src"),
):
    m = (arr[:, 0] >= 0.0) & (arr[:, 0] <= 60.0)
    ax.semilogy(arr[m, 0], np.maximum(np.abs(arr[m, 1]), 1e-4), color=col, ls=ls, lw=lw, label=lab)
ax.set_xlim(0, 50)
ax.set_ylim(1e-3, 300)
ax.set_xlabel("time from S0′ closing [ns]", fontsize=FS_S)
ax.set_ylabel("|$V_{REF} - V_{REF,0}$| [mV]", fontsize=FS_S)
ax.set_title("(b) Settling tail: %.1f ns typ (250 ns gate, %.0f× margin)" % (TS, 250 / TS), fontsize=FS_S, loc="left")
ax.legend(fontsize=FS_T - 1.2, frameon=False, loc="upper right")
ax.grid(True, which="both", color="#E6E6E6", lw=0.5)

# (c) Internal divider tap (vin) disturbance during S0' kick
ax = axs[2]
ax.plot(pre1[:, 0], pre1[:, 2], color=BLUE, lw=1.4, ls="--", alpha=0.85,
        label=f"Pre c1 tap ({S['pre']['kick']['typ_c1']['tap_pk_mv']:.1f} mV)")
ax.plot(pex1[:, 0], pex1[:, 2], color=BLUE, lw=2.0,
        label=f"PEX c1 tap ({S['pex']['kick']['typ_c1']['tap_pk_mv']:.1f} mV, {_d('tap_pk_mv', 'typ_c1'):+.0f}%)")
ax.plot(pre2[:, 0], pre2[:, 2], color=ORANGE, lw=1.4, ls="--", alpha=0.85,
        label=f"Pre c2 tap ({S['pre']['kick']['typ_c2']['tap_pk_mv']:.1f} mV)")
ax.plot(pex2[:, 0], pex2[:, 2], color=ORANGE, lw=2.0,
        label=f"PEX c2 tap ({S['pex']['kick']['typ_c2']['tap_pk_mv']:.1f} mV, {_d('tap_pk_mv', 'typ_c2'):+.0f}%)")
ax.axvline(0, color=GREY, lw=0.9, ls=":")
ax.axhline(0, color=INK, lw=0.6)
ax.set_xlim(-2, 45)
ax.set_ylim(-55, 55)
ax.set_xlabel("time from S0′ closing [ns]", fontsize=FS_S)
ax.set_ylabel("divider tap $V_{in} - V_{in,0}$ [mV]", fontsize=FS_S)
ax.set_title("(c) Divider tap $V_{in}$: %+.0f / %+.0f%% disturbance" % (_d("tap_pk_mv", "typ_c1"), _d("tap_pk_mv", "typ_c2")), fontsize=FS_S - 0.3, loc="left")
ax.legend(fontsize=FS_T - 1.3, frameon=False, loc="upper right")
ax.grid(True, color="#E6E6E6", lw=0.6)

for ax in axs:
    ax.tick_params(labelsize=FS_T)

save_fig(fig, "midref_pex_02_waveform")
