#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONOPTIMIZE
INPUTS=$PWD/.work/native-inputs
export INPUTS
export SUGAR_KVER=${SUGAR_KVER:-7.4.0}
export SUGAR_OS_VERSION=${SUGAR_OS_VERSION:-20261229.c8e8a36}
test ! -e out/armada-sugar1-0.1.1-installer.img || { echo "Move previous output from out first."; exit 1; }
test ! -e .work/work/installer || { echo 'Previous build exists. Save logs or output then run make clean.'; exit 1; }
for f in "$INPUTS"/base/deployment/p{1,2,3}-root "$INPUTS"/base/{OSTREE_COMMIT,OSTREE_BOOTSUM,oci-ownership.json} "$INPUTS"/base/deployment/special-modes.json "$INPUTS"/tools/{btrfs-root,deb-mtools/root,zstd-root,fakeroot-root}; do
    test -e "$f" || { echo "Missing $f"; exit 1; }
done
export PATH="$PATH:/usr/sbin:/sbin"
for tool in cpio unshare python3 sha256sum mkfs.ext4 e2fsck; do command -v "$tool" >/dev/null; done
unshare -Urm true
mkdir -p out
bash build.sh
bash publish-local.sh
