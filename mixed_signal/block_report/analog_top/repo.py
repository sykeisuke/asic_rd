"""repo.py -- where the records are. A path is looked up in this repository first and then in
RECORDS_ROOT (environment, optional): runs/ and the raw waveforms are not in git, so a clean checkout can point
at the working copy that made them:  RECORDS_ROOT=/path/to/working/copy python extract.py"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BASES = [ROOT] + ([os.environ["RECORDS_ROOT"]] if os.environ.get("RECORDS_ROOT") else [])


def find(*rels):
    """The first of the given repo-relative paths that exists; None if there is none."""
    for rel in rels:
        for b in BASES:
            p = os.path.join(b, rel)
            if os.path.exists(p):
                return p
    return None
