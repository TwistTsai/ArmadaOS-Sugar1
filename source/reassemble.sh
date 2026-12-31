#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
rev=$(cat source/UPSTREAM)
cache=$(realpath "${SUGAR_INPUTS:-../sugar1-inputs/${rev:0:8}}")
python3 source/archive.py "$cache"
cmp source/UPSTREAM "$cache/UPSTREAM"
case ${SUGAR_SD_ONLY:-0} in 1) target=sd;; *) target=installer;; esac
test ! -e "out/armada-sugar1-0.1.1-$target.img"
test ! -e .work/native-inputs
test ! -e .work/work
export SUGAR_LOCAL_SYSTEM=localhost/sugar1-archive-armada:${rev:0:8}
skopeo --override-arch arm64 copy --quiet "oci:$cache/images:armada-sugar1:dev" "containers-storage:$SUGAR_LOCAL_SYSTEM"
mkdir -p .work
for item in tools kernel-out kernel control; do
    test ! -e ".work/$item" || { echo "Expected a clean local build directory: $item" >&2; exit 1; }
done
tar --zstd -xf "$cache/assembly.tar.zst" -C .work
(cd .work/kernel-out; sha256sum -c outputs.sha256)
bash source/image.sh
