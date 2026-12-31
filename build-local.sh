#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
    installer) target=image ;;
    sd) target=source-sd ;;
    *) echo "Usage: $0 installer|sd [input-directory]" >&2; exit 2 ;;
esac
test "$#" -le 2
if [[ -e "out/armada-sugar1-0.1.1-$1.img" ]]; then
    echo "Move the existing $1 image and checksum out of out/ first." >&2
    exit 1
fi
if [[ -e .work/native-inputs || -e .work/work ]]; then
    echo "Previous build found. Save logs and run make clean before rebuilding." >&2
    exit 1
fi
unset SUGAR_SD_ONLY SUGAR_LOCAL_SYSTEM
unshare -Urm true
podman unshare true
if [[ $# == 2 ]]; then
    export SUGAR_INPUTS=$(realpath "$2")
    [[ $(uname -m) == x86_64 ]] || { echo "Archived host tools require x86_64" >&2; exit 1; }
    target=local-$target
else
    bash upstream/tools.sh "$PWD/.work/tools"
fi
exec make "$target"
