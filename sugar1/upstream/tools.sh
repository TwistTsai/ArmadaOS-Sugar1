#!/bin/bash
# Ubuntu 24.04 amd64. Use signed apt metadata without installing as root.
set -euo pipefail
export LC_ALL=C
mkdir -p .cache/debs
dest=$(realpath -m "$1")
mkdir -p "$dest"
cd .cache/debs
for spec in dtc-root:device-tree-compiler,libfdt1 btrfs-root:btrfs-progs,liblzo2-2,libzstd1 fakeroot-root:fakeroot,libfakeroot deb-mtools/root:mtools,dosfstools zstd-root:zstd,libzstd1; do
    dir="$dest/${spec%:*}"
    mkdir -p "$dir"
    IFS=, read -ra names <<< "${spec#*:}"
    for pkg in "${names[@]}"; do
        version=$(apt-cache policy "$pkg" | awk '$1=="Candidate:" {print $2}')
        test -n "$version" && test "$version" != '(none)' || { echo "Missing $pkg. Refresh apt indexes."; exit 1; }
        deb="${pkg}_${version//:/%3a}_amd64.deb"
        hash=$(apt-cache show "$pkg=$version" | awk '$1=="SHA256:" && !seen++ {print $2}')
        [[ $hash =~ ^[a-f0-9]{64}$ ]] || exit 1
        if ! echo "$hash  $deb" | sha256sum -c --status - 2>/dev/null; then
            rm -f -- "$deb"
            apt-get -o Acquire::Retries=3 -o Acquire::http::Timeout=30 download "$pkg=$version"
        fi
        echo "$hash  $deb" | sha256sum -c -
        dpkg-deb -x "$deb" "$dir"
    done
done

# Noble's mkfs.btrfs lacks --compress for --rootdir.
pkg=btrfs-progs_6.17.1-1build1_amd64.deb
if [[ ! -f $pkg ]]; then
    curl -fL --retry 3 "https://archive.ubuntu.com/ubuntu/pool/main/b/btrfs-progs/$pkg" -o "$pkg.tmp"
    mv "$pkg.tmp" "$pkg"
fi
echo "89fb4fe8fce0d2ca42d2f26d626c7f46181ef6c7c8e2656ea1462579ec9b67e8  $pkg" | sha256sum -c -
dpkg-deb -x "$pkg" "$dest/sd-btrfs"
