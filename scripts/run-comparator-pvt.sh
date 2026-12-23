#!/bin/sh
# comparator over PVT (45 cells, ngspice, the comparator and the previous
# 12-device comparator side by side), Monte Carlo and offset signal-independence
# at 7 corner cells (mixed_signal/comparator/run-pvt.sh). Long: launch detached.
#
#   ./scripts/sim.sh comparator-pvt
#   ./scripts/sim.sh comparator-pvt PHASES='bench plot'
set -eu

. "$(dirname -- "$0")/eda-common.sh"

cd "$PROJECT_ROOT/mixed_signal/comparator"
TARGET=comparator-pvt NO_RECORD=1 ./run-pvt.sh
