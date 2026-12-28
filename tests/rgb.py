from pathlib import Path
import runpy
from unittest.mock import patch

probe = runpy.run_path(str(Path('rgb-probe.py')))
switch = probe['switch']
color = probe['color']
assert switch(1, 3) == bytes.fromhex('b8 3f 01 fd 01 05 03') + bytes(55) + b'\x3f\xb8'
assert color((248,72,9)) == bytes.fromhex('b8 3f 01 fe 00 00 00 00 fe fe 00 00 f8 48 09') + bytes(47) + b'\x3f\xb8'
with patch('os.write', return_value=65) as write, patch('time.sleep'):
    probe['send'](10, switch(0,1))
    write.assert_called_once_with(10, b'\0'+switch(0,1))
state = probe['frame'](bytes([0xfc,0,5,2]))
with patch.dict(probe['probe'].__globals__) as env:
    from unittest.mock import Mock
    env['read_state'] = Mock(side_effect=[state,TimeoutError(),state])
    env['send'] = Mock()
    try:
        probe['probe'](10)
    except TimeoutError:
        pass
    env['send'].assert_called_with(10,switch(0,2))
    env['read_state'] = Mock(return_value=bytes(64))
    env['send'].reset_mock()
    probe['probe'](10)
    env['send'].assert_not_called()
print('RGB frame checks passed')

pulse = runpy.run_path('rgb-pulse.py')['pulse']
with patch.dict(pulse.__globals__) as env, patch('time.sleep'):
    env['query'] = Mock(return_value=None)
    env['power'] = Mock()
    pulse(7)
    assert [c.args for c in env['power'].call_args_list] == [(7,1,4),(7,0,1)]
    env['query'] = Mock(side_effect=[state, TimeoutError(), state])
    env['power'].reset_mock()
    try:
        pulse(7)
    except TimeoutError:
        pass
    env['power'].assert_called_with(7,0,2)
