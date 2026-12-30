#!/bin/bash
set -euo pipefail
root=$1/base/deployment
z=$1/tools/zstd-root/usr/bin/zstd
sub=ostree/default-$(cat upstream/OSTREE_BOOTSUM)
initrd=$root/p3-root/ostree/deploy/default/deploy/$(cat upstream/OSTREE_COMMIT).0/usr/lib/modules/7.2.6/initramfs.img
target=$root/p2-root/$sub/initramfs-7.2.6.img
(cd upstream/initrd; find usr -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --owner=0:0) > "$1/extra.cpio"
{ "$z" -dc "$initrd"; cat "$1/extra.cpio"; } | "$z" -T3 -12 -c > "$target"
"$z" -dc "$target" | tail -c "$(stat -c%s "$1/extra.cpio")" | cmp - "$1/extra.cpio"
cp "$target" "$root/p1-root/$sub/"

# Preserve the original OSTree object. Install the same AOSS-enabled Image
# into the deployed modules tree and both boot partitions.
kernel=${initrd%/*}/vmlinuz
"$z" -dc --patch-from="$kernel" upstream/linux-sleep.delta >"$kernel.new"
echo "$(cat upstream/KERNEL_SHA256)  $kernel.new" | sha256sum -c -
mv -f "$kernel.new" "$kernel"
for part in p1-root p2-root; do
    cp --remove-destination "$kernel" "$root/$part/$sub/vmlinuz-7.2.6"
done
