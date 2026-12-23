#!/usr/bin/env python3
"""The antenna rules of the PDK DRC run just made, as two scalars.

    python3 atop_dig/antenna_report.py work/atop_dig-drc.lyrdb

`signoff.py drc` runs gf180mcu.drc with `all,-density`; the deck's antenna
table (ANT.*) is part of `all`. This counts the ANT categories the report
lists (the rules that ran) and the violations filed under them.
"""

import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
rules = [c.findtext("name") for c in root.iter("category")]
rules = [r for r in rules if r and r.startswith("ANT")]
hits = sum(1 for it in root.iter("item") if (it.findtext("category") or "").strip("'").startswith("ANT"))
print(f"atop_dig_antenna_rules_run = {len(rules)}")
print(f"atop_dig_antenna_violations = {hits if rules else 'not run'}")
