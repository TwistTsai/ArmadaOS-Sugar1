#!/bin/bash
# Run with podman unshare, using the local arm64 build only.
set -euo pipefail
cd "$(dirname "$0")/.."
test "$(id -u)" = 0
test -n "${_CONTAINERS_USERNS_CONFIGURED:-}"
image=${SUGAR_LOCAL_SYSTEM:-localhost/armada-sugar1:dev}
test "$(podman image inspect --format '{{.Architecture}}' "$image")" = arm64
base=$PWD/.work/native-inputs/base
mkdir "$base"
tree=$base/deployment
mkdir -p "$tree"/p{1,3}-root
sys=$tree/p3-root
esp=$tree/p1-root
repo=$sys/ostree/repo
stage=$base/rootfs
mkdir "$stage"
src=$(podman image mount "$image")
trap 'podman image unmount "$image" >/dev/null' EXIT
for name in usr bin lib lib64 sbin; do
    if test -e "$src/$name" || test -L "$src/$name"; then
        cp -a --reflink=auto "$src/$name" "$stage/"
    fi
done
# ostree-prepare-root bind-mounts the physical root here before switch-root.
mkdir -p "$stage"/{dev,proc,run,sys,sysroot,tmp,var,boot,usr/etc}
ln -s sysroot/ostree "$stage/ostree"
for link in home:var/home root:var/roothome opt:var/opt mnt:var/mnt media:run/media srv:var/srv; do
    ln -s "${link#*:}" "$stage/${link%:*}"
done
cp -a "$src/etc/." "$stage/usr/etc/"
if [[ -z ${SUGAR_LOCAL_SYSTEM:-} ]]; then
    python3 source/password.py "$stage/usr/etc/shadow"
fi
ln -s usr/etc "$stage/etc"
systemd-hwdb --root="$stage" update
unlink "$stage/etc"
test -s "$stage/usr/etc/udev/hwdb.bin"
test -s "$stage/usr/lib/modules/7.4.0/initramfs.img"
cmp "$stage/usr/lib/modules/7.4.0/vmlinuz" .work/kernel/linux-7.4/arch/arm64/boot/Image
sha256sum "$stage/usr/lib/modules/7.4.0/vmlinuz" | cut -d' ' -f1 >"$base/KERNEL_SHA256"
# Include the independently built plugin in the OSTree commit itself.
plugin=$stage/usr/share/decky-plugins/armada-control
test -s .work/control/sugar1-manifest.json
test -d "$plugin"
find "$plugin" -mindepth 1 -delete
cp -a .work/control/. "$plugin/"
for name in armada-control armada-powerd device-env; do
    cp -a --remove-destination "runtime/$name" "$stage/usr/libexec/armada/$name"
done
for name in sugar1_hw.py sugar1_controller.py sugar1-gamepad.yaml.in; do
    cp -a --remove-destination "overlay/etc/armada/$name" "$stage/usr/etc/armada/$name"
done
ostree admin init-fs --modern "$sys"
ostree admin os-init --sysroot="$sys" default
ostree --repo="$repo" config set sysroot.bootloader none
ostree --repo="$repo" config set sysroot.bootprefix true
ostree --repo="$repo" commit --branch=armada/45/aarch64 --tree="dir=$stage" \
    --add-metadata-string="version=$(cat "$stage/usr/lib/armada/version").sugar1" >"$base/OSTREE_COMMIT"
ostree admin deploy --sysroot="$sys" --os=default --karg-none armada/45/aarch64
ostree admin status --sysroot="$sys"
ostree --repo="$repo" fsck --quiet
mv "$sys/boot" "$tree/p2-root"
mkdir "$sys/boot"
boot=$tree/p2-root
entry=$boot/loader/entries/ostree-1.conf
sum=$(sed -n 's|^linux .*/default-\([0-9a-f]*\)/vmlinuz-7.4.0$|\1|p' "$entry")
[[ $sum =~ ^[a-f0-9]{64}$ ]]
echo "$sum" >"$base/OSTREE_BOOTSUM"
dep=$sys/ostree/deploy/default
test "$(realpath -e "$sys/ostree/boot.1/default/$sum/0")" = "$dep/deploy/$(cat "$base/OSTREE_COMMIT").0"
cp -a --reflink=auto "$src/var/." "$dep/var/"
test -s "$dep/var/home/armada/.local/share/Steam/steamrtarm64/libcef.so"
etc=$dep/deploy/$(cat "$base/OSTREE_COMMIT").0/etc
printf '%s\n' 'UUID=c5f1d96e-b976-48e4-95e1-753d90242360 /boot ext4 ro 0 0' \
  'UUID=5355-4731 /boot/efi vfat umask=0077,shortname=winnt 0 2' >"$etc/fstab"
for unit in gamescope screen; do
    drop=$etc/systemd/user/armada-bottom-$unit.service.d
    mkdir -p "$drop"
    printf '[Unit]\nConditionPathExists=/run/sugar1/enable-secondary\n' >"$drop/sugar1-secondary.conf"
done
install -Dm644 upstream/initrd/usr/lib/sugar1/armada.conf "$etc/sddm.conf.d/armada.conf"
install -Dm644 upstream/initrd/usr/lib/sugar1/steam "$etc/gamescope-session-plus/sessions.d/steam"
install -Dm755 overlay/etc/armada/sugar1-client "$etc/armada/sugar1-client"
install -Dm644 overlay/home/.config/steamos-manager/state.toml "$dep/var/home/armada/.config/steamos-manager/state.toml"
mkdir -p "$esp"/{loader/entries,dtbs/qcom,openabl/SM8650}
printf 'timeout 3\neditor no\ndefault armada-*\n' >"$esp/loader/loader.conf"
cp -a "$boot/ostree" "$esp/"
cp "$boot/ostree/default-$sum/dtb/qcom/sm8650-onexsugar-sugar1.dtb" "$esp/dtbs/qcom/"
abl=$stage/usr/lib/openabl-updater
digest=$(sed -n 's/^ARMADA_ABL_SHA256_SM8650=//p' "$abl/manifest-v2")
[[ $digest =~ ^[a-f0-9]{64}$ ]]
cp "$abl/abl_signed-SM8650.elf" "$esp/openabl/SM8650/"
(cd "$esp/openabl/SM8650" && echo "$digest  abl_signed-SM8650.elf" >abl_signed-SM8650.elf.sha256 && sha256sum -c *.sha256)
python3 source/ownership.py "$base"
