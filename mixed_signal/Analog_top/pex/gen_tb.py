#!/usr/bin/env python3
"""gen_tb.py -- write the post-layout functional bench of analog_top as one
self-contained deck set (the package run_mars.sh sends to Mars).

    python3 gen_tb.py --dut schematic|<netlist> --probes <probes.tsv>
                      --case tt_27_3.3 --pdk-root /path/to/pdk
                      --stdcell <gf180mcu_as_sc_mcu7t3v3.spice> --out <dir>
                      [--top <subckt name in the netlist>] [--stim <input>]

The bench IS ../tb_analog_top.spice + ../tb_params.inc + ../tb_measure.inc
(the `func` phase of analog-top): they are read here and rewritten, never
copied by hand. What changes, and nothing else:

  tb_pex.spice     tb_analog_top.spice with the model path (--pdk-root), the
                   case's model sections and `.temp`, and the four includes
                   made relative: stdcell.spice, dut.spice, tb_params.inc,
                   tb_measure.inc
  dut.spice        the DUT: ../analog_top.spice (--dut schematic) or the given
                   netlist. It must define `.subckt analog_top` with the
                   macro's port order; a netlist whose top has another name
                   (--top) or port order gets a one-line wrapper subckt
  tb_params.inc    unchanged at 3.3 V; at another supply VDD and the
                   ratiometric LSB grid, as ../pvt_bench.py
  tb_measure.inc   `.save all ...` replaced by the vectors the measures and
                   wrdata read (no `.save all`: memory and data size), every
                   probe of an internal node renamed through the probe map,
                   measures and wrdata columns of unavailable optional probes
                   removed. Accuracy settings (.options, .tran) untouched.
  columns.txt      the canonical name of every wrdata column, in order, then
                   `# dropped <name>` lines (run_mars.sh restores the header
                   the reducer expects from this)
  job.env          the three times the decimator needs (T_FINE1, T_FINE2, TSTOP)
  gen_report.txt   `REPORT:` lines: DUT, sha256, case, dropped probes / measures

Input (--stim, default `base` = the bench's own four levels, nothing changed).
The other inputs are the tests of the reference between samples (README.md,
"Input variants"); they change the POS0..3 lines of tb_params.inc and, for
the sine, the VVIN line of the bench, and nothing else:
  equal:<pos>        four equal, steady inputs at <pos> LSB above VR_LO
  step:<pos0>:<pos>  cell 0 samples <pos0>, then ONE step (at TS0 + TSTEP) to
                     <pos>, which cells 1..3 sample 30 / 80 / 130 ns later
  sine:<deg>         10 MHz sine, 16.5 .. 240.5 LSB (the bench's range), phase
                     <deg> at TS0; POS_k = the sine at the clock edge TS_k

Probe map (--probes): one row per vector of tb_measure.inc that lies inside
the macro: `<canonical vector>  <must|opt>  <vector in this DUT | ->`.
A `must` probe cannot be `-`; a vector of tb_measure.inc that has no row stops
the generator (a new measure in the bench needs a row in every map).
"""
import argparse
import hashlib
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = os.path.dirname(HERE)
CONT = "/foss/designs/mixed_signal/Analog_top"
PORTS = "vin ramp_rst cnt_clk acq q0 q1 q2 q3 avdd avss dvdd dvss".split()
CORNERS = {"tt": "typical", "typical": "typical", "ss": "ss", "ff": "ff", "sf": "sf", "fs": "fs"}
TOKEN = re.compile(r"@[a-z0-9_.\[\]]+?\[[a-z]+\]|\b[vi]\([^()\s]+\)", re.I)
SUFFIX = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3}


def die(msg):
    sys.exit("FAIL: gen_tb: " + msg)


def sub1(text, old, new):
    if text.count(old) != 1:
        die("expected exactly one %r in the bench" % old)
    return text.replace(old, new)


def read(path):
    with open(path) as f:
        return f.read()


def load_probes(path):
    """canonical -> (class, dut vector or None)"""
    pm = {}
    for n, line in enumerate(read(path).splitlines(), 1):
        s = line.split("#", 1)[0].split()
        if not s:
            continue
        if len(s) != 3 or s[1] not in ("must", "opt"):
            die("%s:%d: want `<canonical> <must|opt> <vector|->`" % (path, n))
        key, cls, tgt = s[0].lower(), s[1], s[2].lower()
        if key in pm:
            die("%s:%d: %s twice" % (path, n, key))
        if tgt == "-":
            if cls == "must":
                die("%s:%d: must-have probe %s has no vector in this DUT" % (path, n, key))
            tgt = None
        elif not TOKEN.fullmatch(tgt):
            die("%s:%d: %r is not a vector (v(node), i(source) or @dev[par])" % (path, n, tgt))
        pm[key] = (cls, tgt)
    return pm


