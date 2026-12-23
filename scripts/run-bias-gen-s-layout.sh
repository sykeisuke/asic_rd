#!/bin/sh
# Leaf layout `bias_gen_s` of the analog macro: build, KLayout DRC / LVS, controls.
#   ./scripts/sim.sh bias-gen-s-layout
exec "$(dirname -- "$0")/run-leaf-layout.sh" bias_gen_s
