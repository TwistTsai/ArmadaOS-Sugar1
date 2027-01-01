#!/bin/bash
set -euo pipefail
umask 022
cd "$(dirname "$0")"
if [[ $# == 0 ]]; then set -- both; fi
case "$1" in
    installer|sd) targets=("$1") ;;
    both) targets=(installer sd) ;;
    *) echo "Usage: $0 installer|sd|both [existing-input-directory]" >&2; exit 2 ;;
esac
test "$#" -le 2
for target in "${targets[@]}"; do
    img=out/armada-sugar1-0.1.1-$target.img
    if [[ -e $img || -e $img.sha256 ]]; then
        echo "Move $img and its checksum before rebuilding." >&2
        exit 1
    fi
done
if [[ -e .work/native-inputs || -e .work/work ]]; then
    echo "Save the previous logs and run make clean-image first." >&2
    exit 1
fi
unset SUGAR_SD_ONLY SUGAR_LOCAL_SYSTEM
export PATH="$PATH:/usr/sbin:/sbin"
unshare -Urm true
podman unshare true
if [[ $# == 2 ]]; then
    [[ $1 != both && $(uname -m) == x86_64 ]] || { echo "Archive mode requires one target and x86_64." >&2; exit 1; }
    SUGAR_INPUTS=$(realpath "$2")
    export SUGAR_INPUTS
    if [[ $1 == sd ]]; then exec make local-sd; else exec make local-image; fi
fi
for cmd in git curl podman make openssl systemd-hwdb python3 node npm cpio ostree zstd mkfs.ext4 e2fsck debugfs; do
    command -v "$cmd" >/dev/null || { echo "Missing $cmd. See source/README.md." >&2; exit 1; }
done
if [[ $(node --version) != v22.24.0 || $(npm --version) != 12.2.3 ]]; then
    mkdir -p .cache/node
    cp source/node/package*.json .cache/node/
    (cd .cache/node && npm ci --ignore-scripts --prefer-offline --no-audit --no-fund)
    export PATH="$PWD/.cache/node/node_modules/.bin:$PATH"
fi
[[ $(node --version) == v22.24.0 && $(npm --version) == 12.2.3 ]] || {
    echo "Could not activate locked Node.js and npm versions." >&2
    exit 1
}
echo "Node $(node --version), npm $(npm --version)"
python3 -c 'import sys; assert sys.version_info >= (3,12)'
if [[ $(uname -m) == x86_64 ]]; then
    grep -q '^flags:.*F' /proc/sys/fs/binfmt_misc/qemu-aarch64 ||
        { echo 'Enable qemu-aarch64 binfmt with the F flag.' >&2; exit 1; }
fi
bash upstream/tools.sh "$PWD/.work/tools"
if [[ -z ${SUGAR_PASSWORD_HASH_FILE:-} ]]; then
    SUGAR_PASSWORD_HASH_FILE=$(mktemp)
    trap 'rm -f -- "$SUGAR_PASSWORD_HASH_FILE"' EXIT
    export SUGAR_PASSWORD_HASH_FILE
    python3 source/password.py --create > "$SUGAR_PASSWORD_HASH_FILE"
fi
python3 source/password.py --check
mkdir -p .work
log=$(mktemp "$PWD/.work/source-system.XXXXXXXX.log")
echo "Build log: $log"
make -j2 source-system 2>&1 | tee "$log" || {
    status=$?
    grep -F -B 12 '***' "$log" | tail -n 50 >&2 || true
    echo "source-system failed (exit $status). Full log: $log" >&2
    exit "$status"
}
for target in "${targets[@]}"; do
    if [[ $target != "${targets[0]}" ]]; then make clean-image; fi
    make "assemble-$target"
done
