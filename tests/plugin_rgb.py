import asyncio
import runpy
import tempfile
from pathlib import Path
from unittest.mock import patch, call

mod = runpy.run_path('plugin/main.py')
probe = runpy.run_path('rgb-probe.py')
base = mod['RGB_DEFAULT']
reports = mod['rgb_reports']
for level in range(1,5):
    cfg = dict(base,level=level)
    assert reports(cfg) == [b'\0'+probe['switch'](False, level)]
    cfg['on'] = True
    assert reports(cfg) == [b'\0'+probe['switch'](True,level), b'\0'+probe['color'](cfg['color'])]
    for mode in range(10):
        frame = reports(dict(cfg,mode=mode))[1]
        assert frame == b'\0'+probe['frame'](bytes([mode,0,2]))
for invalid in [dict(mode=10),dict(mode=-2),dict(level=True),dict(level=0),dict(level=5),
                dict(color=[0,1,256]),dict(color=[]),dict(on=1),dict(extra='x')]:
    try: reports(dict(base,**invalid))
    except ValueError: continue
    raise AssertionError(invalid)

async def check(root):
    node = root/'hidraw2'
    node.touch()
    state = root/'prefs/rgb.json'
    env=mod['rgb_apply'].__globals__
    with patch.dict(env,RGB_STATE=state,rgb_node=lambda:node,status=mod['rgb_status']),patch('time.sleep'):
        plugin=mod['Plugin']()
        await plugin._main()
        assert not (await plugin.status())['saved']
        result=await plugin.change('rgb',cfg)
        assert result==dict(cfg,available=True,saved=True)
        assert node.read_bytes()==b''.join(reports(cfg))
        with patch('os.write',return_value=1):
            try: await plugin.change('rgb',base)
            except OSError: pass
            else: raise AssertionError('short write')
        assert (await plugin.status())==result
        node.unlink()
        assert not (await plugin.status())['available']
with tempfile.TemporaryDirectory() as tmp:
    asyncio.run(check(Path(tmp)))
print('Sugar Control RGB checks passed')
