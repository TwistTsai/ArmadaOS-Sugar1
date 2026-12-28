#!/bin/bash
# Ubuntu 24.04 amd64. Use signed apt metadata without installing as root.
set -euo pipefail
export LC_ALL=C
mkdir -p .cache/debs
dest=$(realpath -m "$1")
mkdir -p "$dest"
cd .cache/debs
for spec in btrfs-root:btrfs-progs,liblzo2-2,libzstd1 fakeroot-root:fakeroot,libfakeroot deb-mtools/root:mtools,dosfstools zstd-root:zstd,libzstd1; do
    dir="$dest/${spec%:*}"
    mkdir -p "$dir"
    IFS=, read -ra names <<< "${spec#*:}"
    for pkg in "${names[@]}"; do
        version=$(apt-cache policy "$pkg" | awk '$1=="Candidate:" {print $2}')
        test -n "$version" && test "$version" != '(none)' || { echo "Missing $pkg. Refresh apt indexes."; exit 1; }
        apt-get download "$pkg=$version"
        dpkg-deb -x "${pkg}_${version//:/%3a}_amd64.deb" "$dir"
    done
done
