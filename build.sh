#!/bin/bash
set -euo pipefail
umask 022
export PORT=$(cd "$(dirname "$0")" && pwd)
export TOOLS=$(realpath "$PORT/inputs/tools")
base=$(realpath "$PORT/inputs/base")
out="$PORT/.work"
name=armada-sugar1-0.1-ufs58-installer.img
test ! -e "$out/$name"
mkdir -p "$out/work/r11"
cd "$out/work"
for x in OSTREE_COMMIT OSTREE_BOOTSUM oci-ownership.json r5b-full; do ln -sfnT "$base/$x" "$x"; done
ln -sfnT "$PORT/inputs/base.img" ../armada-sugar1-armadaos-20261227-r5b-full.img
cd r11
cp -a "$PORT/installer/." .
if [[ ${1:-} != --staged ]]; then
    test ! -e p3-root
    cp -a --reflink=auto ../r5b-full/p3-root .
fi
bash "$PORT/stage.sh"
bash build-p3.sh >p3-result
z="$TOOLS/zstd-root/usr/bin/zstd"
"$z" -T4 -2 -f p3.img -o root.zst
bash boot.sh internal >internal.log 2>&1
"$z" -T3 -3 -f internal/p1.img -o esp.zst
"$z" -T3 -3 -f internal/p2.img -o boot.zst
bash build.sh >build.log 2>&1
python3 checks.py >checks.log
bash check-root.sh >readback.log
bash verify.sh >verify.log 2>&1
echo "Verified $out/$name"
