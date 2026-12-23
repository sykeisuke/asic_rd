#!/bin/sh
# Leaf layout `atop_dig` of the analog macro: build, KLayout DRC / LVS, controls.
#   ./scripts/sim.sh atop-dig-layout
exec "$(dirname -- "$0")/run-leaf-layout.sh" atop_dig
