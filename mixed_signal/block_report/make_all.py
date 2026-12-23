"""Regenerate every slide figure: python make_all.py [block-or-name-substring ...]

Runs <block>/fig*.py and studies/<study>/fig*.py. Each script calls
style.set_block(__file__) so its figures land in its own fig/ folder.
Run (host venv):
    source /root/github/asic_rd/asic/bin/activate && python make_all.py
"""
import glob
import os
import runpy
import sys
import warnings

warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import matplotlib  # noqa: E402
import style  # noqa: E402,F401

BASE = dict(matplotlib.rcParams)      # style.py's settings, restored before every script
keys = sys.argv[1:]
scripts = (glob.glob(os.path.join(here, "*", "fig*.py"))
           + glob.glob(os.path.join(here, "studies", "*", "fig*.py")))
for f in sorted(scripts):
    rel = os.path.relpath(f, here)
    if keys and not any(k in rel for k in keys):
        continue
    d = os.path.dirname(f)
    # block folders carry same-named helpers (pvtmap.py, slide_kit.py ...): drop every module
    # loaded from a block folder, so each script imports its own copy and that copy's
    # rcParams are applied again
    matplotlib.rcParams.update(BASE)
    for name, mod in list(sys.modules.items()):
        mf = getattr(mod, "__file__", None) or ""
        md = os.path.dirname(os.path.abspath(mf)) if mf else ""
        if md.startswith(here + os.sep):
            del sys.modules[name]
    sys.path.insert(0, d)
    os.chdir(d)
    runpy.run_path(f, run_name="__main__")
    sys.path.remove(d)
