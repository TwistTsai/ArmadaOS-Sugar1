#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
unit=sugar1-main-mobile.service
session=armada-plasma-mobile.desktop
current() { timeout 8 steamosctl get-default-desktop-session | tail -1; }
keyboard="$HOME/.config/plasma-mobile/plasmakeyboardrc"
marker="$HOME/.local/lib/sugar1/main-mobile-keyboard.seed"
case ${1:-install} in
    install)
        case $(current) in
            armada-plasma.desktop|armada-plasma-mobile.desktop) ;;
            *) echo 'Unexpected desktop session' >&2; exit 1 ;;
        esac
        test -x /usr/bin/startplasmamobile
        test -f "/usr/share/wayland-sessions/$session"
        command -v kscreen-doctor >/dev/null
        install -Dm644 overlay/home/.local/lib/sugar1/main_mobile.py "$HOME/.local/lib/sugar1/main_mobile.py"
        install -Dm644 "overlay/home/.config/systemd/user/$unit" "$HOME/.config/systemd/user/$unit"
        if [[ ! -e $keyboard && ! -L $keyboard ]]; then
            install -Dm644 overlay/home/.config/sugar1-mobile/plasmakeyboardrc "$keyboard"
            cp "$keyboard" "$marker"
        fi
        systemctl --user daemon-reload
        systemctl --user enable "$unit"
        ;;
    --rollback)
        session=armada-plasma.desktop
        systemctl --user disable --now "$unit"
        if [[ -f $marker ]]; then
            if cmp -s "$marker" "$keyboard"; then rm "$keyboard"; fi
            rm "$marker"
        fi
        ;;
    *) echo 'Usage: bash update-main-mobile.sh [--rollback]' >&2; exit 2 ;;
esac
timeout 8 steamosctl set-default-desktop-session "$session"
test "$(current)" = "$session"
echo "Next desktop session: $session"
