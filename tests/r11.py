"""Preflight the factory settings shared with the verified Sugar 1."""
from pathlib import Path
import json

root = Path('overlay')
home = root/'home'
cfg = home/'.config'
small = cfg/'sugar1-mobile'
assert (root/'etc/locale.conf').read_text().strip() == 'LANG=zh_CN.UTF-8'
assert str((root/'etc/localtime').readlink()) == '../usr/share/zoneinfo/Asia/Shanghai'
state = (cfg/'steamos-manager/state.toml').read_text()
assert 'default_login_mode = "Game"' in state
assert 'desktop_session = "armada-plasma-mobile.desktop"' in state
for folder, output, name in [(cfg,cfg,'DSI-2'),(small,small/'armada/plasma/bottom','X11-0')]:
    assert 'ColorScheme=BreezeDark' in (folder/'kdeglobals').read_text()
    assert 'LANG=zh_CN.UTF-8' in (folder/'plasma-localerc').read_text()
    data = json.loads((output/'kwinoutputconfig.json').read_text())
    screen, = next(item['data'] for item in data if item['name']=='outputs')
    assert screen['connectorName']==name and screen['scale']==2
    assert 'enabledLocales=zh_CN,en_US' in ((output if folder==small else cfg/'plasma-mobile')/'plasmakeyboardrc').read_text()
layout='plasma-org.kde.plasma.mobileshell-appletsrc'
assert 'armada-return-to-gamemode.desktop' in (cfg/layout).read_text()
assert 'Icon=steam' in (home/'.local/share/applications/armada-return-to-gamemode.desktop').read_text()
for entry in [small/layout,small/'menus/applications-merged/sugar1-settings.menu']:
    assert 'org.kde.mobile.plasmasettings.desktop' in entry.read_text()
for unit in ['sugar1-fold','sugar1-main-mobile','sugar1-pointer','sugar1-rotate']:
    assert (cfg/f'systemd/user/{unit}.service').exists()
    assert unit in Path('stage.sh').read_text()
assert not (home/'.ssh').exists() and not (home/'.local/share/Steam').exists()
assert json.loads(Path('plugin/package.json').read_text())['version']=='0.1.7'
print('R11 desktop, plugin and session defaults verified')
