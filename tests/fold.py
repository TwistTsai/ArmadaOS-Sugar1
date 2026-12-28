import sys
from pathlib import Path
from unittest.mock import patch, call
sys.path.insert(0, str(Path('overlay/home/.local/lib/sugar1').resolve()))
import fold

with patch.object(fold, 'apply', return_value=True) as apply:
    switch = fold.Switch()
    for state in '11100111x111000000111':
        switch.sample(state)
    assert apply.call_args_list == [call(True), call(False), call(True)]
    # A manual change does not alter GPIO65 and must remain in effect.
    for _ in range(50):
        switch.sample('1')
    assert apply.call_count == 3
with patch.object(fold, 'ctl', return_value=False) as ctl:
    assert not fold.apply(False) and not fold.apply(True)
    assert ctl.call_args_list == 2*[call('is-active','--quiet',fold.GAME)]
with patch.object(fold, 'apply', side_effect=[False,True]) as apply, patch.object(fold.time,'monotonic',return_value=10) as clock:
    switch = fold.Switch()
    for state in '00000':
        switch.sample(state)
    assert apply.call_count == 1
    clock.return_value = 14
    switch.sample('0')
    assert apply.call_count == 2 and switch.last == '0'
with patch.object(fold, 'ctl',return_value=True) as ctl, patch.object(fold,'LEASE') as lease:
    lease.is_socket.return_value = False
    assert not fold.apply(False)
    assert ctl.call_count == 1
    assert fold.apply(True)
    ctl.assert_called_with('stop',fold.PLASMA,fold.BOTTOM)
print('Fold checks passed')
