#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
tree=$PWD/.work/kernel/linux-7.4
test -s "$tree/Module.symvers"
test -s "$tree/arch/arm64/boot/dts/qcom/sm8650-onexsugar-sugar1.dtb"
mkdir -p .work/source-modules .work/kernel-out/modules
cp drivers/{Makefile,*.c} .work/source-modules/
make -C "$tree" ARCH=arm64 CROSS_COMPILE="${CROSS_COMPILE:-}" M="$PWD/.work/source-modules" modules
for name in xpad hid-oxp sugar1_touch; do
    file=.work/source-modules/$name.ko
    readelf -h "$file" | grep -q AArch64
    modinfo -F vermagic "$file" | grep -q '^7\.4\.0 '
    [[ $name != xpad ]] || name=sugar1-xpad
    cp "$file" ".work/kernel-out/modules/$name.ko"
done
