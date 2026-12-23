#!/bin/sh
# Leaf layout `atop_sw` of the analog macro: build, KLayout DRC / LVS, controls.
#   ./scripts/sim.sh atop-sw-layout
exec "$(dirname -- "$0")/run-leaf-layout.sh" atop_sw
