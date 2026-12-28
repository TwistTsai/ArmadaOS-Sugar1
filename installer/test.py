import json
from pathlib import Path
from install import *
dev=json.load(open('layout.json'))['blockdevices'][0]
parts=tuple(Partition(n,p['start']//8,p['start']//8+p['size']//4096,p['partlabel'],p['parttype'],p['partuuid']) for n,p in enumerate(dev['children'],1))
t=Table('/dev/sda',4096,6,dev['size']//4096-6,'00000000-0000-0000-0000-000000000000',parts)
p=sugar_plan(t)
print(p.script())
for a in p.create: print(a.name,(a.end-a.start)*4096/GIB)
print('Android size', (p.userdata_end-p.userdata.start)*4096/GIB)
for bad in (replace(t,device='/dev/sdb'),replace(t,sector_size=512),replace(t,parts=parts[:-1]),replace(t,parts=parts+p.create),replace(t,parts=parts[:-1]+(replace(parts[-1],start=0),))):
    try:sugar_plan(bad)
    except Error:pass
    else:raise AssertionError
print('geometry and refusal checks passed')

# Actual 4Kn device geometry. Android filesystem identifiers have been omitted.
import install as api
from unittest.mock import patch, MagicMock, call
import contextlib
live=json.load(open('installed.json'))['blockdevices'][0]['children']
existing=tuple(Partition(int(x['name'][3:]), x['start']//8, x['start']//8+x['size']//4096,
                          x['partlabel'],x['parttype'],f'00000000-0000-0000-0000-{i:012x}')
               for i,x in enumerate(live,1))
disk=replace(t,parts=existing)
reinstall=sugar_plan(disk)
assert reinstall.operation=='reinstall' and reinstall.create==existing[15:]
assert reinstall.userdata_end==existing[14].end and not reinstall.remove
def rejected(fn,*args):
    try: fn(*args)
    except Error: return
    raise AssertionError(fn)
for n in range(18):
    part=existing[n]
    for attr,v in [('number',99),('start',part.start+1),('end',part.end-1),('type','foreign'),('name','foreign')]:
        rejected(sugar_plan,replace(disk,parts=existing[:n]+(replace(part,**{attr:v}),)+existing[n+1:]))
for bad in (existing[:16],existing[:17],existing+(replace(existing[-1],number=19),)):
    rejected(sugar_plan,replace(disk,parts=bad))
for cmd,plan in [('install',reinstall),('reinstall',p)]:
    rejected(confirm,plan,cmd)
for plan,cmd,answers in [(p,'install',['ERASE ANDROID DATA','INSTALL 58']),
                         (reinstall,'reinstall',['ERASE ARMADAOS','REINSTALL 16-18'])]:
    assert not confirm(plan,'check')
    with patch.object(api.sys,'stdin',isatty=lambda:True):
        for replies,ok in [([''],False),([answers[0],'wrong'],False),(answers,True)]:
            with patch('builtins.input',side_effect=replies):
                assert confirm(plan,cmd)==ok
def probe(cmd,*args):
    if cmd=='lsblk': return ''
    assert cmd=='blkid'
    part=live[int(args[-1][8:])-1]
    return 'TYPE={fstype}\nLABEL={label}\nUUID={uuid}'.format(**part)
for n in (16,17,18):
    node=part_node('/dev/sda',n)
    with patch.object(api,'output',side_effect=probe):
        check_filesystem(node,n)
    for key in ['TYPE','LABEL','UUID']:
        with patch.object(api,'output',return_value=probe('blkid',node).replace(key+'=',key+'=bad')):
            rejected(check_filesystem,node,n)
items=[{'number':n} for n in (16,17,18)]
with contextlib.ExitStack() as stack:
    def stub(obj,name,**kw):return stack.enter_context(patch.object(obj,name,**kw))
    stub(api,'refuse_boot_disk')
    idle=stub(api,'require_idle')
    stub(Plan,'verify_kernel')
    table=stub(api,'read_table',return_value=disk)
    out=stub(api,'output',side_effect=probe)
    write=stub(Plan,'write',side_effect=AssertionError('GPT write'))
    stub(api,'prepare_fresh',side_effect=AssertionError('fresh path'))
    raw=stub(api,'extract')
    commands=stub(api,'run')
    stub(api,'mounted',return_value=contextlib.nullcontext(Path('/mock')))
    stub(api,'configure')
    stub(api.os,'sync')
    install(reinstall,items)
    assert [c.args[-1] for c in raw.call_args_list]==['/dev/sda18','/dev/sda17','/dev/sda16']
    assert commands.call_args_list==[call('btrfs','filesystem','resize','max',Path('/mock')),call('udevadm','settle')]
    assert all(c.args[0].remove==existing[15:] for c in idle.call_args_list)
    raw.reset_mock()
    table.return_value=t
    rejected(install,reinstall,items)
    table.return_value=disk
    out.side_effect=lambda *a:'/mounted'
    rejected(install,reinstall,items)
    out.side_effect=probe
    idle.side_effect=Error('busy')
    rejected(install,reinstall,items)
    raw.assert_not_called()
    write.assert_not_called()
print('REINSTALL tests passed: live GPT, filesystem identity, mode, confirmation, mount and write isolation')
rejected(reinstall.script)
