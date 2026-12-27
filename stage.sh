#!/bin/bash
set -euo pipefail
base=p3-root/ostree/deploy/default
e=$base/deploy/$(cat ../OSTREE_COMMIT).0/etc
h=$base/var/home/armada
cp -a "$PORT/overlay/etc/." "$e/"
cp -a "$PORT/overlay/home/." "$h/"
cp "$PORT"/inputs/modules/{sugar1-xpad,hid-oxp,sugar1_touch}.ko "$e/armada/"
plugin=$h/homebrew/plugins/sugar1-controls
mkdir -p "$plugin"
cp -a "$PORT"/plugin/{main.py,package.json,plugin.json,dist} "$plugin/"
HOME=$(realpath "$h") python3 "$PORT/transparent.py" "$e/.."
test -s "$h/.local/share/icons/SugarInvisible/cursors/left_ptr"
u=$h/.config/systemd/user
s=$e/systemd/system
mkdir -p "$u"/{default.target.wants,gamescope-session-plus@steam.service.wants,sugar1-plasma.service.wants} "$s"/{sleep.target.wants,multi-user.target.wants}
for x in heart rumble; do ln -sf ../sugar1-$x.service "$u/default.target.wants/"; done
ln -sf ../sugar1-rotate.service "$u/gamescope-session-plus@steam.service.wants/"
ln -sf ../sugar1-pointer.service "$u/sugar1-plasma.service.wants/"
for x in reserve.path touch.path pad.service xpad.service; do ln -sf ../sugar1-$x "$s/multi-user.target.wants/"; done
for x in mcu touch-sleep; do ln -sf ../sugar1-$x.service "$s/sleep.target.wants/"; done
rm -f "$s/sysinit.target.wants/sugar1-snapshot.service"
ln -sf /dev/null "$s/armada-installer-visibility.service"
python3 - <<'PY'
from pathlib import Path
import json
root=Path('p3-root').resolve()
data=json.load(open('../r5b-full/special-modes.json'))
m={str(root/k.split('/p3-root/')[1]):v for k,v in data.items()}
assert m and all(Path(k).exists() for k in m)
Path('special-modes.json').write_text(json.dumps(m))
PY
