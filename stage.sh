#!/bin/bash
set -euo pipefail
base=p3-root/ostree/deploy/default
e=$base/deploy/$(cat ../OSTREE_COMMIT).0/etc
h=$base/var/home/armada
cp -a "$PORT/overlay/etc/." "$e/"
cp -a "$PORT/overlay/var/." "$base/var/"
cp -a "$PORT/overlay/home/." "$h/"
cp "$PORT"/modules/{sugar1-xpad,hid-oxp,sugar1_touch}.ko "$e/armada/"
install -Dm644 "$e/../usr/share/icons/hicolor/48x48/apps/steam.png" "$h/.local/share/icons/hicolor/48x48/apps/steam.png"
usr=$e/../usr
for file in libexec/armada/{armada-control,armada-powerd,device-env} lib/armada/devices/onexsugar-sugar1.conf; do
    cp --remove-destination -a "$PORT/runtime/${file##*/}" "$usr/$file"
done
mkdir -p "$usr/share/armada-rgb"
cp --remove-destination "$PORT/runtime/profiles.json" "$usr/share/armada-rgb/profiles.json"
HOME=$(realpath "$h") python3 "$PORT/transparent.py" "$e/.."
test -s "$h/.local/share/icons/SugarInvisible/cursors/left_ptr"
u=$h/.config/systemd/user
s=$e/systemd/system
mkdir -p "$u"/{default.target.wants,gamescope-session-plus@steam.service.wants,sugar1-plasma.service.wants} "$s"/{sleep.target.wants,multi-user.target.wants}
mkdir -p "$u/plasma-workspace.target.wants"
ln -sf ../sugar1-main-mobile.service "$u/plasma-workspace.target.wants/"
for x in heart rumble; do ln -sf ../sugar1-$x.service "$u/default.target.wants/"; done
ln -sf ../sugar1-rotate.service "$u/gamescope-session-plus@steam.service.wants/"
mkdir -p "$u/pipewire.service.wants"
ln -sf ../sugar1-speakers.service "$u/pipewire.service.wants/"
ln -sf ../sugar1-fold.service "$u/gamescope-session-plus@steam.service.wants/"
ln -sf ../sugar1-pointer.service "$u/sugar1-plasma.service.wants/"
for x in reserve.path decky.path dp.path touch.path pad.service xpad.service hardware.service haptics.service; do ln -sf ../sugar1-$x "$s/multi-user.target.wants/"; done
for x in mcu power-sleep touch-sleep; do ln -sf ../sugar1-$x.service "$s/sleep.target.wants/"; done
mkdir -p "$s/timers.target.wants"
ln -sf ../sugar1-policy.timer "$s/timers.target.wants/"
ln -sf /dev/null "$s/armada-installer-visibility.service"
cp ../deployment/special-modes.json .
