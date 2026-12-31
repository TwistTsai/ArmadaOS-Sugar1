#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.work/src"
. packages/kernel/BASE.env
pkg=armada-kernel-${VERSION}.0.tar.zst
(cd ../kernel-out && sha256sum -c "$pkg.sha256")
hash=$(packages/package-hash.sh kernel)
podman build --platform linux/arm64 --pull=never -t "localhost/armada/pkg/kernel:$hash" -f - ../kernel-out <<'CONTAINER'
FROM scratch
COPY armada-kernel-*.tar.zst* /kernel/
CONTAINER
python3 ../../source/rootfs.py
python3 ../../source/rpm_lock.py
