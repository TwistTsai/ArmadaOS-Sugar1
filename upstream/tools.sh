#!/bin/bash
set -euo pipefail
dest=$(realpath -m "$1")
mkdir -p "$dest"
for name in btrfs-root sd-btrfs dtc-root fakeroot-root deb-mtools/root zstd-root; do
    mkdir -p "$dest/$name"
    for dir in usr sbin bin lib; do ln -sfnT "/$dir" "$dest/$name/$dir"; done
done
for cmd in dtc fdtoverlay btrfs mkfs.btrfs fakeroot-sysv mcopy mkfs.fat fsck.fat zstd systemd-hwdb; do
    command -v "$cmd"
done
mkfs.btrfs --help 2>&1 | grep -- '--compress' || { echo "Install btrfs-progs 6.17 or newer" >&2; exit 1; }
