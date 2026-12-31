#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
inputs=$PWD/.work/native-inputs
test ! -e .work/work/installer
if [[ ${SUGAR_SD_ONLY:-0} == 1 ]]; then
    mkdir -p out
    export SUGAR_SD_IMAGE=$PWD/out/armada-sugar1-0.1.1-sd.img
    test ! -e "$SUGAR_SD_IMAGE"
else
    test ! -e out/armada-sugar1-0.1.1-installer.img
fi
mkdir "$inputs"
ln -s ../tools "$inputs/tools"
podman unshare bash source/deploy.sh
mkdir -p modules
cp .work/kernel-out/modules/*.ko modules/
export SUGAR_KVER=7.4.0
export SUGAR_OS_VERSION=20261229.c8e8a36
bash upstream/initrd.sh "$inputs" source
if [[ ${SUGAR_SD_ONLY:-0} == 1 ]]; then
    unset PYTHONOPTIMIZE
    bash build.sh
    (cd out; sha256sum -c "${SUGAR_SD_IMAGE##*/}.sha256")
else
    bash release.sh
    (cd out; sha256sum -c armada-sugar1-0.1.1-installer.img.sha256)
fi
