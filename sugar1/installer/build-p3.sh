#!/usr/bin/env bash
set -euo pipefail

WORK=$(realpath ..)
IMAGE_BUILD=$PWD
P3_ROOT=$(realpath "$IMAGE_BUILD/p3-root")
P3_IMG="$IMAGE_BUILD/p3.img"
COMMIT="$(cat "$WORK/OSTREE_COMMIT")"
OWNERSHIP="$WORK/oci-ownership.json"
SPECIAL="$IMAGE_BUILD/special-modes.json"

FAKEROOT=$TOOLS/fakeroot-root/usr/bin/fakeroot-sysv
FLIB=$TOOLS/fakeroot-root/usr/lib/x86_64-linux-gnu/libfakeroot/libfakeroot-sysv.so
FAKED=$TOOLS/fakeroot-root/usr/bin/faked-sysv
BTRFS_ROOT=$TOOLS/btrfs-root
MKFS_BTRFS="$BTRFS_ROOT/sbin/mkfs.btrfs"

P3_INITIAL_SIZE="${P3_INITIAL_SIZE:-21474836480}"

export PATH="$BTRFS_ROOT/sbin:$BTRFS_ROOT/bin:$PATH"
export LD_LIBRARY_PATH="$BTRFS_ROOT/lib/x86_64-linux-gnu:$BTRFS_ROOT/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
unset FAKEROOTKEY
export FAKEROOTDONTTRYCHOWN=1

python3 - "$P3_IMG" <<'PY'
import pathlib
import sys
pathlib.Path(sys.argv[1]).unlink(missing_ok=True)
PY
truncate -s "$P3_INITIAL_SIZE" "$P3_IMG"

"$FAKEROOT" -l "$FLIB" -f "$FAKED" -- bash -c '
set -euo pipefail
IMAGE_BUILD="$1"
P3_ROOT="$2"
COMMIT="$3"
OWNERSHIP="$4"
SPECIAL="$5"
P3_IMG="$6"
MKFS_BTRFS="$7"

python3 "$IMAGE_BUILD/apply-ownership.py" "$P3_ROOT" "$COMMIT" "$OWNERSHIP" "$SPECIAL"
opts=()
if [[ -n ${SD_COMPRESSION:-} ]]; then
    MKFS_BTRFS="$TOOLS/sd-btrfs/usr/sbin/mkfs.btrfs"
    opts+=(--compress "$SD_COMPRESSION")
fi
"$MKFS_BTRFS" "${opts[@]}" -f -L root -U "${ROOT_FS_UUID:-489b705f-8774-4a6b-8849-3d47fcbd6dd5}" -m single --rootdir "$P3_ROOT" --shrink "$P3_IMG"
' _ "$IMAGE_BUILD" "$P3_ROOT" "$COMMIT" "$OWNERSHIP" "$SPECIAL" "$P3_IMG" "$MKFS_BTRFS" > "$IMAGE_BUILD/p3-build.log" 2>&1

P3_SIZE="$(stat -c%s "$P3_IMG")"
if (( P3_SIZE % 512 )); then
    P3_SIZE=$(( (P3_SIZE + 511) / 512 * 512 ))
    truncate -s "$P3_SIZE" "$P3_IMG"
fi

"$BTRFS_ROOT/bin/btrfs" check --readonly "$P3_IMG" > "$IMAGE_BUILD/p3-check.log" 2>&1
echo "P3_SIZE=$P3_SIZE"
echo "P3_SHA256=$(sha256sum "$P3_IMG" | awk '{print $1}')"
echo "P3_CHECK=ok"
