#!/bin/bash
set -euo pipefail
umask 022
export PORT=$(cd "$(dirname "$0")" && pwd)
export INPUTS=$PORT/.work/native-inputs
export TOOLS="$INPUTS/tools"
base="$INPUTS/base"
out="$PORT/.work"
name=armada-sugar1-0.1.1-installer.img
test ! -e "$out/$name"
mkdir -p "$out/work/installer"
cd "$out/work"
for x in OSTREE_COMMIT OSTREE_BOOTSUM oci-ownership.json deployment; do ln -sfnT "$base/$x" "$x"; done
# Both the live system and UFS installation use the same microphone routing.
deploy=$base/deployment
usr=$deploy/p3-root/ostree/deploy/default/deploy/$(cat OSTREE_COMMIT).0/usr
tree=dtb/qcom/sm8650-onexsugar-sugar1.dtb
boot=ostree/default-$(cat OSTREE_BOOTSUM)
(
    export LD_LIBRARY_PATH="$TOOLS/dtc-root/usr/lib/x86_64-linux-gnu"
    "$TOOLS/dtc-root/usr/bin/dtc" -@ -I dts -O dtb -o microphone.dtbo "$PORT/audio/microphone.dtso"
    "$TOOLS/dtc-root/usr/bin/fdtoverlay" -i "$deploy/p2-root/$boot/$tree" -o sugar1.dtb microphone.dtbo
)
for dt in "$deploy"/p{1,2}-root/"$boot/$tree" "$deploy/p1-root/dtbs/qcom/${tree##*/}" "$usr/lib/modules/7.2.6/$tree"; do
    test -s "$dt"
    cp --remove-destination sugar1.dtb "$dt"
done
cp --remove-destination "$PORT/audio/HiFi.conf" "$usr/share/alsa/ucm2/Qualcomm/sm8650/Sugar1/"
# Use the same Decky plugin on the installation card and in the UFS payload.
src=$PORT/..
plugin=$usr/share/decky-plugins/armada-control
rm -rf "$plugin"
mkdir -p "$plugin/dist"
cp -a "$src"/decky/armada-control/{main.py,plugin.json,package.json,py_modules} "$plugin/"
cp "$src/decky/armada-control/dist/index.js" "$plugin/dist/"
find "$plugin" -name __pycache__ -type d -prune -exec rm -rf {} +
python3 - "$usr/share/decky-plugins" "$deploy/p3-root/ostree/deploy/default/var/home/armada/homebrew/plugins" <<'PYTHON'
from pathlib import Path
import json, sys
controls = [p for folder in sys.argv[1:] for p in Path(folder).glob('*/plugin.json')
            if 'control' in json.loads(p.read_text())['name'].lower()]
if controls != [Path(sys.argv[1]) / 'armada-control/plugin.json'] or json.loads(controls[0].read_text())['name'] != 'Armada Control':
    raise SystemExit(f'Unexpected control plugins: {controls}')
PYTHON
mkdir sdroot
cp "$PORT/installer/"{apply-ownership.py,build-p3.sh} sdroot/
ln -s "$base/deployment/p3-root" sdroot/p3-root
cp "$base/deployment/special-modes.json" sdroot/
(
    cd sdroot
    # The SD boots Plasma directly. Keep the Steam runtime only in the UFS payload.
    steam=p3-root/ostree/deploy/default/var/home/armada/.local/share/Steam
    mv -T "$steam" Steam.ufs
    trap 'mv -T Steam.ufs "$steam"' EXIT
    SD_COMPRESSION=zstd:6 ROOT_FS_UUID=b400a0d4-c2e8-43a9-b5f6-6c0603b6bd4e bash build-p3.sh >p3-result
)
test -s sdroot/p3-root/ostree/deploy/default/var/home/armada/.local/share/Steam/steamrtarm64/libcef.so
cd installer
echo "Staging Sugar 1 system and Armada Control..."
cp -a "$PORT/installer/." .
ln -s "$base/deployment/p3-root" p3-root
bash "$PORT/stage.sh"
echo "Building and checking internal Btrfs root..."
bash build-p3.sh >p3-result
bash check-root.sh >readback.log
z="$TOOLS/zstd-root/usr/bin/zstd"
"$z" -T4 -9 -f p3.img -o root.zst
unlink p3.img
echo "Building internal boot files and 0.1.1 installer..."
bash boot.sh internal >internal.log 2>&1
"$z" -T3 -3 -f internal/p1.img -o esp.zst
"$z" -T3 -3 -f internal/p2.img -o boot.zst
bash build.sh >build.log 2>&1
echo "Verifying boot files and partition payloads..."
python3 checks.py >checks.log
bash verify.sh >verify.log 2>&1
echo "Verified $out/$name"
