#!/usr/bin/env bash
set -euo pipefail

WORK=$(realpath ..)
IMAGE_BUILD=$PWD
P3_ROOT=$(realpath "$IMAGE_BUILD/p3-root")
P3_IMG="$IMAGE_BUILD/p3.img"
COMMIT="$(cat "$WORK/OSTREE_COMMIT")"
OWNERSHIP="$WORK/oci-ownership.json"
SPECIAL="$IMAGE_BUILD/special-modes.json"

BTRFS_ROOT=$TOOLS/btrfs-root
MKFS_BTRFS="$BTRFS_ROOT/sbin/mkfs.btrfs"

P3_INITIAL_SIZE="${P3_INITIAL_SIZE:-21474836480}"

export PATH="$BTRFS_ROOT/sbin:$BTRFS_ROOT/bin:$PATH"
export LD_LIBRARY_PATH="$BTRFS_ROOT/lib/$(uname -m)-linux-gnu:$BTRFS_ROOT/usr/lib/$(uname -m)-linux-gnu:${LD_LIBRARY_PATH:-}"


python3 - "$P3_IMG" <<'PY'
import pathlib
import sys
pathlib.Path(sys.argv[1]).unlink(missing_ok=True)
PY
truncate -s "$P3_INITIAL_SIZE" "$P3_IMG"

# mkfs.btrfs reads inode metadata directly. Use real mapped IDs for its
# entire run, including when the tool bypasses libc stat wrappers.
opts=(--shrink)
if [[ -n ${SD_COMPRESSION:-} ]]; then
    MKFS_BTRFS="$TOOLS/sd-btrfs/usr/sbin/mkfs.btrfs"
    opts+=(--compress "$SD_COMPRESSION")
fi
podman unshare python3 "$IMAGE_BUILD/apply-ownership.py" "$P3_ROOT" "$COMMIT" "$OWNERSHIP" "$SPECIAL" \
    "$MKFS_BTRFS" "${opts[@]}" -f -L root -U "${ROOT_FS_UUID:-489b705f-8774-4a6b-8849-3d47fcbd6dd5}" \
    -m single --rootdir "$P3_ROOT" "$P3_IMG" > "$IMAGE_BUILD/p3-build.log" 2>&1

P3_SIZE="$(stat -c%s "$P3_IMG")"
if (( P3_SIZE % 512 )); then
    P3_SIZE=$(( (P3_SIZE + 511) / 512 * 512 ))
    truncate -s "$P3_SIZE" "$P3_IMG"
fi

"$BTRFS_ROOT/bin/btrfs" check --readonly "$P3_IMG" > "$IMAGE_BUILD/p3-check.log" 2>&1 || {
    status=$?
    cat "$IMAGE_BUILD/p3-check.log" >&2
    exit "$status"
}
# Verify IDs from the resulting filesystem, not the staging directory.
dep=ostree/deploy/default/deploy/$COMMIT.0
pattern="^/(|ostree(|/deploy(|/default(|/deploy(|/$COMMIT[.]0(|/usr(|/bin(|/mount|/umount|/sudo))))|/var(|/home(|/armada))))))$"
check=$(mktemp -d)
podman unshare bash -ec '
    "$1" restore -m -S --path-regex "$2" "$3" "$4"
    for file in mount umount sudo; do
        test "$(stat -c %u:%g "$4/$5/usr/bin/$file")" = 0:0
    done
    test "$(stat -c %u:%g "$4/ostree/deploy/default/var/home/armada")" = 1000:1000
    find "$4" -depth -delete
' _ "$BTRFS_ROOT/bin/btrfs" "$pattern" "$P3_IMG" "$check" "$dep"
echo "P3_SIZE=$P3_SIZE"
echo "P3_SHA256=$(sha256sum "$P3_IMG" | awk '{print $1}')"
echo "P3_CHECK=ok"
