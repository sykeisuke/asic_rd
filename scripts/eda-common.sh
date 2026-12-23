#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(dirname -- "$script_dir")

if [ -f "$PROJECT_ROOT/.env" ]; then
    set -a
    . "$PROJECT_ROOT/.env"
    set +a
fi

EDA_IMAGE='docker.io/hpretl/iic-osic-tools:2026.07@sha256:5d6adf1f437cd0f2f8f8614488ec3c247ba8c768f4663a25d5e997b30ccb13b0'
EDA_CONTAINER='asic-rd-gf180-vnc'

if command -v docker >/dev/null 2>&1; then
    DOCKER_CLI=$(command -v docker)
elif [ -x /Applications/Docker.app/Contents/Resources/bin/docker ]; then
    DOCKER_CLI=/Applications/Docker.app/Contents/Resources/bin/docker
else
    printf '%s\n' 'Docker CLI was not found.' >&2
    exit 1
fi

# Repository-local, git-ignored user site for pinned Python EDA add-ons
# (gdsfactory PDK plugin etc.). Populate with: make tools
EDA_TOOLS_DIR="$PROJECT_ROOT/.eda-tools"

# The project's PDK is gf180mcuD at PDK_COMMIT, a full Ciel install outside
# the image: `make pdk` (.eda-tools/pdk, the default) or PDK_LIBS_ROOT (else
# $HOME/pdks). Blocks mount it read-only at /foss/pdk_libs. The image bakes an
# older commit (PDK_IMAGE_COMMIT) at /foss/pdks; once PDK_COMMIT is installed,
# every `docker run` goes through scripts/docker-pdk.sh, which binds it over
# the image's tree. Before `make pdk` the image's own PDK is used, as in the
# CI steps that need no 3.3 V library. DOCKER_REAL is the plain docker CLI.
# Block scripts source this file from their own folder, where PROJECT_ROOT is
# not the repository root: find the root by its scripts/docker-pdk.sh.
repo_root=$script_dir
while [ "$repo_root" != / ] && [ ! -f "$repo_root/scripts/docker-pdk.sh" ]; do
    repo_root=$(dirname -- "$repo_root")
done
if [ -z "${PDK_LIBS_ROOT:-}" ]; then
    if [ -d "$repo_root/.eda-tools/pdk/gf180mcuD" ]; then PDK_LIBS_ROOT="$repo_root/.eda-tools/pdk"; else PDK_LIBS_ROOT="$HOME/pdks"; fi
fi
PDK_COMMIT='792ef67037d74c8c51811eab3ce23cf793491296'
PDK_IMAGE_COMMIT='f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7'
DOCKER_REAL=$DOCKER_CLI
if [ -f "$PDK_LIBS_ROOT/ciel/gf180mcu/versions/$PDK_COMMIT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice" ]; then
    DOCKER_CLI="$repo_root/scripts/docker-pdk.sh"
fi

export PROJECT_ROOT EDA_IMAGE EDA_CONTAINER DOCKER_CLI DOCKER_REAL EDA_TOOLS_DIR PDK_LIBS_ROOT PDK_COMMIT PDK_IMAGE_COMMIT
