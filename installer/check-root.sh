#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

commit=$(cat ../OSTREE_COMMIT)
root=ostree/deploy/default
dep=$root/deploy/$commit.0
home=$root/var/home/armada
files=(
 "$dep/etc/armada/sugar1-xpad.ko" "$home/.local/lib/sugar1/touch.py" "$home/.local/lib/sugar1/grid.py" "$home/.config/sugar1-mobile/plasmakeyboardrc" "$home/.config/sugar1-mobile/kcminputrc" "$home/.config/systemd/user/sugar1-plasma.service.d/50-mobile.conf" "$home/.local/share/icons/SugarInvisible/cursors/left_ptr"
 "$dep/etc/armada/sugar1_touch.ko" "$dep/etc/armada/hid-oxp.ko" "$dep/etc/armada/power-profiles.conf" "$dep/etc/armada/sugar1-desktop-hook" "$dep/etc/systemd/system/sugar1-pad.service" "$dep/etc/systemd/system/sugar1-mcu.service" "$dep/etc/systemd/system/sugar1-touch-sleep.service" "$home/.local/lib/sugar1/rotate.py" "$home/.local/lib/sugar1-heart/heart.py" "$home/.config/gamescope-session-plus/sessions.d/steam" "$home/homebrew/plugins/sugar1-controls/main.py" "$home/homebrew/plugins/sugar1-controls/dist/index.js" "$home/.local/state/armada/steam-setup-shown" "$home/.config/armada/plasma/bottom/kwinoutputconfig.json"
 "$dep/etc/sddm.conf.d/armada.conf"
 "$dep/etc/armada/sugar1-client"
 "$dep/etc/systemd/user/armada-bottom-gamescope.service.d/r5.conf"
 "$dep/etc/systemd/user/armada-bottom-screen.service.d/r5.conf"
 "$home/.config/steamos-manager/state.toml"
 "$dep/etc/gamescope-session-plus/sessions.d/steam"
 "$dep/etc/armada/sugar1-snapshot"
 "$dep/etc/systemd/system/sugar1-snapshot.service"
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
for file in p3-root/$home/sugar1-tests/{0*.sh,common.sh,*.py}; do files+=("${file#p3-root/}"); done
pattern=$(python3 - "${files[@]}" <<'PY'
import sys
root={}
for path in sys.argv[1:]:
 n=root
 for segment in path.split('/'): n=n.setdefault(segment,{})
def paths(t):
 return '(|'+'|'.join('/'+s.replace('.',r'\.')+paths(x) for s,x in t.items())+')' if t else ''
print('^/(|'+paths(root)[3:-1]+')$')
PY
)
mkdir -p readback
bash ./btr restore -o --path-regex "$pattern" p3.img readback
for file in "${files[@]}"; do cmp "p3-root/$file" "readback/$file"; done
echo "Btrfs readback: ${#files[@]} files verified"
