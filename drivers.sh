#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
: "${KDIR:?set KDIR to the configured Sugar 1 kernel tree}"
test "$(cat "$KDIR/include/config/kernel.release")" = 7.2.6
mkdir -p .work/modules
cp drivers/* .work/modules/
make -C "$KDIR" M="$PWD/.work/modules" ARCH=arm64 CROSS_COMPILE="${CROSS_COMPILE:-aarch64-linux-gnu-}" modules
sha256sum .work/modules/*.ko
