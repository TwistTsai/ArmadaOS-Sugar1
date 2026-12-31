#!/bin/bash
set -euo pipefail
SUGAR_KVER=${SUGAR_KVER:-7.4.0}
root=$1/base/deployment
z=$1/tools/zstd-root/usr/bin/zstd
sub=ostree/default-$(cat "$1"/base/OSTREE_BOOTSUM)
initrd=$root/p3-root/ostree/deploy/default/deploy/$(cat "$1"/base/OSTREE_COMMIT).0/usr/lib/modules/${SUGAR_KVER}/initramfs.img
target=$root/p2-root/$sub/initramfs-${SUGAR_KVER}.img
(cd upstream/initrd; find usr -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --owner=0:0) > "$1/extra.cpio"
{ "$z" -dc "$initrd"; cat "$1/extra.cpio"; } | "$z" -T3 -12 -c > "$target.new"
mv -f "$target.new" "$target"
"$z" -dc "$target" | tail -c "$(stat -c%s "$1/extra.cpio")" | cmp - "$1/extra.cpio"
cp --remove-destination "$target" "$root/p1-root/$sub/"

echo "$(cat "$1/base/KERNEL_SHA256")  ${initrd%/*}/vmlinuz" | sha256sum -c -
cp --remove-destination "${initrd%/*}/vmlinuz" "$root/p2-root/$sub/vmlinuz-${SUGAR_KVER}"
