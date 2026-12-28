#!/bin/bash
set -euo pipefail
umask 022
export PORT=$(cd "$(dirname "$0")" && pwd)
export INPUTS="${INPUTS:-$PORT/inputs}"
export TOOLS="$INPUTS/tools"
base="$INPUTS/base"
out="$PORT/.work"
name=armada-sugar1-0.1-ufs58-installer.img
test ! -e "$out/$name"
mkdir -p "$out/work/r11"
cd "$out/work"
for x in OSTREE_COMMIT OSTREE_BOOTSUM oci-ownership.json r5b-full; do ln -sfnT "$base/$x" "$x"; done
if [[ -f $INPUTS/base.img ]]; then
    ln -sfnT "$INPUTS/base.img" ../armada-sugar1-armadaos-20261227-r5b-full.img
else
    echo "Building SD Btrfs root from Armada OCI..."
    mkdir sdroot
    cp "$PORT/installer/"{apply-ownership.py,build-p3.sh} sdroot/
    ln -s "$base/r5b-full/p3-root" sdroot/p3-root
    cp "$base/r5b-full/special-modes.json" sdroot/
    (cd sdroot && ROOT_FS_UUID=b400a0d4-c2e8-43a9-b5f6-6c0603b6bd4e bash build-p3.sh >p3-result)
fi
cd r11
echo "Staging R11 system and Sugar Control..."
cp -a "$PORT/installer/." .
if [[ ${1:-} != --staged ]]; then
    test ! -e p3-root
    cp -a --reflink=auto ../r5b-full/p3-root .
fi
bash "$PORT/stage.sh"
echo "Building and checking internal Btrfs root..."
bash build-p3.sh >p3-result
z="$TOOLS/zstd-root/usr/bin/zstd"
"$z" -T4 -2 -f p3.img -o root.zst
echo "Building internal boot files and R11.1 installer..."
bash boot.sh internal >internal.log 2>&1
"$z" -T3 -3 -f internal/p1.img -o esp.zst
"$z" -T3 -3 -f internal/p2.img -o boot.zst
bash build.sh >build.log 2>&1
echo "Verifying boot files, Btrfs readback and partition payloads..."
python3 checks.py >checks.log
bash check-root.sh >readback.log
bash verify.sh >verify.log 2>&1
echo "Verified $out/$name"
