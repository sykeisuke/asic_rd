"""build.py -- draw figures and slides, then the PDF. Prints only failures and text that is clipped or overlaps.
    python build.py          phys_data.py, fig01..fig08, fig_f*, all slides, extract.py, make_pdf.py
    python build.py 06 07    only those slides of dslides.py, then make_pdf.py"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = dict(os.environ, PYTHONPATH=os.path.dirname(HERE))
todo = [["dslides.py"] + sys.argv[1:]]
if not sys.argv[1:]:
    figs = sorted(os.path.basename(f) for f in glob.glob(os.path.join(HERE, "fig*.py")))
    todo = [["phys_data.py"]] + [[f] for f in figs if not f.startswith("fig_f")] + todo + [[f] for f in figs if f.startswith("fig_f")] + [["extract.py"]]
bad = 0
for c in todo + [["make_pdf.py"]]:
    r = subprocess.run([sys.executable] + c, capture_output=True, text=True, cwd=HERE, env=ENV)
    for ln in r.stdout.splitlines():
        if ln.startswith(("CLIP", "OVERLAP", "CLAIM")) or c[0] in ("make_pdf.py", "extract.py"):
            print(ln)
    if r.returncode:
        bad = 1
        print("FAILED", c[0], "\n".join(r.stderr.strip().splitlines()[-6:]))
sys.exit(bad)
