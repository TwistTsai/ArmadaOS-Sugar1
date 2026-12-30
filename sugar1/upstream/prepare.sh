#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
test "$(uname -m)" = x86_64
test "$(id -u)" != 0 || { echo 'Run as a regular user.'; exit 1; }
for t in curl apt-get dpkg-deb fallocate cpio gzip python3 unshare /usr/sbin/mkfs.ext4 /usr/sbin/e2fsck; do
    command -v "$t" >/dev/null || { echo "Missing $t. See ../README.md"; exit 1; }
done
python3 -c 'import sys; sys.exit(sys.version_info < (3,11))'
unshare -Urm true
sha256sum -c upstream/SHA256SUMS
test ! -e out/armada-sugar1-0.1.1-installer.img || { echo "Move previous output from out first."; exit 1; }
test ! -e .work/work/installer || { echo "Previous build exists. Run make clean first."; exit 1; }
dest=$PWD/.work/native-inputs
if [[ -e $dest ]]; then
    echo 'Previous preparation found. Run make clean to reset .work.'
    exit 1
fi
[[ ${1:-} != --check ]] || exit 0
mkdir -p .work
mkdir "$dest"
bash upstream/tools.sh "$dest/tools"
python3 upstream/compose.py
bash upstream/initrd.sh "$dest"
