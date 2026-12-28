#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
dest="$HOME/homebrew/plugins/sugar1-controls"
systemctl --user is-enabled --quiet sugar1-fold.service
cmp plugin/main.py "$dest/main.py"
cmp plugin/plugin.json "$dest/plugin.json"
backup=$(mktemp -d "$HOME/sugar-fold-ui.XXXXXX")
echo "Backup $backup"
mkdir "$backup/dist"
for f in package.json dist/index.js dist/index.js.map; do
    cp "$dest/$f" "$backup/$f"
done
sudo -v
for f in dist/index.js dist/index.js.map package.json; do
    sudo install -m 755 "plugin/$f" "$dest/$f"
    cmp "plugin/$f" "$dest/$f"
done
sudo systemctl restart plugin_loader
