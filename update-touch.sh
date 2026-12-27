#!/bin/bash
# Run as armada on a Sugar 1 already configured with R10 Plasma Mobile.
set -euo pipefail
cd "$(dirname "$0")"
lib="$HOME/.local/lib/sugar1"
test -e "$lib/rotate.py"
test -f "$lib/touch.py"
test -e "$HOME/.config/systemd/user/sugar1-plasma.service.d/50-mobile.conf"
command -v wayland-info >/dev/null
dest=$lib/touch.py
backup=$lib/touch.py.r10
test -f "$backup" || cp -p "$dest" "$backup"
if [[ ${1:-} == --rollback ]]; then
    src=$backup
else
    src=overlay/home/.local/lib/sugar1/touch.py
fi
install -m644 "$src" "$dest.new"
mv "$dest.new" "$dest"
if systemctl --user is-active --quiet sugar1-pointer; then
    systemctl --user restart sugar1-pointer
fi
