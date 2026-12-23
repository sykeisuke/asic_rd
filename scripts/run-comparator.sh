#!/bin/sh
# comparator: the cell comparator (mixed_signal/comparator) -- the PMOS 5T OTA
# + three plain skewed inverters (11 devices, size.py; ADR 0033), the floating
# plate on inp and VREF on inn; dout falls at the decision. Sizing record
# re-selected, typical delay / polarity / noise / MC, offset signal-independence
# and the bias requirement, side by side with the previous 12-device comparator
# (frozen copy in ref/, variant `base`).
#
#   ./scripts/sim.sh comparator
#   ./scripts/sim.sh comparator PHASES='size verify'
set -eu

. "$(dirname -- "$0")/eda-common.sh"

cd "$PROJECT_ROOT/mixed_signal/comparator"
TARGET=comparator NO_RECORD=1 ./run.sh
