#!/bin/bash
# Run as armada while the small Plasma Mobile session is active.
set -euo pipefail
for pid in $(pgrep -x -u "$UID" plasmashell); do
    envfile=/proc/$pid/environ
    grep -zqx 'WAYLAND_DISPLAY=armada-plasma-bottom' "$envfile" || continue
    grep -zFxq "XDG_CONFIG_HOME=$HOME/.config/sugar1-mobile" "$envfile" || continue
    bus=$(tr '\0' '\n' < "$envfile" | sed -n 's/^DBUS_SESSION_BUS_ADDRESS=//p')
    test -n "$bus"
    test -f /usr/share/applications/org.kde.mobile.plasmasettings.desktop
    cfg="$HOME/.config/sugar1-mobile/plasma-org.kde.plasma.mobileshell-appletsrc"
    if [[ ! -e $cfg.before-settings ]]; then cp -p "$cfg" "$cfg.before-settings"; fi
    exec gdbus call --address "$bus" --dest org.kde.plasmashell --object-path /PlasmaShell \
        --method org.kde.PlasmaShell.evaluateScript '
        var d=desktops()[0];
        d.currentConfigGroup=["Folio"];
        var f=JSON.parse(d.readConfig("favorites","[]"));
        var id="org.kde.mobile.plasmasettings.desktop";
        if(!f.some(function(x){return x.storageId===id;})){
            f.push({storageId:id,type:"application"});
            d.writeConfig("favorites",JSON.stringify(f));
        }
        print(d.readConfig("favorites"));'
done
echo 'Small Plasma Mobile session is not running' >&2
exit 1
