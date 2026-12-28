#!/bin/bash
set -euo pipefail
data=${XDG_DATA_HOME:-$HOME/.local/share}
icon=icons/hicolor/48x48/apps/steam.png
entry=applications/armada-return-to-gamemode.desktop
export QT_QPA_PLATFORM=offscreen
if [[ ! -e "$data/$icon" ]]; then
    install -Dm644 "/usr/share/$icon" "$data/$icon"
fi
kiconfinder6 steam
mkdir -p "$data/applications"
if [[ ! -e "$data/$entry" ]]; then
    install -m644 "/usr/share/$entry" "$data/$entry"
fi
sed -i "s/^Icon=input-gaming$/Icon=steam/" "$data/$entry"
desktop-file-validate "$data/$entry"
grep -Fx "Icon=steam" "$data/$entry"
kbuildsycoca6 --noincremental
