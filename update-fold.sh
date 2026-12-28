#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
unit=sugar1-fold.service
if [[ ${1:-} == --rollback ]]; then
    systemctl --user disable --now "$unit"
    exit
fi
test -r /sys/bus/platform/devices/sugar1_fold_hall/folded
for file in .config/systemd/user/$unit .local/lib/sugar1/fold.py; do
    install -Dm644 "overlay/home/$file" "$HOME/$file"
done
systemctl --user daemon-reload
systemctl --user enable "$unit"
if systemctl --user is-active --quiet gamescope-session-plus@steam.service; then
    systemctl --user restart "$unit"
fi