def is_internal(tok):
    return "xdut" in tok.lower()


def num(s):
    s = s.strip()
    return float(s[:-1]) * SUFFIX[s[-1]] if s[-1] in SUFFIX else float(s)


def param(par, name):
    m = re.search(r"^\.param %s=(\S+)$" % name, par, re.M)
    if not m:
        die("no plain .param %s in tb_params.inc" % name)
    return num(m.group(1))


SINE_F, SINE_MID, SINE_AMP = 10e6, 128.5, 112.0


def stim_apply(t, p, stim, ts):
    """the bench text and the parameter text for the input variant `stim`"""
    if stim == "base":
        return t, p, "the bench's own (four levels, a step after each sample)"
    f = stim.split(":")
    try:
        a = [float(x) for x in f[1:]]
    except ValueError:
        die("stim %r: numbers expected" % stim)
    if f[0] == "equal" and len(a) == 1:
        pos, note = [a[0]] * 4, "four equal, steady inputs at %g LSB above VR_LO" % a[0]
    elif f[0] == "step" and len(a) == 2:
        pos, note = [a[0]] + [a[1]] * 3, "one step %g -> %g LSB at TS0 + TSTEP, cells 1..3 sample the second level" % (a[0], a[1])
    elif f[0] == "sine" and len(a) == 1:
        pos = [SINE_MID + SINE_AMP * math.sin(math.radians(a[0]) + 2 * math.pi * SINE_F * (x - ts[0])) for x in ts]
        if abs(SINE_F * ts[0] - round(SINE_F * ts[0])) > 1e-6:
            die("TS0 is not a whole number of sine periods: the phase at TS0 would not be --stim's")
        note = "%g MHz sine, %g .. %g LSB above VR_LO, phase %g deg at TS0" % (
            SINE_F / 1e6, SINE_MID - SINE_AMP, SINE_MID + SINE_AMP, a[0])
        m = re.findall(r"^VVIN vin 0 PWL\([^\n]*\n", t, re.M)
        if len(m) != 1:
            die("expected one `VVIN vin 0 PWL(...)` line in the bench")
        t = t.replace(m[0], "VVIN vin 0 SIN({VR_LO+%r*LSB} {%r*LSB} %r 0 0 %r)\n" % (SINE_MID, SINE_AMP, SINE_F, a[0]))
    else:
        die("stim %r: want base, equal:<pos>, step:<pos0>:<pos> or sine:<deg>" % stim)
    if min(pos) < 0 or max(pos) > 254:
        die("stim %r: a level outside 0 .. 254 LSB" % stim)
    for k in range(4):
        p, n = re.subn(r"^\.param POS%d=\S+$" % k, ".param POS%d=%.9g" % (k, pos[k]), p, flags=re.M)
        if n != 1:
            die("no plain .param POS%d in tb_params.inc" % k)
    return t, p, note


