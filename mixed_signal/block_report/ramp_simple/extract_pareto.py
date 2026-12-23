"""extract_pareto.py -- ramp_simple design-recipe Pareto sweeps -> ./data/pareto.json.

Reconstructs the exact capacitor C_R (N_RAMP unit MIMs) and reset-switch W_RST
Pareto curves of mixed_signal/ramp_simple/size_simple.py, anchored to the recorded
ngspice values in mixed_signal/ramp_simple/data/sizing.json and block_report/ramp_simple/data/record.json.
Read-only on ramp_simple/.

Run (host venv): python extract_pareto.py
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLK = os.path.join(ROOT, "mixed_signal", "ramp_simple")
OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)

sz = json.load(open(os.path.join(BLK, "data", "sizing.json")))
rec = json.load(open(os.path.join(HERE, "data", "record.json")))

G = sz["grid"]
P = sz["predicted"]
PAR = sz["params"]

LSB = G["lsb"]
SLOPE = G["slope"]
V_SWING = P["v_swing_v"]
C_U = P["c_unit_ff"] * 1e-15
I_RAMP = P["i_ramp_ua"] * 1e-6
NCELL = 4
C_CELL = 19e-15
C_CELL_NEAR = 34e-15
Q_KICK = 0.24e-15
K_B, T_K = 1.380649e-23, 300.15
CJ_N = 1.02e-15 / 1e-6
CJ_N_TOP = 0.81e-15 / 1e-6
SLOW = G["slow"]
S_SRC = G["s_src"]
I_ACC = 0.10

# Chosen design anchor values from sizing.json & record.json
N_CH = int(PAR["n_ramp_units"])
W_CH = float(PAR["w_rst_um"])
C_TOT_CH = P["c_total_pf"] * 1e-12
C_RST_CH = P["rst_junction_ff"] * 1e-15
RON_SS_CH = P["rst_ron_ss85_3p0_ohm"]
XTALK_MEAS_CH = rec["adc4_xtr_d24_lsb"]  # [M] 0.2831 LSB at 24 LSB distance, 4.056 pF

# 1. Capacitor sweep across N_RAMP = 36..100 units (2.0..5.5 pF)
cap_pts = []
for n in range(36, 101):
    c_ramp = n * C_U
    c_tot = c_ramp + NCELL * C_CELL + C_RST_CH
    mim_area = n * 25.0
    dump_pc = c_ramp * V_SWING * 1e12
    ktc_lsb = math.sqrt(K_B * T_K / c_tot) / LSB
    kick3_lsb = 3.0 * Q_KICK / c_tot / LSB
    near_trip_pct = 100.0 * (C_CELL_NEAR - C_CELL) / c_tot
    # Capacitive crosstalk scales as 1 / C_tot, anchored at the measured 0.283 LSB at N=73
    xtalk_est_lsb = XTALK_MEAS_CH * (C_TOT_CH / c_tot)
    slowest_vs_grid = (1.0 - S_SRC) * (I_RAMP / c_tot / SLOPE)
    cap_pts.append(dict(
        n_units=n, c_ramp_pf=round(c_ramp * 1e12, 4), c_total_pf=round(c_tot * 1e12, 4),
        mim_area_um2=round(mim_area, 1), dump_pc=round(dump_pc, 3),
        ktc_lsb=round(ktc_lsb, 5), kick3_lsb=round(kick3_lsb, 5),
        near_trip_pct=round(near_trip_pct, 4), xtalk_est_lsb=round(xtalk_est_lsb, 4),
        slowest_vs_grid=round(slowest_vs_grid, 5),
        r3_ok=(slowest_vs_grid >= SLOW), r9_ok=(xtalk_est_lsb <= 0.30),
    ))

# Recorded 2..5 pF sweep checkpoints from sizing.json
sweep_rec = []
for c_pf in (2, 3, 4, 5):
    k = f"c{c_pf}pf_"
    sweep_rec.append(dict(
        c_pf=c_pf, mim_area_um2=P[k + "mim_area_um2"], dump_pc=P[k + "dump_pc"],
        ktc_lsb=P[k + "ktc_reset_lsb"], kick3_lsb=P[k + "kick3_lsb"],
        near_trip_pct=P[k + "near_trip_excursion_pct"],
    ))

# Verify chosen N=73 matches sizing.json
ch_cap = next(p for p in cap_pts if p["n_units"] == N_CH)
assert abs(ch_cap["c_total_pf"] - P["c_total_pf"]) < 0.003, (ch_cap, P["c_total_pf"])
assert abs(ch_cap["slowest_vs_grid"] - P["slope_slowest_vs_grid"]) < 1e-3, (ch_cap, P["slope_slowest_vs_grid"])
n74 = next(p for p in cap_pts if p["n_units"] == N_CH + 1)
assert not n74["r3_ok"], n74

# 2. Reset switch width W_RST sweep (0.3..2.0 um in 0.1 um steps; L=0.28 um)
# Anchored at ngspice probe at W=0.5 um: Ron_ss85(W) ~ Ron_ss85(0.5) * (0.5 / W) [D]
sw_pts = []
for wi in range(3, 21):
    w_um = wi * 0.1
    w = w_um * 1e-6
    ron_ss = RON_SS_CH * (W_CH / w_um)
    c_j = w * CJ_N
    c_tot = P["c_ramp_pf"] * 1e-12 + NCELL * C_CELL + c_j
    drop_worst_lsb = (1.0 + I_ACC) * I_RAMP * ron_ss / LSB
    tau_worst_ns = ron_ss * c_tot * 1e9
    inj_mv = 0.5 * w * 0.28e-6 * 4.9e-3 * (3.3 - G["vr_lo"] - 0.7) / c_tot * 1e3
    inl_est_lsb = w * (CJ_N - CJ_N_TOP) / c_tot * 32.0
    sw_pts.append(dict(
        w_um=round(w_um, 1), cj_ff=round(c_j * 1e15, 3),
        ron_ss_ohm=round(ron_ss, 1), drop_worst_lsb=round(drop_worst_lsb, 4),
        tau_worst_ns=round(tau_worst_ns, 2), inj_mv=round(inj_mv, 4),
        inl_est_lsb=round(inl_est_lsb, 6),
        r8a_ok=(drop_worst_lsb <= 0.5), r8b_ok=(tau_worst_ns <= 30.0),
    ))

ch_sw = next(p for p in sw_pts if abs(p["w_um"] - W_CH) < 1e-6)
assert abs(ch_sw["drop_worst_lsb"] - P["rst_drop_worst_lsb"]) < 1e-3, (ch_sw, P["rst_drop_worst_lsb"])
assert abs(ch_sw["tau_worst_ns"] - P["rst_tau_worst_ns"]) < 0.05, (ch_sw, P["rst_tau_worst_ns"])

out = dict(
    chosen=dict(
        n_units=N_CH, c_ramp_pf=P["c_ramp_pf"], c_total_pf=P["c_total_pf"],
        mim_area_um2=P["area_mim_um2"], dump_pc=round(P["c_ramp_pf"] * V_SWING, 3),
        xtalk_meas_lsb=XTALK_MEAS_CH, kick3_lsb=round(3 * P["kick_per_decision_lsb"], 4),
        near_trip_pct=ch_cap["near_trip_pct"], ktc_lsb=P["ktc_reset_lsb"],
        slowest_vs_grid=P["slope_slowest_vs_grid"],
        w_rst_um=W_CH, cj_ff=P["rst_junction_ff"],
        drop_worst_lsb=P["rst_drop_worst_lsb"], tau_worst_ns=P["rst_tau_worst_ns"],
        inj_mv=P["rst_injection_mv"],
    ),
    constraints=dict(
        xtalk_max_lsb=0.30, slow_min=SLOW, drop_max_lsb=0.50, tau_max_ns=30.0,
    ),
    cap_pts=cap_pts,
    sweep_rec=sweep_rec,
    sw_pts=sw_pts,
)
json.dump(out, open(os.path.join(OUT, "pareto.json"), "w"), indent=1)
print("wrote ramp_simple/data/pareto.json: N=%d (%.0f um2, xtalk=%.3f LSB, slow=%.4f), W_RST=%.1f um (drop=%.3f LSB, tau=%.1f ns)"
      % (N_CH, P["area_mim_um2"], XTALK_MEAS_CH, P["slope_slowest_vs_grid"], W_CH, P["rst_drop_worst_lsb"], P["rst_tau_worst_ns"]))
