#!/bin/sh
# The post-layout bench of the analog macro with other inputs and at the other
# slow cases (the tests of the reference between samples), in the pinned
# container, reduced to one record.
#
#   ./scripts/sim.sh analog-top-pex-stim [ONLY='A B'] [PHASE=collect|summary] [JOBS=12]
#
# Details: mixed_signal/Analog_top/pex/README.md, "Input variants"
set -eu

. "$(dirname -- "$0")/eda-common.sh"

exec bash "$PROJECT_ROOT/mixed_signal/Analog_top/pex/run_stim.sh"