def dut_text(args):
    """the DUT file's text for dut.spice, its source path and a note"""
    if args.dut == "schematic":
        src = os.path.join(BLOCK, "analog_top.spice")
        return read(src), src, "schematic (analog_top.spice)"
    src = os.path.abspath(args.dut)
    if not os.path.isfile(src):
        die("DUT netlist %s not found" % src)
    text = read(src)
    # join continuation lines to read the .subckt headers
    flat = re.sub(r"\n\+", " ", text)
    heads = {m.group(1).lower(): m.group(2).lower().split()
             for m in re.finditer(r"^\.subckt\s+(\S+)([^\n]*)", flat, re.I | re.M)}
    top = (args.top or "analog_top").lower()
    if top not in heads:
        die("%s defines no .subckt %s (subckts: %s); give TOP=<name>" % (src, top, " ".join(sorted(heads)) or "none"))
    ports = [p for p in heads[top] if "=" not in p]
    note = "%s (subckt %s)" % (src, top)
    if top == "analog_top" and ports == PORTS:
        return text, src, note
    if sorted(ports) != sorted(PORTS):
        die("subckt %s of %s has ports [%s]; the macro's are [%s]" % (top, src, " ".join(ports), " ".join(PORTS)))
    inner = top if top != "analog_top" else "analog_top_ext"
    if top == "analog_top":
        text = re.sub(r"^(\.subckt\s+)analog_top\b", r"\1analog_top_ext", text, count=1, flags=re.I | re.M)
    wrap = ("\n* wrapper written by gen_tb.py: the macro's name and port order; the\n"
            "* netlist's nodes are xdut.xw.<net> in the probe map\n"
            ".subckt analog_top %s\nXW %s %s\n.ends analog_top\n" % (" ".join(PORTS), " ".join(ports), inner))
    return text + wrap, src, note + ", wrapped: its nodes are xdut.xw.<net>"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dut", required=True)
    ap.add_argument("--top", default="")
    ap.add_argument("--probes", required=True)
    ap.add_argument("--case", default="tt_27_3.3")
    ap.add_argument("--pdk-root", default="/foss/pdks")
    ap.add_argument("--stdcell", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stim", default="base")
    args = ap.parse_args()

    try:
        c, temp, vdd = args.case.split("_")
        corner, temp, vdd = CORNERS[c], float(temp), float(vdd)
    except (ValueError, KeyError):
        die("case %r: want <tt|ss|ff|sf|fs>_<temp C>_<vdd>, e.g. ss_85_3.0" % args.case)

    tb = read(os.path.join(BLOCK, "tb_analog_top.spice"))
    par = read(os.path.join(BLOCK, "tb_params.inc"))
    mea = read(os.path.join(BLOCK, "tb_measure.inc"))
    pm = load_probes(args.probes)
    dut, dut_src, dut_note = dut_text(args)
    report = []

    # ------------------------------------------------------------ the deck
    rc = {"ss": "res_ss", "ff": "res_ff"}.get(corner, "res_typical")
    mc = {"ss": "mimcap_ss", "ff": "mimcap_ff"}.get(corner, "mimcap_typical")
    t = tb
    t = sub1(t, "sm141064.ngspice typical\n", "sm141064.ngspice %s\n" % corner)
    t = sub1(t, "sm141064.ngspice res_typical\n", "sm141064.ngspice %s\n" % rc)
    t = sub1(t, "sm141064.ngspice mimcap_typical\n", "sm141064.ngspice %s\n" % mc)
    t = sub1(t, ".include /foss/pdk_libs/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/spice/gf180mcu_as_sc_mcu7t3v3.spice\n",
             ".include stdcell.spice\n")
    t = sub1(t, ".include %s/analog_top.spice\n" % CONT, ".include dut.spice\n")
    t = sub1(t, ".include %s/tb_params.inc\n" % CONT, ".include tb_params.inc\n.temp %g\n" % temp)
    t = sub1(t, ".include %s/tb_measure.inc\n" % CONT, ".include tb_measure.inc\n")
    if "/foss/pdks/" not in t:
        die("no /foss/pdks model path in tb_analog_top.spice")
    t = t.replace("/foss/pdks/", args.pdk_root.rstrip("/") + "/")
    # (the model path itself is under /foss when the deck runs in the container: WHERE=local)
    if "/foss/" in "\n".join(l for l in t.splitlines() if not l.startswith("*")).replace(args.pdk_root.rstrip("/") + "/", ""):
        die("a /foss path is left in the deck")

    p = par
    if vdd != 3.3:
        p = sub1(p, ".param VDD=3.3\n", ".param VDD=%g\n" % vdd)
        p = sub1(p, ".param LSB_GRID=6.701613m\n", ".param LSB_GRID='6.701613m*VDD/3.3'\n")

    t0_, tsp_ = param(par, "T0"), param(par, "TSPACE")
    t, p, stim_note = stim_apply(t, p, args.stim, [t0_ + 300e-9 + k * tsp_ for k in range(4)])
    if args.stim != "base":
        report.append("REPORT: pex bench: INPUT VARIANT %s: %s. The gates of check-func.awk were written for the bench's own input" % (args.stim, stim_note))

    # ------------------------------------------------- measures and probes
    lines = re.sub(r"\n\+", " ", mea).split("\n")
    out, saved, dropped_meas, dropped_probe = [], [], [], []
    seen_save = False
    columns = None

    def remap(line, where):
        """rename every internal vector of the line; None if one is unavailable"""
        gone = []

        def rep(m):
            tok = m.group(0).lower()
            if not is_internal(tok):
                return m.group(0)
            if tok not in pm:
                die("%s uses %s, which has no row in %s" % (where, tok, args.probes))
            tgt = pm[tok][1]
            if tgt is None:
                gone.append(tok)
                return m.group(0)
            return tgt
        new = TOKEN.sub(rep, line)
        return (None if gone else new), gone

    for line in lines:
        low = line.lower()
        if low.startswith(".save"):
            if seen_save or not low.startswith(".save all"):
                die("tb_measure.inc: expected one `.save all ...` line")
            seen_save = True
            out.append("@SAVE@")
            continue
        if low.startswith(".measure"):
            name = line.split()[2].lower()
            new, gone = remap(line, "measure " + name)
            if new is None:
                dropped_meas.append((name, gone))
                continue
            # a PARAM of a measure that is gone is gone too
            if re.search(r"\bparam\s*=", low):
                names = set(n for n, _ in dropped_meas)
                expr = line.split("=", 1)[1].lower()
                dep = [w for w in re.findall(r"[a-z_][a-z_0-9]*", expr) if w in names]
                if dep:
                    dropped_meas.append((name, ["measure " + dep[0]]))
                    continue
            saved += TOKEN.findall(new)
            out.append(new)
            continue
        if low.startswith("wrdata"):
            f = line.split()
            if f[1] != "wave.csv":
                die("tb_measure.inc: wrdata does not write wave.csv")
            keep, columns = [], ["time"]
            for tok in f[2:]:
                if not TOKEN.fullmatch(tok):
                    die("wrdata column %r is not a vector" % tok)
                new, gone = remap(tok, "wrdata")
                if new is None:
                    dropped_probe.append(tok.lower())
                    continue
                keep.append(new)
                columns.append(tok.lower())
            saved += keep
            out.append("wrdata wave.csv " + " ".join(keep))
            continue
        if TOKEN.search(line) and not line.startswith("*"):
            die("tb_measure.inc: a vector on a line that is neither .measure nor wrdata: %s" % line[:60])
        out.append(line)
    if not seen_save or columns is None:
        die("tb_measure.inc: no `.save all` or no wrdata line")
    uniq = []
    for s in saved:
        s = s.lower()
        if s not in uniq:
            uniq.append(s)
    save_lines = [".save " + " ".join(uniq[i:i + 8]) for i in range(0, len(uniq), 8)]
    m_out = "\n".join(out).replace("@SAVE@", "\n".join(save_lines))
    if re.search(r"^\.save\s+all|savecurrents", m_out, re.I | re.M):
        die("`.save all` / savecurrents survived")

    odd = sorted(set(v[1] for v in pm.values() if v[1] and not re.fullmatch(r"(@[a-z0-9_.#$\[\]]+|[vi]\([a-z0-9_.#$]+\))", v[1])))
    if odd:
        report.append("REPORT: pex bench: probe names with characters ngspice may read as operators in a measure: " + " ".join(odd[:8]))

    # ------------------------------------------------------------ write out
    os.makedirs(args.out, exist_ok=True)
    std = read(args.stdcell)
    files = {"tb_pex.spice": t, "dut.spice": dut, "stdcell.spice": std, "tb_params.inc": p, "tb_measure.inc": m_out,
             ".spiceinit": "set num_threads=1\n"}
    t0, tspace = param(par, "T0"), param(par, "TSPACE")
    ts0 = t0 + 300e-9                      # .param TS0='T0+300n'
    tr = ts0 + 3 * tspace + 300e-9         # .param TR='TS3+300n'
    tstop = tr + 256 * param(par, "TCOUNT") + 3 * param(par, "TCOUNT") + 100e-9
    for expr in (".param TS0='T0+300n'", ".param TR='TS3+300n'", ".param TS3='TS0+3*TSPACE'", ".param TSTOP='TE+TOVR+100n'"):
        if expr not in par:
            die("tb_params.inc changed (%s): update the timeline in gen_tb.py" % expr)
    files["job.env"] = "T_FINE1=%.9g\nT_FINE2=%.9g\nTSTOP=%.9g\n" % (ts0 - 3 * tspace, tr + 200e-9, tstop)
    files["columns.txt"] = "\n".join(columns) + "\n" + "".join("# dropped %s\n" % d for d in dropped_probe)
    sha = hashlib.sha256(dut.encode()).hexdigest()
    report.insert(0, "REPORT: pex bench: DUT %s, sha256 %s (source file %s), case %s (%s, %g C, %g V), probe map %s" % (
        dut_note, sha, hashlib.sha256(open(dut_src, "rb").read()).hexdigest()[:16], args.case, corner, temp, vdd,
        os.path.basename(args.probes)))
    report.append("REPORT: pex bench: standard-cell SPICE sha256 %s; %d vectors saved, %d wrdata columns, %d measures" % (
        hashlib.sha256(std.encode()).hexdigest()[:16], len(uniq), len(columns), sum(1 for l in out if l.lower().startswith(".measure"))))
    if dropped_probe or dropped_meas:
        report.append("REPORT: pex bench: optional probes not in this DUT: %s" % (" ".join(dropped_probe) or "none in wrdata"))
        report.append("REPORT: pex bench: %d measures not taken for that reason: %s" % (
            len(dropped_meas), " ".join(n for n, _ in dropped_meas)))
    files["gen_report.txt"] = "\n".join(report) + "\n"
    for name, s in files.items():
        with open(os.path.join(args.out, name), "w", newline="\n") as f:
            f.write(s)
    sys.stdout.write(files["gen_report.txt"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
