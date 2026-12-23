"""Typical S0' kick waveforms of midref for the slides (container only).

Re-simulates ../../midrail_ref/tb_kick.spice (the S2 = S0' event of one cell
on the one output, both charge directions) at typical / 27 C / 3.3 V with the
ideal 12.36 uA bias, filled by the block's own bench helpers (bench.fill,
verify.kick_subs), and only adds `wrdata` lines so the waveforms land in
this folder's work/.

    ../../midrail_ref/container.sh 'python3 /foss/designs/mixed_signal/block_report/midrail_ref/waves.py'

The record of this case (peak, return to 1/2 LSB, charge) is the midrail-ref
run; this script writes waveforms only and judges nothing.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = os.path.join(HERE, "..", "..", "midrail_ref")
sys.path.insert(0, BLOCK)
import bench as S  # noqa: E402
import verify as V  # noqa: E402

WORK = os.path.join(HERE, "work", "waves")
VECS = "v(vref) v(top) v(bot) i(vsns)"


def main():
    d = os.path.join(WORK, "kick_typ")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, ".spiceinit"), "w").write("set num_threads=1\n")
    shutil.copy(os.path.join(BLOCK, "midref.spice"), os.path.join(d, "dut.spice"))
    deck = S.fill("tb_kick.spice", V.kick_subs(S.I_F, ("typical", 27, 3.3)))
    hdr = "set wr_singlescale\nset wr_vecnames\n"
    w1 = os.path.join(d, "wave_c1.txt")
    w2 = os.path.join(d, "wave_c2.txt")
    assert deck.count("alterparam TOP0") == 1 and deck.count("\nquit\n") == 1
    deck = deck.replace("alterparam TOP0", f"{hdr}wrdata {w1} {VECS}\nalterparam TOP0")
    deck = deck.replace("\nquit\n", f"\n{hdr}wrdata {w2} {VECS}\nquit\n")
    open(os.path.join(d, "kick.spice"), "w").write(deck)
    txt = S.ngspice(d, "kick.spice")
    r = S.grab(txt)
    for k in sorted(r):
        print(f"{k} = {r[k]:.6g}")
    for w in (w1, w2):
        print(("wrote " if os.path.exists(w) else "NO WAVEFORM ") + w)


if __name__ == "__main__":
    main()
