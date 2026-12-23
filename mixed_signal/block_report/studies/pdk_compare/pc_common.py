"""Shared loaders for the pdk_compare figures (read only ./data, written by extract.py)."""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")


def rows(name):
    with open(os.path.join(DATA, name)) as h:
        return list(csv.DictReader(h))


def jload(name):
    with open(os.path.join(DATA, name)) as h:
        return json.load(h)


def tf(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def short_run(p):
    """'/root/asic_rd_pdk792/runs/x/2026...Z' -> 'old runs/x/2026...Z'."""
    p = p.replace("/metrics.json", "")
    if p.startswith("/root/asic_rd_pdk792/"):
        return "old tree " + p.replace("/root/asic_rd_pdk792/", "")
    return p.replace("/root/github/asic_rd/", "")


# targets whose own netlist (or a block its benches load) has poly resistors -> fox_sub
FOX_TARGETS = {"bias-gen", "midrail-ref", "vrlo-ref", "ic-source", "ramp-simple", "analog-top",
               "ramp-gen"}
