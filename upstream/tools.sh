#!/bin/bash
set -euo pipefail
if [[ $(uname -m) == x86_64 ]] && [[ $(. /etc/os-release; echo "${ID:-}:${VERSION_ID:-}") == ubuntu:24.04 ]]; then
    exec bash source/noble-tools.sh "$1"
fi
dest=$(realpath -m "$1")
mkdir -p "$dest/native/bin"
ln -sfnT bin "$dest/native/sbin"
missing=()
for cmd in dtc fdtoverlay btrfs mkfs.btrfs fakeroot mcopy mkfs.fat fsck.fat zstd systemd-hwdb; do
    if path=$(type -P "$cmd"); then
        ln -sfnT "$(realpath -s "$path")" "$dest/native/bin/$cmd"
    else
        missing+=("$cmd")
    fi
done
if ((${#missing[@]})); then
    echo "Missing tools: ${missing[*]}. See source/README.md." >&2
    exit 1
fi
for name in btrfs-root sd-btrfs dtc-root fakeroot-root deb-mtools/root zstd-root; do
    mkdir -p "$dest/$name"
    ln -sfnT "$dest/native" "$dest/$name/usr"
done
ln -sfnT "$dest/native/bin" "$dest/btrfs-root/bin"
ln -sfnT "$dest/native/bin" "$dest/btrfs-root/sbin"
mkfs.btrfs --help 2>&1 | grep -- '--compress' || { echo "Install btrfs-progs 6.17 or newer" >&2; exit 1; }
