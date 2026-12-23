"""build.py -- run every slide script (or the tags given: o17 f05), then make_pdf.py. Prints only problems."""
import os
import subprocess
import sys

import pages

HERE = os.path.dirname(os.path.abspath(__file__))
want = set(sys.argv[1:])
for tag, stem in zip(pages.tags(), pages.order()):
    if want and tag not in want and tag[:3] not in want:
        continue
    r = subprocess.run([sys.executable, stem + ".py"], capture_output=True, text=True, cwd=HERE)
    for ln in r.stdout.splitlines():
        if ln.startswith(("CLIP", "OVERLAP")):
            print(ln)
    if r.returncode:
        print("FAILED", stem, "\n", "\n".join(r.stderr.strip().splitlines()[-6:]))
r = subprocess.run([sys.executable, "make_pdf.py"], capture_output=True, text=True, cwd=HERE)
print("\n".join(r.stdout.strip().splitlines()) if r.returncode == 0 else r.stdout + r.stderr[-600:])
