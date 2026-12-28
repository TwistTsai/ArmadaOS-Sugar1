#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
dest="$HOME/homebrew/plugins/sugar1-controls"
files=(main.py package.json dist/index.js dist/index.js.map)
cmp plugin/plugin.json "$dest/plugin.json"
restore() {
    for file in "${files[@]}"; do
        sudo install -m 755 "backup/$file" "$dest/$file" || return 1
    done
    sudo systemctl restart plugin_loader
}
if [[ ${1:-} == --rollback ]]; then
    test -s backup/main.py
    restore
    exit
fi
if [[ -f SHA256SUMS ]]; then sha256sum -c SHA256SUMS; fi
sudo -v
if [[ ! -d backup ]]; then
    tmp=$(mktemp -d ./backup.XXXXXX)
    mkdir "$tmp/dist"
    for file in "${files[@]}"; do cp "$dest/$file" "$tmp/$file"; done
    mv "$tmp" backup
fi
trap 'trap - ERR; echo "Restoring plugin"; restore; exit 1' ERR
for file in "${files[@]}"; do
    sudo install -m 755 "plugin/$file" "$dest/$file"
    cmp "plugin/$file" "$dest/$file"
done
sudo systemctl restart plugin_loader
sleep 3
systemctl is-active --quiet plugin_loader
trap - ERR
echo 'Sugar Control 0.1.7 installed'
