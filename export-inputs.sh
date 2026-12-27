#!/bin/bash
# Keep the private archive outside Git. Never follow in-tree system symlinks.
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
out=$root/out
mkdir -p "$out"
dst=$out/sugar1-r10-inputs.tar.zst
test ! -e "$dst"
base=$(realpath inputs/base)
tools=$(realpath inputs/tools)
img=$(realpath inputs/base.img)
test "$(basename "$img")" = armada-sugar1-armadaos-20261227-r5b-full.img || test "$(basename "$img")" = base.img
tar --sparse --xattrs --acls --numeric-owner --owner=0 --group=0 \
    --transform='flags=rh;s|^armada-sugar1-armadaos-20261227-r5b-full.img$|base.img|;s|^\(OSTREE_.*\|oci-ownership.json\|r5b-full/.*\)$|base/\1|;s|^\(zstd-root\|btrfs-root\|fakeroot-root\|deb-mtools\)|tools/\1|;s|^|inputs/|' \
    -cf - -C "$root/inputs" modules -C "$(dirname "$img")" "$(basename "$img")" \
    -C "$base" OSTREE_BOOTSUM OSTREE_COMMIT oci-ownership.json r5b-full/{special-modes.json,p1-root,p2-root,p3-root} \
    -C "$tools" zstd-root btrfs-root fakeroot-root deb-mtools/root |
    "$tools/zstd-root/usr/bin/zstd" -T3 -1 -o "$dst.partial"
mv "$dst.partial" "$dst"
cd "$out"
sha256sum sugar1-r10-inputs.tar.zst > sugar1-r10-inputs.tar.zst.sha256
