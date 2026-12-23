"""Extract the latch records into compact files under data/ (figures read only these).

Sources (read-only):
  runs/latch/20261119T003808Z/metrics.json     the cited full record (56/56, every default phase)
  mixed_signal/latch/data/{drive,drive_tspc,explore,slew,aperture,kick}.csv   that record's tables
  mixed_signal/latch/work/drive_typ/out.csv    the typical drive waveform of that record
                                               (written 2026-11-19T00:38Z, inside the run;
                                               tb_kick there uses the previous 12-device comparator)
  the newest runs/latch/<stamp>/metrics.json that carries the opt-in `pvt` phase
  (meas_pvt_*), with mixed_signal/latch/data/pvt.csv, pvt_aperture.csv and the six
  typical waveforms work/pvt_apwave_*/out.csv it wrote
Writes:
  data/record.json, data/record_pvt.json
  data/*.csv copies, data/wave_drive_typ.npz (380-1000 ns), data/wave_aperture.npz

Run (host venv):  python extract.py
"""
import glob
import json
import os
import shutil

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLK = os.path.join(ROOT, "mixed_signal", "latch")
RUN = "20261119T003808Z"
DATA = os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)


def record(stamp):
    m = json.load(open(os.path.join(ROOT, "runs", "latch", stamp, "metrics.json")))
    return {"run": "runs/latch/%s" % stamp, "pass": m["pass"],
            "n_pass": sum(1 for c in m["checks"] if c.startswith("PASS")),
            "n_fail": sum(1 for c in m["checks"] if c.startswith("FAIL")),
            "metrics": m["metrics"], "checks": m["checks"], "reports": m["reports"]}


def load(p, want, t0, t1):
    with open(p) as h:
        names = h.readline().split()
    a = np.loadtxt(p, skiprows=1, usecols=[names.index(n) for n in want])
    keep = np.concatenate(([True], np.diff(a[:, 0]) > 0))
    a = a[keep]
    m = (a[:, 0] >= t0) & (a[:, 0] <= t1)
    return a[m]


def main():
    json.dump(record(RUN), open(os.path.join(DATA, "record.json"), "w"), indent=1)
    for f in ("drive.csv", "drive_tspc.csv", "explore.csv", "slew.csv", "aperture.csv", "kick.csv"):
        shutil.copy(os.path.join(BLK, "data", f), os.path.join(DATA, f))
    a = load(os.path.join(BLK, "work", "drive_typ", "out.csv"), ["time", "v(clk)", "v(d)", "v(q)", "i(vdvdd)"],
             380e-9, 1000e-9)
    np.savez_compressed(os.path.join(DATA, "wave_drive_typ.npz"), time=a[:, 0], clk=a[:, 1].astype(np.float32),
                        d=a[:, 2].astype(np.float32), q=a[:, 3].astype(np.float32),
                        i_dvdd=a[:, 4].astype(np.float32))
    print("drive_typ waveform: %d points" % len(a))

    # the opt-in PVT phase: newest record that has it
    pv = []
    for p in sorted(glob.glob(os.path.join(ROOT, "runs", "latch", "2*", "metrics.json"))):
        try:
            m = json.load(open(p))
        except (OSError, ValueError):
            continue
        if "meas_pvt_tcq_max_ns" in m.get("metrics", {}):
            pv.append(os.path.basename(os.path.dirname(p)))
    if not pv:
        print("no PVT record yet")
        return
    json.dump(record(pv[-1]), open(os.path.join(DATA, "record_pvt.json"), "w"), indent=1)
    for f in ("pvt.csv", "pvt_aperture.csv"):
        shutil.copy(os.path.join(BLK, "data", f), os.path.join(DATA, f))
    waves = {}
    for p in sorted(glob.glob(os.path.join(BLK, "work", "pvt_apwave_*", "out.csv"))):
        off = os.path.basename(os.path.dirname(p)).replace("pvt_apwave_", "")
        a = load(p, ["time", "v(clk)", "v(d)", "v(q)"], 110e-9, 190e-9)
        waves["t_" + off], waves["q_" + off] = a[:, 0], a[:, 3].astype(np.float32)
        waves["clk_" + off], waves["d_" + off] = a[:, 1].astype(np.float32), a[:, 2].astype(np.float32)
    np.savez_compressed(os.path.join(DATA, "wave_aperture.npz"), **waves)
    print("PVT record runs/latch/%s, %d aperture waveforms" % (pv[-1], len(waves) // 4))


if __name__ == "__main__":
    main()
