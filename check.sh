#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
test -z "${PYTHONOPTIMIZE:-}"
for f in *.sh upstream/*.sh installer/*.sh installer/tree/usr/lib/sugar1-r11/* overlay/home/.local/lib/sugar1/plasma-bus; do bash -n "$f"; done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat installer/{base,installer}.inc > "$tmp/install.py"
cp installer/{layout.json,installed.json,test.py} "$tmp/"
(cd "$tmp"; python3 test.py)
python3 - <<'PY'
from pathlib import Path
import json,configparser
for folder in ('installer','overlay','plugin'):
 for p in Path(folder).rglob('*.py'):
  if 'node_modules' not in p.parts:compile(p.read_text(),str(p),'exec')
for p in ['plugin/plugin.json','plugin/package.json','plugin/package-lock.json']:
 json.loads(Path(p).read_text())
assert json.load(open('plugin/plugin.json'))['name']=='Sugar Control'
assert 'sugar1-meter' not in Path('plugin/main.py').read_text()
assert 'Sugar Control' in Path('plugin/dist/index.js').read_text()
u=Path('overlay/home/.config')
assert 'bottom mobile' in (u/'systemd/user/sugar1-plasma.service.d/50-mobile.conf').read_text()
assert 'zh_CN,en_US' in (u/'sugar1-mobile/armada/plasma/bottom/plasmakeyboardrc').read_text()
assert 'SugarInvisible' in (u/'sugar1-mobile/kcminputrc').read_text()
assert '190' == Path('overlay/home/.local/state/sugar1-heart/key').read_text().strip()
PY
mkdir -p "$tmp/usr/share/icons/Breeze/cursors"
touch "$tmp/usr/share/icons/Breeze/cursors/left_ptr"
HOME="$tmp" python3 transparent.py "$tmp"
test -s "$tmp/.icons/SugarInvisible/cursors/left_ptr"
python3 -B tests/touch.py
python3 -B tests/main_mobile.py
python3 -B tests/fold.py
python3 -B tests/rgb.py
python3 -B tests/plugin_rgb.py
python3 -B tests/r11.py
python3 -B tests/release.py
python3 -B tests/upstream.py
echo 'Offline checks passed'
