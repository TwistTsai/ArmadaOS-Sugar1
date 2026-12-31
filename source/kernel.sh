#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export WORK_DIR="$PWD/.work/kernel"
export OUT_DIR="$PWD/.work/kernel-out"
export CCACHE_DIR="$PWD/.cache/ccache"
pkg=$PWD/.work/src/packages/kernel
cache=$PWD/.cache/linux
mkdir -p "$cache" "$WORK_DIR" "$OUT_DIR"
. "$pkg/BASE.env"
test "$VERSION" = 7.4
key=$(
    {
        (cd .work/src && packages/package-hash.sh kernel)
        "${CROSS_COMPILE:-}gcc" -v 2>&1
        sha256sum source/kernel.sh source/modules.sh drivers/{Makefile,*.c}
        printf '%s\n' "${KCFLAGS:-}" "${KBUILD_BUILD_TIMESTAMP:-}"
    } | sha256sum | cut -d' ' -f1
)
if [[ -f $OUT_DIR/inputs && $(cat "$OUT_DIR/inputs") == "$key" ]] &&
    (cd "$OUT_DIR" && sha256sum -c outputs.sha256); then
    echo 'Using verified kernel and modules'
    exit 0
fi
tarball=linux-$VERSION.tar.xz
expected=59e4a4492710120c2bbbb4308a230137d40e5c3addfda656ef443153f02c5db6
cat Linux-87b69755/"$tarball".?? > "$cache/$tarball"
echo "$expected  $cache/$tarball" | sha256sum -c -
cp --reflink=auto "$cache/$tarball" "$WORK_DIR/"
unset FAST KERNEL_VERSION
bash "$pkg/scripts/build-kernel.sh"
bash source/modules.sh
(
    cd "$OUT_DIR"
    sha256sum -c "armada-kernel-${VERSION}.0.tar.zst.sha256"
    sha256sum "armada-kernel-${VERSION}.0.tar.zst" modules/*.ko \
        "../kernel/linux-$VERSION/arch/arm64/boot/Image" > outputs.sha256
    echo "$key" > inputs
)
