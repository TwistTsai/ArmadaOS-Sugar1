#!/bin/bash
# Native DNF solves dependencies for ARM64. RPM runs target scripts via binfmt.
set -euo pipefail
cd "$(dirname "$0")/../.work"
test -n "${_CONTAINERS_USERNS_CONFIGURED:-}"
base=${FEDORA_BOOTC:-$(cat ../source/fedora.lock)}
id=$(podman create --arch arm64 --pull=missing "$base" true)
trap 'podman rm -f "$id" >/dev/null' EXIT
root=$(podman mount "$id")
test ! -e "$root/etc/dnf/versionlock.toml"
install -m0644 src/build_files/versionlock.toml "$root/etc/dnf/versionlock.toml"
mkdir -p native-cache
podman run --rm --arch amd64 --network host -v "$root:/target" \
    -v "$PWD/native-cache:/target/var/cache" --tmpfs /target/var/log \
    -v "$PWD/src/build_files/10-base-packages.sh:/base:ro" localhost/sugar1-cross:45 bash -ec '
mkdir -p /etc/rpm /etc/pki/rpm-gpg
# Debian RPM requests nested namespaces unavailable in rootless Podman.
rm -f /usr/lib/rpm/macros.d/macros.transaction_unshare
echo "%_dbpath /usr/lib/sysimage/rpm" > /etc/rpm/macros.sugar1
dnf5() {
    mkdir -p /usr/share/pki/rpm-gpg
    cp -a /target/usr/share/pki/rpm-gpg/. /usr/share/pki/rpm-gpg/
    cp -a /target/etc/pki/rpm-gpg/. /etc/pki/rpm-gpg/
    command dnf5 --installroot=/target --forcearch=aarch64 --releasever=45 --setopt=max_parallel_downloads=8 --setopt=keepcache=True "$@"
}
sed "s|/etc/flatpak|/target/etc/flatpak|g" /base >/tmp/base.sh
export SUGAR_INSTALLROOT=/target
source /tmp/base.sh
rpm --root /target -qa --qf "%{ARCH}\n" | sort | uniq -c
test -z "$(rpm --root /target -qa --qf "%{NAME} %{ARCH}\n" | grep -Ev " (noarch|aarch64)$|^gpg-pubkey " || :)"
'
rm "$root/etc/dnf/versionlock.toml"
podman unmount "$id"
podman commit "$id" localhost/sugar1-native-base:45
