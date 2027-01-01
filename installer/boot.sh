set -euo pipefail
cd "$(dirname "$0")"
mode=$1
export PATH="$PATH:/usr/sbin:/sbin"
z=$TOOLS/zstd-root/usr/bin/zstd
mkdir -p "$mode"
cd "$mode"
for i in 1 2; do
  mkdir -p p$i-root
  cp -a ../.."/deployment/p$i-root/." p$i-root/
done
# The boot filesystem is mounted read-only, so the ESP needs an existing target.
mkdir -p p2-root/efi
sub=ostree/default-$(cat ../../OSTREE_BOOTSUM)
entry=p2-root/loader/entries/ostree-1.conf
sum=$(cat ../../OSTREE_BOOTSUM)
[[ $sum =~ ^[0-9a-f]{64}$ ]]
sed "s/@BOOTSUM@/$sum/g;s/@KVER@/$SUGAR_KVER/g;s/@VERSION@/$SUGAR_OS_VERSION/g" ../sugar1.conf >"$entry"
if [[ $mode = internal ]]; then
    sed -i 's/b400a0d4-c2e8-43a9-b5f6-6c0603b6bd4e/489b705f-8774-4a6b-8849-3d47fcbd6dd5/g;s/c5f1d96e-b976-48e4-95e1-753d90242360/dde7948b-cd9a-4558-a82e-edc629b973be/g;s/s.r=8s/s.r=8i/' "$entry"
    sed -i 's/^timeout .*/timeout 0/' p1-root/loader/loader.conf
    size=1G
    uuid=dde7948b-cd9a-4558-a82e-edc629b973be
    rm -r p1-root/openabl
else
    size=256M
    uuid=c5f1d96e-b976-48e4-95e1-753d90242360
    if [[ ${SUGAR_SD_ONLY:-0} == 1 ]]; then
        size=512M
    else
    (cd ../tree; find usr|cpio -o -H newc --owner=0:0) >extra
    ( "$z" -dc ../../deployment/p2-root/$sub/initramfs-${SUGAR_KVER}.img; cat extra ) | "$z" -T3 -10 -c >p2-root/$sub/initramfs-${SUGAR_KVER}.img
    fi
fi
export ESP=$PWD/p1-root BOOTROOT=$PWD/p2-root SYSROOT=$(realpath ../../deployment/p3-root)
d=$(echo "$SYSROOT"/ostree/deploy/default/deploy/*/)
export ARGS_FILE=$d/usr/lib/armada/bootimg-args DTB_LIST=$d/usr/lib/armada/supported-dtbs MKBOOTIMG=$d/usr/libexec/armada/mkbootimg.py
export BOOTIMG=$d/usr/libexec/armada/armada-bootimg-update EFIUPDATE=$d/usr/libexec/armada/armada-efi-update
unshare -Urm bash -ec '
mount --bind "$ESP" "$ESP"
mount -t tmpfs tmpfs /run
for n in 1 2; do
    bash "$1"
    (cd "$ESP"; find . -type f -print0 |sort -z|xargs -0 sha256sum) > sync-$n.sha256
done
cmp sync-1.sha256 sync-2.sha256
' _ "$d/usr/libexec/armada/armada-boot-update"
truncate -s "$size" p2.img
fr=$TOOLS/fakeroot-root/usr
if [[ -x $fr/bin/fakeroot ]]; then
    fakeroot_cmd=("$fr/bin/fakeroot")
else
    fakeroot_cmd=("$fr/bin/fakeroot-sysv" -l "$fr/lib/$(uname -m)-linux-gnu/libfakeroot/libfakeroot-sysv.so" -f "$fr/bin/faked-sysv")
fi
FAKEROOTDONTTRYCHOWN=1 "${fakeroot_cmd[@]}" -- bash -ec 'chown -hR 0:0 p2-root; mkfs.ext4 -b4096 -q -F -L boot -U "$1" -E root_owner=0:0 -d p2-root p2.img' _ "$uuid"
e2fsck -fn p2.img
debugfs -R "stat /efi" p2.img 2>/dev/null | grep -q "Type: directory"
mt=$TOOLS/deb-mtools/root
export PATH=$mt/usr/bin:$mt/usr/sbin:$PATH MTOOLS_SKIP_CHECK=1 LD_LIBRARY_PATH=$mt/usr/lib/$(uname -m)-linux-gnu:$mt/lib/$(uname -m)-linux-gnu
if [[ $mode = internal ]]; then
    truncate -s 512M p1.img
    mkfs.fat -F16 -S4096 -s4 -n ARMADA -i 58315347 p1.img
else
    if [[ ${SUGAR_SD_ONLY:-0} == 1 ]]; then truncate -s 512M p1.img; else truncate -s 384M p1.img; fi
    mkfs.fat -F32 -n ARMADA -i 53554731 p1.img
fi
mcopy -i p1.img -s p1-root/* p1-root/.armada-bootimg.id ::/
fsck.fat -vn p1.img >fat.log
mcopy -i p1.img ::/KERNEL kernel.check
cmp kernel.check p1-root/KERNEL
rm kernel.check
grep '^options' p1-root/loader/entries/*
