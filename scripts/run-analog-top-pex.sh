#!/bin/sh
# The functional record of the analog macro (mixed_signal/Analog_top, phase
# `func`) with a chosen DUT netlist, simulated on Mars (ngspice-46, UH VPN),
# reduced and judged here by the local flow's func_reduce.py / check-func.awk.
#
#   ./scripts/sim.sh analog-top-pex DUT=schematic
#   ./scripts/sim.sh analog-top-pex DUT=<extracted netlist> [TOP= PROBES= CASES= TAG=]
#   ./scripts/sim.sh analog-top-pex DUT=... MODE=fetch      (after a dropped connection)
#   ./scripts/sim.sh analog-top-pex MODE=decim-check        (no Mars: what the waveform decimation costs)
#   ./scripts/sim.sh analog-top-pex DUT=... WHERE=local     (no Mars: ngspice in the pinned container)
#
# Details: mixed_signal/Analog_top/pex/README.md
set -eu

. "$(dirname -- "$0")/eda-common.sh"

exec bash "$PROJECT_ROOT/mixed_signal/Analog_top/pex/run_mars.sh" "${MODE:-all}"
