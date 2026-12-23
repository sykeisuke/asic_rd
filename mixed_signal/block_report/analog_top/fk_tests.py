"""fk_tests -- data access of the slides f05..f08 (the input tests of the reference): data/f_tests.json and
f_tests_wave.npz, written by extract_f_tests.py from the record of `analog-top-pex-stim`."""
import os

import numpy as np

import fk

T = fk.load("f_tests.json")
M = T["m"]
LEVELS = ("16p5", "80p5", "160p5", "240p5")
C_HOLD = 54.52e-15
CELL = ("#1F6FB2", "#C77700", "#2E7D4F", "#7A3E9D")       # cells 0..3


def wave():
    return np.load(os.path.join(fk.DATA, "f_tests_wave.npz"))


def d_cases():
    """(label, key) of the nine slow cases after layout: the eight of test D and the earlier failing record."""
    out = []
    for temp in (0, 27, 85):
        for vdd in ("3.0", "3.3", "3.6"):
            k = "d_spread_lsb_slow_ss_%d_%s" % (temp, vdd.replace(".", "_"))
            v = M["base_spread_lsb"] if (temp, vdd) == (85, "3.0") else M.get(k)
            out.append((temp, vdd, v, T["sch_ss"]["%d_%s" % (temp, vdd)]))
    return out


def sine_points(t="c"):
    """(phase of the sample in degrees, cell, residual of the common fit, VREF off at the clock edge in mV)"""
    pts = []
    for ph in (0, 45, 90, 135):
        for k in range(4):
            n = "sine_%d_c%d" % (ph, k)
            if "%s_res_%s_lsb" % (t, n) in M:
                pts.append(((ph + 180 * k) % 360, k, M["%s_res_%s_lsb" % (t, n)], M["%s_low_%s_mv" % (t, n)]))
    return pts
