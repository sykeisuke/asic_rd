"""Typical start-up waveforms of bias_gen for the slides (container only).

Re-simulates the startup bench of ../../bias_gen/verify_bg.py with the deck
builder it uses itself (verify_bg.startup_deck, bg.netlist, the consumer
diodes), at typical / 27 C / res_typical, and only adds a `wrdata` line so the
waveforms land in this folder's work/. Cases: the 100 ns and 10 us supply
ramps, the forced dead state released at 10 us, and the same dead state with
the kick device removed (the control that must stay dead).

    ../../bias_gen/container.sh 'python3 /foss/designs/mixed_signal/block_report/bias_gen/waves.py'

The record of these cases (their final currents and t90) is the bias-gen run;
this script writes waveforms only and judges nothing.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = os.path.join(HERE, "..", "..", "bias_gen")
sys.path.insert(0, BLOCK)
import bg  # noqa: E402
import verify_bg as V  # noqa: E402

WORK = os.path.join(HERE, "work", "waves")
CELL = ("typical", 27.0, "res_typical")
VECS = "v(vdd) v(nb) v(pb) v(su) @m.xg.xmn1.m0[id] i(vmc0) i(vmr) i(vmv)"


def main():
    os.makedirs(WORK, exist_ok=True)
    dut = os.path.join(WORK, "gen_x.spice")
    dutnk = os.path.join(WORK, "gen_x_nokick.spice")
    open(dut, "w").write(bg.netlist(V.SIZ, "bias_gen_v2x", export=True))
    open(dutnk, "w").write(bg.netlist(V.SIZ, "bias_gen_v2x", export=True, kick=False))
    for case in ("ramp100n", "ramp10u", "dead", "dead_nokick"):
        deck = V.startup_deck(*CELL, case, dutnk if case == "dead_nokick" else dut)
        out = os.path.join(WORK, f"wave_{case}.txt")
        deck = deck.replace("quit\n.endc", f"set wr_singlescale\nset wr_vecnames\nwrdata {out} {VECS}\nquit\n.endc")
        txt = bg.run(os.path.join(WORK, case), deck, timeout=900)
        ok = os.path.exists(out)
        print(f"{case}: {'wrote ' + out if ok else 'NO WAVEFORM; ' + bg.first_error(txt)}")


if __name__ == "__main__":
    main()
