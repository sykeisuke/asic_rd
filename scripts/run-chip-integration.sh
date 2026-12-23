#!/bin/sh
# Digital-on-top chip integration (chip_integration/): the wafer.space
# 1x0p5 pad ring, the hardened digital top and the analog GDS as hard
# macros, LibreLane Chip flow, sign-off, step renders.
#
#   ./scripts/run-chip-integration.sh            # macros, chip, renders
#   ./scripts/run-chip-integration.sh macros     # analog GDS -> hard macro (minutes)
#   ./scripts/run-chip-integration.sh chip       # LibreLane Chip flow (~30 min)
#   ./scripts/run-chip-integration.sh collect    # re-read the last chip run
#   ./scripts/run-chip-integration.sh renders    # the step pictures
#
# The flow's own entry point is chip_integration/scripts/run.sh; this
# wrapper exists so `make chip-integration` and scripts/sim.sh find it.
set -eu
exec "$(dirname -- "$0")/../chip_integration/scripts/run.sh" "${1:-all}"
