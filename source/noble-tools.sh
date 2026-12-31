#!/bin/bash
set -euo pipefail
python3 source/debs.py noble
while read -r hash path; do
    name=${path##*/}
    case "${name%%_*}" in
        device-tree-compiler|libfdt1) dirs=dtc-root ;;
        btrfs-progs)
            if [[ $name == btrfs-progs_6.17.* ]]; then dirs=sd-btrfs; else dirs=btrfs-root; fi ;;
        liblzo2-2) dirs=btrfs-root ;;
        libzstd1) dirs="btrfs-root zstd-root" ;;
        fakeroot|libfakeroot) dirs=fakeroot-root ;;
        mtools|dosfstools) dirs=deb-mtools/root ;;
        zstd) dirs=zstd-root ;;
        *) exit 1 ;;
    esac
    for dir in $dirs; do
        mkdir -p "$1/$dir"
        dpkg-deb -x ".cache/debs/$name" "$1/$dir"
    done
done < source/noble.lock
