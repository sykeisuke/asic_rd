#!/bin/sh
# The docker CLI with the project's PDK on /foss/pdks (ADR 0028).
#
# scripts/eda-common.sh sets DOCKER_CLI to this script. For `docker run` it
# binds $PDK_LIBS_ROOT/ciel/gf180mcu/versions/$PDK_COMMIT/gf180mcuD read-only
# over the image's own gf180mcuD (PDK_IMAGE_COMMIT), so /foss/pdks/gf180mcuD
# (models, xschem symbols, KLayout and Magic decks, libraries) is PDK_COMMIT
# in every container. Every other docker command passes through unchanged.
# It refuses to run when PDK_COMMIT is not installed or not the enabled
# version of PDK_LIBS_ROOT, rather than fall back to the image's PDK.
#
# ngspice user init: .designinit (sourced from /foss/designs at startup)
# points SPICE_USERINIT_DIR at the PDK's libs.tech/ngspice, where the image
# placed an EMPTY .spiceinit in its gf180mcuD tree: every record was made with
# no ngspice compatibility mode. A Ciel install has no such file, so ngspice
# fell back to /headless/.spiceinit (ngbehavior=hsa), which reads m= on a
# .subckt line differently (ramp_gen's sizing moved 4 %). This script keeps
# the image's behaviour: SPICE_USERINIT_DIR is .eda-tools/ngspice-userinit,
# an empty .spiceinit created here (*.spiceinit is git-ignored), and
# .designinit and the image profile keep a value that is already set.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
userinit="$(dirname -- "$here")/.eda-tools/ngspice-userinit"

if [ -z "${DOCKER_REAL:-}" ]; then
    . "$(dirname -- "$0")/eda-common.sh"
fi

if [ "${1:-}" = run ]; then
    shift
    src="$PDK_LIBS_ROOT/ciel/gf180mcu/versions/$PDK_COMMIT/gf180mcuD"
    if [ ! -f "$src/libs.tech/ngspice/sm141064.ngspice" ]; then
        printf '%s\n' "PDK $PDK_COMMIT is not installed under $PDK_LIBS_ROOT. Run: make pdk" >&2
        exit 1
    fi
    if [ "$(readlink -f "$PDK_LIBS_ROOT/gf180mcuD")" != "$(readlink -f "$src")" ]; then
        printf '%s\n' "$PDK_LIBS_ROOT/gf180mcuD is not commit $PDK_COMMIT. Run: make pdk" >&2
        exit 1
    fi
    if [ ! -f "$userinit/.spiceinit" ] || [ -s "$userinit/.spiceinit" ]; then
        mkdir -p "$userinit"
        : > "$userinit/.spiceinit"
    fi
    chmod a+rx "$userinit"
    chmod a+r "$userinit/.spiceinit"
    exec "$DOCKER_REAL" run \
        -v "$src:/foss/pdks/ciel/gf180mcu/versions/$PDK_IMAGE_COMMIT/gf180mcuD:ro" \
        -v "$userinit:/foss/ngspice-userinit:ro" \
        -e SPICE_USERINIT_DIR=/foss/ngspice-userinit \
        "$@"
fi
exec "$DOCKER_REAL" "$@"
