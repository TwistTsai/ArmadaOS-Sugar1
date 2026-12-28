#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONOPTIMIZE
INPUTS=${INPUTS:-$PWD/inputs}
export INPUTS
test ! -e out/armada-sugar1-0.1-ufs58-installer.img || { echo "Move previous output from out first."; exit 1; }
test ! -e .work/work/r11 || { echo 'Previous build exists. Save logs or output then run make clean.'; exit 1; }
for f in "$INPUTS"/base/r5b-full/p{1,2,3}-root "$INPUTS"/base/{OSTREE_COMMIT,OSTREE_BOOTSUM,oci-ownership.json} "$INPUTS"/base/r5b-full/special-modes.json "$INPUTS"/tools/{btrfs-root,deb-mtools/root,zstd-root,fakeroot-root}; do
    test -e "$f" || { echo "Missing $f"; exit 1; }
done
for tool in cpio unshare python3 sha256sum /usr/sbin/mkfs.ext4 /usr/sbin/e2fsck; do command -v "$tool" >/dev/null; done
unshare -Urm true
if [[ "$INPUTS" = "$PWD/inputs" ]]; then sha256sum -c base.sha256; fi
mkdir -p out
bash build.sh
bash publish-local.sh
