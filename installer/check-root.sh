#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

commit=$(cat ../OSTREE_COMMIT)
root=ostree/deploy/default
dep=$root/deploy/$commit.0
home=$root/var/home/armada
# Check the mount target in the actual Btrfs image, including empty directories.
test -d "p3-root/$dep/sysroot" && test ! -L "p3-root/$dep/sysroot" || {
    echo "Missing OSTree sysroot mount point" >&2
    exit 1
}
files=(
 "$dep/sysroot"
 "$dep/usr/lib/modules/${SUGAR_KVER}/vmlinuz"
 "$dep/usr/libexec/armada/armada-powerd"
 "$home/.local/share/Steam/steamrtarm64/libcef.so"
 "$dep/etc/armada/sugar1-xpad.ko" "$home/.local/lib/sugar1/touch.py" "$home/.local/lib/sugar1/grid.py" "$home/.config/sugar1-mobile/plasmakeyboardrc" "$home/.config/sugar1-mobile/kcminputrc" "$home/.config/systemd/user/sugar1-plasma.service.d/50-mobile.conf" "$home/.local/share/icons/SugarInvisible/cursors/left_ptr"
 "$dep/etc/armada/sugar1_touch.ko" "$dep/etc/armada/hid-oxp.ko" "$dep/etc/armada/power-profiles.conf" "$dep/etc/armada/sugar1-desktop-hook" "$dep/etc/systemd/system/sugar1-pad.service" "$dep/etc/systemd/system/sugar1-mcu.service" "$dep/etc/systemd/system/sugar1-touch-sleep.service" "$home/.local/lib/sugar1/rotate.py" "$home/.local/lib/sugar1-heart/heart.py" "$home/.config/gamescope-session-plus/sessions.d/steam" "$dep/usr/libexec/armada/armada-control" "$dep/usr/share/armada-rgb/profiles.json" "$home/.local/state/armada/steam-setup-shown" "$home/.config/armada/plasma/bottom/kwinoutputconfig.json"
 "$dep/etc/sddm.conf.d/armada.conf"
 "$dep/etc/armada/sugar1-client"
 "$dep/etc/systemd/user/armada-bottom-gamescope.service.d/sugar1-secondary.conf"
 "$dep/etc/systemd/user/armada-bottom-screen.service.d/sugar1-secondary.conf"
 "$home/.config/steamos-manager/state.toml"
 "$dep/etc/gamescope-session-plus/sessions.d/steam"
 "$dep/usr/libexec/armada/session-control"
 "$dep/usr/lib/armada/plasma-session-lib"
 "$dep/usr/share/wayland-sessions/gamescope-session-steam.desktop"
 "$dep/usr/lib/systemd/system/sddm.service.d/armada-splash.conf"
 "$dep/usr/lib/systemd/system/armada-session-default.service"
 "$dep/usr/share/gamescope-session-plus/gamescope-session-plus"
 "$dep/usr/lib/armada/devices/onexsugar-sugar1.conf"
 "$dep/usr/libexec/armada/device-env"
 "$dep/usr/lib/armada/devices/defaults.conf"
)
while IFS= read -r -d '' item; do
    case "$item" in
        home/*) files+=("$home/${item#home/}") ;;
        etc/*) files+=("$dep/$item") ;;
        var/*) files+=("$root/$item") ;;
    esac
done < <(find "$PORT/overlay" \( -type f -o -type l \) -printf '%P\0')
files+=("$home/.local/share/icons/hicolor/48x48/apps/steam.png")
while IFS= read -r -d "" item; do
    files+=("$dep/usr/share/decky-plugins/armada-control/$item")
done < <(find "$PORT/.work/control" -type f -printf '%P\0')
for item in p3-root/"$home"/.config/systemd/user/*.wants/sugar1-* p3-root/"$dep"/etc/systemd/system/*.wants/sugar1-*; do
    [[ -L "$item" ]] && files+=("${item#p3-root/}")
done
mapfile -t files < <(printf '%s\n' "${files[@]}" | sort -u)
pattern=$(python3 - "${files[@]}" <<'PY'
import sys
root={}
for path in sys.argv[1:]:
 n=root
 for segment in path.split('/'): n=n.setdefault(segment,{})
def paths(t):
 return '(|'+'|'.join('/'+s.replace('.',r'\.').replace('+',r'\+')+paths(x) for s,x in t.items())+')' if t else ''
print('^/(|'+paths(root)[3:-1]+')$')
PY
)
mkdir -p readback
bash ./btr restore -o -S --path-regex "$pattern" p3.img readback
for file in "${files[@]}"; do
    if [[ "$file" == "$dep/sysroot" ]]; then
        test -d "readback/$file"
        test ! -L "readback/$file"
    elif [[ -L "p3-root/$file" ]]; then
        test "$(readlink "p3-root/$file")" = "$(readlink "readback/$file")"
    else
        cmp "p3-root/$file" "readback/$file"
    fi
done
echo "Btrfs readback: ${#files[@]} files verified"
