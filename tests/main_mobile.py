from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0, str(Path('overlay/home/.local/lib/sugar1').resolve()))
import main_mobile as mobile

seen = []
mobile.follow('0100x11100', lambda side: seen.append(side) or True)
assert seen == ['left', 'right', 'left']
seen.clear()
mobile.follow('1111', lambda side: seen.append(side) or False, iter([0,0,1,5,5]).__next__)
assert seen == ['right', 'right']
with patch.object(mobile.subprocess, 'run') as run:
    assert mobile.rotate('left')
    run.assert_called_once_with(['kscreen-doctor','output.DSI-2.rotation.left'], check=True, timeout=5)
print('Standalone rotation checks passed')
